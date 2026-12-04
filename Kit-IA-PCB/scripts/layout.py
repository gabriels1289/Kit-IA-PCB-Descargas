"""Layout quality: measure, simplify routes, evaluate orientations and place schematic fields.

Works on candidate copies under .pcb-local/edit-candidates/<case>/ (made by pcb_edit.py stage) and
leaves the originals alone; pcb_edit.py plan/apply then moves a candidate into hardware/ behind ERC/DRC."""
from __future__ import annotations
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from common import inside, json_text, kicad_cli, read_json, utf8_io
import layout_pcb
import layout_sch
import sexp

PROFILE_PATH = "docs/design/layout-profile.json"


def load_profile(root, explicit=None):
    path = Path(explicit) if explicit else Path(root) / PROFILE_PATH
    return read_json(path, {}) if path.is_file() else {}


def candidate_dir(root, case):
    folder = Path(root).resolve() / ".pcb-local/edit-candidates" / case
    if not folder.is_dir():
        raise ValueError(f"Falta {folder}. Ejecuta primero pcb_edit.py stage --case {case}.")
    return folder


def pick(folder, suffix, name=None):
    files = sorted(folder.glob(f"*{suffix}")) if not name else [folder / name]
    if not files or not files[0].is_file():
        raise ValueError(f"No hay archivo {suffix} en {folder}.")
    return files[0]


def read(path):
    return Path(path).read_text(encoding="utf-8")


def write_manifest(folder, targets):
    manifest = {"changes": [{"source": (folder.relative_to(folder.parents[2])).as_posix() + "/" + name,
                             "target": f"hardware/{name}"} for name in targets]}
    (folder / "edit.json").write_text(json_text(manifest), encoding="utf-8")


def sandbox(support, board):
    """Temporary copy of the project's hardware/ folder with `board` in place of its board, so DRC sees the
    real libraries and a refill never touches the original."""
    import shutil
    tmp = Path(tempfile.mkdtemp(prefix="layout-drc-"))
    for item in Path(support).iterdir():
        if item.is_dir():
            shutil.copytree(item, tmp / item.name)
        elif item.suffix != ".kicad_pcb":
            shutil.copy2(item, tmp / item.name)
    target = tmp / next(iter(sorted(Path(support).glob("*.kicad_pcb")))).name
    shutil.copy2(board, target)
    return tmp, target


def drc_findings(board, support=None, refill=True, keep=None):
    """Normalised DRC findings (volatile ids removed) after refilling zones, or None without kicad-cli.
    Zone fills are stored in the file: a moved track is judged against a stale fill unless zones are refilled.
    With `keep`, the refilled board is saved there."""
    import shutil
    cli = kicad_cli()
    if not cli:
        return None
    import pcb_edit
    tmp, target = sandbox(support or Path(board).parent, board)
    try:
        out = tmp / "drc-report.json"
        command = [str(cli), "pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity", "-o", str(out)]
        if refill:
            command += ["--refill-zones", "--save-board"]
        subprocess.run(command + [str(target)], capture_output=True, text=True, timeout=600)
        data = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
        if keep and refill:
            shutil.copy2(target, keep)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if data is None:
        return None
    found = Counter()
    for group in ("violations", "unconnected_items", "schematic_parity"):
        for issue in data.get(group, []):
            found[json.dumps([group, pcb_edit.stable_issue(group, issue)], sort_keys=True, ensure_ascii=False)] += 1
    return {"total": sum(found.values()), "unconnected": len(data.get("unconnected_items", [])), "set": found}


def compare_drc(before, after):
    if before is None or after is None:
        return {"checked": False, "reason": "kicad-cli no disponible"}
    new = after["set"] - before["set"]
    return {"checked": True, "before": before["total"], "after": after["total"],
            "newFindings": sum(new.values()), "unconnectedBefore": before["unconnected"],
            "unconnectedAfter": after["unconnected"], "ok": not new and after["unconnected"] <= before["unconnected"]}


