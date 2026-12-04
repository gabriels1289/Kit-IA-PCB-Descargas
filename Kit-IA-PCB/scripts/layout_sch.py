"""Schematic legibility: field boxes, collisions and deterministic field placement (no KiCad needed).

Text width comes from KiCad's own SVG export, where each text carries its rendered `textLength`:
over the 329 texts of a real sheet the width is about 1.0 x text size x characters (it is 2.1 for two
characters, 3.0 for three, 3.9 for four). The box uses 1.02 x size per character, so it errs wide.
Only fields move; wires, pins and symbols never change."""
from __future__ import annotations
import math

import sexp

CHAR_WIDTH = 1.02
MARGIN = 0.25
GAP = 0.7


def rect_overlap(a, b, margin=0.0):
    return not (a[2] + margin <= b[0] or b[2] + margin <= a[0] or a[3] + margin <= b[1] or b[3] + margin <= a[1])


def rect_segment(rect, p, q, margin=0.0):
    r = (rect[0] - margin, rect[1] - margin, rect[2] + margin, rect[3] + margin)
    if r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3] or r[0] <= q[0] <= r[2] and r[1] <= q[1] <= r[3]:
        return True
    corners = [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]
    for i in range(4):
        c, d = corners[i], corners[(i + 1) % 4]
        d1 = (d[0] - c[0]) * (p[1] - c[1]) - (d[1] - c[1]) * (p[0] - c[0])
        d2 = (d[0] - c[0]) * (q[1] - c[1]) - (d[1] - c[1]) * (q[0] - c[0])
        d3 = (q[0] - p[0]) * (c[1] - p[1]) - (q[1] - p[1]) * (c[0] - p[0])
        d4 = (q[0] - p[0]) * (d[1] - p[1]) - (q[1] - p[1]) * (d[0] - p[0])
        if d1 * d2 < 0 and d3 * d4 < 0:
            return True
    return False


def transform(point, at, rot, mirror):
    x, y = point[0], -point[1]
    if mirror == "x":
        y = -y
    elif mirror == "y":
        x = -x
    r = math.radians(rot)
    return (at[0] + x * math.cos(r) + y * math.sin(r), at[1] - x * math.sin(r) + y * math.cos(r))


def _points(node):
    pts = node.find("pts")
    return [(float(xy.atoms()[0]), float(xy.atoms()[1])) for xy in (pts.nodes("xy") if pts else [])]


def symbol_extent(lib_node, unit):
    """Bounding box of a library symbol (library coordinates, Y up): graphics and pin endpoints."""
    points = []
    for sub in lib_node.nodes("symbol"):
        name = sub.atoms()[0] if sub.atoms() else ""
        parts = name.rsplit("_", 2)
        if len(parts) == 3 and parts[1] not in ("0", str(unit)):
            continue
        for shape in sub.items:
            if not hasattr(shape, "head"):
                continue
            if shape.head == "rectangle":
                for key in ("start", "end"):
                    points.append(tuple(float(v) for v in shape.find(key).atoms()[:2]))
            elif shape.head in ("polyline", "bezier"):
                points += _points(shape)
            elif shape.head == "circle":
                c = shape.find("center").atoms()
                r = shape.number("radius", default=0) or float(shape.find("radius").atoms()[0])
                cx, cy = float(c[0]), float(c[1])
                points += [(cx - r, cy - r), (cx + r, cy + r)]
            elif shape.head == "arc":
                for key in ("start", "mid", "end"):
                    points.append(tuple(float(v) for v in shape.find(key).atoms()[:2]))
            elif shape.head == "pin":
                at = [float(v) for v in shape.find("at").atoms()]
                length = shape.number("length", default=0)
                a = math.radians(at[2] if len(at) > 2 else 0)
                points += [(at[0], at[1]), (at[0] + length * math.cos(a), at[1] + length * math.sin(a))]
    return points


