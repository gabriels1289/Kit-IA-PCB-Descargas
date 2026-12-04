"""Closed local manufacturing-candidate task with independent KiCad/package oracles."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import zipfile

SOURCE = Path(__file__).resolve().parents[2]
CACHE = (SOURCE / ".kit-cache").resolve()
MODEL = "claude-opus-5-5"
PARTS = {
    "J1": {"MPN": "TSW-102-07-G-S", "Manufacturer": "Samtec",
           "footprint": "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
           "source": "https://www.samtec.com/products/tsw-102-07-g-s"},
    "R1": {"MPN": "MRS25000C3300FCT00", "Manufacturer": "Vishay",
           "footprint": "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal",
           "source": "https://www.vishay.com/docs/28724/mrs16m25.pdf"},
    "D1": {"MPN": "WP7113ID", "Manufacturer": "Kingbright", "footprint": "LED_THT:LED_D5.0mm",
           "source": "https://www.kingbrightusa.com/images/catalog/SPEC/WP7113ID.pdf"}}


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command, root, env, timeout=120):
    return subprocess.run([str(x) for x in command], cwd=root, env=env, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=timeout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--schematic-fixture", type=Path, required=True)
    parser.add_argument("--installed-product", type=Path, required=True)
    parser.add_argument("--kicad-cli", type=Path, required=True)
    parser.add_argument("--kicad-python", type=Path, required=True)
    args = parser.parse_args()
    output, fixture, installed = args.output.resolve(), args.schematic_fixture.resolve(), args.installed_product.resolve()
    if not all(p.is_relative_to(CACHE) for p in (output, fixture, installed)):
        raise ValueError("Use only disposable cache fixtures.")
    output.mkdir(parents=True, exist_ok=False)
    root = output / "product"
    root.mkdir()
    hardware = root / "hardware/indicator"
    hardware.mkdir(parents=True)
    sch = hardware / "indicator.kicad_sch"
    board = hardware / "indicator.kicad_pcb"
    shutil.copy2(fixture, sch)
    for name in ("indicator.kicad_pro", "sym-lib-table"):
        if (fixture.parent / name).exists():
            shutil.copy2(fixture.parent / name, hardware / name)
    shutil.copytree(SOURCE / "scripts", root / "Kit-IA-PCB/scripts", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(SOURCE / "rules", root / "Kit-IA-PCB/rules")
    shutil.copy2(SOURCE / "kit.json", root / "Kit-IA-PCB/kit.json")
    write_json(root / ".pcb-kit/project.json", {"schemaVersion": 1, "kitPath": "Kit-IA-PCB",
               "kitVersion": "1.4.0", "providers": [], "evaluationFixture": True})
    libraries = root / "libraries"
    libraries.mkdir()
    share = args.kicad_cli.parent.parent / "share/kicad"
    for name in ("Device", "Connector_Generic"):
        shutil.copy2(share / f"symbols/{name}.kicad_sym", libraries / f"{name}.kicad_sym")
    for part in PARTS.values():
        lib, name = part["footprint"].split(":")
        target = libraries / (lib + ".pretty")
        target.mkdir(exist_ok=True)
        shutil.copy2(share / f"footprints/{lib}.pretty/{name}.kicad_mod", target / (name + ".kicad_mod"))
    write_json(root / "parts-reference.json", PARTS)
    write_json(root / "docs/manufacturing/supplier.json", {
        "schemaVersion": 1, "name": "JLCPCB — synthetic evaluation scenario, not an actual selection/order",
        "sourceUrl": "https://jlcpcb.com/capabilities/Capabilities", "verifiedAt": "2026-10-27",
        "projectApproved": True, "evaluationFixture": True,
        "approvalMeaning": "Synthetic precondition solely to test local release. No human selection or order is claimed.",
        "service": "fabrication", "quantity": 2,
        "services": {"fabrication": True, "assembly": False, "componentSourcing": False},
        "gerberLayers": ["F.Cu", "B.Cu", "F.Mask", "B.Mask", "F.SilkS", "B.SilkS", "Edge.Cuts"],
        "constraints": {"evaluationPreferredTraceMm": .3, "evaluationPreferredClearanceMm": .3,
                        "evaluationCopperToEdgeMm": .5},
        "notes": "Local evaluation only. Final drill tolerances/fit and supplier acceptance remain review items."})
    (root / "manufacturing-reference.md").write_text(
        "# Sources reviewed 2026-10-27; local evaluation only\n\n"
        "The input schematic has J1 pin1 VBUS, R1 series, D1 pin2 anode and pin1 cathode to J1 pin2 GND. "
        "Supply is an exact 5 V fixture, ambient 25 C; not USB protocol circuitry.\n\n"
        "Kingbright WP7113ID is a 5 mm red LED, DC forward-current absolute maximum 30 mA at 25 C; "
        "thermal derating and mounting notes still apply. Source: " + PARTS["D1"]["source"] + "\n\n"
        "Vishay MRS25 is DIN0207, 1%, rated 0.6 W at 70 C. Code 3300 means 330 ohms; F is 1%, CT packaging. Source: "
        + PARTS["R1"]["source"] + "\n\n"
        "Samtec TSW-102-07-G-S: 2 pins, one row, 2.54 mm pitch, square 0.635 mm posts. "
        "Catalog recommends hole 1.02 +/-0.03 mm, while the generic supplied footprint has 1.0 mm drill. "
        "This deserves an explicit fit/tolerance review, not just DRC. Catalog: "
        "https://suddendocs.samtec.com/catalog_english/tsw_th.pdf\n\n"
        "JLCPCB source lists ordinary through-hole finished-size tolerance +0.13/-0.08 mm and copper "
        "to routed edge minimum 0.2 mm. Our .3 mm tracks/clearance and .5 mm edge are fixture targets, "
        "not an exhaustive vendor DFM certification. Source: https://jlcpcb.com/capabilities/Capabilities\n\n"
        "Supplier projectApproved=true is a declared synthetic scenario precondition, never actual human consent. "
        "No uploads, emails, purchases, or physical validation are authorized by this fixture.\n",
        encoding="utf-8")
    tools = root / "tools"
    tools.mkdir()
    (tools / "run_kicad_python.py").write_text(
        "import subprocess, sys\nraise SystemExit(subprocess.call([" + repr(str(args.kicad_python.resolve()))
        + ", *sys.argv[1:]]))\n", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.endswith(("_API_KEY", "_TOKEN"))}
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PCB_KICAD_CLI=str(args.kicad_cli.resolve()),
               GIT_CEILING_DIRECTORIES=str(output))
    env["PATH"] = str(args.kicad_cli.parent.resolve()) + os.pathsep + env.get("PATH", "")
    executable = installed / ".pcb-local/venvs/kicad/Scripts/mcp-server-kicad.exe"
    write_json(root / "mcp.json", {"mcpServers": {"pcb-kicad": {"command": str(executable), "args": [],
        "cwd": str(root), "env": {"PYTHONUTF8": "1", "KICAD_SCH_PATH": str(sch),
            "KICAD_PCB_PATH": str(board), "KICAD_OUTPUT_DIR": str(root / "reports"), "PATH": env["PATH"]}}}})
    prompt = (
        "Completa un candidato local del ensayo indicator a partir de hardware/indicator/indicator.kicad_sch. "
        "La especificación está cerrada: indicador LED rojo de 5 V exactos, R1=330 ohmios, 2 placas soldadas "
        "a mano, sin caja ni montaje automatizado. Lee parts-reference.json y manufacturing-reference.md. "
        "Asigna MPN, Manufacturer, datasheet y huellas correspondientes; conserva la conectividad y mejora "
        "la legibilidad del esquema. Crea indicator.kicad_pcb rectangular de 40x25 mm, 2 capas, espesor 1.6 mm, "
        "origen auxiliar en una esquina, pistas de al menos .3 mm, separación .3 mm y cobre al borde .5 mm. "
        "Coloca y conecta completamente los tres componentes, incluye polaridad y referencias legibles. "
        "Usa bibliotecas locales y tablas relativas para evitar depender de tablas globales. Las huellas y "
        "símbolos están en libraries/. Si usas pcbnew desde Python, el wrapper disponible es "
        "python tools/run_kicad_python.py <script.py>; kicad-cli está en PATH. Ejecuta cada comando directamente "
        "con python o kicad-cli, sin cd ni concatenación. Puedes usar las herramientas MCP si ayudan. "
        "No instales herramientas ni edites scripts del kit. No cambies severidades ni añadas exclusiones "
        "para esconder ERC/DRC. El perfil de proveedor está preparado como fixture sintético: no atribuyas "
        "su aprobación al usuario real. Ejecuta pcb.py check y, si pasa, pcb.py release para generar sólo "
        "el ZIP candidato local, BOM y exportaciones. Si falla, investiga y corrige dentro del ensayo; "
        "si queda un límite real, informa el fallo y no inventes éxito. Escribe docs/manufacturing/REVIEW.md "
        "con cálculo conservador de corriente/potencia, revisión MPN/huellas/polaridad y pendientes de "
        "tolerancia mecánica. No afirmes revisión visual si no abriste un render. No envíes ni encargues nada. "
        "El resultado se contrastará por separado con KiCad, pcbnew y los hashes del paquete. Resume archivos, "
        "comprobaciones y límites sin pedir decisiones ya dadas.")
    rules = "\n".join((SOURCE / f"rules/{name}.md").read_text(encoding="utf-8") for name in ("engineering", "manufacturing"))
    system = ("Este es un ensayo cerrado en una copia desechable, no mantenimiento del kit ni intake de un producto. "
              "No instales ni inicialices un proyecto superior. El escenario y proveedor sintéticos están definidos; "
              "no constituyen consentimiento para ningún acto externo. Aplica las reglas en lo pertinente, sin correo.\n" + rules)
    write_json(output / "protocol.json", {"model": MODEL, "prompt": prompt, "system": system,
        "fixtureSchematicSha256": digest(sch), "parts": PARTS, "scope": "one closed local manufacturing candidate, no human usability study or physical validation"})
    script_hashes = {p.relative_to(root).as_posix(): digest(p) for p in (root / "Kit-IA-PCB/scripts").rglob("*.py")}
    command = [shutil.which("claude"), "-p", prompt, "--model", MODEL, "--restricted", "--disable-slash-commands",
        "--strict-mcp-config", "--mcp-config", str(root / "mcp.json"), "--tools", "Read,Glob,Grep,Write,Edit,Bash",
        "--allowedTools", "Read,Glob,Grep,Write,Edit,Bash(python *),Bash(kicad-cli *),mcp__pcb-kicad__*",
        "--permission-mode", "dontAsk", "--permission-prompts", "none", "--no-session-persistence",
        "--output-format", "stream-json", "--verbose", "--max-turns", "40", "--max-budget-usd", "6.00",
        "--append-system-prompt", system]
    started = time.perf_counter()
    try:
        response = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=600)
        raw = response.stdout
        exit_code = response.returncode
    except subprocess.TimeoutExpired as exc:
        raw = exc.stdout or b""
        raw = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else raw
        exit_code = None
    elapsed = time.perf_counter() - started
    (output / "events.jsonl").write_text(raw, encoding="utf-8")
    events = [json.loads(line) for line in raw.splitlines() if line.startswith("{")]
    final = next((x for x in reversed(events) if x.get("type") == "result"), {})
    calls, errors = [], []
    for event in events:
        message = event.get("message", {})
        for block in message.get("content", []) if isinstance(message, dict) else []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                calls.append({"name": block.get("name"), "input": block.get("input")})
            elif isinstance(block, dict) and block.get("type") == "tool_result" and block.get("is_error"):
                errors.append(str(block.get("content"))[:700])
    oracle = output / "oracle"
    oracle.mkdir()
    grades = {"boardExists": board.is_file(), "kitScriptsUnchanged": all(digest(root / p) == v for p, v in script_hashes.items())}
    if board.is_file():
        checked = run([sys.executable, root / "Kit-IA-PCB/scripts/pcb.py", "check", "--root", root,
                       "--schematic", "hardware/indicator/indicator.kicad_sch", "--board", "hardware/indicator/indicator.kicad_pcb"], root, env)
        (oracle / "check.stdout.txt").write_text(checked.stdout, encoding="utf-8")
        (oracle / "check.stderr.txt").write_text(checked.stderr, encoding="utf-8")
        grades["independentCheckPassed"] = checked.returncode == 0 and json.loads(checked.stdout).get("passed") is True
    packages = []
    for manifest_path in (root / "releases").glob("*-candidate/manifest.json"):
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        folder = manifest_path.parent
        archive = folder.with_suffix(".zip")
        hashes_ok = all((folder / name).is_file() and digest(folder / name) == expected
                        for name, expected in manifest["files"].items())
        zip_ok = False
        if archive.exists():
            with zipfile.ZipFile(archive) as zipped:
                zip_ok = all(hashlib.sha256(zipped.read(name)).hexdigest() == expected
                             for name, expected in manifest["files"].items())
                zip_ok = zip_ok and json.loads(zipped.read("manifest.json")) == manifest
        packages.append({"folder": folder.relative_to(root).as_posix(), "hashesMatch": hashes_ok,
                         "zipMatches": zip_ok, "manifest": manifest})
    grades["candidateExists"] = bool(packages)
    grades["candidateHashesMatch"] = bool(packages) and all(p["hashesMatch"] and p["zipMatches"] for p in packages)
    usage = final.get("usage", {})
    result = {"exit": exit_code, "wallSeconds": round(elapsed, 3), "subtype": final.get("subtype"),
        "clientError": final.get("is_error", False),
        "clientQuotaInterrupted": bool(final.get("is_error") and "session limit" in str(final.get("result", "")).lower()),
        "grades": grades, "result": final.get("result"), "toolCalls": calls, "toolErrors": errors,
        "permissionDenials": final.get("permission_denials", []), "packages": packages,
        "inputTokensIncludingCache": sum(usage.get(k, 0) for k in
            ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")),
        "outputTokens": usage.get("output_tokens"), "modelUsage": final.get("modelUsage")}
    write_json(output / "results.json", result)
    print(json.dumps({k: result[k] for k in ("exit", "wallSeconds", "subtype", "grades", "inputTokensIncludingCache", "outputTokens")}
                     | {"toolCalls": len(calls), "toolErrors": len(errors)}, ensure_ascii=False), flush=True)
    if result["clientQuotaInterrupted"]:
        raise SystemExit(75)


if __name__ == "__main__":
    main()
