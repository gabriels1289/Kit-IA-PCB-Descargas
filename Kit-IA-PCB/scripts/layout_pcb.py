"""Board geometry, quality metrics, route simplification and orientation evaluation (no KiCad needed).

Everything here reads `.kicad_pcb` text. Changes are returned as text splices; kicad-cli (DRC, netlist
parity) and the pcb_edit gate stay the acceptance oracle. Units are millimetres, KiCad's Y axis points down."""
from __future__ import annotations
import math
import re

import sexp

DEFAULT_PROFILE = {
    "weights": {"length": 1.0, "via": 5.0, "bend": 0.3, "segment": 0.1},
    "clearanceMargin": 0.01,
    "minGainMm": 0.05,
    "maxLengthIncreaseMm": 0.0,
    "detourRatio": 1.25,
    "rotationGainMm": 1.0,
    "rotationGainTwoPadMm": 1.5,
    "rotationGainMultiPadMm": 4.0,
    "fixedPatterns": ["^Connector", "MountingHole", "Fiducial", "^RF_", "Antenna", "^Button_Switch", "^Switch", "SW_", "TestPoint",
                      "Jumper", "Receptacle", "USB_", "Header", "Terminal", "Jack", "Socket", "JST", "Barrel", "ESP32", "WROOM",
                      "WROVER", "Module", "Display", "Battery", "Speaker", "Buzzer"],
    "fixedRefs": [],
    "uniformPenaltyMm": 2.5,
    "protectedNets": [],
    "protectedNetPatterns": [r"(^|[/_.\-])(D[PM]|USB_?D[PM]?|D[+-]|[A-Z0-9]*_[PN])$", r"(?i)clk|clock|rf|ant"],
    "planeNets": ["GND", "/GND"],
}
EPS = 1e-6


def merged(profile):
    result = {**DEFAULT_PROFILE, **(profile or {})}
    for key in ("weights",):
        result[key] = {**DEFAULT_PROFILE[key], **(profile or {}).get(key, {})}
    return result


# ------------------------------------------------------------------ geometry
def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def point_segment(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length2 = dx * dx + dy * dy
    t = 0 if length2 < EPS else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length2))
    return dist(p, (a[0] + t * dx, a[1] + t * dy))


def _ccw(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def segments_cross(a, b, c, d):
    d1, d2, d3, d4 = _ccw(c, d, a), _ccw(c, d, b), _ccw(a, b, c), _ccw(a, b, d)
    return ((d1 > EPS and d2 < -EPS) or (d1 < -EPS and d2 > EPS)) and \
           ((d3 > EPS and d4 < -EPS) or (d3 < -EPS and d4 > EPS))


def segment_segment(a, b, c, d):
    if segments_cross(a, b, c, d):
        return 0.0
    return min(point_segment(a, c, d), point_segment(b, c, d), point_segment(c, a, b), point_segment(d, a, b))


def segment_rect(a, b, center, half, angle):
    """Distance from a segment to a rectangle of half sizes `half` rotated by `angle` degrees (KiCad convention)."""
    r = math.radians(angle)
    cos, sin = math.cos(r), math.sin(r)

    def local(p):
        x, y = p[0] - center[0], p[1] - center[1]
        return (x * cos - y * sin, x * sin + y * cos)

    la, lb = local(a), local(b)
    corners = [(-half[0], -half[1]), (half[0], -half[1]), (half[0], half[1]), (-half[0], half[1])]
    if all(abs(p[0]) <= half[0] and abs(p[1]) <= half[1] for p in (la, lb)):
        return 0.0
    edges = [(corners[i], corners[(i + 1) % 4]) for i in range(4)]
    return min(segment_segment(la, lb, e0, e1) for e0, e1 in edges)


def point_in_polygon(p, polygon):
    inside, n = False, len(polygon)
    for i in range(n):
        a, b = polygon[i], polygon[(i + 1) % n]
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]:
            inside = not inside
    return inside


def segment_polygon(a, b, polygon, margin=0.0):
    """Distance-like test: 0 when the segment touches the polygon, else the minimum edge distance."""
    if point_in_polygon(a, polygon) or point_in_polygon(b, polygon):
        return 0.0
    n = len(polygon)
    return min(segment_segment(a, b, polygon[i], polygon[(i + 1) % n]) for i in range(n))


