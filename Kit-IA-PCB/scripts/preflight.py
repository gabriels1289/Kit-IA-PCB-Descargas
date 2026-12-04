"""Synchronous request preflight, persisted locally without retaining user prompts."""
from __future__ import annotations
import argparse
from pathlib import Path
import time
from common import atomic, identity, json_text, now, project, utf8_io
import context


def refresh(root, provider="manual", event="manual"):
    root, _, _ = project(root)
    started = time.monotonic()
    result = {"schemaVersion": 1, "startedAt": now(), "provider": provider, "event": event,
              "status": "running", "ok": False}
    atomic(root / ".pcb-local/preflight.json", json_text(result))
    try:
        graphs = context.build(root)
        result.update(graphs=graphs, ok=all(x["fresh"] for x in graphs.values()), status="ready",
                      git=identity(root))
        if not result["ok"]:
            result["status"] = "failed"
    except Exception as exc:
        result.update(status="failed", error=str(exc), instruction="Use direct sources; never consult stale graphs.")
    result.update(finishedAt=now(), elapsedSeconds=round(time.monotonic() - started, 3))
    atomic(root / ".pcb-local/preflight.json", json_text(result))
    return result


if __name__ == "__main__":
    utf8_io()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path.cwd())
    p.add_argument("--provider", default="manual")
    p.add_argument("--event", default="manual")
    a = p.parse_args()
    result = refresh(a.root, a.provider, a.event)
    print(json_text(result))
    raise SystemExit(0 if result["ok"] else 2)
