"""IPC-based design checks: class decision, current-carrying width, limits against the board, compliance matrix.

What is computed here is only what can be computed honestly:
- the IPC-2221 section 6.2 conductor equation (public: I = k * dT^0.44 * A^0.725, k 0.048 outer / 0.024 inner);
- the measured board (track widths, via and hole sizes, annular rings) against limits the project registers
  with their origin and source;
- the KiCad design rules against those same limits, because DRC only enforces what is configured.
Limits that come from an IPC table (spacing by voltage, class-dependent annular ring) are never typed in from
memory: they live in docs/compliance/limits.json with the text they came from, or the row stays pending."""
from __future__ import annotations
import argparse
import csv
import io
import json
from pathlib import Path
import re
import sys

from common import atomic, inside, json_text, now, read_json, utf8_io
import layout_pcb

COLUMNS = ["id", "family", "revision", "section", "applicability", "reason", "source", "value", "unit",
           "conditions", "kicad_rule", "verification", "evidence", "status", "owner", "exception"]
STATES = ("pendiente", "verificado", "no_aplica", "desviado")
CLASSES = {1: "general (consumo sin exigencia de vida útil continua)",
           2: "servicio dedicado (vida útil prolongada; servicio ininterrumpido deseable pero no crítico)",
           3: "alta fiabilidad (el fallo no es tolerable; servicio continuo o crítico)"}
OZ_MIL = 1.378  # one ounce of copper per square foot, in mils
REQUIREMENTS = "docs/project/requirements.json"
NETS = "docs/design/net-requirements.json"
LIMITS = "docs/compliance/limits.json"
MATRIX = "docs/compliance/matrix.csv"
RULES = {"minTrackMm": ("min_track_width", "ancho mínimo de pista"),
         "minClearanceMm": ("min_clearance", "separación mínima"),
         "minHoleMm": ("min_through_hole_diameter", "agujero mínimo"),
         "minAnnularRingMm": ("min_via_annular_width", "anillo anular mínimo"),
         # Reglas que KiCad comprueba en el DRC pero que el kit no medía: sólo se exige que estén configuradas
         # con un límite que tenga origen y fuente; la medida la hace el DRC (pcb.py check).
         "minCopperEdgeMm": ("min_copper_edge_clearance", "distancia mínima cobre-borde"),
         "minHoleToHoleMm": ("min_hole_to_hole", "separación mínima entre agujeros"),
         "minViaDiameterMm": ("min_via_diameter", "diámetro mínimo de vía"),
         "minTextHeightMm": ("min_text_height", "altura mínima de texto"),
         "minTextThicknessMm": ("min_text_thickness", "trazo mínimo de texto"),
         "minSilkClearanceMm": ("min_silk_clearance", "separación serigrafía-cobre")}


# ------------------------------------------------------------- the equation
def trace_width(current, oz=1.0, rise=10.0, internal=False):
    """Width in mm that carries `current` amperes within `rise` C above ambient (IPC-2221 section 6.2 equation)."""
    if current <= 0 or oz <= 0 or rise <= 0:
        raise ValueError("Corriente, onzas de cobre y elevación de temperatura deben ser positivas.")
    k = 0.024 if internal else 0.048
    area = (current / (k * rise ** 0.44)) ** (1 / 0.725)  # square mils
    width_mm = area / (oz * OZ_MIL) * 0.0254
    warnings = []
    if current > 35:
        warnings.append("corriente fuera del rango de la ecuación (hasta 35 A)")
    if not 10 <= rise <= 100:
        warnings.append("elevación fuera de 10-100 C")
    if not 0.5 <= oz <= 3:
        warnings.append("cobre fuera de 0,5-3 oz")
    return {"widthMm": round(width_mm, 4), "areaMil2": round(area, 3), "k": k, "warnings": warnings,
            "basis": "IPC-2221 sección 6.2 (ecuación); IPC-2152 usa datos distintos y no se reproduce aquí: agrega margen"}


# ------------------------------------------------------- tables from the norm
TABLES = "templates/project/docs/compliance/ipc2221-tables.json"
TABLES_IN_PROJECT = "docs/compliance/ipc2221-tables.json"


def _tables(root=None):
    for base, rel in ((Path(__file__).resolve().parents[1], TABLES), (Path(root) if root else None, TABLES_IN_PROJECT)):
        if base and (base / rel).is_file():
            return read_json(base / rel)
    raise ValueError("Falta ipc2221-tables.json (kit o docs/compliance/).")