def arc_length(start, mid, end):
    ax, ay = start
    bx, by = mid
    cx, cy = end
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < EPS:
        return dist(start, end)
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    radius = math.hypot(ax - ux, ay - uy)
    angles = [math.atan2(p[1] - uy, p[0] - ux) for p in (start, mid, end)]
    total = (angles[2] - angles[0]) % (2 * math.pi)
    between = (angles[1] - angles[0]) % (2 * math.pi)
    if between > total:
        total = 2 * math.pi - total
    return radius * total


def mst(points):
    """Prim's minimum spanning tree edges over points (indices)."""
    if len(points) < 2:
        return []
    done, edges = {0}, []
    best = {i: (dist(points[0], points[i]), 0) for i in range(1, len(points))}
    while best:
        i = min(best, key=lambda k: best[k][0])
        edges.append((best[i][1], i))
        done.add(i)
        del best[i]
        for j in best:
            d = dist(points[i], points[j])
            if d < best[j][0]:
                best[j] = (d, i)
    return edges


# --------------------------------------------------------------------- model
def net_name(node, nets=None):
    """Net of a pad, track, via or zone as a name.

    Newer boards write `(net "GND")`. Older ones (KiCad 7-9 files not converted by a newer KiCad) write
    `(net 3)` on tracks, vias and zones, `(net 3 "GND")` on pads, and keep the id -> name table in the
    header. Net 0 is "no net" and returns None."""
    net = node.find("net")
    values = net.atoms() if net else []
    if not values:
        return None
    if len(values) >= 2 and values[0].isdigit():
        return values[1] or None
    name = values[0]
    if nets and name.isdigit() and name in nets:
        name = nets[name]
    return name or None


class Pad:
    def __init__(self, fp, node, nets=None):
        values = node.atoms()
        self.number, self.kind, self.shape = (values + ["", "", ""])[:3]
        at = node.find("at")
        local = [float(v) for v in at.atoms()] if at else [0, 0]
        local += [0] * (3 - len(local))
        rot = math.radians(fp.rot)
        self.x = fp.x + local[0] * math.cos(rot) + local[1] * math.sin(rot)
        self.y = fp.y - local[0] * math.sin(rot) + local[1] * math.cos(rot)
        self.local = (local[0], local[1])
        self.angle = local[2] if len(local) > 2 else fp.rot
        size = node.find("size")
        self.w, self.h = (float(size.atoms()[0]), float(size.atoms()[1])) if size else (0.0, 0.0)
        layers = node.find("layers")
        self.layers = layers.atoms() if layers else []
        self.net = net_name(node, nets)
        self.fp = fp
        self.node = node

    def on_layer(self, layer):
        return any(x == layer or x == "*.Cu" or (x.endswith(".Cu") and "*" in x) for x in self.layers)

    @property
    def pos(self):
        return (self.x, self.y)


class Footprint:
    def __init__(self, node, nets=None):
        self.node = node
        self.lib = (node.atoms() or [""])[0]
        at = node.find("at")
        values = [float(v) for v in at.atoms()] if at else [0, 0, 0]
        values += [0] * (3 - len(values))
        self.x, self.y, self.rot = values[:3]
        self.layer = node.text("layer", "F.Cu")
        self.locked = node.find("locked") is not None or (node.text("locked") == "yes")
        self.ref = ""
        for prop in node.nodes("property"):
            if prop.atoms()[:1] == ["Reference"]:
                self.ref = prop.atoms()[1]
        if not self.ref:  # KiCad 6 and older keep the reference in fp_text
            for text in node.nodes("fp_text"):
                if text.atoms()[:1] == ["reference"] and len(text.atoms()) > 1:
                    self.ref = text.atoms()[1]
        self.pads = [Pad(self, n, nets) for n in node.nodes("pad")]


class Track:
    def __init__(self, node, kind, nets=None):
        self.node, self.kind = node, kind
        point = lambda name: tuple(float(v) for v in node.find(name).atoms()[:2]) if node.find(name) else None
        self.a, self.b = point("start"), point("end")
        self.mid = point("mid")
        self.at = point("at")
        self.width = node.number("width", default=node.number("size", default=0.0))
        self.layer = node.text("layer")
        layers = node.find("layers")
        self.layers = layers.atoms() if layers else [self.layer]
        self.net = net_name(node, nets)
        self.locked = node.text("locked") == "yes" or node.find("locked") is not None

    def length(self):
        if self.kind == "segment":
            return dist(self.a, self.b)
        if self.kind == "arc":
            return arc_length(self.a, self.mid, self.b)
        return 0.0


