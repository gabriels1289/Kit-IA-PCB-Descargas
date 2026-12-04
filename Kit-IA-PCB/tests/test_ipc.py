"""IPC checks: equation, class decision, limits against board and rules, matrix and the board-stage gate."""
from __future__ import annotations
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ipc  # noqa: E402
import layout_pcb  # noqa: E402
import stages  # noqa: E402
from test_layout import board, footprint, pin, segment  # noqa: E402


def make_root(width=0.3, via=None, rules=None, limits=None, nets=None, class_value=None, with_key=True):
    root = Path(tempfile.mkdtemp(prefix="ipc-test-"))
    (root / "hardware").mkdir()
    (root / "docs/project").mkdir(parents=True)
    (root / "docs/compliance").mkdir(parents=True)
    (root / "docs/design").mkdir(parents=True)
    items = [pin(10, 10, "VBUS"), pin(30, 10, "VBUS"), segment((10, 10), (30, 10), "VBUS", width=width)]
    if via:
        items.append(f'(via (at 20 20) (size {via[0]}) (drill {via[1]}) (layers "F.Cu" "B.Cu") (net "VBUS") (uuid "v1"))')
    (root / "hardware/p.kicad_pcb").write_text(board(*items), encoding="utf-8")
    (root / "hardware/p.kicad_pro").write_text(json.dumps({"board": {"design_settings": {"rules": rules or {}}}}), encoding="utf-8")
    req = {"schemaVersion": 1, "stages": {}, "hardware": {"board": "hardware/p.kicad_pcb"}}
    if with_key:
        req["ipcClass"] = {"value": class_value, "decidedBy": "persona"} if class_value else None
    (root / "docs/project/requirements.json").write_text(json.dumps(req), encoding="utf-8")
    (root / "docs/design/net-requirements.json").write_text(json.dumps(nets if nets is not None else {
        "copperOz": 1, "tempRiseC": 10, "maxVoltageV": 5, "testAccess": "none", "testAccessReason": "prueba de banco con sonda",
        "nets": {"VBUS": {"currentA": 1.0, "source": "calculo del esquema"}}}), encoding="utf-8")
    (root / "docs/compliance/limits.json").write_text(json.dumps(limits if limits is not None else {"limits": {}}), encoding="utf-8")
    (root / "docs/compliance/matrix.csv").write_text(",".join(ipc.COLUMNS) + "\n", encoding="utf-8")
    return root


FULL_LIMITS = {"limits": {
    "minTrackMm": {"min": 0.127, "origin": "fabricante", "source": "capacidades, 2026-10-28"},
    "minClearanceMm": {"min": 0.127, "origin": "fabricante", "source": "capacidades, 2026-10-28"},
    "minHoleMm": {"min": 0.2, "origin": "fabricante", "source": "capacidades, 2026-10-28"},
    "minAnnularRingMm": {"min": 0.18, "origin": "fabricante", "source": "capacidades, 2026-10-28"},
    **{k: {"min": 0.2, "origin": "fabricante", "source": "capacidades, 2026-10-28"} for k in (
        "minCopperEdgeMm", "minHoleToHoleMm", "minViaDiameterMm", "minTextHeightMm", "minTextThicknessMm", "minSilkClearanceMm")}},
    "spacingByVoltage": [{"upToV": 50, "minMm": 0.1, "origin": "norma", "source": "tabla de prueba, página 1"}]}
RULES = {"min_track_width": 0.2, "min_clearance": 0.2, "min_through_hole_diameter": 0.3, "min_via_annular_width": 0.2,
         "min_copper_edge_clearance": 0.3, "min_hole_to_hole": 0.25, "min_via_diameter": 0.5, "min_text_height": 0.2,
         "min_text_thickness": 0.2, "min_silk_clearance": 0.2}


def status(rows, ident):
    return next(r for r in rows if r["id"] == ident)["status"]


