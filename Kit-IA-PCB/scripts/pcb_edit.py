"""Apply prepared KiCad file replacements with revision checks and local recovery."""
from __future__ import annotations

import argparse
from collections import Counter
import difflib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

from common import atomic, digest, hardware_snapshot, inside, json_text, project, read_json, stamp, utf8_io
import pcb

SOURCE_DIR = Path(".pcb-local/edit-candidates")
PLAN_DIR = Path(".pcb-local/edit-plans")
BACKUP_DIR = Path(".pcb-local/edit-backups")
EDITABLE = {".kicad_sch", ".kicad_pcb", ".kicad_pro", ".kicad_dru"}
MAX_BYTES = 64 * 1024 * 1024


def file_path(root, value, prefix):
    relative = Path(value)
    if relative.is_absolute() or ".." in relative.parts or not relative.is_relative_to(prefix):
        raise ValueError(f"Ruta no permitida: {value}")
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"Enlace simbólico no permitido: {value}")
    return inside(root, relative), relative.as_posix()


def sha(path):
    """Digest of a file, or None when it does not exist yet (a new sheet or library the edit creates)."""
    return digest(path) if path.is_file() else None


def preview(before, after):
    if not before.is_file():
        return f"Archivo nuevo ({after.stat().st_size} bytes)."
    if before.stat().st_size > 128 * 1024 or after.stat().st_size > 128 * 1024:
        return "Vista textual omitida por tamaño; comparar fuentes en KiCad."
    try:
        old = before.read_text(encoding="utf-8").splitlines()
        new = after.read_text(encoding="utf-8").splitlines()
    except UnicodeError:
        return "Vista textual no disponible; comparar fuentes en KiCad."
    lines = list(difflib.unified_diff(old, new, fromfile="actual", tofile="candidato", lineterm=""))
    return "\n".join(lines[:80]) + ("\n… vista truncada" if len(lines) > 80 else "")


def plan(root, manifest, schematic, board):
    root, _, _ = project(root)
    manifest_path, _ = file_path(root, manifest, SOURCE_DIR)
    data = read_json(manifest_path)
    if not isinstance(data, dict) or not isinstance(data.get("changes"), list) or not data["changes"]:
        raise ValueError("El manifiesto necesita una lista no vacía de cambios.")
    sch, sch_rel = file_path(root, schematic, Path("hardware"))
    brd, brd_rel = file_path(root, board, Path("hardware"))
    if sch.suffix != ".kicad_sch" or brd.suffix != ".kicad_pcb" or not sch.is_file() or not brd.is_file():
        raise ValueError("Indica un esquemático y PCB existentes de hardware/.")
    if sch.stem != brd.stem or sch.parent != brd.parent:
        raise ValueError("Esquemático y PCB deben pertenecer al mismo proyecto.")
    changes, seen = [], set()
    for item in data["changes"]:
        if not isinstance(item, dict) or set(item) != {"source", "target"}:
            raise ValueError("Cada cambio necesita sólo source y target.")
        source, source_rel = file_path(root, item["source"], SOURCE_DIR)
        target, target_rel = file_path(root, item["target"], Path("hardware"))
        if target_rel in seen or target.suffix not in EDITABLE or source.suffix != target.suffix:
            raise ValueError("Destino duplicado o tipo KiCad no admitido.")
        if not source.is_file() or source.stat().st_size > MAX_BYTES:
            raise ValueError("Candidato o fuente ausente, o candidato demasiado grande.")
        seen.add(target_rel)
        changes.append({"source": source_rel, "target": target_rel, "sourceSha256": digest(source),
                        "beforeSha256": sha(target), "afterBytes": source.stat().st_size,
                        "diffPreview": preview(target, source)})
    record = {"schemaVersion": 1, "status": "planned", "id": stamp(),
              "schematic": sch_rel, "board": brd_rel,
              "baseSnapshot": hardware_snapshot(root), "changes": changes}
    location, _ = file_path(root, PLAN_DIR / (record["id"] + ".json"), PLAN_DIR)
    atomic(location, json_text(record))
    return {"plan": location.relative_to(root).as_posix(), **record}


