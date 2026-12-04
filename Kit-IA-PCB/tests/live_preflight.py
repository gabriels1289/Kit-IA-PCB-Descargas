"""Opt-in integration: open both MCPs, change a source, run a prompt hook, query again.

Run with a product's kicad venv Python and --root pointing to an isolated fixture.
This creates firmware/pcb_live_probe.py only in that fixture; never use a live product.
"""
from __future__ import annotations
import argparse
import asyncio
from contextlib import AsyncExitStack
import json
from pathlib import Path
import sys

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / "scripts"))
import context
from common import atomic, clean_env, json_text, project, venv_entry


async def verify(root):
    root, kit, _ = project(root)
    name = "pcb_live_prompt_refresh_20261008"
    fixture = root / "firmware/pcb_live_probe.py"
    if fixture.exists():
        raise ValueError("Fixture ya existe; usa una carpeta de prueba nueva o retira sólo ese fixture propio.")
    initial = context.build(root)
    sessions = {}
    commands = {
        "crg": (venv_entry(root, "crg", "code-review-graph"),
                ["serve", "--repo", str(root), "--tools", "query_graph_tool"]),
        "graphify": (venv_entry(root, "graphify", "graphify-mcp"),
                     [str(root / "graphify-out/graph.json")])
    }
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    async with AsyncExitStack() as stack:
        for tool, (command, args) in commands.items():
            io = await stack.enter_async_context(stdio_client(
                StdioServerParameters(command=str(command), args=args, cwd=str(root), env=clean_env())))
            session = await stack.enter_async_context(ClientSession(*io))
            await session.initialize()
            sessions[tool] = session
        async def query():
            crg = await sessions["crg"].call_tool("query_graph_tool", {
                "pattern": "file_summary", "target": fixture.relative_to(root).as_posix(), "repo_root": str(root)})
            graphify = await sessions["graphify"].call_tool("query_graph", {
                "question": name, "depth": 1, "token_budget": 500})
            return {tool: result.model_dump_json() for tool, result in (("crg", crg), ("graphify", graphify))}
        before = await query()
        assert name not in before["crg"], "El fixture no debería estar indexado todavía."
        stats_before = await sessions["graphify"].call_tool("graph_stats", {})
        atomic(fixture, f"def {name}():\n    return 555\n")
        assert all(not x["fresh"] for x in context.status(root).values()), "Cambiar código debe invalidar ambos índices."
        import subprocess
        payload = json.dumps({"session_id": "live-preflight-test", "prompt": "Revisar el fixture"})
        hook = await asyncio.to_thread(subprocess.run,
            [sys.executable, str(kit / "scripts/hooks.py"), "--root", str(root),
             "--provider", "codex", "--event", "UserPromptSubmit"],
            input=payload, cwd=root, env=clean_env(), capture_output=True,
            text=True, encoding="utf-8", timeout=300)
        assert hook.returncode == 0, hook.stderr + hook.stdout
        after = await query()
        stats_after = await sessions["graphify"].call_tool("graph_stats", {})
        atomic(root / ".pcb-local/live-preflight-debug.json", json_text({
            "before": before, "after": after, "statsBefore": stats_before.model_dump_json(),
            "statsAfter": stats_after.model_dump_json()}))
        assert stats_after.model_dump_json() != stats_before.model_dump_json(), "Graphify debe recargar el grafo, no sólo repetir la pregunta."
        assert all(name in value for value in after.values()), "Los dos MCP abiertos deben encontrar la función nueva."
        assert all(x["fresh"] for x in context.status(root).values())
        from common import read_json
        report = {"initial": initial, "promptHookExitCode": hook.returncode,
                  "preflight": read_json(root / ".pcb-local/preflight.json"),
                  "sameOpenSessionsSawNewSource": {tool: name in value for tool, value in after.items()}}
        atomic(root / ".pcb-local/live-preflight.json", json_text(report))
        print(json_text(report))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    a = p.parse_args()
    asyncio.run(verify(a.root))