class EquationTests(unittest.TestCase):
    def test_one_amp_one_ounce_ten_degrees_matches_the_published_value(self):
        self.assertAlmostEqual(0.30, ipc.trace_width(1.0)["widthMm"], 2)

    def test_internal_layers_need_a_wider_conductor_and_more_copper_needs_less(self):
        self.assertGreater(ipc.trace_width(1.0, internal=True)["widthMm"], ipc.trace_width(1.0)["widthMm"] * 1.8)
        self.assertLess(ipc.trace_width(1.0, oz=2)["widthMm"], ipc.trace_width(1.0, oz=1)["widthMm"])

    def test_out_of_range_inputs_warn_and_invalid_inputs_fail(self):
        self.assertTrue(ipc.trace_width(40.0)["warnings"])
        with self.assertRaises(ValueError):
            ipc.trace_width(0)


class ClassTests(unittest.TestCase):
    def test_class_needs_a_person_and_a_reason_and_only_1_2_3(self):
        root = make_root()
        with self.assertRaises(ValueError):
            ipc.set_class(root, 2, None, "consumo")
        with self.assertRaises(ValueError):
            ipc.set_class(root, 4, "persona", "x")
        saved = ipc.set_class(root, 2, "persona", "producto de consumo con uso diario")
        self.assertEqual(2, saved["value"])
        self.assertEqual("verificado", status(ipc.evaluate(root), "AUTO-CLASS"))


class CheckTests(unittest.TestCase):
    def test_declared_current_against_the_real_track_width(self):
        narrow = ipc.evaluate(make_root(width=0.2, limits=FULL_LIMITS, rules=RULES))
        self.assertEqual("pendiente", status(narrow, "AUTO-W-VBUS"))
        self.assertIn("NO CUMPLE", next(r for r in narrow if r["id"] == "AUTO-W-VBUS")["exception"])
        wide = ipc.evaluate(make_root(width=0.35, limits=FULL_LIMITS, rules=RULES))
        self.assertEqual("verificado", status(wide, "AUTO-W-VBUS"))

    def test_nets_without_a_sourced_current_stay_pending(self):
        rows = ipc.evaluate(make_root(nets={"copperOz": 1, "nets": {}}))
        self.assertEqual("pendiente", status(rows, "AUTO-W-UNDECLARED"))

    def test_declared_net_matches_a_hierarchical_sheet_path(self):
        self.assertTrue(ipc._same_net("VBUS", "/Alimentacion/VBUS"))
        self.assertTrue(ipc._same_net("/Alimentacion/VBUS", "VBUS"))
        self.assertFalse(ipc._same_net("/A/VBUS", "/B/VBUS"))
        self.assertFalse(ipc._same_net("VBUS", "/A/VBUS2"))

    def test_limit_without_source_does_not_count(self):
        rows = ipc.evaluate(make_root(limits={"limits": {"minTrackMm": {"min": 0.1}}}, rules=RULES))
        self.assertEqual("pendiente", status(rows, "AUTO-minTrackMm"))

    def test_kicad_rule_looser_than_the_limit_is_caught(self):
        loose = dict(RULES, min_via_annular_width=0.15)
        rows = ipc.evaluate(make_root(via=(0.6, 0.3), limits=FULL_LIMITS, rules=loose))
        row = next(r for r in rows if r["id"] == "AUTO-minAnnularRingMm")
        self.assertEqual("pendiente", row["status"])
        self.assertIn("más laxa", row["exception"])
        self.assertIn("medido", row["exception"])

    def test_annular_ring_is_measured_from_via_size_and_drill(self):
        rows = ipc.evaluate(make_root(via=(0.8, 0.4), limits=FULL_LIMITS, rules=RULES))
        self.assertEqual("verificado", status(rows, "AUTO-minAnnularRingMm"))

    def test_spacing_uses_a_sourced_table_never_a_built_in_one(self):
        self.assertEqual("pendiente", status(ipc.evaluate(make_root(limits={"limits": {}})), "AUTO-SPACING"))
        rows = ipc.evaluate(make_root(limits=FULL_LIMITS, rules=RULES))
        self.assertEqual("verificado", status(rows, "AUTO-SPACING"))

    def test_slotted_holes_use_each_axis(self):
        root = make_root(limits=FULL_LIMITS, rules=RULES)
        slot = ('(footprint "Connector:USB" (layer "F.Cu") (at 20 30 0) (property "Reference" "J9" (at 0 0 0)) '
                '(pad "SH" thru_hole oval (at 0 0 0) (size 1.0 2.1) (drill oval 0.6 1.7) (layers "*.Cu") (net "VBUS")))')
        text = (root / "hardware/p.kicad_pcb").read_text(encoding="utf-8")
        (root / "hardware/p.kicad_pcb").write_text(text[:-1] + " " + slot + ")", encoding="utf-8")
        self.assertEqual("verificado", status(ipc.evaluate(root), "AUTO-minAnnularRingMm"))


