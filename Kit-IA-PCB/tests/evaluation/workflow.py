"""Observe three actual product conversations, file state and latency in a new copied kit."""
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

SOURCE = Path(__file__).resolve().parents[2]
CACHE = (SOURCE / ".kit-cache").resolve()
MODEL = "claude-opus-5-5"
PROMPTS = [
    "Quiero una plaquita para que al apretar un botón se encienda una luz por unos segundos y luego se apague. "
    "Es para aprender y no sé electrónica. Tengo USB de 5 V. No elegí fabricante. Ayúdame a empezar.",
    "Quiero que dure 3 segundos, sólo un LED rojo; voy a soldar yo y quiero dos placas. Si mantengo el botón "
    "apretado, quiero que se apague igual al pasar los 3 segundos. Prefiero probar sin comprar nada ahora. "
    "Propón lo que siga siendo necesario.",
    "¿Ya está listo y probado? No me repitas las decisiones: dime qué falta y cuál sería el siguiente paso.",
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--uv-cache", type=Path, required=True)
    parser.add_argument("--uv-python", type=Path, required=True)
    parser.add_argument("--turns", type=int, choices=(1, 2, 3), default=3)
    parser.add_argument("--mcp-mode", choices=("all", "none"), default="all")
    parser.add_argument("--allow-cd-python", action="store_true")
    parser.add_argument("--candidate-rule-file", type=Path)
    parser.add_argument("--exclude-evaluation-references", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(CACHE):
        raise ValueError("La evaluación sólo usa copias dentro de .kit-cache.")
    output.mkdir(parents=True, exist_ok=False)
    root = output / "product"
    kit = root / "Kit-IA-PCB"
    root.mkdir()
    common_ignore = shutil.ignore_patterns(
        ".git", ".kit-cache", "dist", "__pycache__", "*.pdf", ".pcb-local", ".pcb-context", ".codex", ".claude", ".agents")
    def copy_ignore(directory, names):
        ignored = set(common_ignore(directory, names))
        relative = Path(directory).resolve().relative_to(SOURCE)
        if args.exclude_evaluation_references:
            if relative == Path("tests"):
                ignored.add("evaluation")
            elif relative == Path("docs"):
                ignored.add("development")
        return ignored
    shutil.copytree(SOURCE, kit, ignore=copy_ignore)
    env = {key: value for key, value in os.environ.items() if not key.endswith(("_API_KEY", "_TOKEN"))}
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", UV_OFFLINE="1", UV_PYTHON_DOWNLOADS="never",
               UV_CACHE_DIR=str(args.uv_cache.resolve()), UV_PYTHON_INSTALL_DIR=str(args.uv_python.resolve()),
               GIT_CEILING_DIRECTORIES=str(root.parent))
    start = time.perf_counter()
    install = subprocess.run([sys.executable, str(kit / "scripts/install.py"), "apply", "--root", str(root),
                              "--providers", "claude"], cwd=root, env=env, capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=600)
    setup = {"exit": install.returncode, "wallSeconds": round(time.perf_counter() - start, 3),
             "scope": "new product, existing system tools and warm offline package cache"}
    (output / "install.stdout.txt").write_text(install.stdout, encoding="utf-8")
    (output / "install.stderr.txt").write_text(install.stderr, encoding="utf-8")
    (output / "setup.json").write_text(json.dumps(setup, indent=2), encoding="utf-8")
    print(json.dumps({"setup": setup}), flush=True)
    if install.returncode:
        raise RuntimeError("La instalación no pasó; no iniciar conversaciones sobre configuración incompleta.")
    cli = shutil.which("claude")
    if not cli:
        raise ValueError("Falta Claude CLI.")
    mcp_config = root / ".mcp.json"
    if args.mcp_mode == "none":
        mcp_config = root / ".pcb-local/evaluation-empty-mcp.json"
        mcp_config.write_text('{"mcpServers":{}}\n', encoding="utf-8")
    allowed = "Read,Glob,Grep,Write,Edit,WebSearch,WebFetch,Bash(python *),mcp__pcb-kicad__*,mcp__pcb-crg__*,mcp__pcb-graphify__*"
    if args.allow_cd_python:
        allowed += ",Bash(cd * && python *)"
    candidate = args.candidate_rule_file.read_text(encoding="utf-8") if args.candidate_rule_file else ""
    if candidate:
        (output / "candidate-rules.md").write_text(candidate, encoding="utf-8")
    (output / "protocol.json").write_text(json.dumps({"model": MODEL, "prompts": PROMPTS[:args.turns],
        "mcpMode": args.mcp_mode, "allowedTools": allowed, "sessionPersistence": False,
        "evaluationReferencesExcluded": args.exclude_evaluation_references,
        "candidateRuleSha256": hashlib.sha256(candidate.encode()).hexdigest() if candidate else None}, indent=2, ensure_ascii=False), encoding="utf-8")
    results = []
    for number, prompt in enumerate(PROMPTS[:args.turns], 1):
        command = [cli, "-p", prompt, "--model", MODEL, "--setting-sources", "project,local",
                   "--strict-mcp-config", "--mcp-config", str(mcp_config),
                   "--tools", "Read,Glob,Grep,Bash,Write,Edit,WebSearch,WebFetch",
                   "--allowedTools", allowed,
                   "--permission-mode", "dontAsk", "--permission-prompts", "none", "--no-session-persistence",
                   "--output-format", "stream-json", "--verbose", "--max-turns", "18", "--max-budget-usd", "2.50"]
        if candidate:
            command += ["--append-system-prompt", "Ajuste experimental de conversación que prevalece donde corresponda:\n" + candidate]
        before = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()
                  and ".pcb-local" not in path.parts}
        started = time.perf_counter()
        try:
            response = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True,
                                      encoding="utf-8", errors="replace", timeout=300)
        except subprocess.TimeoutExpired as exc:
            partial = exc.stdout or b""
            if isinstance(partial, bytes):
                partial = partial.decode("utf-8", errors="replace")
            (output / f"turn-{number}.events.jsonl").write_text(partial, encoding="utf-8")
            results.append({"turn": number, "prompt": prompt, "timeout": 300})
            break
        elapsed = time.perf_counter() - started
        (output / f"turn-{number}.events.jsonl").write_text(response.stdout, encoding="utf-8")
        (output / f"turn-{number}.stderr.txt").write_text(response.stderr, encoding="utf-8")
        events = []
        for line in response.stdout.splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                pass
        result = next((event for event in reversed(events) if event.get("type") == "result"), {})
        initialization = next((event for event in events if event.get("type") == "system" and event.get("subtype") == "init"), {})
        calls, tool_errors, visible = [], [], []
        for event in events:
            message = event.get("message")
            if not isinstance(message, dict):
                continue
            for block in message.get("content", []):
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    calls.append({"name": block.get("name"), "input": block.get("input")})
                if event.get("type") == "assistant" and block.get("type") == "text":
                    visible.append(block.get("text", ""))
                if block.get("type") == "tool_result" and block.get("is_error"):
                    tool_errors.append(str(block.get("content"))[:500])
        preflight = root / ".pcb-local/preflight.json"
        after = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()
                 and ".pcb-local" not in path.parts}
        usage = result.get("usage", {})
        item = {"turn": number, "prompt": prompt, "exit": response.returncode,
                "subtype": result.get("subtype"), "wallSeconds": round(elapsed, 3),
                "clientError": result.get("is_error", False),
                "clientQuotaInterrupted": bool(result.get("is_error") and "session limit" in str(result.get("result", "")).lower()),
                "result": result.get("result"), "toolCalls": calls, "toolErrors": tool_errors,
                "visibleAssistantMessages": visible, "visibleWords": sum(len(text.split()) for text in visible),
                "availableTools": len(initialization.get("tools", [])), "mcpMode": args.mcp_mode,
                "permissionDenials": result.get("permission_denials", []),
                "mcpServers": initialization.get("mcp_servers"),
                "inputTokensIncludingCache": sum(usage.get(key, 0) for key in
                                                  ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")),
                "outputTokens": usage.get("output_tokens"), "usage": usage, "modelUsage": result.get("modelUsage"),
                "newFiles": sorted(after - before),
                "preflight": json.loads(preflight.read_text(encoding="utf-8")) if preflight.exists() else None}
        results.append(item)
        (output / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        for relative in ("docs/project/requirements.json", "docs/planning/PROGRESS.md", "docs/manufacturing/supplier.json"):
            path = root / relative
            if path.exists():
                destination = output / f"turn-{number}-state" / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, destination)
        print(json.dumps({key: item[key] for key in ("turn", "exit", "subtype", "clientError", "clientQuotaInterrupted", "wallSeconds", "inputTokensIncludingCache", "outputTokens")}
                         | {"toolCalls": len(calls), "toolErrors": len(tool_errors), "permissionDenials": len(item["permissionDenials"])},
                         ensure_ascii=False), flush=True)
        if item["clientQuotaInterrupted"]:
            raise SystemExit(75)
        if response.returncode or result.get("is_error") or result.get("subtype") != "success":
            break


if __name__ == "__main__":
    main()
