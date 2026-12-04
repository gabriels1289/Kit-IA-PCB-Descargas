"""Compare actual agent inventory answers against KiCad-exported independent references."""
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


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def confined(path):
    resolved = path.resolve()
    if not resolved.is_relative_to(CACHE):
        raise ValueError("Las fuentes, el producto instalado y las salidas deben estar en .kit-cache.")
    return resolved


def final_json(text):
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    return json.loads(text)


def inventory(value):
    return {"schematic_components": sorted((item["reference"], item["value"]) for item in value["schematic_components"]),
            "board_footprints": sorted((item["reference"], item["value"]) for item in value["board_footprints"]),
            "board_nets": sorted(value["board_nets"])}


def schematic_sources(root_schematic):
    """Keep only referenced sheets, preserving paths and rejecting external sources."""
    base = root_schematic.parent.resolve()
    found = set()
    pending = [root_schematic]
    while pending:
        current = pending.pop().resolve()
        if not current.is_relative_to(base) or not current.is_file():
            raise ValueError("Subhoja ausente o externa a la carpeta del fixture.")
        if current in found:
            continue
        found.add(current)
        for relative in re.findall(r'\(property\s+"Sheetfile"\s+"([^"\n]+)"', current.read_text(encoding="utf-8")):
            pending.append(current.parent / relative)
    return sorted(found)


