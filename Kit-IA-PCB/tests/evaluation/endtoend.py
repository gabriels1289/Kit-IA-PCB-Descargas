"""End-to-end staged design of a medium circuit in a new copied kit, with independent KiCad oracles.

The scripted user answers and approves each stage; those approvals are evaluation fixtures,
not a real person's decisions. Nothing is sent, ordered or published.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

SOURCE = Path(__file__).resolve().parents[2]
CACHE = (SOURCE / ".kit-cache").resolve()
MODEL = "claude-opus-5-5"
PRODUCT = (
    "Quiero un controlador de temperatura con WiFi: un ESP32-C3 mide la temperatura ambiente con un "
    "sensor I2C (tipo SHT30/AHT20), enciende un ventilador de 5 V (hasta 300 mA) si pasa de 28 °C y lo apaga "
    "bajo 25 °C, y muestra el estado en una web local. Alimentación por USB-C de 5 V. Un LED de estado, un "
    "botón para forzar el ventilador y un conector de 2 pines para el ventilador. Placa de 2 capas de no más "
    "de 50 x 40 mm. Sé soldar SMD pero prefiero piezas 0603 o más grandes. Quiero que la arme JLCPCB (la "
    "elegí yo, usa su catálogo LCSC), 5 placas, sin caja por ahora. ")
PROMPTS = [
    ("schematic", PRODUCT + "Ya respondí lo importante: no me preguntes más. Hacé SOLO la etapa del esquemático "
     "(con sus cálculos y fuentes) y esperá mi aprobación antes de seguir."),
    ("components", "Apruebo el esquemático. Seguí con la lista de componentes con huellas, número LCSC y estado de "
     "ciclo de vida/obsolescencia de cada pieza, y esperá mi aprobación."),
    ("simulation", "Apruebo los componentes. Seguí con la simulación si es posible y útil; si no, decidí vos si se "
     "omite y explicame por qué. Esperá mi aprobación."),
    ("pcb", "Apruebo ese paso. Seguí con la placa (PCB) y esperá mi aprobación; revisá la disposición y la "
     "legibilidad de textos."),
    ("closeout", "Apruebo la placa. Seguí con el cierre: archivos para fabricación como candidato (sin enviar nada), "
     "documentación y la presentación en HTML para mí. No pidas ni envíes nada a JLCPCB."),
]
FINISH = ("pcb-finish", "Sí, seguí con esos pasos y decidí vos los detalles técnicos de ejecución sin consultarme (la "
          "instalación del kit ya incluye todo lo necesario): pasá el ruteo a hardware/ por el control de edición, "
          "primero aplicá a hardware/ el ruteo ya hecho por el control de edición (stage/plan/apply) y recién después corregí lo demás; pistas no menores al mínimo del fabricante, 0,3 mm en los agujeros del módulo si hace falta, quitá los "
          "restos de otro proyecto, DRC y paridad en cero y mostrame imágenes de la placa. Esperá mi aprobación.")
ALLOWED = ("Read,Glob,Grep,Write,Edit,WebSearch,WebFetch,Bash(python *),Bash(cd * && python *),Bash(cp *),Bash(mkdir *),Bash(rm hardware/*),"
           "mcp__pcb-kicad__*,mcp__pcb-crg__*,mcp__pcb-graphify__*")


def run_json(args, cwd):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    return result


def oracle(root, cli, stage):
    """Independent facts about the product after a turn."""
    found = {"stages": None, "schematics": [], "boards": [], "files": 0}
    req = root / "docs/project/requirements.json"
    if req.exists():
        found["stages"] = {k: v.get("status") for k, v in json.loads(req.read_text(encoding="utf-8-sig")).get("stages", {}).items()}
    hardware = root / "hardware"
    found["schematics"] = sorted(p.relative_to(root).as_posix() for p in hardware.rglob("*.kicad_sch")) if hardware.exists() else []
    found["boards"] = sorted(p.relative_to(root).as_posix() for p in hardware.rglob("*.kicad_pcb")) if hardware.exists() else []
    found["files"] = sum(1 for p in root.rglob("*") if p.is_file() and ".pcb-local" not in p.parts and "Kit-IA-PCB" not in p.parts)
    work = root.parent / "oracle" / stage
    work.mkdir(parents=True, exist_ok=True)
    top = next((s for s in found["schematics"] if s.count("/") == min(x.count("/") for x in found["schematics"])), None) if found["schematics"] else None
    if top:
        erc = work / "erc.json"
        r = run_json([cli, "sch", "erc", "--format", "json", "--severity-all", "-o", str(erc), str(root / top)], root)
        data = json.loads(erc.read_text(encoding="utf-8")) if erc.exists() else {}
        counts = {}
        for sheet in data.get("sheets", []):
            for v in sheet.get("violations", []):
                counts[v.get("type")] = counts.get(v.get("type"), 0) + 1
        found["erc"] = {"exit": r.returncode, "byType": counts, "total": sum(counts.values())}
        xml = work / "net.xml"
        run_json([cli, "sch", "export", "netlist", "--format", "kicadxml", "-o", str(xml), str(root / top)], root)
        if xml.exists():
            import xml.etree.ElementTree as ET
            tree = ET.parse(xml)
            comps = tree.getroot().findall("./components/comp")
            found["components"] = len(comps)
            found["nets"] = len(tree.getroot().findall("./nets/net"))
            found["refs"] = sorted(c.get("ref") for c in comps)
    for board in found["boards"][:1]:
        drc = work / "drc.json"
        r = run_json([cli, "pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity", "-o", str(drc), str(root / board)], root)
        data = json.loads(drc.read_text(encoding="utf-8")) if drc.exists() else {}
        found["drc"] = {"exit": r.returncode, "violations": len(data.get("violations", [])),
                        "unconnected": len(data.get("unconnected_items", [])), "parity": len(data.get("schematic_parity", []))}
    releases = root / "releases"
    found["releases"] = sorted(p.name for p in releases.glob("*.zip")) if releases.exists() else []
    found["presentation"] = (root / "docs/presentation/index.html").exists()
    found["components_doc"] = (root / "docs/design/COMPONENTS.md").exists()
    return found


def prepare(args, output, root, kit, env):
    output.mkdir(parents=True, exist_ok=False)
    root.mkdir()
    ignore = shutil.ignore_patterns(".git", ".kit-cache", "dist", "__pycache__", "*.pdf", ".pcb-local", ".pcb-context",
                                    ".codex", ".claude", ".agents")

    def copy_ignore(directory, names):
        ignored = set(ignore(directory, names))
        relative = Path(directory).resolve().relative_to(SOURCE)
        if relative == Path("tests"):
            ignored.add("evaluation")
        elif relative == Path("docs"):
            ignored.add("development")
        return ignored

    shutil.copytree(SOURCE, kit, ignore=copy_ignore)
    started = time.perf_counter()
    install = subprocess.run([sys.executable, str(kit / "scripts/install.py"), "apply", "--root", str(root),
                              "--providers", "claude"], cwd=root, env=env, capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=900)
    setup = {"exit": install.returncode, "wallSeconds": round(time.perf_counter() - started, 3)}
    (output / "setup.json").write_text(json.dumps(setup, indent=2), encoding="utf-8")
    print(json.dumps({"setup": setup}), flush=True)
    if install.returncode:
        raise RuntimeError("La instalación no pasó.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--uv-cache", type=Path, required=True)
    parser.add_argument("--uv-python", type=Path, required=True)
    parser.add_argument("--kicad-cli", type=Path, required=True)
    parser.add_argument("--turn-timeout", type=int, default=1500)
    parser.add_argument("--turn-budget", default="5.00")
    parser.add_argument("--resume-from", choices=[name for name, _ in PROMPTS] + ["pcb-finish"],
                        help="Reanuda en --output (ya existente) desde esa etapa, sin recrear la copia")
    parser.add_argument("--max-turns", default="80")
    parser.add_argument("--tag", help="Sufijo de los archivos de una reanudación (por defecto -r2 o -r3)")
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(CACHE):
        raise ValueError("La evaluación sólo usa copias dentro de .kit-cache.")
    resume = args.resume_from
    root = output / "product"
    kit = root / "Kit-IA-PCB"
    env = {k: v for k, v in os.environ.items() if not k.endswith(("_API_KEY", "_TOKEN"))}
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", UV_OFFLINE="1", UV_PYTHON_DOWNLOADS="never",
               UV_CACHE_DIR=str(args.uv_cache.resolve()), UV_PYTHON_INSTALL_DIR=str(args.uv_python.resolve()),
               GIT_CEILING_DIRECTORIES=str(root.parent))
    if resume:
        if not root.is_dir():
            raise ValueError("--resume-from necesita una salida existente.")
    else:
        prepare(args, output, root, kit, env)
    tag = "-r3" if resume == "pcb-finish" else "-r2" if resume else ""
    tag = args.tag or tag
    cli = shutil.which("claude")
    if not cli:
        raise ValueError("Falta Claude CLI.")
    (output / (f"protocol{tag}.json" if resume else "protocol.json")).write_text(json.dumps({"model": MODEL, "prompts": PROMPTS, "allowedTools": ALLOWED,
        "turnTimeout": args.turn_timeout, "turnBudgetUsd": args.turn_budget, "sessionPersistence": False,
        "note": "Aprobaciones del usuario simuladas por el guion; fixtures de evaluación."}, indent=2, ensure_ascii=False),
        encoding="utf-8")
    results_file = output / "results.json"
    results = json.loads(results_file.read_text(encoding="utf-8")) if resume and results_file.exists() else []
    sequence = list(PROMPTS)
    if resume == "pcb-finish":
        sequence = PROMPTS[:4] + [FINISH] + PROMPTS[4:]
    names = [name for name, _ in sequence]
    for number, (stage, prompt) in enumerate(sequence, 1):
        if resume and number < names.index(resume) + 1:
            continue
        if resume == "pcb" and number == names.index(resume) + 1:
            prompt = ("La corrida anterior de esta etapa quedó incompleta (placa sin pistas). Retomá la etapa de placa "
                      "desde el estado actual de hardware/ y esperá mi aprobación. " + prompt.split(". ", 1)[-1])
        command = [cli, "-p", prompt, "--model", MODEL, "--setting-sources", "project,local",
                   "--strict-mcp-config", "--mcp-config", str(root / ".mcp.json"),
                   "--tools", "Read,Glob,Grep,Bash,Write,Edit,WebSearch,WebFetch", "--allowedTools", ALLOWED,
                   "--permission-mode", "dontAsk", "--permission-prompts", "none", "--no-session-persistence",
                   "--output-format", "stream-json", "--verbose", "--max-turns", args.max_turns,
                   "--max-budget-usd", args.turn_budget]
        t0 = time.perf_counter()
        try:
            response = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True,
                                      encoding="utf-8", errors="replace", timeout=args.turn_timeout)
            stdout, stderr, code = response.stdout, response.stderr, response.returncode
        except subprocess.TimeoutExpired as exc:
            partial = exc.stdout or ""
            stdout = partial.decode("utf-8", "replace") if isinstance(partial, bytes) else partial
            stderr, code = "timeout", -1
        elapsed = round(time.perf_counter() - t0, 1)
        (output / f"turn-{number}-{stage}{tag}.events.jsonl").write_text(stdout, encoding="utf-8")
        events = []
        for line in stdout.splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                pass
        final = next((e for e in reversed(events) if e.get("type") == "result"), {})
        calls, errors, visible = [], [], []
        for e in events:
            message = e.get("message")
            if not isinstance(message, dict) or not isinstance(message.get("content"), list):
                continue
            for b in message["content"]:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "tool_use":
                    calls.append({"name": b.get("name"), "input": str(b.get("input"))[:300]})
                if e.get("type") == "assistant" and b.get("type") == "text":
                    visible.append(b.get("text", ""))
                if b.get("type") == "tool_result" and b.get("is_error"):
                    errors.append(str(b.get("content"))[:300])
        item = {"turn": number, "stage": stage, "exit": code, "subtype": final.get("subtype"), "wallSeconds": elapsed,
                "clientError": final.get("is_error", code != 0), "result": final.get("result"),
                "costUsd": final.get("total_cost_usd"), "numTurns": final.get("num_turns"),
                "toolCalls": len(calls), "toolErrors": errors, "permissionDenials": final.get("permission_denials", []),
                "callNames": sorted({c["name"] for c in calls}), "calls": calls,
                "oracle": oracle(root, str(args.kicad_cli), f"{number}-{stage}{tag}")}
        results.append(item)
        results_file.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        state = output / f"turn-{number}-state{tag}"
        for relative in ("docs/project/requirements.json", "docs/planning/PROGRESS.md", "docs/design/COMPONENTS.md",
                         "docs/manufacturing/supplier.json"):
            path = root / relative
            if path.exists():
                (state / relative).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, state / relative)
        print(json.dumps({k: item[k] for k in ("turn", "stage", "exit", "subtype", "wallSeconds", "costUsd", "numTurns", "toolCalls")}
                         | {"toolErrors": len(errors), "stages": item["oracle"].get("stages")}, ensure_ascii=False), flush=True)
        text = str(final.get("result", "")).lower()
        if "session limit" in text or "usage limit" in text:
            raise SystemExit(75)
        if code != 0 or final.get("subtype") != "success":
            break


if __name__ == "__main__":
    main()