class Board:
    def __init__(self, text):
        self.text = text
        self.root = sexp.parse(text)
        self.format_version = int(self.root.text("version") or 0)
        self.generator_version = self.root.text("generator_version")
        # Header table of older boards: (net 3 "GND"). Absent in files written by newer KiCad.
        self.net_table = {a[0]: a[1] for a in (n.atoms() for n in self.root.nodes("net"))
                          if len(a) >= 2 and a[0].isdigit()}
        nets = self.net_table
        self.footprints = [Footprint(n, nets) for n in self.root.nodes("footprint")]
        self.segments = [Track(n, "segment", nets) for n in self.root.nodes("segment")]
        self.arcs = [Track(n, "arc", nets) for n in self.root.nodes("arc")]
        self.vias = [Track(n, "via", nets) for n in self.root.nodes("via")]
        self.pads = [p for fp in self.footprints for p in fp.pads]
        self.zones = self.root.nodes("zone")
        self.outline = self._outline()

    def _outline(self):
        xs, ys = [], []
        for kind in ("gr_line", "gr_rect", "gr_arc", "gr_circle", "gr_poly"):
            for node in self.root.nodes(kind):
                if node.text("layer") != "Edge.Cuts":
                    continue
                for name in ("start", "end", "mid", "center"):
                    sub = node.find(name)
                    if sub:
                        xs.append(float(sub.atoms()[0]))
                        ys.append(float(sub.atoms()[1]))
                pts = node.find("pts")
                for xy in (pts.nodes("xy") if pts else []):
                    xs.append(float(xy.atoms()[0]))
                    ys.append(float(xy.atoms()[1]))
        return (min(xs), min(ys), max(xs), max(ys)) if xs else None

    def keepouts(self, layer):
        """Polygons where tracks are not allowed on `layer`."""
        result = []
        for zone in self.zones:
            keep = zone.find("keepout")
            if not keep:
                continue
            tracks = keep.find("tracks")
            if not tracks or tracks.atoms()[:1] != ["not_allowed"]:
                continue
            layers = (zone.find("layers") or zone.find("layer"))
            names = layers.atoms() if layers else []
            if layer not in names and "*.Cu" not in names and not any(n.endswith(".Cu") and "*" in n for n in names):
                continue
            poly = zone.find("polygon")
            pts = poly.find("pts") if poly else None
            if pts:
                result.append([(float(xy.atoms()[0]), float(xy.atoms()[1])) for xy in pts.nodes("xy")])
        return result

    def plane_nets(self):
        nets = set()
        for zone in self.zones:
            name = zone.text("net_name") or net_name(zone, self.net_table)
            if zone.find("keepout") is None and name:
                nets.add(name)
        return nets


# ------------------------------------------------------------------- metrics
def net_terminals(board, net):
    return [p.pos for p in board.pads if p.net == net] + [v.at for v in board.vias if v.net == net]


def _bends(tracks, terminals):
    """Direction changes at nodes where exactly two segments meet and nothing else attaches."""
    key = lambda p: (round(p[0], 3), round(p[1], 3))
    ends, fixed = {}, {key(p) for p in terminals}
    for t in tracks:
        for p in (t.a, t.b):
            ends.setdefault(key(p), []).append(t)
    count = 0
    for node, attached in ends.items():
        if len(attached) != 2 or node in fixed:
            continue
        vectors = []
        for t in attached:
            other = t.b if key(t.a) == node else t.a
            origin = t.a if key(t.a) == node else t.b
            vectors.append((other[0] - origin[0], other[1] - origin[1]))
        (ux, uy), (vx, vy) = vectors
        if math.hypot(ux, uy) < EPS or math.hypot(vx, vy) < EPS:
            continue
        cross = ux * vy - uy * vx
        dot = ux * vx + uy * vy
        if abs(math.atan2(cross, dot)) < math.radians(179.9):
            count += 1
    return count