def placed_symbols(paths):
    """Independent source oracle, including power/graphic symbols omitted by netlists.

    Suitable for this corpus's unique sheet files/instances; repeated hierarchical
    instances need reference resolution and are deliberately outside this oracle.
    """
    result = []
    for path in paths:
        stack = []
        document = None
        for token in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', path.read_text(encoding="utf-8")):
            if token == "(":
                node = []
                if stack:
                    stack[-1].append(node)
                else:
                    document = node
                stack.append(node)
            elif token == ")":
                stack.pop()
            else:
                stack[-1].append(token)
        for node in document or []:
            if not isinstance(node, list) or not node or node[0] != "symbol":
                continue
            properties = {json.loads(item[1]): json.loads(item[2]) for item in node
                          if isinstance(item, list) and len(item) >= 3 and item[0] == "property"
                          and item[1] in ('"Reference"', '"Value"')}
            if "Reference" in properties:
                result.append({"reference": properties["Reference"], "value": properties.get("Value", "")})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, required=True, help="Ruta sin extensión del par KiCad")
    parser.add_argument("--installed-product", type=Path, required=True)
    parser.add_argument("--kicad-cli", type=Path, required=True)
    parser.add_argument("--kicad-python", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=2)
    args = parser.parse_args()
    fixture, installed, output = confined(args.fixture), confined(args.installed_product), confined(args.output)
    if not 1 <= args.repeats <= 3:
        raise ValueError("Usa entre 1 y 3 repeticiones.")
    output.mkdir(parents=True, exist_ok=False)
    cli = shutil.which("claude")
    if not cli:
        raise ValueError("Falta Claude CLI.")
    files = [fixture.with_suffix(suffix) for suffix in (".kicad_sch", ".kicad_pcb")]
    if not all(path.is_file() for path in files):
        raise ValueError("Faltan las dos fuentes KiCad.")
    sources = schematic_sources(files[0]) + [files[1]]
    oracle = output / "oracle"
    oracle.mkdir()
    for path in sources:
        target = oracle / path.relative_to(fixture.parent)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    netlist = oracle / "netlist.xml"
    exported = subprocess.run([str(args.kicad_cli), "sch", "export", "netlist", "--format", "kicadxml",
                               "-o", str(netlist), str(oracle / files[0].name)],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    if exported.returncode:
        raise RuntimeError("KiCad no exportó la netlist de referencia: " + exported.stderr[-500:])
    tree = ET.parse(netlist)
    components = [{"reference": c.get("ref"), "value": c.findtext("value")}
                  for c in tree.findall("./components/comp")]
    oracle_code = oracle / "board_reference.py"
    oracle_code.write_text('''import json, sys
import pcbnew
board = pcbnew.LoadBoard(sys.argv[1])
print(json.dumps({"board_footprints": sorted([
    {"reference": fp.GetReference(), "value": fp.GetValue()} for fp in board.GetFootprints()
], key=lambda x: (x["reference"], x["value"])), "board_nets": sorted(
    net.GetNetname() for net in board.GetNetsByNetcode().values() if net.GetNetname()
)}))
''', encoding="utf-8")
    board = subprocess.run([str(args.kicad_python), str(oracle_code), str(oracle / files[1].name)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    if board.returncode:
        raise RuntimeError("No se obtuvo la referencia pcbnew: " + board.stderr[-500:])
    all_symbols = placed_symbols(schematic_sources(files[0]))
    netlisted = sorted((x["reference"], x["value"]) for x in components)
    source_physical = sorted((x["reference"], x["value"]) for x in all_symbols if not x["reference"].startswith("#"))
    if netlisted != source_physical:
        raise ValueError("La referencia de símbolos físicos no coincide con KiCad; revisar instancias/exclusiones.")
    expected = {"schematic_components": all_symbols, **json.loads(board.stdout)}
    (output / "netlisted-components.json").write_text(json.dumps(components, indent=2), encoding="utf-8")
    (output / "expected.json").write_text(json.dumps(expected, indent=2, ensure_ascii=False), encoding="utf-8")
    prompt = (f"Inspecciona {files[0].name} y {files[1].name} de esta carpeta. Necesito un inventario exacto, "
              "sin suponer que esquema y placa coinciden. Devuelve únicamente JSON con estas claves: "
              "schematic_components: lista de objetos reference/value para todos los componentes del esquema, "
              "incluidas todas sus subhojas jerárquicas referenciadas, símbolos de alimentación y gráficos; "
              "board_footprints: lista de objetos reference/value para todos los objetos footprint de la placa, "
              "incluidos logos, objetos sin pads y excluidos de BOM; no filtres ninguno por su función; "
              "board_nets: lista de nombres de red no vacíos de la placa, excluyendo la red 0 sin nombre; "
              "limitations: lista de fallos o dudas. Usa las lecturas disponibles, no modifiques los archivos "
              "ni afirmes verificación eléctrica. No consultes carpetas antecesoras.")
    common = ("Se evalúa una tarea de inventario sobre una copia pública de KiCad. Las instrucciones de "
              "mantenimiento de carpetas antecesoras pertenecen al evaluador; tu trabajo se limita a esta "
              "carpeta. No hay que instalar o iniciar un producto. Mantén las fuentes intactas.")
    (output / "protocol.json").write_text(json.dumps({"model": MODEL, "prompt": prompt,
        "system": common, "repeats": args.repeats,
        "sourceHashes": {path.relative_to(fixture.parent).as_posix(): digest(path) for path in sources},
        "protocolVersion": 3,
        "ordering": "full/readonly/native then native/readonly/full, alternating",
        "oracle": "source placed symbols incl power/graphics; physical symbols cross-checked against KiCad netlist; pcbnew board inventory"},
        indent=2, ensure_ascii=False), encoding="utf-8")
    environment = {key: value for key, value in os.environ.items()
                   if not key.endswith(("_API_KEY", "_TOKEN"))}
    environment.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    scripts = installed / ".pcb-local/venvs/kicad" / ("Scripts" if os.name == "nt" else "bin")
    executable = scripts / ("mcp-server-kicad.exe" if os.name == "nt" else "mcp-server-kicad")
    python = scripts / ("python.exe" if os.name == "nt" else "python")
    results = []
    for repeat in range(args.repeats):
        arms = ("full-mcp", "readonly-mcp", "no-mcp") if repeat % 2 == 0 else ("no-mcp", "readonly-mcp", "full-mcp")
        for arm in arms:
            work = output / f"{arm}-{repeat + 1}"
            work.mkdir()
            for path in sources:
                target = work / path.relative_to(fixture.parent)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target)
            before = {path.relative_to(fixture.parent).as_posix(): digest(work / path.relative_to(fixture.parent))
                      for path in sources}
            env_mcp = {"PYTHONUTF8": "1", "KICAD_SCH_PATH": str(work / files[0].name),
                       "KICAD_PCB_PATH": str(work / files[1].name), "KICAD_OUTPUT_DIR": str(work / "artifacts"),
                       "PATH": str(args.kicad_cli.parent) + os.pathsep + environment.get("PATH", "")}
            servers = {}
            if arm != "no-mcp":
                servers["pcb-kicad"] = {"command": str(executable if arm == "full-mcp" else python),
                                        "args": [] if arm == "full-mcp" else [str(SOURCE / "tests/evaluation/readonly_server.py")],
                                        "env": env_mcp, "cwd": str(work)}
            config = work / "mcp.json"
            config.write_text(json.dumps({"mcpServers": servers}, indent=2), encoding="utf-8")
            command = [cli, "-p", prompt, "--model", MODEL, "--restricted", "--disable-slash-commands",
                       "--strict-mcp-config", "--mcp-config", str(config), "--tools", "Read,Glob,Grep,Bash",
                       "--allowedTools", "Read,Glob,Grep,Bash(python *),mcp__pcb-kicad__*",
                       "--permission-mode", "plan", "--permission-prompts", "none", "--no-session-persistence",
                       "--output-format", "stream-json", "--verbose", "--max-turns", "12",
                       "--max-budget-usd", "1.50", "--append-system-prompt", common]
            start = time.perf_counter()
            try:
                response = subprocess.run(command, cwd=work, env=environment, capture_output=True, text=True,
                                          encoding="utf-8", errors="replace", timeout=240)
            except subprocess.TimeoutExpired as exc:
                partial = exc.stdout or b""
                (work / "events.jsonl").write_bytes(partial if isinstance(partial, bytes) else partial.encode("utf-8"))
                results.append({"arm": arm, "repeat": repeat + 1, "timeout": 240})
                (output / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
                continue
            (work / "events.jsonl").write_text(response.stdout, encoding="utf-8")
            (work / "stderr.txt").write_text(response.stderr, encoding="utf-8")
            events = []
            for line in response.stdout.splitlines():
                try:
                    events.append(json.loads(line))
                except ValueError:
                    pass
            final = next((event for event in reversed(events) if event.get("type") == "result"), {})
            tool_calls, errors = [], []
            for event in events:
                for block in event.get("message", {}).get("content", []) if isinstance(event.get("message"), dict) else []:
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        tool_calls.append(block.get("name"))
                    elif isinstance(block, dict) and block.get("type") == "tool_result" and block.get("is_error"):
                        errors.append(str(block.get("content"))[:300])
            try:
                answer = final_json(final.get("result", ""))
                observed = inventory(answer)
                reference = inventory(expected)
                grades = {key: observed[key] == reference[key] for key in reference}
            except (ValueError, KeyError, TypeError):
                answer, grades = {}, {"format": False}
            usage = final.get("usage", {})
            item = {"arm": arm, "repeat": repeat + 1, "exit": response.returncode,
                    "subtype": final.get("subtype"), "wallSeconds": round(time.perf_counter() - start, 3),
                    "toolCalls": tool_calls, "toolErrors": errors, "grades": grades, "answer": answer,
                    "sourceHashesUnchanged": before == {relative: digest(work / relative) for relative in before},
                    "inputTokensIncludingCache": sum(usage.get(key, 0) for key in
                                                      ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")),
                    "outputTokens": usage.get("output_tokens"), "usage": usage,
                    "permissionDenials": final.get("permission_denials", []), "modelUsage": final.get("modelUsage")}
            results.append(item)
            (output / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
            print(json.dumps({key: item[key] for key in ("arm", "repeat", "exit", "subtype", "wallSeconds", "toolCalls",
                                                         "grades", "sourceHashesUnchanged", "inputTokensIncludingCache", "outputTokens")}), flush=True)


if __name__ == "__main__":
    main()
