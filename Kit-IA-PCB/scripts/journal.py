"""Explicit decisions and closeouts, kept with each product repository."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
from common import atomic, identity, inside, json_text, now, project, read_json, stamp, utf8_io


def close(root, summary, next_action, evidence, state="in_progress"):
    root, _, _ = project(root)
    filename = stamp()
    data = {"schemaVersion": 1, "closedAt": now(), "summary": summary, "next": next_action,
            "evidence": evidence, "state": state, "git": identity(root)}
    rel = f"docs/sessions/{filename}.json"
    atomic(root / rel, json_text(data))
    md = f"# Cierre de sesión\n\n{summary}\n\nEstado: {state}\n\n## Evidencia\n\n{evidence}\n\n## Siguiente acción\n\n{next_action}\n"
    atomic(root / f"docs/sessions/{filename}.md", md)
    progress = root / "docs/planning/PROGRESS.md"
    previous = progress.read_text(encoding="utf-8") if progress.exists() else ""
    # Keep the former handoff in history, and put only the current one at the entry point.
    if previous.strip():
        atomic(root / f"docs/sessions/{filename}-previous-handoff.md", previous)
    atomic(progress, f"# Continuidad del proyecto\n\n{summary}\n\nEstado: {state}\n\n"
           f"Evidencia: {evidence}\n\nSiguiente acción: {next_action}\n\n"
           f"Cierre completo: [sesión](../sessions/{filename}.md).\n")
    active = read_json(root / ".pcb-local/active-session.json", {})
    atomic(root / ".pcb-local/last-close.json", json_text({**data, "sessionKey": active.get("sessionKey"),
           "requestKey": active.get("requestKey"), "artifact": rel}))
    return rel


def decision(root, text, reason, author, confirmed):
    root, _, _ = project(root)
    rel = f"docs/decisions/{stamp()}.json"
    atomic(root / rel, json_text({"schemaVersion": 1, "createdAt": now(), "decision": text,
        "reason": reason, "author": author, "confirmed": confirmed,
        "git": identity(root), "supersedes": None}))
    return rel


def main():
    utf8_io()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cmd", choices=["close", "decision"])
    p.add_argument("--root", type=Path, default=Path.cwd())
    p.add_argument("--summary", required=True)
    p.add_argument("--next")
    p.add_argument("--evidence")
    p.add_argument("--state", choices=["in_progress", "waiting_for_user", "validated_local", "closed"], default="in_progress")
    p.add_argument("--reason")
    p.add_argument("--author", choices=["user", "agent"], default="agent")
    p.add_argument("--confirmed", action="store_true")
    a = p.parse_args()
    try:
        if a.cmd == "close":
            if not a.next or not a.evidence:
                raise ValueError("El cierre necesita --next y --evidence.")
            print(close(a.root, a.summary, a.next, a.evidence, a.state))
        else:
            if not a.reason:
                raise ValueError("La decisión necesita --reason.")
            print(decision(a.root, a.summary, a.reason, a.author, a.confirmed))
        return 0
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