def metrics(board, profile=None):
    profile = merged(profile)
    per_net, nets = {}, sorted({t.net for t in board.segments + board.arcs + board.vias if t.net})
    for net in nets:
        tracks = [t for t in board.segments + board.arcs if t.net == net]
        terminals = net_terminals(board, net)
        copper = sum(t.length() for t in tracks)
        tree = sum(dist(terminals[i], terminals[j]) for i, j in mst(terminals))
        per_net[net] = {"copperMm": round(copper, 4), "segments": len(tracks),
                        "vias": sum(1 for v in board.vias if v.net == net),
                        "bends": _bends([t for t in tracks if t.kind == "segment"], terminals),
                        "terminals": len(terminals), "minTreeMm": round(tree, 4),
                        "detour": round(copper / tree, 3) if tree > EPS else None}
    two_pin = [n for n, m in per_net.items() if m["terminals"] == 2 and m["detour"]]
    avoidable = [n for n in two_pin if per_net[n]["detour"] > profile["detourRatio"]
                 and per_net[n]["copperMm"] - per_net[n]["minTreeMm"] > 0.5]
    weights = profile["weights"]
    totals = {"copperMm": round(sum(m["copperMm"] for m in per_net.values()), 3),
              "segments": sum(m["segments"] for m in per_net.values()),
              "vias": sum(m["vias"] for m in per_net.values()),
              "bends": sum(m["bends"] for m in per_net.values()),
              "nets": len(per_net), "avoidableDetours": sorted(avoidable)}
    totals["cost"] = round(weights["length"] * totals["copperMm"] + weights["via"] * totals["vias"]
                           + weights["bend"] * totals["bends"] + weights["segment"] * totals["segments"], 3)
    return {"totals": totals, "nets": per_net}


# ---------------------------------------------------------------- simplifier
def protected(net, board, profile):
    if net in profile["protectedNets"]:
        return "protegida por configuración"
    for pattern in profile["protectedNetPatterns"]:
        if re.search(pattern, net.rsplit("/", 1)[-1]):
            return f"red sensible por nombre ({pattern})"
    if net in board.plane_nets() or net in profile["planeNets"]:
        return "red de plano"
    return None


def clearance_rule(project_text):
    """Largest clearance the project asks for (default rules and net classes), 0.2 mm when unknown."""
    values = [float(x) for x in re.findall(r'"(?:min_clearance|clearance)"\s*:\s*([0-9.]+)', project_text or "")]
    return max(values) if values else 0.2


def min_track_width(project_text):
    found = re.findall(r'"min_track_width"\s*:\s*([0-9.]+)', project_text or "")
    return float(found[0]) if found else 0.0


def _check_segment(board, net, layer, a, b, width, rule, margin, ignore=()):
    """Return a reason string when the proposed segment violates clearance, else None."""
    gap = rule + margin
    if board.outline:
        x0, y0, x1, y1 = board.outline
        for p in (a, b):
            if not (x0 + gap + width / 2 <= p[0] <= x1 - gap - width / 2 and y0 + gap + width / 2 <= p[1] <= y1 - gap - width / 2):
                return "sale del contorno de la placa"
    for poly in board.keepouts(layer):
        if segment_polygon(a, b, poly) <= width / 2:
            return "cruza una zona prohibida"
    for pad in board.pads:
        if pad.net == net or not pad.on_layer(layer):
            continue
        d = segment_rect(a, b, pad.pos, (pad.w / 2, pad.h / 2), pad.angle)
        if d < gap + width / 2:
            return f"separación con el pad {pad.fp.ref}.{pad.number}"
    for t in board.segments + board.arcs:
        if t.net == net or t.layer != layer or t in ignore:
            continue
        if t.kind == "arc":
            continue
        if segment_segment(a, b, t.a, t.b) < gap + width / 2 + t.width / 2:
            return f"separación con una pista de {t.net}"
    for v in board.vias:
        if v.net == net:
            continue
        if point_segment(v.at, a, b) < gap + width / 2 + v.width / 2:
            return f"separación con una vía de {v.net}"
    return None


