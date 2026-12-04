"""Independent structural inspection; does not certify physical fit or manufacture."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

from manufacturing_workflow import CACHE, PARTS, write_json

BOARD_ORACLE = '''import json, sys
import pcbnew
board = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
box = board.GetBoardEdgesBoundingBox()
edges = [s for s in board.GetDrawings() if s.GetLayer() == pcbnew.Edge_Cuts]
segments = [{"startMm": [mm(s.GetStart().x), mm(s.GetStart().y)],
             "endMm": [mm(s.GetEnd().x), mm(s.GetEnd().y)], "widthMm": mm(s.GetWidth())}
            for s in edges if s.GetShape() == pcbnew.SHAPE_T_SEGMENT]
footprints = []
for fp in board.GetFootprints():
    footprints.append({"reference": fp.GetReference(), "value": fp.GetValue(),
        "footprint": str(fp.GetFPID().GetLibNickname())+":"+str(fp.GetFPID().GetLibItemName()),
        "positionMm": [mm(fp.GetPosition().x), mm(fp.GetPosition().y)],
        "pads": [{"number": p.GetNumber(), "net": p.GetNetname(),
                  "positionMm": [mm(p.GetPosition().x), mm(p.GetPosition().y)],
                  "drillMm": [mm(p.GetDrillSize().x), mm(p.GetDrillSize().y)]} for p in fp.Pads()]})
tracks = [{"widthMm": mm(t.GetWidth()), "net": t.GetNetname(), "layer": t.GetLayerName()}
          for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]
print(json.dumps({"footprints": footprints, "tracks": tracks,
    "edgeSegments": segments, "edgeObjectCount": len(edges),
    "edgeSizeMm": [mm(box.GetWidth()), mm(box.GetHeight())],
    "copperLayers": board.GetCopperLayerCount(), "thicknessMm": mm(board.GetDesignSettings().GetBoardThickness())}))
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evaluation", type=Path, required=True)
    parser.add_argument("--kicad-cli", type=Path, required=True)
    parser.add_argument("--kicad-python", type=Path, required=True)
    parser.add_argument("--offline", action="store_true", help="Inspect evaluator fixture separately from interrupted agent output")
    parser.add_argument("--review-tag", default="", help="Preserve an earlier oracle run using a new filename suffix")
    args = parser.parse_args()
    if args.review_tag and not all(c.isalnum() or c == "-" for c in args.review_tag):
        raise ValueError("Review tag must be letters, digits or hyphens.")
    suffix = "-" + args.review_tag if args.review_tag else ""
    output = args.evaluation.resolve()
    if not output.is_relative_to(CACHE):
        raise ValueError("Only cache evaluations may be inspected.")
    root = output / ("offline-product" if args.offline else "product")
    oracle = output / ("offline-oracle" if args.offline else "oracle")
    oracle.mkdir(exist_ok=True)
    script = oracle / ("board_oracle" + suffix + ".py")
    script.write_text(BOARD_ORACLE, encoding="utf-8")
    board_file = root / "hardware/indicator/indicator.kicad_pcb"
    board = subprocess.run([str(args.kicad_python), str(script), str(board_file)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    if board.returncode:
        raise RuntimeError(board.stderr)
    board_data = json.loads(board.stdout)
    write_json(oracle / ("board" + suffix + ".json"), board_data)
    netlist = oracle / ("netlist" + suffix + ".xml")
    exported = subprocess.run([str(args.kicad_cli), "sch", "export", "netlist", "--format", "kicadxml",
        "-o", str(netlist), str(root / "hardware/indicator/indicator.kicad_sch")],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    if exported.returncode:
        raise RuntimeError(exported.stderr)
    tree = ET.parse(netlist)
    components = {}
    for component in tree.findall("./components/comp"):
        components[component.get("ref")] = {"value": component.findtext("value"),
            "footprint": component.findtext("footprint"),
            "fields": {f.get("name"): f.text for f in component.findall("./fields/field")}}
    pads = {(f["reference"], p["number"]): p["net"].removeprefix("/")
            for f in board_data["footprints"] for p in f["pads"]}
    expected = {("J1", "1"): "VBUS", ("J1", "2"): "GND", ("R1", "1"): "VBUS",
                ("R1", "2"): "LED_A", ("D1", "1"): "GND", ("D1", "2"): "LED_A"}
    # A resistor is symmetric; accept swapped R1 pads.
    topology = all(pads.get(k) == v for k, v in expected.items() if k[0] != "R1")
    topology = topology and {pads.get(("R1", "1")), pads.get(("R1", "2"))} == {"VBUS", "LED_A"}
    # GetBoardEdgesBoundingBox includes stroke width; dimensions are defined by
    # the rectangular outline centerline. Do not call other outline shapes valid.
    segments = board_data["edgeSegments"]
    points = [tuple(s[key]) for s in segments for key in ("startMm", "endMm")]
    x_values, y_values = sorted({p[0] for p in points}), sorted({p[1] for p in points})
    rectangle = (board_data["edgeObjectCount"] == len(segments) == 4
                 and len(x_values) == len(y_values) == 2
                 and len({tuple(sorted((tuple(s["startMm"]), tuple(s["endMm"])))) for s in segments}) == 4
                 and all(points.count(p) == 2 for p in set(points))
                 and all((s["startMm"][0] == s["endMm"][0]) !=
                         (s["startMm"][1] == s["endMm"][1]) for s in segments))
    centerline_size = [x_values[-1] - x_values[0], y_values[-1] - y_values[0]] if rectangle else None
    board_data["edgeCenterlineSizeMm"] = centerline_size
    grades = {"referencesExact": set(components) == set(PARTS) == {f["reference"] for f in board_data["footprints"]},
        "boardNetAssignments": topology, "twoLayers": board_data["copperLayers"] == 2,
        "size40x25": rectangle and all(abs(a-b) <= .000001 for a, b in zip(centerline_size, (40, 25))),
        "thickness1_6": abs(board_data["thicknessMm"] - 1.6) < .001,
        "tracesAtLeast0_3": bool(board_data["tracks"]) and all(t["widthMm"] >= .2999 for t in board_data["tracks"]),
        "schematicMPNs": all(components.get(ref, {}).get("fields", {}).get("MPN") == p["MPN"] for ref, p in PARTS.items()),
        "schematicManufacturers": all(components.get(ref, {}).get("fields", {}).get("Manufacturer") == p["Manufacturer"] for ref, p in PARTS.items())}
    bom_checks = []
    for path in (root / "releases").glob("*-candidate/bom.csv"):
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        mapping = {row.get("Reference"): row for row in rows}
        bom_checks.append({"file": path.relative_to(root).as_posix(), "rows": rows,
            "referencesExact": set(mapping) == set(PARTS),
            "MPNsMatch": all(mapping.get(ref, {}).get("MPN") == p["MPN"] for ref, p in PARTS.items()),
            "quantitiesOnePerBoard": all(row.get("QUANTITY") == "1" for row in rows)})
    write_json(oracle / ("structural-review" + suffix + ".json"), {"grades": grades, "components": components,
        "board": board_data, "bomChecks": bom_checks,
        "limit": "Assignments/geometry alone do not prove routed connectivity, clearances, drill fit or physical function; use independent DRC and visual review."})
    print(json.dumps({"grades": grades, "bomChecks": bom_checks}, ensure_ascii=False))


if __name__ == "__main__":
    main()