def replace_bytes(source, target):
    fd, temporary = tempfile.mkstemp(prefix=".pcb-edit-", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as output, source.open("rb") as input_file:
            shutil.copyfileobj(input_file, output)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def lock(root):
    location = root / ".pcb-local/hardware-edit.lock"
    location.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(location, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise ValueError("Hay otra edición en curso; revisar el lock antes de continuar.") from exc
    os.close(fd)
    return location


def restore_files(root, record):
    originals = []
    for item in record["changes"]:
        target, _ = file_path(root, item["target"], Path("hardware"))
        expected = item["sourceSha256"]
        if digest(target) != expected:
            raise ValueError("Un archivo cambió después de aplicar; restauración manual necesaria.")
        original, _ = file_path(root, BACKUP_DIR / record["id"] / item["target"], BACKUP_DIR)
        if item["beforeSha256"] is not None and digest(original) != item["beforeSha256"]:
            raise ValueError("Copia previa dañada; restauración manual necesaria.")
        originals.append((original, target, item["beforeSha256"] is None))
    for original, target, created in originals:
        if created:
            target.unlink()
        else:
            replace_bytes(original, target)


def stable_issue(group, issue):
    """A ratsnest item gets a new uuid on every KiCad run, and overlapping same-net pads (the A1/B12
    pair of a USB-C receptacle) may be reported under either name. Position and net identify it."""
    if not isinstance(issue, dict):
        return issue
    if issue.get("type") == "missing_footprint":
        # «Huella faltante J3 (valor)»: lo que identifica el aviso es la referencia; cambiar el valor del
        # componente o su huella no es un hallazgo nuevo.
        issue = {**issue, "description": re.sub(r" \(.*\)$", "", str(issue.get("description", "")))}
    if group != "unconnected_items":
        # Reference and value fields have no stored uuid, so KiCad invents one for each report.
        # KiCad orders the items of one report by those invented ids too, so sort them.
        stripped = [{key: value for key, value in item.items() if key != "uuid"}
                    if isinstance(item, dict) else item for item in issue.get("items", [])]
        return {**issue, "items": sorted(stripped, key=lambda value: json.dumps(value, sort_keys=True))}
    items = []
    for item in issue.get("items", []):
        if not isinstance(item, dict):
            items.append(item)
            continue
        net = re.search(r"\[([^\]]*)\]", str(item.get("description", "")))
        items.append({"net": net.group(1) if net else item.get("description"), "pos": item.get("pos")})
    return {**issue, "items": sorted(items, key=lambda value: json.dumps(value, sort_keys=True))}


def inspect_check(root, schematic, board):
    result = pcb.check(root, schematic, board)
    if not result.get("stable") or result.get("sources") != hardware_snapshot(root):
        raise ValueError("KiCad detectó fuentes inestables durante la comprobación.")
    report, _ = file_path(root, result["report"], Path("docs/verification/runs"))
    findings = Counter()
    commands = {}
    for name in ("erc", "drc"):
        check = result["checks"][name]
        path = report.parent / (name + ".json")
        if check["exitCode"] not in (0, 5) or not path.is_file() or digest(path) != check["reportHash"]:
            raise ValueError(f"Informe {name} incompleto o KiCad falló sin reportar hallazgos.")
        data = read_json(path)
        if not isinstance(data, dict) or data.get("kicad_version") != result["kicadVersion"]:
            raise ValueError(f"Informe {name} incompatible con la comprobación.")
        command = list(check["command"])
        if "-o" in command:
            index = command.index("-o")
            if index + 1 >= len(command):
                raise ValueError(f"Comando {name} sin ruta de informe.")
            command[index + 1] = "<report>"
        commands[name] = {"command": command,
                          "ignoredChecks": data.get("ignored_checks"),
                          "severities": data.get("included_severities")}
        if name == "erc":
            if not isinstance(data.get("sheets"), list):
                raise ValueError("Informe ERC sin hojas.")
            for sheet in data["sheets"]:
                for issue in sheet["violations"]:
                    findings[json.dumps([name, sheet["uuid_path"], issue], sort_keys=True,
                                        ensure_ascii=False)] += 1
        else:
            for group in ("violations", "unconnected_items", "schematic_parity"):
                if not isinstance(data.get(group), list):
                    raise ValueError(f"Informe DRC sin {group}.")
                for issue in data[group]:
                    findings[json.dumps([name, group, stable_issue(group, issue)], sort_keys=True,
                                        ensure_ascii=False)] += 1
    return {"stable": True, "version": result["kicadVersion"], "commands": commands,
            "findings": dict(findings), "report": result["report"]}


def apply(root, plan_path):
    root, _, _ = project(root)
    location, _ = file_path(root, plan_path, PLAN_DIR)
    record = read_json(location)
    if not isinstance(record, dict) or record.get("schemaVersion") != 1 or record.get("status") != "planned":
        raise ValueError("Plan inexistente, incompatible o ya consumido.")
    guard = lock(root)
    try:
        if hardware_snapshot(root) != record["baseSnapshot"]:
            raise ValueError("El hardware cambió desde el plan; preparar otro plan.")
        for item in record["changes"]:
            source, _ = file_path(root, item["source"], SOURCE_DIR)
            target, _ = file_path(root, item["target"], Path("hardware"))
            if digest(source) != item["sourceSha256"] or sha(target) != item["beforeSha256"]:
                raise ValueError("Candidato o fuente cambiaron desde el plan.")
        baseline = inspect_check(root, record["schematic"], record["board"])
        if hardware_snapshot(root) != record["baseSnapshot"]:
            raise ValueError("El hardware cambió durante la comprobación inicial.")
        if baseline["findings"]:
            repeated = inspect_check(root, record["schematic"], record["board"])
            if (repeated["version"] != baseline["version"] or repeated["commands"] != baseline["commands"]
                    or repeated["findings"] != baseline["findings"]
                    or hardware_snapshot(root) != record["baseSnapshot"]):
                record["status"] = "baseline-unstable"
                record["validation"] = {"firstReport": baseline["report"],
                                        "secondReport": repeated["report"],
                                        "firstFindings": sum(baseline["findings"].values()),
                                        "secondFindings": sum(repeated["findings"].values())}
                atomic(location, json_text(record))
                raise ValueError("Los hallazgos iniciales de KiCad no son reproducibles; no se editó hardware.")
        backup, _ = file_path(root, BACKUP_DIR / record["id"], BACKUP_DIR)
        backup.mkdir(parents=True, exist_ok=False)
        try:
            for item in record["changes"]:
                target, _ = file_path(root, item["target"], Path("hardware"))
                saved, _ = file_path(root, BACKUP_DIR / record["id"] / item["target"], BACKUP_DIR)
                saved.parent.mkdir(parents=True, exist_ok=True)
                if item["beforeSha256"] is None:
                    continue
                shutil.copy2(target, saved)
                if digest(saved) != item["beforeSha256"]:
                    raise ValueError("La copia previa no coincide; no se aplicó el plan.")
        except (OSError, ValueError) as exc:
            record["status"] = "backup-failed"
            record["error"] = str(exc)
            atomic(location, json_text(record))
            raise ValueError("Copia previa incompleta; prepara un plan nuevo.") from exc
        applied = []
        try:
            for item in record["changes"]:
                source, _ = file_path(root, item["source"], SOURCE_DIR)
                target, _ = file_path(root, item["target"], Path("hardware"))
                if digest(source) != item["sourceSha256"] or sha(target) != item["beforeSha256"]:
                    raise ValueError("Cambio concurrente de candidato o fuente antes de escribir.")
                replace_bytes(source, target)
                applied.append(item)
                if digest(target) != item["sourceSha256"]:
                    raise ValueError("La escritura no coincide con el candidato.")
            after = inspect_check(root, record["schematic"], record["board"])
            new_findings = Counter(after["findings"]) - Counter(baseline["findings"])
            if (after["version"] != baseline["version"] or after["commands"] != baseline["commands"]
                    or new_findings or hardware_snapshot(root) != {
                    **record["baseSnapshot"], **{x["target"]: x["sourceSha256"] for x in record["changes"]}}):
                raise ValueError("Aparecieron hallazgos nuevos o cambió la validación/fuente KiCad.")
        except Exception as exc:
            record["status"] = "needs-manual-review"
            record["error"] = str(exc)
            try:
                for item in applied:
                    target, _ = file_path(root, item["target"], Path("hardware"))
                    if digest(target) != item["sourceSha256"]:
                        raise ValueError("Archivo modificado tras aplicar; no se sobrescribió.")
                    original, _ = file_path(root, BACKUP_DIR / record["id"] / item["target"], BACKUP_DIR)
                    if item["beforeSha256"] is not None and digest(original) != item["beforeSha256"]:
                        raise ValueError("Copia previa dañada; no se restauró el lote.")
                for item in applied:
                    original, _ = file_path(root, BACKUP_DIR / record["id"] / item["target"], BACKUP_DIR)
                    target, _ = file_path(root, item["target"], Path("hardware"))
                    if item["beforeSha256"] is None:
                        target.unlink()
                    else:
                        replace_bytes(original, target)
                record["status"] = ("reverted" if hardware_snapshot(root) == record["baseSnapshot"]
                                    else "needs-manual-review")
            finally:
                atomic(location, json_text(record))
            raise ValueError(f"Edición fallida ({record['status']}): {exc}") from exc
        record["status"] = "applied"
        record["afterSnapshot"] = hardware_snapshot(root)
        record["validation"] = {"baselineReport": baseline["report"], "afterReport": after["report"],
                                "baselineFindings": sum(baseline["findings"].values()),
                                "afterFindings": sum(after["findings"].values()), "newFindings": 0,
                                "comparison": "exact issue multiset; reproducible baseline and no new findings"}
        atomic(location, json_text(record))
        return {"status": "applied", "plan": str(location.relative_to(root)),
                "backup": str(backup.relative_to(root)), "validation": record["validation"]}
    finally:
        guard.unlink()


def restore(root, plan_path):
    root, _, _ = project(root)
    location, _ = file_path(root, plan_path, PLAN_DIR)
    record = read_json(location)
    if not isinstance(record, dict) or record.get("status") != "applied":
        raise ValueError("Sólo puede restaurarse un plan aplicado.")
    guard = lock(root)
    try:
        if hardware_snapshot(root) != record["afterSnapshot"]:
            raise ValueError("El hardware cambió después de aplicar; no se restaura automáticamente.")
        try:
            restore_files(root, record)
            if hardware_snapshot(root) != record["baseSnapshot"]:
                raise ValueError("La restauración no coincide con las fuentes originales; revisión manual necesaria.")
        except (OSError, ValueError):
            record["status"] = "needs-manual-review"
            atomic(location, json_text(record))
            raise
        record["status"] = "restored"
        atomic(location, json_text(record))
        return {"status": "restored", "plan": str(location.relative_to(root))}
    finally:
        guard.unlink()


def stage(root, case):
    """Copy the KiCad sources of hardware/ into a private candidate folder, so no shell copy is needed."""
    root = Path(root).resolve()
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", case):
        raise ValueError("--case admite letras, números, punto, guion y guion bajo.")
    target, _ = file_path(root, f".pcb-local/edit-candidates/{case}", Path(".pcb-local/edit-candidates"))
    if target.exists():
        raise ValueError("El candidato ya existe; usa otro --case para conservarlo.")
    hardware, _ = file_path(root, "hardware", Path("hardware"))
    if not hardware.is_dir():
        raise ValueError("Falta la carpeta hardware/.")
    suffixes = {".kicad_sch", ".kicad_pcb", ".kicad_pro", ".kicad_dru", ".kicad_sym", ".kicad_mod"}
    selected = []
    for folder, directories, filenames in os.walk(hardware, followlinks=False):
        directories[:] = sorted(d for d in directories if not d.startswith(".")
                                and not d.endswith("-backups") and d not in {"production", "legado"})
        for directory in directories:
            file_path(root, Path(folder, directory).relative_to(root), Path("hardware"))
        for name in sorted(filenames):
            if Path(name).suffix not in suffixes and name not in {"fp-lib-table", "sym-lib-table"}:
                continue
            source, _ = file_path(root, Path(folder, name).relative_to(root), Path("hardware"))
            selected.append((source, source.relative_to(hardware)))
    if not selected:
        raise ValueError("No hay fuentes KiCad en hardware/.")
    target.mkdir(parents=True)
    copied = []
    for source, relative in selected:
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        copied.append(relative.as_posix())
    return {"status": "staged", "folder": str(target.relative_to(root)), "files": copied}


def main():
    utf8_io()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cmd", choices=("stage", "plan", "apply", "restore"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--manifest")
    parser.add_argument("--schematic")
    parser.add_argument("--board")
    parser.add_argument("--plan")
    parser.add_argument("--case")
    args = parser.parse_args()
    try:
        if args.cmd == "stage":
            if not args.case:
                raise ValueError("stage necesita --case.")
            result = stage(args.root, args.case)
        elif args.cmd == "plan":
            if not args.manifest or not args.schematic or not args.board:
                raise ValueError("plan necesita --manifest, --schematic y --board.")
            result = plan(args.root, args.manifest, args.schematic, args.board)
        elif not args.plan:
            raise ValueError("apply/restore necesitan --plan.")
        else:
            result = apply(args.root, args.plan) if args.cmd == "apply" else restore(args.root, args.plan)
        print(json_text(result))
        return 0
    except (OSError, ValueError) as exc:
        print(f"Edición KiCad detenida: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