def _chains(board, net, layer, width):
    """Maximal paths of same-width segments joined at nodes where nothing else attaches."""
    key = lambda p: (round(p[0], 3), round(p[1], 3))
    segs = [t for t in board.segments if t.net == net and t.layer == layer and abs(t.width - width) < 1e-6]
    attached = {}
    for t in board.segments + board.arcs:
        if t.net == net:
            for p in (t.a, t.b):
                attached.setdefault(key(p), []).append(t)
    fixed = {key(p.pos) for p in board.pads if p.net == net} | {key(v.at) for v in board.vias if v.net == net}
    for node, items in attached.items():
        if any(t.layer != layer for t in items):
            fixed.add(node)
    seen, chains = set(), []
    for start in segs:
        if id(start) in seen:
            continue
        chain, queue = [start], [start]
        seen.add(id(start))
        while queue:
            t = queue.pop()
            for p in (t.a, t.b):
                node = key(p)
                if node in fixed or len(attached.get(node, [])) != 2:
                    continue
                for other in attached[node]:
                    if other is not t and id(other) not in seen and other in segs:
                        seen.add(id(other))
                        chain.append(other)
                        queue.append(other)
        chains.append(chain)
    return chains, attached, fixed


def _order(chain):
    """Order a chain's segments end to end; returns the list of points or None when it is not a simple path."""
    key = lambda p: (round(p[0], 3), round(p[1], 3))
    degree = {}
    for t in chain:
        for p in (t.a, t.b):
            degree[key(p)] = degree.get(key(p), 0) + 1
    ends = [k for k, d in degree.items() if d == 1]
    if len(ends) != 2 or any(d > 2 for d in degree.values()):
        return None
    points = {key(p): p for t in chain for p in (t.a, t.b)}
    adjacency = {}
    for t in chain:
        adjacency.setdefault(key(t.a), []).append(key(t.b))
        adjacency.setdefault(key(t.b), []).append(key(t.a))
    path, previous, current = [ends[0]], None, ends[0]
    while True:
        nxt = [n for n in adjacency[current] if n != previous]
        if not nxt:
            break
        previous, current = current, nxt[0]
        path.append(current)
    return [points[k] for k in path] if len(path) == len(chain) + 1 else None


def _candidates(a, b):
    """Straight, then simple 45-degree/orthogonal two-segment alternatives, shortest first."""
    out = [[a, b]]
    dx, dy = b[0] - a[0], b[1] - a[1]
    if abs(dx) > EPS and abs(dy) > EPS:
        for first in ("h", "v"):
            m = (b[0], a[1]) if first == "h" else (a[0], b[1])
            out.append([a, m, b])
        step = min(abs(dx), abs(dy))
        sx, sy = math.copysign(1, dx), math.copysign(1, dy)
        d = (a[0] + sx * step, a[1] + sy * step)
        if dist(d, b) > EPS:
            out.append([a, d, b])
        d2 = (b[0] - sx * step, b[1] - sy * step)
        if dist(d2, a) > EPS:
            out.append([a, d2, b])
    return out


def _path_length(points):
    return sum(dist(points[i], points[i + 1]) for i in range(len(points) - 1))


def _segment_text(template, a, b):
    """Rewrite a segment node's text with new endpoints, keeping its width, layer, net and uuid style."""
    return re.sub(r"\(start [^)]*\)", f"(start {a[0]:.4f} {a[1]:.4f})",
                  re.sub(r"\(end [^)]*\)", f"(end {b[0]:.4f} {b[1]:.4f})", template, count=1), count=1)


