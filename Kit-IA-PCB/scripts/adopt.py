"""Adopt a KiCad project that was started before the kit: read-only audit, then a non-destructive copy into hardware/.

The originals are never modified, moved, converted or deleted. Saving a board with a newer KiCad rewrites it in the new
format; this script avoids that by reading the text as it is and copying files byte for byte."""
from __future__ import annotations
import argparse
from pathlib import Path
import shutil
import sys

import layout_pcb
import sexp
from common import atomic, digest, inside, json_text, read_json, utf8_io

KICAD = {".kicad_pro", ".kicad_pcb", ".kicad_sch", ".kicad_dru", ".kicad_sym", ".kicad_mod", ".kicad_wks"}
TABLES = {"sym-lib-table", "fp-lib-table"}
SKIP_DIRS = {".git", ".pcb-local", ".pcb-kit", ".pcb-context", ".kit-cache", "graphify-out", ".code-review-graph",
             "hardware", "fp-info-cache", "__pycache__", "node_modules", ".venv", "venv"}
MAX_FILES = 2000


def skipped_dir(name):
    return name in SKIP_DIRS or name.endswith("-backups") or name.startswith("_autosave") or name.startswith(".")


def wanted(path):
    name = path.name
    if name.startswith(("_autosave-", "~", ".")) or name.endswith((".lck", ".bak")):
        return False
    return path.suffix in KICAD or name in TABLES


def find_files(base):
    """KiCad files under `base`, skipping backups, caches and the kit's own folders."""
    base, found = Path(base), []
    stack = [base]
    while stack:
        folder = stack.pop()
        for item in sorted(folder.iterdir()):
            if item.is_dir():
                if not skipped_dir(item.name) and not (item / "kit.json").is_file():
                    stack.append(item)
            elif wanted(item):
                found.append(item)
                if len(found) > MAX_FILES:
                    raise ValueError("Demasiados archivos; indica la carpeta del proyecto KiCad con --source.")
    return found


def describe(path, root):
    entry = {"path": path.relative_to(root).as_posix(), "sha256": digest(path), "bytes": path.stat().st_size}
    if path.suffix in (".kicad_pcb", ".kicad_sch"):
        try:
            head = sexp.parse(path.read_text(encoding="utf-8"))
            entry["formatVersion"] = int(head.text("version") or 0)
            entry["generatorVersion"] = head.text("generator_version")
            if path.suffix == ".kicad_pcb":
                board = layout_pcb.Board(path.read_text(encoding="utf-8"))
                entry["numericNetTable"] = bool(board.net_table)
                entry["nets"] = len(board.net_table)
        except (OSError, ValueError) as error:
            entry["unreadable"] = str(error)
    return entry


def inspect(root, source=None):
    root = Path(root).resolve()
    base = inside(root, source) if source else root
    files = [describe(p, root) for p in find_files(base)]
    hardware = root / "hardware"
    inside_hw = sorted(p.relative_to(root).as_posix() for p in hardware.rglob("*") if p.is_file() and wanted(p)) \
        if hardware.is_dir() else []
    projects = [f["path"] for f in files if f["path"].endswith(".kicad_pro")]
    boards = [f for f in files if f["path"].endswith(".kicad_pcb")]
    notes = []
    if files and not inside_hw:
        notes.append("Hay archivos KiCad fuera de hardware/. El kit exige las fuentes dentro de hardware/ "
                     "(pcb.py check, pcb_edit.py): ejecuta `adopt.py copy` para copiarlos sin tocar los originales.")
    if inside_hw and files:
        notes.append("Ya hay archivos en hardware/ y otros fuera. Revisa cuáles son los vigentes antes de copiar; "
                     "copy no sobrescribe.")
    if len(projects) > 1:
        notes.append("Varios .kicad_pro: indica cuál adoptar con --source <carpeta>.")
    if any(b.get("numericNetTable") for b in boards):
        notes.append("Placa en formato anterior (redes numéricas): el kit la lee tal cual. No la guardes con una versión "
                     "nueva de KiCad sin una copia previa: reescribe el archivo completo y mezcla ese cambio con el diseño.")
    for f in files:
        if f.get("unreadable"):
            notes.append(f"{f['path']}: no se pudo leer ({f['unreadable']}).")
    state = {"kitInitialized": (root / ".pcb-kit/project.json").is_file(),
             "requirements": (root / "docs/project/requirements.json").is_file(),
             "hardwareFolder": hardware.is_dir()}
    if not state["kitInitialized"]:
        notes.append("El proyecto aún no está iniciado con el kit: primero `bootstrap.py init --root <raíz>` "
                     "(con --dry-run si ya tiene configuración).")
    return {"root": str(root), "source": base.relative_to(root).as_posix() or ".", "state": state, "files": files,
            "hardwareFiles": inside_hw, "notes": notes, "writes": False}


def copy(root, source=None, apply=False):
    """Copy KiCad sources into hardware/ keeping their relative layout. Existing targets are never overwritten."""
    root = Path(root).resolve()
    base = inside(root, source) if source else root
    plan, conflicts = [], []
    for path in find_files(base):
        target = root / "hardware" / path.relative_to(base)
        if target.exists():
            (plan if digest(target) == digest(path) else conflicts).append((path, target, "igual" if digest(target) == digest(path) else "distinto"))
        else:
            plan.append((path, target, "copiar"))
    todo = [p for p in plan if p[2] == "copiar"]
    if conflicts:
        raise ValueError("Ya existe en hardware/ con contenido distinto (no se sobrescribe): "
                         + ", ".join(t.relative_to(root).as_posix() for _, t, _ in conflicts))
    if apply:
        for path, target, _ in todo:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            if digest(path) != digest(target):
                raise ValueError(f"La copia de {path.name} no coincide con el original.")
        log = root / "docs/verification/adopt-copy.json"
        previous = read_json(log, {"copies": []}) if log.parent.is_dir() else None
        if previous is not None:
            previous["copies"].extend({"from": p.relative_to(root).as_posix(), "to": t.relative_to(root).as_posix(),
                                       "sha256": digest(t)} for p, t, _ in todo)
            atomic(log, json_text(previous))
    return {"applied": apply, "copied" if apply else "wouldCopy": [t.relative_to(root).as_posix() for _, t, _ in todo],
            "identical": [t.relative_to(root).as_posix() for _, t, s in plan if s == "igual"],
            "originalsTouched": False}


def main():
    utf8_io()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cmd", choices=("inspect", "copy"))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--source", help="carpeta del proyecto KiCad dentro de la raíz (por defecto, la raíz)")
    parser.add_argument("--apply", action="store_true", help="copy: escribe; sin esto sólo muestra el plan")
    args = parser.parse_args()
    try:
        result = inspect(args.root, args.source) if args.cmd == "inspect" else copy(args.root, args.source, args.apply)
        print(json_text(result))
        return 0
    except (OSError, ValueError) as error:
        print(f"Adopción detenida: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
