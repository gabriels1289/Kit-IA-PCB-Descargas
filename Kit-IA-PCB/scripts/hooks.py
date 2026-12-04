"""Provider-specific lifecycle reminders, no network or LLM calls."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
from common import atomic, inside, json_text, now, project, read_json, utf8_io
from preflight import refresh

ALIASES = {"sessionStart": "SessionStart", "sessionEnd": "SessionEnd",
           "userPromptSubmitted": "UserPromptSubmit", "beforeSubmitPrompt": "UserPromptSubmit",
           "pre_user_prompt": "UserPromptSubmit", "preCompact": "PreCompact",
           "agentStop": "Stop", "stop": "Stop", "post_cascade_response": "Stop",
           "subagentStart": "SubagentStart"}


def respond(provider, event, context=None, block=None, payload=None):
    if provider == "cursor":
        if event == "Stop":
            return {"followup_message": block} if block else {}
        if event == "UserPromptSubmit":
            return {"continue": True}
        if event in ("SessionStart", "SubagentStart"):
            return {"additional_context": context} if context else {}
        return {}
    if provider in ("windsurf", "opencode"):
        return {}
    if provider == "copilot":
        if block:
            return {"decision": "block", "reason": block}
        if event not in ("SessionStart", "SubagentStart"):
            return {}
        if payload and payload.get("hook_event_name"):
            return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": context}}
        return {"additionalContext": context} if context else {}
    if block:
        return {"decision": "block", "reason": block}
    if not context:
        return {}
    if provider == "gemini":
        return {"hookSpecificOutput": {"additionalContext": context}}
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": context}}


def handle(root, provider, event, payload):
    root, kit, _ = project(root)
    event = ALIASES.get(event, event)
    payload = {**payload, "session_id": payload.get("session_id") or payload.get("sessionId")
               or payload.get("conversation_id") or "manual"}
    preflight = None
    # Every request and delegated start checks/refreshes both graphs before continuing.
    if event in ("UserPromptSubmit", "BeforeAgent", "SubagentStart"):
        preflight = refresh(root, provider, event)
    # Root agent closes sessions. Child lifecycle events must not replace its state.
    if payload.get("agent_id") or payload.get("agent_type") or event == "SubagentStart":
        msg = "Preflight " + ("ready." if preflight and preflight["ok"] else "failed; use direct sources.")
        return respond(provider, event, context=msg, payload=payload)
    key = hashlib.sha256(str(payload.get("session_id", "manual")).encode()).hexdigest()[:20]
    folder = root / ".pcb-local/hooks" / key
    state = read_json(folder / "state.json", {})
    prompt_event = event in ("UserPromptSubmit", "BeforeAgent")
    if prompt_event:
        state.pop("reminded", None)
        state.update(sessionKey=key, requestKey=payload.get("turn_id") or hashlib.sha256(
            (str(payload.get("prompt", "")) + now()).encode()).hexdigest()[:20], startedAt=now())
        atomic(folder / "state.json", json_text(state))
        atomic(root / ".pcb-local/active-session.json", json_text(state))
    if event in ("SessionStart", "UserPromptSubmit", "BeforeAgent", "PreCompact", "PreCompress"):
        relkit = kit.relative_to(root).as_posix()
        result_message = ("Preflight ejecutado: CRG y Graphify vigentes. " if preflight and preflight["ok"] else
                          "Preflight falló: lee .pcb-local/preflight.json y usa fuentes directas, sin grafos viejos. " if preflight else "")
        return respond(provider, event,
            result_message + f"Kit PCB: lee {relkit}/rules/entry.md, docs/planning/PROGRESS.md y requisitos. "
            "Antes de diseño nuevo consulta al usuario sobre funcionamiento, alimentación, tamaño y montaje. "
            "No supongas que monoestable parpadea continuamente. Antes de usar grafos ejecuta "
            f"python {relkit}/scripts/context.py preflight. Antes de responder registra "
            f"python {relkit}/scripts/journal.py close --summary ... --next ... --evidence ...; "
            "si esperas respuesta, estado waiting_for_user. Para tareas relevantes consulta "
            f"python {relkit}/scripts/uames.py --root . retrieve con dominio/señales y lee rules/memory.md del kit. "
            "Reflexiona sobre evidencia antes del cierre; no guardes prompts ni secretos. "
            "No anuncies cumplimiento sin evidencia.", payload=payload)
    if event in ("Stop", "AfterAgent"):
        close = read_json(root / ".pcb-local/last-close.json", {})
        missing = state and (close.get("sessionKey"), close.get("requestKey")) != (
            state.get("sessionKey"), state.get("requestKey"))
        if missing and not payload.get("stop_hook_active") and not state.get("reminded"):
            state["reminded"] = True
            atomic(folder / "state.json", json_text(state))
            reason = "Falta el handoff de este pedido. Registra resumen, evidencia, pendientes y siguiente acción con journal.py close."
            if provider == "gemini":
                # AfterAgent uses deny to request one retry; never erase the user's prompt.
                return {"decision": "deny", "reason": reason}
            return respond(provider, event, block=reason)
    if event == "SessionEnd":
        atomic(folder / "ended.json", json_text({"endedAt": now(), "semanticCloseout":
               bool(state.get("requestKey")) and read_json(root / ".pcb-local/last-close.json", {}).get("requestKey") == state.get("requestKey")}))
    return {}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--provider", choices=["codex", "claude", "gemini", "copilot", "cursor", "windsurf", "opencode"], required=True)
    p.add_argument("--event", required=True)
    a = p.parse_args()
    utf8_io()
    try:
        # Clients write UTF-8; decoding with the platform default garbles accented prompts.
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        result = handle(a.root, a.provider, a.event, payload)
        # ASCII-only JSON (\uXXXX escapes) is read correctly whatever decoder the client uses.
        print(json.dumps(result))
    except Exception as exc:
        # A hook crash is visible; it does not silently mark work as completed.
        print(json.dumps({"systemMessage": f"Hook PCB no ejecutado: {exc}"}))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