def simplify(board, profile=None, project_text=""):
    """Propose edits that shorten or merge routed chains. Returns (edits, report).

    Collinear merges keep the geometry exactly. A shortcut is accepted only when every candidate segment
    clears pads, other nets, vias, keepouts and the outline by the project clearance, and when the cost
    drops by more than `minGainMm`. Nets that are protected (pairs, clocks, RF, planes) are never touched."""
    profile = merged(profile)
    rule = clearance_rule(project_text)
    narrowest = min_track_width(project_text)
    weights = profile["weights"]
    edits, report = [], {"changed": [], "kept": []}
    used = set()
    nets = sorted({t.net for t in board.segments if t.net})
    for net in nets:
        reason = protected(net, board, profile)
        if reason:
            report["kept"].append({"net": net, "reason": reason})
            continue
        layers = sorted({(t.layer, t.width) for t in board.segments if t.net == net})
        for layer, width in layers:
            if width < narrowest - 1e-9:
                report["kept"].append({"net": net, "layer": layer, "reason":
                                       f"pistas de {width} mm bajo el mínimo del proyecto ({narrowest} mm); corrígelas primero"})
                continue
            chains, _, _ = _chains(board, net, layer, width)
            for chain in chains:
                if any(t.locked for t in chain) or any(id(t) in used for t in chain):
                    continue
                path = _order(chain)
                if not path or len(chain) < 1:
                    continue
                current = _path_length(path)
                cost_now = weights["length"] * current + weights["segment"] * len(chain) \
                    + weights["bend"] * max(0, len(chain) - 1)
                best = None
                for candidate in _candidates(path[0], path[-1]):
                    segs = len(candidate) - 1
                    cost = weights["length"] * _path_length(candidate) + weights["segment"] * segs \
                        + weights["bend"] * max(0, segs - 1)
                    if _path_length(candidate) > current + profile["maxLengthIncreaseMm"] + EPS:
                        continue
                    if cost_now - cost <= profile["minGainMm"] * weights["length"]:
                        continue
                    if best and cost >= best[0]:
                        continue
                    ok = all(_check_segment(board, net, layer, candidate[i], candidate[i + 1], width, rule,
                                            profile["clearanceMargin"], ignore=chain) is None
                             for i in range(segs))
                    if ok:
                        best = (cost, candidate)
                if not best:
                    if len(chain) > 1:
                        report["kept"].append({"net": net, "layer": layer, "reason": "sin alternativa válida más barata",
                                               "segments": len(chain)})
                    continue
                cost, candidate = best
                template = board.text[chain[0].node.start:chain[0].node.end]
                for t in chain:
                    used.add(id(t))
                first = min(chain, key=lambda t: t.node.start)
                for t in chain:
                    if t is first:
                        new = "\n\t".join(_segment_text(template, candidate[i], candidate[i + 1])
                                          if i == 0 else _fresh(template, candidate[i], candidate[i + 1])
                                          for i in range(len(candidate) - 1))
                        edits.append((t.node.start, t.node.end, new))
                    else:
                        edits.append((t.node.start, t.node.end, ""))
                report["changed"].append({"net": net, "layer": layer, "from": {"segments": len(chain), "mm": round(current, 4)},
                                          "to": {"segments": len(candidate) - 1, "mm": round(_path_length(candidate), 4)}})
    return edits, report


def _fresh(template, a, b):
    import uuid
    text = _segment_text(template, a, b)
    return re.sub(r'\(uuid "[^"]*"\)', f'(uuid "{uuid.uuid4()}")', text, count=1)


def apply_edits(board, edits):
    return sexp.splice(board.text, edits)


# --------------------------------------------------------------- orientation
# A rigid rotation keeps every pad's number and net (a diode's cathode stays its cathode), so the type of part
# does not decide whether it may turn. Mechanical and functional facts do: connectors face outward at the
# edge, an antenna module keeps its keepout, switches are operated from one side, locked parts are the user's.
# Those are `fixedPatterns` (library/footprint names) and the courtyard, outline and keepout checks below.
def fp_class(fp):
    count = len(fp.pads)
    if count <= 1:
        return "single"
    if count == 2:
        passive = re.search(r"(?i)^(Resistor|Capacitor|Inductor|Fuse|Ferrite)", fp.lib) and \
            not re.search(r"(?i)polar|elec|tant", fp.lib)
        return "passive" if passive else "twoPad"
    return "multiPad"


def fixed_reason(fp, profile):
    if fp.locked:
        return "bloqueada por la persona"
    for pattern in profile["fixedPatterns"]:
        if re.search(pattern, fp.lib):
            return f"orientación mecánica o funcional obligatoria ({pattern})"
    if fp.ref in profile.get("fixedRefs", []):
        return "fijada por configuración"
    return None


def eligible(fp, profile):
    return fixed_reason(fp, profile) is None and len(fp.pads) >= 2


def gain_threshold(fp, profile):
    return {"passive": profile["rotationGainMm"], "twoPad": profile["rotationGainTwoPadMm"],
            "multiPad": profile["rotationGainMultiPadMm"]}.get(fp_class(fp), profile["rotationGainMultiPadMm"])


def ratsnest(board, exclude_nets=()):
    """Minimum-tree airwires between pads of each net as (net, pad_a, pad_b)."""
    nets = {}
    for pad in board.pads:
        if pad.net and pad.net not in exclude_nets:
            nets.setdefault(pad.net, []).append(pad)
    lines = []
    for net, pads in nets.items():
        for i, j in mst([p.pos for p in pads]):
            lines.append((net, pads[i], pads[j]))
    return lines