class LegacyFormatTests(unittest.TestCase):
    """Boards saved by KiCad 7-9 keep numeric net ids and a header table; they must read like newer ones."""

    @staticmethod
    def legacy_board(width):
        pad = lambda x: ('(footprint "Connector:Pin" (layer "F.Cu") (at %s 10 0) (fp_text reference "J1" (at 0 0) (layer "F.SilkS")) '
                         '(pad "1" smd rect (at 0 0) (size 1 1) (layers "F.Cu") (net 2 "VBUS")) '
                         '(pad "2" smd rect (at 3 0) (size 1 1) (layers "F.Cu") (net 0 "")))' % x)
        return ('(kicad_pcb (version 20240108) (generator "pcbnew") (generator_version "8.0") '
                '(net 0 "") (net 1 "GND") (net 2 "VBUS") ' + pad(10) + pad(30) +
                f'(segment (start 10 10) (end 30 10) (width {width}) (layer "F.Cu") (net 2) (uuid "s1")) '
                '(zone (net 1) (net_name "GND") (layers "B.Cu") (polygon (pts (xy 0 0) (xy 1 0) (xy 1 1)))) '
                '(gr_rect (start 0 0) (end 60 40) (layer "Edge.Cuts")))')

    def test_numeric_nets_resolve_to_names_and_net_zero_means_no_net(self):
        b = layout_pcb.Board(self.legacy_board(0.35))
        self.assertEqual({"VBUS"}, {t.net for t in b.segments})
        self.assertEqual(["VBUS", None], [p.net for p in b.footprints[0].pads])
        self.assertEqual({"GND"}, b.plane_nets())
        self.assertEqual(20240108, b.format_version)
        self.assertEqual("J1", b.footprints[0].ref)

    def test_declared_current_applies_by_name_on_a_legacy_board(self):
        root = make_root(limits=FULL_LIMITS, rules=RULES)
        (root / "hardware/p.kicad_pcb").write_text(self.legacy_board(0.2), encoding="utf-8")
        row = next(r for r in ipc.evaluate(root) if r["id"] == "AUTO-W-VBUS")
        self.assertEqual("pendiente", row["status"])
        self.assertIn("NO CUMPLE", row["exception"])

    def test_new_format_names_are_left_alone(self):
        b = layout_pcb.Board('(kicad_pcb (version 20260206) (segment (start 0 0) (end 1 0) (width 0.2) (layer "F.Cu") (net "12")))')
        self.assertEqual("12", b.segments[0].net)


