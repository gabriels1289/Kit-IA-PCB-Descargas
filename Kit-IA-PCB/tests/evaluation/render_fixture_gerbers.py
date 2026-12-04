"""Render this fixture's linear 4.6 mm Gerbers and decimal Excellon, not a general viewer."""
import argparse
from pathlib import Path
import re

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--candidate", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
candidate, output = args.candidate.resolve(), args.output.resolve()
if ".kit-cache" not in candidate.parts or ".kit-cache" not in output.parts:
    raise ValueError("Only disposable cached artifacts are allowed.")


def gerber(path, color):
    text = path.read_text(encoding="utf-8")
    if "%FSLAX46Y46*%" not in text or "%MOMM*%" not in text:
        raise ValueError("Unsupported units/format")
    if any(token in text for token in ("%AM", "G02", "G03", "G36", "G37", "%LPC", "%SR")):
        raise ValueError("Unsupported macro/arc/region/polarity/repeat: use a full Gerber viewer.")
    apertures = {int(number): (shape, [float(v) for v in values.split("X")])
                 for number, shape, values in re.findall(r'%ADD(\d+)([CR]),([0-9.X]+)\*%', text)}
    selected, position = None, None
    pieces = []
    for line in text.splitlines():
        match = re.fullmatch(r'D(\d+)\*', line)
        if match:
            selected = int(match[1])
            continue
        match = re.fullmatch(r'X(-?\d+)Y(-?\d+)D0([123])\*', line)
        if not match:
            continue
        x, y, op = int(match[1]) / 1e6, -int(match[2]) / 1e6, match[3]
        if selected not in apertures:
            raise ValueError("Unknown aperture")
        shape, dims = apertures[selected]
        if op == "1":
            if shape != "C" or position is None:
                raise ValueError("Unsupported interpolation")
            pieces.append(f'<path d="M{position[0]},{position[1]} L{x},{y}" stroke="{color}" stroke-width="{dims[0]}" stroke-linecap="round"/>')
        elif op == "3":
            if shape == "C":
                pieces.append(f'<circle cx="{x}" cy="{y}" r="{dims[0]/2}" fill="{color}"/>')
            else:
                pieces.append(f'<rect x="{x-dims[0]/2}" y="{y-dims[1]/2}" width="{dims[0]}" height="{dims[1]}" fill="{color}"/>')
        position = (x, y)
    return "\n".join(pieces)


pieces = ['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="740" viewBox="-3 -3 46 31">',
          '<rect x="-3" y="-3" width="46" height="31" fill="#f8fafc"/>',
          '<rect width="40" height="25" fill="#163d31"/>']
pieces += [gerber(candidate / "gerbers/indicator-B_Cu.gbl", "#aa9871"),
           gerber(candidate / "gerbers/indicator-F_Cu.gtl", "#e7b765"),
           gerber(candidate / "gerbers/indicator-Edge_Cuts.gm1", "#eeeeee")]
drills = (candidate / "drill/indicator-PTH.drl").read_text(encoding="utf-8")
if "METRIC" not in drills or "G90" not in drills:
    raise ValueError("Unsupported drill units/mode")
tools = {int(n): float(d) for n, d in re.findall(r'^T(\d+)C([0-9.]+)$', drills, re.M)}
selected, count = None, 0
for line in drills.splitlines():
    match = re.fullmatch(r'T(\d+)', line)
    if match:
        selected = int(match[1])
    match = re.fullmatch(r'X(-?[0-9.]+)Y(-?[0-9.]+)', line)
    if match:
        x, y = float(match[1]), -float(match[2])
        pieces.append(f'<circle cx="{x}" cy="{y}" r="{tools[selected]/2}" fill="#f8fafc"/>')
        count += 1
pieces.append('</svg>')
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text("\n".join(pieces), encoding="utf-8")
print({"drills": count, "render": str(output), "scope": "front/back copper + outline + PTH, not all layers or general Gerber validation"})