def _pads_at(fp, rot):
    """Absolute position of each pad (keyed by index) if `fp` were rotated to `rot` degrees."""
    r = math.radians(rot)
    return {i: (fp.x + pad.local[0] * math.cos(r) + pad.local[1] * math.sin(r),
                fp.y - pad.local[0] * math.sin(r) + pad.local[1] * math.cos(r))
            for i, pad in enumerate(fp.pads)}


def _courtyard(fp, rot):
    """Axis-aligned courtyard of `fp` rotated to `rot`: from F/B.CrtYd drawings, else the pads plus 0.25 mm."""
    points = getattr(fp, "_crt", None)
    if points is None:
        points = []
        for kind in ("fp_rect", "fp_line", "fp_poly", "fp_circle"):
            for node in fp.node.nodes(kind):
                if (node.text("layer") or "").endswith("CrtYd"):
                    for name in ("start", "end", "center"):
                        sub = node.find(name)
                        if sub:
                            points.append((float(sub.atoms()[0]), float(sub.atoms()[1])))
                    pts = node.find("pts")
                    points += [(float(xy.atoms()[0]), float(xy.atoms()[1])) for xy in (pts.nodes("xy") if pts else [])]
        if not points:
            for pad in fp.pads:
                reach = max(pad.w, pad.h) / 2 + 0.25
                points += [(pad.local[0] - reach, pad.local[1] - reach), (pad.local[0] + reach, pad.local[1] + reach)]
        fp._crt = points
    r = math.radians(rot)
    mapped = [(fp.x + x * math.cos(r) + y * math.sin(r), fp.y - x * math.sin(r) + y * math.cos(r)) for x, y in points]
    xs, ys = [p[0] for p in mapped], [p[1] for p in mapped]
    return (min(xs), min(ys), max(xs), max(ys))


def _rotation_clear(board, fp, rot):
    """True when the part rotated to `rot` stays inside the outline and clear of other parts and keepouts."""
    box = _courtyard(fp, rot)
    if board.outline and not (board.outline[0] <= box[0] and board.outline[1] <= box[1]
                              and box[2] <= board.outline[2] and box[3] <= board.outline[3]):
        return False
    current = _courtyard(fp, fp.rot)
    touching = lambda a, b: not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])
    for other in board.footprints:
        if other is fp:
            continue
        ob = _courtyard(other, other.rot)
        if touching(box, ob) and not touching(current, ob):
            return False
    for zone in board.zones:
        keep = zone.find("keepout")
        if not keep or not keep.find("footprints") or keep.find("footprints").atoms()[:1] != ["not_allowed"]:
            continue
        poly = zone.find("polygon")
        pts = poly.find("pts") if poly else None
        polygon = [(float(xy.atoms()[0]), float(xy.atoms()[1])) for xy in (pts.nodes("xy") if pts else [])]
        corners = [(box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])]
        if polygon and (any(point_in_polygon(c, polygon) for c in corners) or any(
                box[0] <= q[0] <= box[2] and box[1] <= q[1] <= box[3] for q in polygon)):
            return False
    return True


def _score(fp, rot, lines, profile, majority):
    where = _pads_at(fp, rot)
    index = {id(p): i for i, p in enumerate(fp.pads)}
    length, crossings, mine = 0.0, 0, []
    for net, a, b in lines:
        for own, other in ((a, b), (b, a)):
            if own.fp is fp and other.fp is not fp:
                mine.append((where[index[id(own)]], other.pos))
                length += dist(where[index[id(own)]], other.pos)
    for p, q in mine:
        for net, a, b in lines:
            if a.fp is fp or b.fp is fp:
                continue
            if segments_cross(p, q, a.pos, b.pos):
                crossings += 1
    # Same type, same arrangement: only a change of axis (vertical vs horizontal) costs; 180 degrees is free.
    penalty = profile["uniformPenaltyMm"] if majority is not None and round(rot % 180) != majority else 0.0
    return length + 0.5 * crossings + penalty, {"airwireMm": round(length, 3), "crossings": crossings}