def norm_limits(revision, category, level, root=None):
    """Limits taken from the IPC-2221 text for one revision, board category (B1..A7) and producibility level (A/B/C)."""
    data = _tables(root)
    rev = (data.get("revisions") or {}).get(revision)
    if not rev:
        raise ValueError("Revisión desconocida: " + ", ".join(data.get("revisions", {})))
    spacing = rev["spacingByVoltage"]
    if category not in spacing["categories"]:
        raise ValueError("Categoría de espaciado: " + ", ".join(spacing["categories"]))
    if level not in ("A", "B", "C"):
        raise ValueError("El nivel de producibilidad es A, B o C.")
    col = spacing["categories"].index(category)
    doc = rev["document"]
    rows = [{"upToV": r["upToV"], "minMm": r["mm"][col], "origin": "norma",
             "source": f"{doc}, {spacing['table']}, categoría {category}"} for r in spacing["rows"]]
    ring, land = rev["annularRingMm"], rev["landAllowanceMm"]
    allowance = land[level]
    limits = {"minAnnularRingMm": {
        "min": round(ring["externalSupported"] + allowance / 2, 4), "origin": "norma",
        "source": f"{doc}, {ring['table']} (anillo externo con soporte {ring['externalSupported']} mm) + mitad de la holgura "
                  f"{allowance} mm de {land['table']}, nivel {level}",
        "family": "IPC-2221", "revision": revision,
        "conditions": "agujero metalizado, capa externa; la holgura cubre tolerancias de fabricación (§9.1.1)"}}
    for key, field, label in (("minHoleToHoleMm", "holeToHoleMm", "separación entre agujeros"),):
        if rev.get(field):
            limits[key] = {"min": rev[field]["value"], "origin": "norma", "source": f"{doc}, {rev[field]['section']}",
                           "family": "IPC-2221", "revision": revision, "conditions": label}
    if rev.get("textMm"):
        text = rev["textMm"]
        for key, value, label in (("minTextHeightMm", text["height"], "altura"), ("minTextThicknessMm", text["stroke"], "trazo")):
            limits[key] = {"min": value, "origin": "norma", "source": f"{doc}, {text['section']}", "family": "IPC-2221",
                           "revision": revision, "conditions": f"serigrafía, {label} mínimo recomendado"}
    if rev.get("minConductorWidthMm"):
        limits["minTrackMm"] = {"min": rev["minConductorWidthMm"]["value"], "origin": "norma",
                                "source": f"{doc}, {rev['minConductorWidthMm']['section']}", "family": "IPC-2221",
                                "revision": revision, "conditions": "ancho terminado mínimo"}
    return {"spacingByVoltage": rows, "limits": limits,
            "warning": "Es un borrador, no la norma publicada." if "borrador" in revision else ""}


def apply_norm(root, revision, category, level):
    """Fill only what is still empty in docs/compliance/limits.json; never overwrite a manufacturer or earlier value."""
    found = norm_limits(revision, category, level, root)
    path = inside(root, LIMITS)
    data = read_json(path, {}) if path.is_file() else {}
    data.setdefault("schemaVersion", 1)
    data.setdefault("limits", {})
    filled, kept = [], []
    for key, item in found["limits"].items():
        if _limit(data, key):
            kept.append(key)
        else:
            data["limits"][key] = item
            filled.append(key)
    if data.get("spacingByVoltage"):
        kept.append("spacingByVoltage")
    else:
        data["spacingByVoltage"] = found["spacingByVoltage"]
        filled.append("spacingByVoltage")
    atomic(path, json_text(data))
    return {"filled": filled, "keptExisting": kept, "warning": found["warning"]}


# --------------------------------------------------------------- project IO
def _load(root, rel, default=None):
    path = inside(root, rel)
    return read_json(path, default) if path.is_file() else default


def board_path(root):
    data = _load(root, REQUIREMENTS, {}) or {}
    declared = (data.get("hardware") or {}).get("board")
    if declared and (Path(root) / declared).is_file():
        return Path(root) / declared
    found = sorted((Path(root) / "hardware").glob("*.kicad_pcb"))
    return found[0] if found else None