class Field:
    def __init__(self, symbol, node, hidden_by_symbol=False):
        values = node.atoms()
        self.name, self.value = (values + ["", ""])[:2]
        self.node = node
        at = node.find("at")
        nums = [float(v) for v in at.atoms()] if at else [0, 0, 0]
        nums += [0] * (3 - len(nums))
        self.x, self.y, self.angle = nums[:3]
        effects = node.find("effects")
        font = effects.find("font") if effects else None
        size = font.find("size") if font else None
        self.size = float(size.atoms()[0]) if size else 1.27
        self.hidden = bool(effects and (effects.find("hide") is not None and effects.find("hide").atoms()[:1] != ["no"]
                                         or "hide" in effects.atoms()))
        justify = effects.find("justify") if effects else None
        self.justify = justify.atoms() if justify else []
        self.symbol = symbol

    def box(self, x=None, y=None, angle=None, justify=None):
        x = self.x if x is None else x
        y = self.y if y is None else y
        angle = self.angle if angle is None else angle
        justify = self.justify if justify is None else justify
        w = max(len(self.value), 1) * self.size * CHAR_WIDTH
        h = self.size
        if round(angle) % 180 == 90:
            w, h = h, w
        horizontal = (angle % 180) == 0
        left, right = ("left" in justify), ("right" in justify)
        top, bottom = ("top" in justify), ("bottom" in justify)
        if round(angle) % 180 == 90:
            left, right, top, bottom = bottom, top, left, right
        x0 = x if left else x - w if right else x - w / 2
        y0 = y if top else y - h if bottom else y - h / 2
        return (x0, y0, x0 + w, y0 + h)


class Symbol:
    def __init__(self, node, libs):
        self.node = node
        self.lib_id = node.text("lib_id", "")
        at = node.find("at")
        nums = [float(v) for v in at.atoms()] if at else [0, 0, 0]
        nums += [0] * (3 - len(nums))
        self.x, self.y, self.rot = nums[:3]
        mirror = node.find("mirror")
        self.mirror = mirror.atoms()[0] if mirror else None
        self.unit = int(node.number("unit", default=1))
        self.power = self.lib_id.startswith("power:")
        self.lib = libs.get(self.lib_id) or libs.get(node.text("lib_name", "")) or libs.get(self.lib_id.split(":", 1)[-1])
        points = symbol_extent(self.lib, self.unit) if self.lib is not None else []
        mapped = [transform(p, (self.x, self.y), self.rot, self.mirror) for p in points]
        self.body = (min(p[0] for p in mapped), min(p[1] for p in mapped), max(p[0] for p in mapped),
                     max(p[1] for p in mapped)) if mapped else (self.x, self.y, self.x, self.y)
        self.fields = [Field(self, n) for n in node.nodes("property")]
        self.ref = next((f.value for f in self.fields if f.name == "Reference"), "?")

    def visible(self):
        return [f for f in self.fields if not f.hidden and f.value and f.name in ("Reference", "Value")]


