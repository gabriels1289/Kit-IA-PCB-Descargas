"""Discover MCP tools without mutating a user's design. Run with kicad venv Python."""
from __future__ import annotations
import argparse
import asyncio
import os
import traceback
from pathlib import Path
from common import atomic, clean_env, json_text, kicad_cli, now, project, read_json, utf8_io, venv_entry


async def probe(root, name, spec):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    args = {"kicad": [], "crg": ["serve", "--repo", str(root), "--tools",
            "get_minimal_context_tool,detect_changes_tool,get_review_context_tool,query_graph_tool,"
            "get_impact_radius_tool,list_graph_stats_tool,traverse_graph_tool"],
            "graphify": [str(root / "graphify-out/graph.json")]}[name]
    env = clean_env()
    if name == "kicad" and kicad_cli():
        env["PATH"] = str(kicad_cli().parent) + os.pathsep + env.get("PATH", "")
    params = StdioServerParameters(command=str(venv_entry(root, name, spec["entry"])),
                                   args=args, cwd=str(root), env=env)
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            initialization = await session.initialize()
            listing = await session.list_tools()
            info = initialization.model_dump(by_alias=True)
            return {"connected": True, "server": info.get("serverInfo", info.get("server_info", info)),
                    "tools": [t.name for t in listing.tools],
                    "scope": "initialize-and-discovery; no design edits"}


async def smoke(root):
    root, kit, _ = project(root)
    tools = {}
    for name, spec in read_json(kit / "kit.json")["tools"].items():
        try:
            tools[name] = await asyncio.wait_for(probe(root, name, spec), timeout=45)
        except Exception as exc:
            tools[name] = {"connected": False, "errorType": type(exc).__name__,
                           "error": str(exc) or type(exc).__name__}
            if isinstance(exc, TimeoutError):
                tools[name]["timeoutSeconds"] = 45
            atomic(root / f".pcb-local/smoke-{name}.log", traceback.format_exc())
    result = {"testedAt": now(), "root": str(root), "tools": tools,
              "clientScope": "standalone-MCP-client; actual client sessions need separate verification"}
    atomic(root / ".pcb-local/smoke.json", json_text(result))
    print(json_text(result))
    return 0 if all(t["connected"] and t["tools"] for t in tools.values()) else 2


if __name__ == "__main__":
    utf8_io()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    raise SystemExit(asyncio.run(smoke(args.root)))