def set_class(root, value, decided_by, reason):
    if value not in CLASSES:
        raise ValueError("La clase IPC es 1, 2 o 3.")
    if not decided_by or not reason:
        raise ValueError("Registrar la clase exige --decided-by (quién) y --reason (motivo): la decide la persona, "
                         "no el precio ni el agente.")
    path = inside(root, REQUIREMENTS)
    data = read_json(path)
    if not isinstance(data, dict):
        raise ValueError("Falta docs/project/requirements.json.")
    data["ipcClass"] = {"value": value, "meaning": CLASSES[value], "decidedBy": decided_by, "reason": reason,
                        "decidedAt": now()}
    atomic(path, json_text(data))
    return data["ipcClass"]


# ------------------------------------------------------------------ rows
def row(**values):
    base = {c: "" for c in COLUMNS}
    base.update({k: ("" if v is None else v) for k, v in values.items()})
    return base


def _limit(limits, key):
    item = (limits or {}).get("limits", {}).get(key)
    if isinstance(item, dict) and isinstance(item.get("min"), (int, float)) and item.get("origin") and item.get("source"):
        return item
    return None


def _same_net(a, b):
    """A declared name matches the board net with or without a hierarchical sheet path (/Hoja/NET)."""
    if a == b or a.lstrip("/") == b.lstrip("/"):
        return True
    declared, actual = (a, b) if "/" not in a.strip("/") else (b, a)
    return "/" not in declared.strip("/") and declared == actual.rsplit("/", 1)[-1]


def board_facts(board):
    segs = [t for t in board.segments + board.arcs if t.width]
    tracks = {}
    for t in segs:
        tracks.setdefault(t.net, []).append(t.width)
    drills = []
    rings = []
    for via in board.vias:
        drill = via.node.number("drill")
        if drill:
            drills.append(drill)
            rings.append((via.width - drill) / 2)
    for pad in board.pads:
        drill_node = pad.node.find("drill")
        if pad.kind == "thru_hole" and drill_node:
            values = [float(v) for v in drill_node.atoms() if re.fullmatch(r"[0-9.]+", v)]
            if values and pad.w and pad.h:
                drills.append(min(values))
                if len(values) >= 2:  # slot: each axis keeps its own ring
                    rings.append(min((pad.w - values[0]) / 2, (pad.h - values[1]) / 2))
                else:
                    rings.append((min(pad.w, pad.h) - values[0]) / 2)
    return {"tracks": tracks, "minTrackMm": min((t.width for t in segs), default=None),
            "minHoleMm": min(drills, default=None), "minAnnularRingMm": min(rings, default=None)}


def test_access_row(board, nets, rel_board):
    """IPC-2221 3.5.4.1 / 3.5.6.5: every node (or the declared strategic ones) needs a place to put a probe."""
    base = dict(id="AUTO-TESTACCESS", family="IPC-2221", revision="1998", section="acceso de prueba (puntos de prueba)",
                applicability="placas que se prueban en banco o en fábrica",
                source="IPC-2221 (1998) 3.5.4.1 y 3.5.6.5: un punto de prueba por nodo, de 0,9 mm como mínimo (0,6 mm en placas de "
                       "menos de 7700 mm2), sin máscara y accesible desde un solo lado")
    mode = nets.get("testAccess")
    if mode not in ("all", "strategic", "none"):
        return row(**base, reason="La persona decide cuánto acceso de prueba exige el producto",
                   verification="declarar testAccess (all|strategic|none) en " + NETS, status="pendiente")
    if mode == "none":
        reason = str(nets.get("testAccessReason") or "").strip()
        return row(**base, reason=reason or "falta testAccessReason", verification="decisión de la persona",
                   status="no_aplica" if reason else "pendiente")
    on_net = {}
    for pad in board.pads:
        if pad.net:
            on_net.setdefault(pad.net, []).append(pad)
    planes = board.plane_nets()
    reachable = lambda p: "testpoint" in p.fp.lib.lower() or p.kind == "thru_hole"
    wanted = sorted(n for n, pads in on_net.items() if len(pads) >= 2 and n not in planes) if mode == "all" else         sorted(n for n in (nets.get("testNets") or []) if isinstance(n, str))
    if mode == "strategic" and not wanted:
        return row(**base, reason="testAccess=strategic necesita testNets", verification="listar testNets en " + NETS, status="pendiente")
    missing = [n for n in wanted if not any(reachable(p) for p in on_net.get(n, []))]
    box = board._outline()
    area = (box[2] - box[0]) * (box[3] - box[1]) if box else None
    limit = 0.6 if area is not None and area < 7700 else 0.9
    small = sorted({p.fp.ref for pads in on_net.values() for p in pads
                    if "testpoint" in p.fp.lib.lower() and min(p.w, p.h) + 1e-9 < limit})
    problems = []
    if missing:
        problems.append("sin punto de prueba ni agujero pasante: " + ", ".join(missing))
    if small:
        problems.append(f"puntos de prueba menores de {limit} mm: " + ", ".join(small))
    return row(**base, reason=f"{len(wanted)} redes a comprobar ({mode})", value=limit, unit="mm",
               conditions="diámetro mínimo del punto de prueba", verification="ipc.py check (placa medida)",
               evidence=f"{rel_board}: {len(wanted) - len(missing)} de {len(wanted)} redes con acceso",
               status="pendiente" if problems else "verificado", exception=("NO CUMPLE: " + "; ".join(problems)) if problems else "")