class MatrixAndGateTests(unittest.TestCase):
    def good_root(self):
        return make_root(width=0.35, limits=FULL_LIMITS, rules=RULES, class_value=2, via=(0.8, 0.4))

    def test_check_write_fills_the_matrix_and_keeps_manual_rows(self):
        root = self.good_root()
        manual = {c: "" for c in ipc.COLUMNS}
        manual.update(id="MAN-1", family="IPC-A-610", status="no_aplica", reason="sin ensamble propio")
        ipc.write_matrix(root, [manual])
        result = ipc.cmd_check(root, write=True)
        rows = ipc.read_matrix(root)
        self.assertEqual({"MAN-1"}, {r["id"] for r in rows if not r["id"].startswith("AUTO-")})
        self.assertEqual([], result["blockers"])
        self.assertEqual(result["rows"], len(rows))

    def test_an_accepted_exception_survives_a_rewrite_but_a_bare_deviation_does_not(self):
        root = make_root(width=0.2, limits=FULL_LIMITS, rules=RULES, class_value=2, via=(0.8, 0.4))
        ipc.cmd_check(root, write=True)
        rows = ipc.read_matrix(root)
        target = next(r for r in rows if r["id"] == "AUTO-W-VBUS")
        target.update(status="desviado")
        ipc.write_matrix(root, rows)
        self.assertTrue(any("sin excepción" in p for p in ipc.cmd_check(root, write=False)["blockers"]))
        target.update(exception="Corriente real 0,4 A medida; riesgo aceptado", owner="persona")
        ipc.write_matrix(root, rows)
        again = ipc.cmd_check(root, write=True)
        self.assertEqual([], again["blockers"])

    def test_board_stage_cannot_be_approved_with_pending_rows(self):
        root = make_root(limits={"limits": {}})
        for name in ("schematic", "components"):
            stages.approve(root, name, "persona")
        stages.approve(root, "simulation", "persona", skip=True, reason="no aplica")
        with self.assertRaises(ValueError) as caught:
            stages.approve(root, "pcb", "persona")
        self.assertIn("IPC", str(caught.exception))
        self.assertEqual("pcb", stages.view(stages.load(root)[1]["stages"])["current"])

    def test_board_stage_is_approved_when_everything_is_verified(self):
        root = self.good_root()
        for name in ("schematic", "components"):
            stages.approve(root, name, "persona")
        stages.approve(root, "simulation", "persona", skip=True, reason="no aplica")
        result = stages.approve(root, "pcb", "persona")
        self.assertEqual("closeout", result["current"])

    def test_projects_without_the_ipc_key_keep_the_old_behaviour(self):
        root = make_root(with_key=False, limits={"limits": {}})
        for name in ("schematic", "components"):
            stages.approve(root, name, "persona")
        stages.approve(root, "simulation", "persona", skip=True, reason="no aplica")
        self.assertEqual("closeout", stages.approve(root, "pcb", "persona")["current"])


class ExtraRuleTests(unittest.TestCase):
    def test_new_drc_rules_need_a_limit_and_a_configured_rule(self):
        rows = ipc.evaluate(make_root(limits={"limits": {}}, rules=RULES))
        self.assertEqual("pendiente", status(rows, "AUTO-minCopperEdgeMm"))
        configured = dict(RULES)
        del configured["min_hole_to_hole"]
        rows = ipc.evaluate(make_root(limits=FULL_LIMITS, rules=configured))
        self.assertEqual("pendiente", status(rows, "AUTO-minHoleToHoleMm"))
        self.assertEqual("verificado", status(ipc.evaluate(make_root(limits=FULL_LIMITS, rules=RULES)), "AUTO-minHoleToHoleMm"))

    def test_aspect_ratio_uses_board_thickness_and_smallest_hole(self):
        root = make_root(via=(0.8, 0.4), limits=FULL_LIMITS, rules=RULES)
        board_file = root / "hardware/p.kicad_pcb"
        text = board_file.read_text(encoding="utf-8")
        for thickness, expected in ((1.6, "verificado"), (2.4, "pendiente")):
            board_file.write_text(text.replace("(kicad_pcb", f"(kicad_pcb (general (thickness {thickness}))", 1), encoding="utf-8")
            aspect = next(r for r in ipc.evaluate(root) if r["id"] == "AUTO-ASPECT")
            self.assertEqual(expected, aspect["status"], aspect["evidence"])


