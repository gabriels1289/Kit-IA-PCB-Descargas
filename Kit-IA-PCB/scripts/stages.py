"""Design stages that the person validates one by one, recorded in requirements.json."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
from common import atomic, inside, json_text, now, project, read_json, utf8_io

STAGES = ["schematic", "components", "simulation", "pcb", "closeout"]
REQUIREMENTS = "docs/project/requirements.json"


def blank():
    return {name: {"status": "pending", "approvedAt": None, "approvedBy": None, "note": None}
            for name in STAGES}


def load(root):
    path = inside(root, REQUIREMENTS)
    data = read_json(path)
    if not isinstance(data, dict):
        raise ValueError("Falta docs/project/requirements.json.")
    stages = data.get("stages")
    if not isinstance(stages, dict):
        stages = {}
    data["stages"] = {name: {**blank()[name], **(stages.get(name) or {})} for name in STAGES}
    return path, data


def current(stages):
    for name in STAGES:
        if stages[name]["status"] not in ("approved", "skipped"):
            return name
    return None


def view(stages):
    return {"current": current(stages), "stages": {n: stages[n]["status"] for n in STAGES}}


def approve(root, stage, approved_by, skip=False, reason=None):
    path, data = load(root)
    stages = data["stages"]
    if stage not in STAGES:
        raise ValueError(f"Etapa desconocida: {stage}. Opciones: {', '.join(STAGES)}.")
    if current(stages) != stage:
        raise ValueError(f"La etapa vigente es {current(stages)}; no se puede cerrar {stage} antes "
                         "ni repetirla sin reabrirla.")
    if skip:
        if stage != "simulation":
            raise ValueError("Sólo la simulación puede omitirse.")
        if not reason:
            raise ValueError("Omitir la simulación exige --reason con el motivo.")
        stages[stage].update(status="skipped", note=reason, approvedAt=now(), approvedBy=approved_by)
    else:
        if not approved_by:
            raise ValueError("Falta --approved-by: registra sólo un visto bueno explícito de la persona.")
        if stage == "pcb" and "ipcClass" in data:
            import ipc
            problems = ipc.compliance_blockers(root)
            if problems:
                raise ValueError("La placa no puede aprobarse con requisitos IPC sin resolver. Ejecuta "
                                 "ipc.py check --write y corrige o acepta una excepción:" +
                                 "".join("; " + p for p in problems[:12]))
        stages[stage].update(status="approved", approvedAt=now(), approvedBy=approved_by, note=reason)
    atomic(path, json_text(data))
    return view(stages)


def reopen(root, stage):
    path, data = load(root)
    stages = data["stages"]
    if stage not in STAGES:
        raise ValueError(f"Etapa desconocida: {stage}. Opciones: {', '.join(STAGES)}.")
    for name in STAGES[STAGES.index(stage):]:
        stages[name] = blank()[name]
    atomic(path, json_text(data))
    return view(stages)


def main():
    utf8_io()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cmd", choices=["status", "approve", "reopen"])
    p.add_argument("--root", type=Path, default=Path.cwd())
    p.add_argument("--stage")
    p.add_argument("--approved-by", help="Quién validó; «usuario» sin nombre propio")
    p.add_argument("--skip", action="store_true", help="Omitir la simulación (con --reason)")
    p.add_argument("--reason")
    a = p.parse_args()
    try:
        root, _, _ = project(a.root)
        if a.cmd == "status":
            result = view(load(root)[1]["stages"])
        elif not a.stage:
            raise ValueError(f"{a.cmd} necesita --stage.")
        elif a.cmd == "approve":
            result = approve(root, a.stage, a.approved_by, a.skip, a.reason)
        else:
            result = reopen(root, a.stage)
        print(json_text(result))
        return 0
    except Exception as exc:
        print(f"Etapas: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