def evaluate(root):
    """All automatic compliance rows for the product as it is on disk."""
    root = Path(root)
    req = _load(root, REQUIREMENTS, {}) or {}
    nets = _load(root, NETS, {}) or {}
    limits = _load(root, LIMITS, {}) or {}
    rows = []
    cls = req.get("ipcClass") or {}
    value = cls.get("value") if isinstance(cls, dict) else None
    rows.append(row(id="AUTO-CLASS", family="IPC-6011/6012", revision="sin registrar", section="clase de rendimiento",
                    applicability="siempre", reason="El resto de los límites depende de la clase elegida",
                    source=REQUIREMENTS, value=value, conditions="decide la persona; no se elige por precio",
                    verification="ipc.py set-class", evidence=REQUIREMENTS,
                    status="verificado" if value in CLASSES else "pendiente",
                    owner=cls.get("decidedBy", "") if isinstance(cls, dict) else ""))
    path = board_path(root)
    if not path:
        rows.append(row(id="AUTO-BOARD", family="IPC-2221", applicability="placa", reason="No hay placa KiCad en hardware/",
                        status="pendiente", verification="falta hardware/*.kicad_pcb"))
        return rows
    board = layout_pcb.Board(path.read_text(encoding="utf-8"))
    facts = board_facts(board)
    pro = path.with_suffix(".kicad_pro")
    rules = {}
    if pro.is_file():
        design = (read_json(pro, {}) or {}).get("board", {}).get("design_settings", {}).get("rules", {})
        rules = design if isinstance(design, dict) else {}
    rel_board = path.relative_to(root).as_posix() if path.is_relative_to(root) else path.name
    oz = float(nets.get("copperOz") or 1.0)
    rise = float(nets.get("tempRiseC") or 10.0)
    declared = {k: v for k, v in (nets.get("nets") or {}).items() if isinstance(v, dict)}
    default = nets.get("defaultSignal") or {}
    planes = board.plane_nets()
    undeclared = []
    for net in sorted(facts["tracks"]):
        if net in planes:
            continue
        spec = next((v for k, v in declared.items() if _same_net(k, net)), None)
        current = (spec or {}).get("currentA") if spec else None
        source = (spec or {}).get("source") if spec else None
        if current is None and isinstance(default.get("currentA"), (int, float)) and default.get("source"):
            current, source = default["currentA"], default["source"]
        if not isinstance(current, (int, float)) or not source:
            undeclared.append(net)
            continue
        need = trace_width(current, oz, rise)
        smallest = min(facts["tracks"][net])
        ok = smallest + 1e-9 >= need["widthMm"]
        rows.append(row(id=f"AUTO-W-{net.lstrip('/')}", family="IPC-2221", revision="ecuación sección 6.2",
                        section="anchura de conductor por corriente", applicability="pista de red " + net,
                        reason="Evitar calentamiento excesivo del conductor", source=source, value=need["widthMm"],
                        unit="mm", conditions=f"{current} A, {oz} oz, {rise} C de elevación, capa externa",
                        kicad_rule="ancho de la clase de red en .kicad_pro", verification="ipc.py check (placa medida)",
                        evidence=f"{rel_board}: pista más angosta {round(smallest, 4)} mm",
                        status="verificado" if ok else "pendiente",
                        exception="" if ok else f"NO CUMPLE: {round(smallest, 4)} mm < {need['widthMm']} mm"))
    if undeclared:
        rows.append(row(id="AUTO-W-UNDECLARED", family="IPC-2221", section="anchura de conductor por corriente",
                        applicability="redes con pista", reason="Falta corriente con fuente para: " + ", ".join(undeclared),
                        source=NETS, status="pendiente",
                        verification="declarar currentA y source por red (o defaultSignal) en " + NETS))
    for key, (rule_key, label) in RULES.items():
        limit = _limit(limits, key)
        if not limit:
            rows.append(row(id=f"AUTO-{key}", family="IPC-2221/6012 o fabricante", section=label,
                            applicability="siempre", reason="Sin límite con origen y fuente en " + LIMITS,
                            source=LIMITS, status="pendiente",
                            verification="registrar min, origin (norma|fabricante|datasheet|buena-practica) y source"))
            continue
        actual = facts.get(key)
        configured = rules.get(rule_key)
        problems = []
        if isinstance(configured, (int, float)) and configured + 1e-9 < limit["min"]:
            problems.append(f"regla KiCad {rule_key}={configured} es más laxa que el límite {limit['min']}")
        if configured is None:
            problems.append(f"regla KiCad {rule_key} sin configurar: DRC no impone el límite")
        if actual is not None and actual + 1e-9 < limit["min"]:
            problems.append(f"medido {round(actual, 4)} < límite {limit['min']}")
        rows.append(row(id=f"AUTO-{key}", family=limit.get("family", "IPC / fabricante"), revision=str(limit.get("revision", "sin registrar")),
                        section=label, applicability="siempre", reason=f"Origen del límite: {limit['origin']}",
                        source=limit["source"], value=limit["min"], unit="mm",
                        conditions=str(limit.get("conditions", "")), kicad_rule=f"{rule_key}={configured}",
                        verification="regla KiCad >= límite, medida en placa y DRC sin violaciones (pcb.py check)",
                        evidence=f"{rel_board}: medido {None if actual is None else round(actual, 4)}",
                        status="pendiente" if problems else "verificado",
                        exception="NO CUMPLE: " + "; ".join(problems) if problems else ""))
    text = path.read_text(encoding="utf-8")
    found_thickness = re.search(r"\(general.*?\(thickness ([0-9.]+)\)", text, re.S)
    thickness = float(found_thickness.group(1)) if found_thickness else None
    drill = facts.get("minHoleMm")
    if thickness and drill:
        ratio = thickness / drill
        rows.append(row(id="AUTO-ASPECT", family="IPC-2221", revision="1998", section="relación espesor/agujero",
                        applicability="agujeros metalizados", reason="Un agujero fino en una placa gruesa se metaliza mal y se agrieta",
                        source="IPC-2221 (1998) Tabla 5-1, p. 25: se prefieren relaciones <= 5:1; excepción para vías pequeñas",
                        value=5, unit=":1", conditions="espesor de la placa / agujero metalizado más chico",
                        kicad_rule="no hay regla en KiCad", verification="ipc.py check (placa medida)",
                        evidence=f"{rel_board}: {thickness} mm / {round(drill, 4)} mm = {round(ratio, 2)}:1",
                        status="verificado" if ratio <= 5 + 1e-9 else "pendiente",
                        exception="" if ratio <= 5 + 1e-9 else f"{round(ratio, 2)}:1 supera 5:1: cambiar agujero o espesor, o aceptar la excepción"))
    rows.append(test_access_row(board, nets, rel_board))
    table = [t for t in (limits.get("spacingByVoltage") or []) if isinstance(t, dict)]
    voltage = nets.get("maxVoltageV")
    usable = [t for t in table if isinstance(t.get("upToV"), (int, float)) and isinstance(t.get("minMm"), (int, float))
              and t.get("origin") and t.get("source")]
    if not isinstance(voltage, (int, float)) or not usable:
        rows.append(row(id="AUTO-SPACING", family="IPC-2221", section="separación entre conductores por tensión",
                        applicability="siempre", reason="Falta tensión máxima o tabla con fuente: los valores de IPC-2221 "
                        "no se cargan de memoria", source=LIMITS, status="pendiente",
                        verification="maxVoltageV en " + NETS + " y spacingByVoltage con source en " + LIMITS))
    else:
        applicable = min((t for t in usable if t["upToV"] >= voltage), key=lambda t: t["upToV"], default=None)
        configured = rules.get("min_clearance")
        if not applicable:
            status, note = "pendiente", f"la tabla no cubre {voltage} V"
        elif not isinstance(configured, (int, float)) or configured + 1e-9 < applicable["minMm"]:
            status, note = "pendiente", f"min_clearance={configured} < {applicable['minMm']}"
        else:
            status, note = "verificado", ""
        rows.append(row(id="AUTO-SPACING", family="IPC-2221", section="separación entre conductores por tensión",
                        applicability="siempre", reason=f"{voltage} V máximo declarado", source=(applicable or {}).get("source", LIMITS),
                        value=(applicable or {}).get("minMm"), unit="mm", conditions=f"hasta {(applicable or {}).get('upToV')} V",
                        kicad_rule=f"min_clearance={configured}",
                        verification="regla KiCad >= tabla y DRC sin violaciones (pcb.py check)", evidence=rel_board,
                        status=status, exception="NO CUMPLE: " + note if note else ""))
    return rows