class TestAccessTests(unittest.TestCase):
    def row_for(self, nets_extra, probe=None):
        nets = {"copperOz": 1, "tempRiseC": 10, "maxVoltageV": 5,
                "nets": {"VBUS": {"currentA": 1.0, "source": "calculo"}}, **nets_extra}
        root = make_root(limits=FULL_LIMITS, rules=RULES, nets=nets)
        if probe:
            path = root / "hardware/p.kicad_pcb"
            text = path.read_text(encoding="utf-8").rstrip()
            path.write_text(text[:-1] + footprint("TP1", 20, 20, 0, {"1": (0, 0, "VBUS")}, lib="Connector:TestPoint_Pad",
                                                  size=(probe, probe)) + ")", encoding="utf-8")
        return next(r for r in ipc.evaluate(root) if r["id"] == "AUTO-TESTACCESS")

    def test_undeclared_access_is_a_decision_for_the_person(self):
        self.assertEqual("pendiente", self.row_for({"testAccess": None})["status"])

    def test_none_needs_a_reason(self):
        self.assertEqual("no_aplica", self.row_for({"testAccess": "none", "testAccessReason": "banco"})["status"])
        self.assertEqual("pendiente", self.row_for({"testAccess": "none"})["status"])

    def test_all_nets_need_a_probe_point_of_enough_size(self):
        self.assertIn("VBUS", self.row_for({"testAccess": "all"})["exception"])
        self.assertEqual("verificado", self.row_for({"testAccess": "all"}, probe=1.0)["status"])
        self.assertEqual("pendiente", self.row_for({"testAccess": "all"}, probe=0.4)["status"])

    def test_strategic_lists_the_nets_that_matter(self):
        self.assertEqual("pendiente", self.row_for({"testAccess": "strategic"})["status"])
        self.assertEqual("verificado", self.row_for({"testAccess": "strategic", "testNets": ["VBUS"]}, probe=1.0)["status"])


class NormTests(unittest.TestCase):
    def test_spacing_and_ring_come_from_the_table_with_their_source(self):
        found = ipc.norm_limits("1998", "B2", "B")
        row = next(r for r in found["spacingByVoltage"] if r["upToV"] == 50)
        self.assertEqual(0.6, row["minMm"])
        self.assertIn("Tabla 6-1", row["source"])
        self.assertAlmostEqual(0.05 + 0.25 / 2, found["limits"]["minAnnularRingMm"]["min"], 4)
        self.assertEqual("", found["warning"])

    def test_the_draft_is_flagged_and_revisions_differ(self):
        draft = ipc.norm_limits("2221B-borrador-2007", "B2", "B")
        self.assertTrue(draft["warning"])
        self.assertNotEqual(ipc.norm_limits("1998", "B2", "B")["spacingByVoltage"][0]["minMm"],
                            draft["spacingByVoltage"][0]["minMm"])

    def test_unknown_choices_fail(self):
        for args in (("1999", "B2", "B"), ("1998", "Z9", "B"), ("1998", "B2", "D")):
            with self.assertRaises(ValueError):
                ipc.norm_limits(*args)

    def test_write_fills_only_what_is_empty(self):
        root = make_root(limits={"limits": {"minAnnularRingMm": {"min": 0.18, "origin": "fabricante", "source": "x"}}})
        done = ipc.apply_norm(root, "1998", "B2", "B")
        self.assertIn("minAnnularRingMm", done["keptExisting"])
        saved = json.loads((root / "docs/compliance/limits.json").read_text(encoding="utf-8"))
        self.assertEqual(0.18, saved["limits"]["minAnnularRingMm"]["min"])
        self.assertTrue(saved["spacingByVoltage"])
        self.assertEqual("norma", saved["limits"]["minTrackMm"]["origin"])


if __name__ == "__main__":
    unittest.main()
