"""Evaluator-built PCB fixture. Run with KiCad's Python, never label as agent completion."""
import json
from pathlib import Path
import re
import sys

import pcbnew

root = Path(sys.argv[1]).resolve()
if ".kit-cache" not in root.parts or root.name != "offline-product":
    raise ValueError("Only the named disposable offline fixture is allowed.")
hardware = root / "hardware/indicator"
sch = (hardware / "indicator.kicad_sch").read_text(encoding="utf-8")
root_uuid = re.search(r'\(uuid "([^"]+)"\)', sch).group(1)
symbol_ids = {ref: uid for uid, ref in re.findall(
    r'\(symbol\s+\(lib_id.*?\(uuid "([^"]+)"\).*?\(property "Reference" "([^"]+)"', sch, re.S)}
parts = json.loads((root / "parts-reference.json").read_text(encoding="utf-8"))
board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
settings = board.GetDesignSettings()
settings.SetBoardThickness(pcbnew.FromMM(1.6))
settings.SetAuxOrigin(pcbnew.VECTOR2I(pcbnew.FromMM(50), pcbnew.FromMM(50)))
nets = {}
for name in ("/VBUS", "/LED_A", "/GND"):
    net = pcbnew.NETINFO_ITEM(board, name)
    board.Add(net)
    nets[name] = net
positions = {"J1": (55, 58), "R1": (65, 58), "D1": (80, 60)}
pin_nets = {"J1": {"1": "/VBUS", "2": "/GND"}, "R1": {"1": "/VBUS", "2": "/LED_A"},
            "D1": {"1": "/GND", "2": "/LED_A"}}
for ref, part in parts.items():
    lib, name = part["footprint"].split(":")
    fp = pcbnew.FootprintLoad(str(root / "libraries" / (lib + ".pretty")), name)
    if fp is None:
        raise ValueError("Missing footprint " + part["footprint"])
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue({"J1": "Conn_01x02", "R1": "330", "D1": "Red"}[ref])
    fp.SetPath(pcbnew.KIID_PATH("/" + root_uuid + "/" + symbol_ids[ref]))
    x, y = positions[ref]
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    board.Add(fp)
    symbol_block = next(block for block in re.split(r'(?=\n\t\(symbol \(lib_id)', sch)
                        if re.search(r'\(property "Reference" "' + ref + '"', block))
    for key, value in re.findall(r'\(property "([^"]+)" "([^"]*)"', symbol_block):
        if key not in ("Reference", "Value", "Footprint"):
            fp.SetField(key, value)
            fp.GetField(key).SetVisible(False)
    for pad in fp.Pads():
        pad.SetNet(nets[pin_nets[ref][pad.GetNumber()]])
    fp.Reference().SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x + (1.27 if ref == "D1" else 0)), pcbnew.FromMM(54.5)))
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(1), pcbnew.FromMM(1)))
    fp.Reference().SetTextThickness(pcbnew.FromMM(.15))
    fp.Reference().SetVisible(True)
points = [(50, 50), (90, 50), (90, 75), (50, 75)]
for a, b in zip(points, points[1:] + points[:1]):
    line = pcbnew.PCB_SHAPE()
    line.SetShape(pcbnew.SHAPE_T_SEGMENT)
    line.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
    line.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(b[0]), pcbnew.FromMM(b[1])))
    line.SetLayer(pcbnew.Edge_Cuts)
    line.SetWidth(pcbnew.FromMM(.05))
    board.Add(line)
routes = {"/VBUS": [(55, 58), (65, 58)],
          "/LED_A": [(75.16, 58), (82.54, 58), (82.54, 60)],
          "/GND": [(55, 60.54), (55, 68), (80, 68), (80, 60)]}
for name, route in routes.items():
    for a, b in zip(route, route[1:]):
        track = pcbnew.PCB_TRACK(board)
        track.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
        track.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(b[0]), pcbnew.FromMM(b[1])))
        track.SetWidth(pcbnew.FromMM(.3))
        track.SetLayer(pcbnew.F_Cu)
        track.SetNet(nets[name])
        board.Add(track)
for text, x, y in (("5V +", 55, 56), ("GND", 55, 63), ("K", 78, 62), ("LED TEST A", 70, 72)):
    item = pcbnew.PCB_TEXT(board)
    item.SetText(text)
    item.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    item.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(.9), pcbnew.FromMM(.9)))
    item.SetTextThickness(pcbnew.FromMM(.15))
    item.SetLayer(pcbnew.F_SilkS)
    board.Add(item)
pcbnew.SaveBoard(str(hardware / "indicator.kicad_pcb"), board)
pro = json.loads((hardware / "indicator.kicad_pro").read_text(encoding="utf-8"))
pro["board"] = {"design_settings": {"rules": {"min_clearance": .3, "min_track_width": .3,
                                              "min_copper_edge_clearance": .5}}}
pro["net_settings"] = {"classes": [{"name": "Default", "clearance": .3, "track_width": .3,
                                   "via_diameter": .6, "via_drill": .3}]}
(hardware / "indicator.kicad_pro").write_text(json.dumps(pro, indent=2), encoding="utf-8")
table = '(fp_lib_table\n(version 7)\n' + ''.join(
    f'(lib (name "{name}")(type "KiCad")(uri "${{KIPRJMOD}}/../../libraries/{name}.pretty")(options "")(descr "Evaluation local source"))\n'
    for name in sorted({p["footprint"].split(":")[0] for p in parts.values()})) + ')\n'
(hardware / "fp-lib-table").write_text(table, encoding="utf-8")
print("Evaluator fixture created; not an agent-completed task or a manufacturing approval.")