# ---------------------------------------------------------------- commands
def cmd_metrics(args):
    profile = load_profile(args.root, args.profile)
    path = Path(args.file)
    text = read(path)
    if path.suffix == ".kicad_pcb":
        return {"file": path.name, "kind": "pcb", **layout_pcb.metrics(layout_pcb.Board(text), profile)}
    if path.suffix == ".kicad_sch":
        return {"file": path.name, "kind": "schematic", **layout_sch.metrics(layout_sch.Sheet(text))}
    raise ValueError("Se esperaba .kicad_pcb o .kicad_sch.")


def cmd_simplify(args):
    profile = load_profile(args.root, args.profile)
    folder = candidate_dir(args.root, args.case)
    board_path = pick(folder, ".kicad_pcb", args.board)
    pro = next(iter(sorted(folder.glob("*.kicad_pro"))), None)
    before_text = read(board_path)
    board = layout_pcb.Board(before_text)
    before = layout_pcb.metrics(board, profile)
    edits, report = layout_pcb.simplify(board, profile, read(pro) if pro else "")
    after_text = layout_pcb.apply_edits(board, edits) if edits else before_text
    after_board = layout_pcb.Board(after_text)
    after = layout_pcb.metrics(after_board, profile)
    result = {"board": board_path.name, "edits": len(edits), "changed": report["changed"], "kept": report["kept"],
              "before": before["totals"], "after": after["totals"]}
    if sorted(layout_pcb.net_connectivity(board)) != sorted(layout_pcb.net_connectivity(after_board)):
        raise ValueError("La simplificación cambiaría la conectividad; se descarta.")
    if edits:
        support = Path(args.root).resolve() / "hardware"
        trial = Path(tempfile.mkdtemp(prefix="layout-trial-", dir=folder)) / board_path.name
        trial.write_text(after_text, encoding="utf-8")
        refilled = trial.with_name("refilled.kicad_pcb")
        verdict = compare_drc(drc_findings(board_path, support), drc_findings(trial, support, keep=refilled))
        result["drc"] = verdict
        refilled_text = refilled.read_text(encoding="utf-8") if refilled.exists() else None
        import shutil
        shutil.rmtree(trial.parent, ignore_errors=True)
        if verdict.get("checked") and not verdict["ok"]:
            result["status"] = "rejected"
            result["reason"] = "La simplificación introduce hallazgos DRC nuevos o conexiones sin rutear; no se escribe."
            return result
        if not args.dry_run:
            board_path.write_text(refilled_text or after_text, encoding="utf-8")
            write_manifest(folder, [board_path.name])
    result["status"] = "unchanged" if not edits else ("proposed" if args.dry_run else "written")
    (folder / "layout-report.json").write_text(json_text(result), encoding="utf-8")
    return result


def cmd_orient(args):
    profile = load_profile(args.root, args.profile)
    folder = candidate_dir(args.root, args.case)
    board_path = pick(folder, ".kicad_pcb", args.board)
    board = layout_pcb.Board(read(board_path))
    plan = layout_pcb.orientation_plan(board, profile, uniform=not args.no_uniform)
    changes = [p for p in plan if p["to"] != p["from"]]
    result = {"board": board_path.name, "evaluated": len(plan), "changes": changes,
              "notes": [p for p in plan if p.get("note")], "applied": False}
    if args.apply and changes:
        python = kicad_python()
        script = Path(__file__).with_name("layout_pcbnew.py")
        refs = json.dumps({p["ref"]: p["to"] for p in changes})
        run = subprocess.run([str(python), str(script), str(board_path), refs], capture_output=True, text=True, timeout=300)
        if run.returncode:
            raise ValueError("No se pudo reorientar con pcbnew: " + (run.stderr or run.stdout)[-500:])
        write_manifest(folder, [board_path.name])
        result["applied"] = True
    (folder / "orientation-report.json").write_text(json_text(result), encoding="utf-8")
    return result


def kicad_python():
    cli = kicad_cli()
    candidates = []
    if cli:
        candidates += [Path(cli).parent / "python.exe", Path(cli).parent / "python3", Path(cli).parent / "python"]
    candidates.append(Path(sys.executable))
    for candidate in candidates:
        if candidate.is_file():
            probe = subprocess.run([str(candidate), "-c", "import pcbnew"], capture_output=True, text=True, timeout=60)
            if probe.returncode == 0:
                return candidate
    raise ValueError("No hay un Python con pcbnew (el de KiCad). Reorienta con el MCP o a mano.")