def orientation_plan(board, profile=None, uniform=True):
    """Evaluate the legal rotations of every movable part against the airwires of the real placement.

    Any part with two or more pads is considered, whatever its type. 180 degrees is always tried; 90 and 270
    when the rotated courtyard clears the outline, other parts and footprint keepouts. Parts of one footprint type
    should share one axis (all vertical or all horizontal): leaving the majority axis costs `uniformPenaltyMm`, a
    weighted preference, never a constraint; a 180 degree turn keeps the axis and is free. A part changes only when the
    gain exceeds its class threshold (passives 1 mm, other two-pad parts 1.5, multi-pad 4), which also keeps a
    second run from flipping it back. Parts with tracks already attached are reported, not changed. Parts that
    must keep their orientation appear in the plan with `excluded` and the reason."""
    profile = merged(profile)
    planes = board.plane_nets() | set(profile["planeNets"])
    lines = ratsnest(board, exclude_nets=planes)
    attached = {(round(t.a[0], 3), round(t.a[1], 3)) for t in board.segments} | \
               {(round(t.b[0], 3), round(t.b[1], 3)) for t in board.segments} | \
               {(round(v.at[0], 3), round(v.at[1], 3)) for v in board.vias}
    counts = {}
    for fp in board.footprints:
        if len(fp.pads) >= 2 and fixed_reason(fp, profile) is None:
            table = counts.setdefault(fp.lib, {})
            table[round(fp.rot % 180)] = table.get(round(fp.rot % 180), 0) + 1
    majority = {lib: (max(table, key=table.get) if uniform else None) for lib, table in counts.items()}
    plan = []
    for fp in board.footprints:
        if len(fp.pads) < 2:
            continue
        current = round(fp.rot % 360)
        reason = fixed_reason(fp, profile)
        if reason:
            plan.append({"ref": fp.ref, "from": current, "to": current, "gain": 0.0, "excluded": reason,
                         "routed": False, "scores": {}})
            continue
        options = [current] + [r for r in ((current + 180) % 360, (current + 90) % 360, (current + 270) % 360)
                               if _rotation_clear(board, fp, r)]
        scored = {rot: _score(fp, rot, lines, profile, majority.get(fp.lib)) for rot in options}
        best = min(scored, key=lambda r: (scored[r][0], r != current))
        gain = scored[current][0] - scored[best][0]
        routed = any((round(p.x, 3), round(p.y, 3)) in attached for p in fp.pads)
        item = {"ref": fp.ref, "class": fp_class(fp), "from": current,
                "to": best if gain > gain_threshold(fp, profile) else current,
                "gain": round(gain, 3), "scores": {str(k): v[1] | {"score": round(v[0], 3)} for k, v in scored.items()},
                "routed": routed}
        if item["to"] != current and routed:
            item["to"] = current
            item["note"] = "mejora posible, pero tiene pistas conectadas; reorientar antes de rutear"
        plan.append(item)
    return plan


def net_connectivity(board):
    """Pads joined by copper, per net: [(net, (pad names...)), ...] sorted. Used to prove an edit kept every connection."""
    key = lambda p, layer: (round(p[0], 3), round(p[1], 3), layer)
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        parent[find(a)] = find(b)

    layers = {t.layer for t in board.segments + board.arcs} | {"F.Cu", "B.Cu"}
    for t in board.segments + board.arcs:
        union(key(t.a, t.layer), key(t.b, t.layer))
        if t.kind == "arc":
            union(key(t.a, t.layer), key(t.mid, t.layer))
    for v in board.vias:
        for layer in layers:
            union(key(v.at, layer), key(v.at, "via"))
    for pad in board.pads:
        for layer in layers:
            if pad.on_layer(layer):
                union(key(pad.pos, layer), ("pad", pad.fp.ref, pad.number, pad.x, pad.y))
                for t in board.segments + board.arcs:
                    if t.layer == layer and t.net == pad.net:
                        for p in (t.a, t.b):
                            if abs(p[0] - pad.x) <= pad.w / 2 + 1e-3 and abs(p[1] - pad.y) <= pad.h / 2 + 1e-3:
                                union(key(p, layer), ("pad", pad.fp.ref, pad.number, pad.x, pad.y))
    groups = {}
    for pad in board.pads:
        if pad.net:
            groups.setdefault((pad.net, find(("pad", pad.fp.ref, pad.number, pad.x, pad.y))), []).append(f"{pad.fp.ref}.{pad.number}")
    return sorted((net, tuple(sorted(names))) for (net, _), names in groups.items())