# ------------------------------------------------------------------ matrix
def read_matrix(root):
    path = inside(root, MATRIX)
    if not path.is_file():
        return []
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_matrix(root, rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows({c: r.get(c, "") for c in COLUMNS} for r in rows)
    atomic(inside(root, MATRIX), stream.getvalue())


def merge(existing, fresh):
    """Manual rows stay; AUTO rows are replaced, keeping an accepted exception (status desviado) untouched."""
    kept = [r for r in existing if not r.get("id", "").startswith("AUTO-")]
    previous = {r["id"]: r for r in existing if r.get("id", "").startswith("AUTO-")}
    out = []
    for r in fresh:
        old = previous.get(r["id"])
        if old and old.get("status") == "desviado" and old.get("exception") and r["status"] == "pendiente":
            r = {**r, "status": "desviado", "exception": old["exception"], "owner": old.get("owner", "")}
        out.append(r)
    return kept + out


def blockers(rows):
    problems = []
    for r in rows:
        status = r.get("status", "")
        if status not in STATES:
            problems.append(f"{r.get('id')}: estado inválido «{status}»")
        elif status == "pendiente":
            problems.append(f"{r.get('id')}: pendiente" + (f" ({r['exception']})" if r.get("exception") else
                                                          (f" ({r['reason']})" if r.get("reason") else "")))
        elif status == "desviado" and not (r.get("exception") and r.get("owner")):
            problems.append(f"{r.get('id')}: desviado sin excepción y responsable")
    return problems


def compliance_blockers(root):
    """What keeps the board stage from being approved: pending or unaccepted rows after a fresh evaluation."""
    existing = read_matrix(root)
    return blockers(merge(existing, evaluate(root)))


def cmd_check(root, write):
    existing = read_matrix(root)
    merged = merge(existing, evaluate(root))
    if write:
        write_matrix(root, merged)
    problems = blockers(merged)
    counts = {}
    for r in merged:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    return {"rows": len(merged), "byStatus": counts, "blockers": problems, "written": write,
            "note": "Verificado significa cumplido en el diseño y las reglas, no certificación IPC ni aceptación A-600/A-610."}


def main():
    utf8_io()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cmd", choices=("width", "set-class", "check", "norm"))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--current", type=float)
    parser.add_argument("--oz", type=float, default=1.0)
    parser.add_argument("--rise", type=float, default=10.0)
    parser.add_argument("--internal", action="store_true")
    parser.add_argument("--class", dest="ipc_class", type=int)
    parser.add_argument("--decided-by")
    parser.add_argument("--reason")
    parser.add_argument("--write", action="store_true", help="check: escribe las filas AUTO en docs/compliance/matrix.csv; norm: completa limits.json")
    parser.add_argument("--revision", help="norm: revisión de IPC-2221 (1998, 2221B-borrador-2007)")
    parser.add_argument("--category", help="norm: categoría de espaciado B1, B2, B3, B4, A5, A6 o A7")
    parser.add_argument("--level", help="norm: nivel de producibilidad A, B o C")
    args = parser.parse_args()
    try:
        if args.cmd == "width":
            if args.current is None:
                raise ValueError("width necesita --current.")
            result = trace_width(args.current, args.oz, args.rise, args.internal)
        elif args.cmd == "set-class":
            result = set_class(args.root, args.ipc_class, args.decided_by, args.reason)
        elif args.cmd == "norm":
            if not (args.revision and args.category and args.level):
                raise ValueError("norm necesita --revision, --category y --level (los elige la persona).")
            result = (apply_norm(args.root, args.revision, args.category, args.level) if args.write
                      else norm_limits(args.revision, args.category, args.level, args.root))
        else:
            result = cmd_check(args.root, args.write)
        print(json_text(result))
        return 0
    except (OSError, ValueError) as error:
        print(f"IPC detenido: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