def cmd_fields(args):
    folder = candidate_dir(args.root, args.case)
    sheet_path = pick(folder, ".kicad_sch", args.sheet)
    text = read(sheet_path)
    sheet = layout_sch.Sheet(text)
    before = layout_sch.metrics(sheet)
    edits, moved = layout_sch.place_fields(sheet)
    new_text = sexp.splice(text, edits) if edits else text
    after = layout_sch.metrics(layout_sch.Sheet(new_text))
    result = {"sheet": sheet_path.name, "moved": moved, "before": before, "after": after, "status": "unchanged"}
    if edits and after["collisions"]["total"] <= before["collisions"]["total"]:
        if not args.dry_run:
            sheet_path.write_text(new_text, encoding="utf-8")
            write_manifest(folder, [sheet_path.name])
        result["status"] = "proposed" if args.dry_run else "written"
    elif edits:
        result["status"] = "rejected"
        result["reason"] = "El reposicionamiento no reduce las colisiones; no se escribe."
    (folder / "fields-report.json").write_text(json_text(result), encoding="utf-8")
    return result


def cmd_compare(args):
    profile = load_profile(args.root, args.profile)
    before, after = Path(args.before), Path(args.after)
    result = {"before": cmd_metrics(argparse.Namespace(root=args.root, profile=args.profile, file=before)),
              "after": cmd_metrics(argparse.Namespace(root=args.root, profile=args.profile, file=after))}
    if before.suffix == ".kicad_pcb":
        result["drc"] = compare_drc(drc_findings(before, Path(args.root).resolve() / "hardware"), drc_findings(after, Path(args.root).resolve() / "hardware"))
        b, a = result["before"]["totals"], result["after"]["totals"]
        result["delta"] = {k: round(a[k] - b[k], 3) for k in ("copperMm", "segments", "vias", "bends", "cost")}
        result["note"] = "drc.newFindings sólo es significativo si la colocación no cambió; con otra colocación compara totales."
    return result


def cmd_rank(args):
    """Rank alternative routings of the same placement: fewest unconnected, then fewest DRC findings, then lowest cost.
    Freerouting gives a different result on every run, so several runs are candidates, not one answer."""
    profile = load_profile(args.root, args.profile)
    support = Path(args.root).resolve() / "hardware"
    rows = []
    for name in args.files:
        path = Path(name)
        totals = layout_pcb.metrics(layout_pcb.Board(read(path)), profile)["totals"]
        drc = drc_findings(path, support)
        rows.append({"file": str(path), "cost": totals["cost"], "copperMm": totals["copperMm"], "vias": totals["vias"],
                     "segments": totals["segments"], "unconnected": drc["unconnected"] if drc else None,
                     "drcFindings": drc["total"] if drc else None})
    rows.sort(key=lambda r: (r["unconnected"] if r["unconnected"] is not None else 0,
                             r["drcFindings"] if r["drcFindings"] is not None else 0, r["cost"]))
    return {"best": rows[0]["file"] if rows else None, "ranking": rows}


def main():
    utf8_io()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cmd", choices=("metrics", "simplify", "orient", "fields", "compare", "rank"))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--case")
    parser.add_argument("--file")
    parser.add_argument("--board")
    parser.add_argument("--sheet")
    parser.add_argument("--before")
    parser.add_argument("--after")
    parser.add_argument("--profile")
    parser.add_argument("--files", nargs="+")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--no-uniform", action="store_true")
    args = parser.parse_args()
    try:
        if args.cmd in ("simplify", "orient", "fields") and not args.case:
            raise ValueError(f"{args.cmd} necesita --case.")
        if args.cmd == "metrics" and not args.file:
            raise ValueError("metrics necesita --file.")
        if args.cmd == "rank" and not args.files:
            raise ValueError("rank necesita --files.")
        if args.cmd == "compare" and not (args.before and args.after):
            raise ValueError("compare necesita --before y --after.")
        result = {"metrics": cmd_metrics, "simplify": cmd_simplify, "orient": cmd_orient,
                  "fields": cmd_fields, "compare": cmd_compare, "rank": cmd_rank}[args.cmd](args)
        print(json_text(result))
        return 0
    except (OSError, ValueError) as error:
        print(f"Layout detenido: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
