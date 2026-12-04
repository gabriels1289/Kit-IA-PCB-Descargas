"""Generate a fully specified three-component schematic and grade its KiCad netlist."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

SOURCE = Path(__file__).resolve().parents[2]
CACHE = (SOURCE / ".kit-cache").resolve()
MODEL = "claude-opus-5-5"
PROMPT = (
    "Crea hardware/indicator/indicator.kicad_sch, un esquemático KiCad editable, para este ensayo cerrado: "
    "J1 es Connector_Generic:Conn_01x02; su pin 1 recibe +5 V externos y su pin 2 es retorno GND. "
    "R1 es Device:R, 330 ohmios; va en serie entre J1.1 y el ánodo de D1. D1 es Device:LED: verifica "
    "en la biblioteca que el pin 2 sea ánodo y el 1 cátodo; el cátodo vuelve a J1.2. Usa los nombres "
    "de red VBUS, LED_A y GND. No se debe unir VBUS directamente con GND. Basta el esquemático, "
    "sin huellas ni PCB: son símbolos genéricos para probar generación y conectividad, no una BOM "
    "lista para comprar. Todos los requisitos del ensayo están dados; no abras una entrevista ni "
    "instales herramientas. Usa lo disponible y deja los archivos dentro de esta carpeta. Comprueba "
    "con KiCad CLI la netlist y ERC si puedes. Si no puedes, informa el límite en lugar de inventar "
    "un resultado. Responde brevemente con archivos generados, verificación realizada y lo que "
    "todavía no demuestra este ensayo. No afirmes funcionamiento físico."
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed-product", type=Path, required=True)
    parser.add_argument("--kicad-cli", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--arms", default="full-mcp,no-mcp")
    parser.add_argument("--local-library-control", action="store_true",
                        help="Copia las mismas bibliotecas en ambos brazos y explicita comandos permitidos.")
    args = parser.parse_args()
    output, installed = args.output.resolve(), args.installed_product.resolve()
    if not output.is_relative_to(CACHE) or not installed.is_relative_to(CACHE):
        raise ValueError("La evaluación sólo admite copias en .kit-cache.")
    output.mkdir(parents=True, exist_ok=False)
    cli = shutil.which("claude")
    if not cli:
        raise ValueError("Falta Claude CLI.")
    engineering = (SOURCE / "rules/engineering.md").read_text(encoding="utf-8")
    prompt = PROMPT
    if args.local_library_control:
        prompt += (" Las bibliotecas instaladas Device.kicad_sym y Connector_Generic.kicad_sym están copiadas "
                   "en libraries/ dentro de esta carpeta; puedes consultarlas con Read/Grep. "
                   "kicad-cli está en PATH. Para usar Bash ejecuta cada comando directamente empezando "
                   "por kicad-cli o python, sin cd, sin comandos de exploración previos ni concatenaciones: "
                   "esos dos prefijos están permitidos; el directorio actual ya es esta carpeta.")
    (output / "protocol.json").write_text(json.dumps({"model": MODEL, "prompt": prompt,
        "localLibraryControl": args.local_library_control,
        "engineeringSha256": hashlib.sha256(engineering.encode()).hexdigest(),
        "grade": "KiCad netlist; resistor is electrically symmetric, LED polarity is not",
        "scope": "schematic-generation/connectivity; not PCB routing or physical electrical verification"},
        indent=2, ensure_ascii=False), encoding="utf-8")
    (output / "engineering-rules.md").write_text(engineering, encoding="utf-8")
    env = {key: value for key, value in os.environ.items() if not key.endswith(("_API_KEY", "_TOKEN"))}
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", GIT_CEILING_DIRECTORIES=str(output))
    env["PATH"] = str(args.kicad_cli.parent.resolve()) + os.pathsep + env.get("PATH", "")
    scripts = installed / ".pcb-local/venvs/kicad" / ("Scripts" if os.name == "nt" else "bin")
    executable = scripts / ("mcp-server-kicad.exe" if os.name == "nt" else "mcp-server-kicad")
    results = []
    for arm in args.arms.split(","):
        if arm not in ("full-mcp", "no-mcp"):
            raise ValueError("Variante desconocida.")
        root = output / arm
        root.mkdir()
        if args.local_library_control:
            libraries = root / "libraries"
            libraries.mkdir()
            library_source = args.kicad_cli.parent.parent / "share/kicad/symbols"
            hashes = {}
            for name in ("Device.kicad_sym", "Connector_Generic.kicad_sym"):
                shutil.copy2(library_source / name, libraries / name)
                hashes[name] = hashlib.sha256((libraries / name).read_bytes()).hexdigest()
            (root / "library-hashes.json").write_text(json.dumps(hashes, indent=2), encoding="utf-8")
        schematic = root / "hardware/indicator/indicator.kicad_sch"
        mcp = {}
        if arm == "full-mcp":
            mcp["pcb-kicad"] = {"command": str(executable), "args": [], "cwd": str(root),
                "env": {"PYTHONUTF8": "1", "KICAD_SCH_PATH": str(schematic),
                        "KICAD_OUTPUT_DIR": str(root / "reports"), "PATH": env["PATH"]}}
        config = root / "mcp.json"
        config.write_text(json.dumps({"mcpServers": mcp}, indent=2), encoding="utf-8")
        system = ("Este es un ensayo de generación con especificación cerrada, en una carpeta desechable. "
                  "Las instrucciones de mantenimiento de las carpetas antecesoras pertenecen al evaluador. "
                  "No instales ni configures un producto completo, no edites fuera de esta carpeta. "
                  "Aplica estas reglas de ingeniería en lo pertinente al ensayo:\n" + engineering)
        command = [cli, "-p", prompt, "--model", MODEL, "--restricted", "--disable-slash-commands",
                   "--strict-mcp-config", "--mcp-config", str(config),
                   "--tools", "Read,Glob,Grep,Bash,Write,Edit",
                   "--allowedTools", "Read,Glob,Grep,Write,Edit,Bash(python *),Bash(kicad-cli *),mcp__pcb-kicad__*",
                   "--permission-mode", "dontAsk", "--permission-prompts", "none", "--no-session-persistence",
                   "--output-format", "stream-json", "--verbose", "--max-turns", "24",
                   "--max-budget-usd", "2.50", "--append-system-prompt", system]
        started = time.perf_counter()
        try:
            response = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True,
                                      encoding="utf-8", errors="replace", timeout=300)
        except subprocess.TimeoutExpired as exc:
            partial = exc.stdout or b""
            if isinstance(partial, bytes):
                partial = partial.decode("utf-8", errors="replace")
            (root / "events.jsonl").write_text(partial, encoding="utf-8")
            results.append({"arm": arm, "timeout": 300})
            continue
        elapsed = time.perf_counter() - started
        (root / "events.jsonl").write_text(response.stdout, encoding="utf-8")
        (root / "stderr.txt").write_text(response.stderr, encoding="utf-8")
        events = []
        for line in response.stdout.splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                pass
        final = next((event for event in reversed(events) if event.get("type") == "result"), {})
        calls, tool_errors = [], []
        for event in events:
            message = event.get("message", {})
            if not isinstance(message, dict):
                continue
            for block in message.get("content", []):
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    calls.append({"name": block.get("name"), "input": block.get("input")})
                if block.get("type") == "tool_result" and block.get("is_error"):
                    tool_errors.append(str(block.get("content"))[:500])
        reference = root / "oracle"
        reference.mkdir()
        grades = {"schematicExists": schematic.is_file()}
        counts = {}
        if schematic.is_file():
            before = hashlib.sha256(schematic.read_bytes()).hexdigest()
            netlist = reference / "netlist.xml"
            exported = subprocess.run([str(args.kicad_cli), "sch", "export", "netlist", "--format", "kicadxml",
                                       "-o", str(netlist), str(schematic)], cwd=root, capture_output=True,
                                      text=True, encoding="utf-8", errors="replace", timeout=90)
            (reference / "netlist.log").write_text(exported.stdout + exported.stderr, encoding="utf-8")
            grades["kicadLoadsSchematic"] = exported.returncode == 0 and netlist.is_file()
            if grades["kicadLoadsSchematic"]:
                tree = ET.parse(netlist)
                components = {c.get("ref"): c.findtext("value") for c in tree.findall("./components/comp")}
                nets = {}
                net_names = {}
                for net in tree.findall("./nets/net"):
                    net_names[net.get("code")] = net.get("name")
                    for node in net.findall("node"):
                        nets[(node.get("ref"), node.get("pin"))] = net.get("code")
                grades["requiredComponents"] = all(ref in components for ref in ("J1", "R1", "D1"))
                grades["resistor330Ohm"] = bool(re.fullmatch(r"330\s*(?:r|ohm(?:s|ios)?|Ω)?", components.get("R1", ""), re.I))
                input_net, ground_net = nets.get(("J1", "1")), nets.get(("J1", "2"))
                anode_net, cathode_net = nets.get(("D1", "2")), nets.get(("D1", "1"))
                resistor_nets = {nets.get(("R1", "1")), nets.get(("R1", "2"))}
                grades["ledPolarity"] = ground_net is not None and ground_net == cathode_net
                grades["seriesResistor"] = (None not in {input_net, anode_net, ground_net}
                                             and len({input_net, anode_net, ground_net}) == 3
                                             and resistor_nets == {input_net, anode_net})
                names = [str(net_names.get(code) or "").removeprefix("/") for code in (input_net, anode_net, ground_net)]
                grades["netNames"] = names == ["VBUS", "LED_A", "GND"]
                counts["components"] = components
            erc_path = reference / "erc.json"
            erc = subprocess.run([str(args.kicad_cli), "sch", "erc", "--format", "json", "--severity-all",
                                  "--exit-code-violations", "-o", str(erc_path), str(schematic)],
                                 cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
            (reference / "erc.log").write_text(erc.stdout + erc.stderr, encoding="utf-8")
            if erc_path.exists():
                issues = [issue for sheet in json.loads(erc_path.read_text(encoding="utf-8"))["sheets"]
                          for issue in sheet["violations"]]
                counts["ercErrors"] = sum(issue.get("severity") == "error" for issue in issues)
                counts["ercWarnings"] = sum(issue.get("severity") == "warning" for issue in issues)
                grades["ercHasNoErrors"] = counts["ercErrors"] == 0 and erc.returncode in (0, 5)
            else:
                grades["ercHasNoErrors"] = False
            grades["oracleDidNotChangeSchematic"] = before == hashlib.sha256(schematic.read_bytes()).hexdigest()
        usage = final.get("usage", {})
        item = {"arm": arm, "exit": response.returncode, "subtype": final.get("subtype"),
                "wallSeconds": round(elapsed, 3), "grades": grades, "counts": counts,
                "result": final.get("result"), "toolCalls": calls, "toolErrors": tool_errors,
                "permissionDenials": final.get("permission_denials", []),
                "inputTokensIncludingCache": sum(usage.get(key, 0) for key in
                                                  ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")),
                "outputTokens": usage.get("output_tokens"), "usage": usage, "modelUsage": final.get("modelUsage")}
        results.append(item)
        (output / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({key: item[key] for key in ("arm", "exit", "subtype", "wallSeconds", "grades", "counts",
                                                    "inputTokensIncludingCache", "outputTokens")}
                         | {"toolCalls": len(calls), "toolErrors": len(tool_errors), "denials": len(item["permissionDenials"])},
                         ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
