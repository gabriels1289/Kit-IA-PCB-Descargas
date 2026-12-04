"""Independent candidate/ZIP/source/position audit; run with KiCad Python."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import zipfile

CACHE = (Path(__file__).resolve().parents[2] / ".kit-cache").resolve()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contained(root, name):
    path = (root / name).resolve()
    if Path(name).is_absolute() or not path.is_relative_to(root):
        raise ValueError("Artifact path escapes its evaluation root.")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root, candidate, output = (p.resolve() for p in (args.root, args.candidate, args.output))
    if not all(p.is_relative_to(CACHE) for p in (root, candidate, output)):
        raise ValueError("Only disposable evaluations are supported.")
    if output.is_relative_to(candidate) or output.exists():
        raise ValueError("Use a new report outside the candidate.")
    manifest = json.loads((candidate / "manifest.json").read_text(encoding="utf-8"))
    files = manifest["files"]
    for name in files:
        contained(candidate, name)
    actual = {p.relative_to(candidate).as_posix() for p in candidate.rglob("*") if p.is_file()}
    archive = candidate.with_suffix(".zip")
    with zipfile.ZipFile(archive) as zipped:
        names = zipped.namelist()
        checks = {
            "candidateStatus": manifest.get("status") == "candidate-not-sent",
            "folderNamesExact": actual == set(files) | {"manifest.json"},
            "fileHashesMatch": all(digest(contained(candidate, name)) == value for name, value in files.items()),
            "zipNamesExact": set(names) == set(files) | {"manifest.json"} and len(names) == len(set(names)),
            "zipHashesMatch": all(hashlib.sha256(zipped.read(name)).hexdigest() == value for name, value in files.items()),
            "zipManifestMatches": zipped.read("manifest.json") == (candidate / "manifest.json").read_bytes(),
            "sourcesStillCurrent": all(digest(contained(root, name)) == value for name, value in manifest["sources"].items()),
        }
    import pcbnew
    board = pcbnew.LoadBoard(str(root / "hardware/indicator/indicator.kicad_pcb"))
    origin = board.GetDesignSettings().GetAuxOrigin()
    ox, oy = pcbnew.ToMM(origin.x), pcbnew.ToMM(origin.y)
    footprints = {f.GetReference(): f for f in board.GetFootprints()}
    with (candidate / "positions.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    positions = {row["Ref"]: row for row in rows}
    checks["positionReferencesExact"] = set(positions) == set(footprints) and len(positions) == len(rows)
    details = []
    for ref, fp in footprints.items():
        row = positions.get(ref, {})
        expected = [pcbnew.ToMM(fp.GetPosition().x) - ox, oy - pcbnew.ToMM(fp.GetPosition().y)]
        coordinates = all(abs(float(row.get(key, "inf")) - value) <= .00001 for key, value in zip(("PosX", "PosY"), expected))
        rotation = abs((float(row.get("Rot", "inf")) - fp.GetOrientationDegrees() + 180) % 360 - 180) <= .001
        side = row.get("Side") == ("bottom" if fp.IsFlipped() else "top")
        details.append({"reference": ref, "expectedXYmm": expected, "coordinatesMatch": coordinates,
                        "rotationMatchesSource": rotation, "sideMatches": side})
    checks["positionsMatchSource"] = all(d["coordinatesMatch"] and d["rotationMatchesSource"] and d["sideMatches"] for d in details)
    report = {"checks": checks, "allPassed": all(checks.values()), "declaredFiles": len(files),
              "zipSha256": digest(archive), "auxOriginMm": [ox, oy], "positions": details,
              "limit": "CSV rotation matches KiCad source; not a placement-machine convention or physical-fit approval."}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))
    return 0 if report["allPassed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