class Sheet:
    def __init__(self, text):
        self.text = text
        self.root = sexp.parse(text)
        lib = self.root.find("lib_symbols")
        self.libs = {n.atoms()[0]: n for n in (lib.nodes("symbol") if lib else [])}
        self.symbols = [Symbol(n, self.libs) for n in self.root.nodes("symbol")]
        self.wires = []
        for wire in self.root.nodes("wire"):
            pts = _points(wire)
            self.wires += [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
        self.labels = []
        for kind in ("label", "global_label", "hierarchical_label"):
            for node in self.root.nodes(kind):
                at = node.find("at")
                text = (node.atoms() or [""])[0]
                if at:
                    nums = [float(v) for v in at.atoms()] + [0.0]
                    x, y, rot = nums[0], nums[1], round(nums[2]) % 360 if len(nums) > 2 else 0
                    w = len(text) * 1.27 * CHAR_WIDTH + (1.5 if kind != "label" else 0.3)
                    box = {0: (x, y - 0.7, x + w, y + 0.7), 180: (x - w, y - 0.7, x, y + 0.7),
                           90: (x - 0.7, y - w, x + 0.7, y), 270: (x - 0.7, y, x + 0.7, y + w)}.get(rot)
                    self.labels.append((text, box or (x, y - 0.7, x + w, y + 0.7)))


def collisions(sheet, overrides=None):
    """List (kind, field, other) for every visible Reference/Value box that hits something it should not.
    `overrides` maps id(field) to a replacement box, used while trying candidate positions."""
    overrides = overrides or {}
    boxes = []
    for symbol in sheet.symbols:
        for field in symbol.visible():
            boxes.append((field, overrides.get(id(field)) or field.box()))
    found = []
    for i, (field, box) in enumerate(boxes):
        for other, obox in boxes[i + 1:]:
            if rect_overlap(box, obox, MARGIN / 2):
                found.append(("field-field", field, other.symbol.ref + "." + other.name))
        for symbol in sheet.symbols:
            if symbol.power and symbol is not field.symbol:
                pass
            if symbol is field.symbol:
                if rect_overlap(box, symbol.body, 0) and not symbol.power and _inside_ok(box, symbol) is False:
                    found.append(("field-body", field, symbol.ref))
            elif rect_overlap(box, symbol.body, 0):
                found.append(("field-body", field, symbol.ref))
        for p, q in sheet.wires:
            if rect_segment(box, p, q, 0.05):
                found.append(("field-wire", field, "wire"))
                break
        for text, lbox in sheet.labels:
            if rect_overlap(box, lbox, 0):
                found.append(("field-label", field, text))
    return found


def _inside_ok(box, symbol):
    """A field sitting wholly inside a large body (an IC's value) is a layout choice, not a collision."""
    w, h = symbol.body[2] - symbol.body[0], symbol.body[3] - symbol.body[1]
    inside = box[0] >= symbol.body[0] and box[1] >= symbol.body[1] and box[2] <= symbol.body[2] and box[3] <= symbol.body[3]
    return inside and w >= 8 and h >= 8


def metrics(sheet):
    found = collisions(sheet)
    kinds = {}
    for kind, _, _ in found:
        kinds[kind] = kinds.get(kind, 0) + 1
    refs = sorted({f.symbol.ref for _, f, _ in found})
    count = lambda kind: len(sheet.root.nodes(kind))
    wires, labels = len(sheet.wires), count("label") + count("global_label") + count("hierarchical_label")
    return {"symbols": len(sheet.symbols), "connections": {
                "wires": wires, "localLabels": count("label"), "globalLabels": count("global_label"),
                "hierarchicalLabels": count("hierarchical_label"), "subsheets": count("sheet"),
                "labelsPerWire": round(count("label") / wires, 2) if wires else None},
            "visibleFields": sum(len(s.visible()) for s in sheet.symbols),
            "collisions": {"total": len(found), **kinds}, "symbolsWithCollisions": refs}


def candidates(symbol, field):
    """Candidate (x, y, justify) slots around a symbol body, nearest-to-convention first."""
    x0, y0, x1, y1 = symbol.body
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    h = field.size
    is_ref = field.name == "Reference"
    right = (x1 + GAP, cy - (h * 0.7 if is_ref else -h * 0.7), ["left"])
    left = (x0 - GAP, cy - (h * 0.7 if is_ref else -h * 0.7), ["right"])
    above = (cx, y0 - GAP - (0 if is_ref else 0) - (h * 1.2 if not is_ref else 0), ["bottom"] if is_ref else ["bottom"])
    below = (cx, y1 + GAP + (0 if not is_ref else h * 1.2), ["top"])
    order = [right, left, above, below] if (y1 - y0) >= (x1 - x0) else [above, below, right, left]
    return order


def place_fields(sheet):
    """Move only colliding Reference/Value fields to the first collision-free slot. Returns (edits, moved)."""
    edits, moved = [], []
    overrides = {}
    initial = collisions(sheet)
    bad = {id(f) for _, f, _ in initial}
    for symbol in sheet.symbols:
        if symbol.power:
            continue
        for field in symbol.visible():
            if id(field) not in bad:
                continue
            best = None
            for rank, (x, y, justify) in enumerate(candidates(symbol, field)):
                box = field.box(x, y, 0, justify)
                trial = dict(overrides)
                trial[id(field)] = box
                mine = [c for c in collisions(sheet, trial) if c[1] is field or c[2].startswith(symbol.ref + ".")]
                score = len(mine) * 1000 + rank
                if best is None or score < best[0]:
                    best = (score, x, y, justify, box, len(mine))
                if not mine:
                    break
            if best is None or best[5] >= len([1 for k, f, _ in initial if f is field]):
                continue
            _, x, y, justify, box, _ = best
            overrides[id(field)] = box
            edits += _field_edits(sheet.text, field, x, y, justify)
            moved.append({"ref": symbol.ref, "field": field.name, "from": [round(field.x, 2), round(field.y, 2)],
                          "to": [round(x, 2), round(y, 2)]})
    return edits, moved


def _field_edits(text, field, x, y, justify):
    node = field.node
    at = node.find("at")
    edits = [(at.start, at.end, f"(at {x:.2f} {y:.2f} 0)")]
    effects = node.find("effects")
    new = "(justify " + " ".join(justify) + ")" if justify else ""
    old = effects.find("justify") if effects else None
    if old:
        edits.append((old.start, old.end, new))
    elif effects and new:
        edits.append((effects.end - 1, effects.end - 1, "\t" + new + "\n\t\t\t"))
    return edits
