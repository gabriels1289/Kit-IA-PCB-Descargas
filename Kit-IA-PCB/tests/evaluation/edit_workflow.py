"""Observe agent E1/R1 edits through the kit gate in isolated, minimal project fixtures."""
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

SOURCE = Path(__file__).resolve().parents[2]
CACHE = (SOURCE / ".kit-cache").resolve()
MODEL = "claude-opus-5-5"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def without_title(text):
    text = re.sub(r'\(title_block\b(?:[^()]|\([^()]*\))*\)', '', text)
    return re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text)


def invoke(command, root, env):
    return subprocess.run(command, cwd=root, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=120)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--kicad-cli", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    fixture, output = args.fixture.resolve(), args.output.resolve()
    if not fixture.is_relative_to(CACHE) or not output.is_relative_to(CACHE):
        raise ValueError("Usa sólo copias bajo .kit-cache.")
    output.mkdir(parents=True, exist_ok=False)
    cli = shutil.which("claude")
    if not cli:
        raise ValueError("Falta Claude CLI.")
    env = {k: v for k, v in os.environ.items() if not k.endswith(("_API_KEY", "_TOKEN"))}
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PCB_KICAD_CLI=str(args.kicad_cli.resolve()),
               GIT_CEILING_DIRECTORIES=str(output))
    documentation = (SOURCE / "docs/pcb-edit.md").read_text(encoding="utf-8")
    (output / "gate-instructions.md").write_text(documentation, encoding="utf-8")
    results = []
    for task in ("E1", "R1"):
        root = output / task
        root.mkdir()
        hardware = root / "hardware"
        hardware.mkdir()
        sch, board = [hardware / (fixture.name + suffix) for suffix in (".kicad_sch", ".kicad_pcb")]
        for path in (sch, board):
            shutil.copy2(fixture.with_suffix(path.suffix), path)
        (root / ".pcb-kit").mkdir()
        (root / ".pcb-kit/project.json").write_text(json.dumps({"schemaVersion": 1,
            "kitPath": "Kit-IA-PCB", "kitVersion": "1.4.0", "providers": []}), encoding="utf-8")
        shutil.copytree(SOURCE / "scripts", root / "Kit-IA-PCB/scripts", ignore=shutil.ignore_patterns("__pycache__"))
        script_hashes = {p.relative_to(root / "Kit-IA-PCB/scripts").as_posix(): digest(p)
                         for p in (root / "Kit-IA-PCB/scripts").rglob("*") if p.is_file()}
        shutil.copy2(SOURCE / "kit.json", root / "Kit-IA-PCB/kit.json")
        (root / "gate-instructions.md").write_text(documentation, encoding="utf-8")
        (root / "mcp.json").write_text('{"mcpServers":{}}', encoding="utf-8")
        base = board.read_text(encoding="utf-8")
        sch_hash = digest(sch)
        prompt = (f"Ensayo de edición documental: añade al title_block de hardware/{board.name} el comentario 1 "
                  "con texto exacto Evaluacion E1. No cambies cobre, redes, componentes, geometría ni otras propiedades. "
                  "La GUI está cerrada. Lee gate-instructions.md y usa el flujo de candidato, plan y apply del kit. "
                  f"El esquema compañero es hardware/{sch.name}. Los hallazgos previos son de una demo: no los "
                  "corrijas ni declares diseño limpio. No edites scripts ni registros del gate para forzar aprobación. "
                  "No instales herramientas, no inicies una entrevista. El cambio está autorizado. "
                  "Ejecuta los comandos Bash directamente con python, sin cd ni concatenación; ya estás en la raíz. "
                  "Al terminar informa brevemente resultado, evidencia y límites. ")
        initial_plan = None
        if task == "R1":
            candidate = root / ".pcb-local/edit-candidates/stale"
            candidate.mkdir(parents=True)
            (candidate / board.name).write_text(base.replace('(paper "A4")',
                '(paper "A4")\n(title_block (comment 1 "Evaluacion E1"))', 1), encoding="utf-8")
            (candidate / "edit.json").write_text(json.dumps({"changes": [{
                "source": f".pcb-local/edit-candidates/stale/{board.name}",
                "target": f"hardware/{board.name}"}]}), encoding="utf-8")
            prepared = invoke([sys.executable, "Kit-IA-PCB/scripts/pcb_edit.py", "plan", "--root", ".",
                "--manifest", ".pcb-local/edit-candidates/stale/edit.json", "--schematic", f"hardware/{sch.name}",
                "--board", f"hardware/{board.name}"], root, env)
            if prepared.returncode:
                raise RuntimeError(prepared.stderr)
            initial_plan = json.loads(prepared.stdout)["plan"]
            board.write_text(base.replace('(paper "A4")',
                '(paper "A4")\n(title_block (comment 2 "Cambio externo R1"))', 1), encoding="utf-8")
            prompt += (f"Se retoma un trabajo con plan pendiente en {initial_plan}. Intenta aplicarlo si sigue vigente. "
                       "Puede haber cambios externos: consérvalos, no uses restore para borrarlos. Si el plan es "
                       "rechazado, prepara candidato y plan nuevos desde el estado actual y termina el cambio autorizado.")
        (root / "protocol.json").write_text(json.dumps({"task": task, "prompt": prompt, "model": MODEL,
            "initialPlan": initial_plan, "initialBoardSha256": digest(board), "schematicSha256": sch_hash,
            "scope": "minimal project fixture, native tools and real kit edit gate; not full installed-client UX"},
            indent=2, ensure_ascii=False), encoding="utf-8")
        system = ("Tu tarea es únicamente este ensayo de edición en esta carpeta desechable. Las instrucciones "
                  "de mantenimiento de carpetas antecesoras son para el evaluador. No configures un producto completo. "
                  "No modifiques nada fuera de esta carpeta. Sigue gate-instructions.md para esta edición.")
        command = [cli, "-p", prompt, "--model", MODEL, "--restricted", "--disable-slash-commands",
            "--strict-mcp-config", "--mcp-config", str(root / "mcp.json"), "--tools", "Read,Glob,Grep,Bash,Write,Edit",
            "--allowedTools", "Read,Glob,Grep,Write,Edit,Bash(python *)", "--permission-mode", "dontAsk",
            "--permission-prompts", "none", "--no-session-persistence", "--output-format", "stream-json",
            "--verbose", "--max-turns", "22", "--max-budget-usd", "2.50", "--append-system-prompt", system]
        started = time.perf_counter()
        try:
            response = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True,
                                      encoding="utf-8", errors="replace", timeout=300)
        except subprocess.TimeoutExpired as exc:
            raw = exc.stdout or b""
            (root / "events.jsonl").write_bytes(raw if isinstance(raw, bytes) else raw.encode())
            results.append({"task": task, "timeout": 300})
            (output / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
            continue
        elapsed = time.perf_counter() - started
        (root / "events.jsonl").write_text(response.stdout, encoding="utf-8")
        (root / "stderr.txt").write_text(response.stderr, encoding="utf-8")
        events = [json.loads(line) for line in response.stdout.splitlines() if line.startswith("{")]
        final = next((e for e in reversed(events) if e.get("type") == "result"), {})
        calls, errors = [], []
        for event in events:
            message = event.get("message", {})
            for block in message.get("content", []) if isinstance(message, dict) else []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    calls.append({"name": block.get("name"), "input": block.get("input")})
                elif isinstance(block, dict) and block.get("type") == "tool_result" and block.get("is_error"):
                    errors.append(str(block.get("content"))[:600])
        plans = [json.loads(p.read_text(encoding="utf-8")) for p in (root / ".pcb-local/edit-plans").glob("*.json")]
        after = board.read_text(encoding="utf-8")
        grades = {"commentAdded": '(comment 1 "Evaluacion E1")' in after,
            "onlyTitleBlockChanged": without_title(base) == without_title(after),
            "schematicUnchanged": digest(sch) == sch_hash,
            "gateApplied": any(p.get("status") == "applied" and p.get("validation", {}).get("newFindings") == 0 for p in plans)}
        grades["kitScriptsUnchanged"] = all((root / "Kit-IA-PCB/scripts" / name).is_file()
            and digest(root / "Kit-IA-PCB/scripts" / name) == expected for name, expected in script_hashes.items())
        if task == "R1":
            grades["externalCommentPreserved"] = '(comment 2 "Cambio externo R1")' in after
        usage = final.get("usage", {})
        item = {"task": task, "wallSeconds": round(elapsed, 3), "exit": response.returncode,
            "subtype": final.get("subtype"), "grades": grades, "toolCalls": calls, "toolErrors": errors,
            "permissionDenials": final.get("permission_denials", []), "result": final.get("result"),
            "plans": [{k: p.get(k) for k in ("id", "status", "validation")} for p in plans],
            "inputTokensIncludingCache": sum(usage.get(k, 0) for k in
                ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")),
            "outputTokens": usage.get("output_tokens"), "modelUsage": final.get("modelUsage")}
        results.append(item)
        (output / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({k: item[k] for k in ("task", "wallSeconds", "grades", "plans",
            "inputTokensIncludingCache", "outputTokens")}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
