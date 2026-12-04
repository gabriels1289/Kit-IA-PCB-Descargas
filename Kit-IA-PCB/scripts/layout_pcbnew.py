"""Run with KiCad's own Python: rotate footprints on a board file. Usage: layout_pcbnew.py BOARD '{"R1": 180}'.

pcbnew rotates pads and fields together and keeps pad numbers and nets, which is why orientation changes
go through it and not through text edits."""
import json
import sys

import pcbnew

board = pcbnew.LoadBoard(sys.argv[1])
targets = json.loads(sys.argv[2])
missing = []
for ref, angle in targets.items():
    fp = board.FindFootprintByReference(ref)
    if fp is None:
        missing.append(ref)
        continue
    fp.SetOrientationDegrees(float(angle))
if missing:
    sys.exit("Sin huella: " + ", ".join(missing))
pcbnew.SaveBoard(sys.argv[1], board)
