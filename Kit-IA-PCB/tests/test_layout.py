"""Regression cases for scripts/layout*.py: small controlled boards and sheets, no KiCad required."""
from __future__ import annotations
import json
from pathlib import Path
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import layout_pcb as L  # noqa: E402
import layout_sch as S  # noqa: E402
import sexp  # noqa: E402

UUID = "00000000-0000-0000-0000-%012d"


def footprint(ref, x, y, rot, pads, lib="Resistor_SMD:R_0603_1608Metric", size=(0.8, 0.9)):
    out = [f'(footprint "{lib}" (layer "F.Cu") (at {x} {y} {rot})',
           f'(property "Reference" "{ref}" (at 0 -1 0) (layer "F.SilkS"))']
    for number, (px, py, net) in pads.items():
        out.append(f'(pad "{number}" smd roundrect (at {px} {py} {rot}) (size {size[0]} {size[1]}) '
                   f'(layers "F.Cu" "F.Mask" "F.Paste") (net "{net}"))')
    out.append(")")
    return " ".join(out)


def segment(a, b, net, width=0.25, layer="F.Cu", n=[0]):
    n[0] += 1
    return (f'(segment (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (width {width}) (layer "{layer}") '
            f'(net "{net}") (uuid "{UUID % n[0]}"))')


def board(*items, outline=(0, 0, 60, 40)):
    x0, y0, x1, y1 = outline
    return ('(kicad_pcb (version 20260206) (generator "pcbnew") '
            f'(gr_rect (start {x0} {y0}) (end {x1} {y1}) (layer "Edge.Cuts")) ' + " ".join(items) + ")")


def pin(x, y, net):
    return footprint("J" + net, x, y, 0, {"1": (0, 0, net)}, lib="Connector:Pin", size=(1.0, 1.0))


class RouteTests(unittest.TestCase):
    def simplify(self, text, profile=None):
        b = L.Board(text)
        edits, report = L.simplify(b, profile, "")
        new = L.apply_edits(b, edits) if edits else text
        return b, L.Board(new), report

    def test_a_free_straight_path_becomes_one_segment_without_vias(self):
        text = board(pin(10, 10, "N"), pin(30, 10, "N"),
                     segment((10, 10), (10, 14), "N"), segment((10, 14), (30, 14), "N"), segment((30, 14), (30, 10), "N"))
        before, after, _ = self.simplify(text)
        self.assertEqual(1, len(after.segments))
        s = after.segments[0]
        self.assertEqual({(10.0, 10.0), (30.0, 10.0)}, {s.a, s.b})
        self.assertEqual(0, len(after.vias))
        self.assertEqual(20.0, round(L.metrics(after)["totals"]["copperMm"], 3))
        self.assertEqual(L.net_connectivity(before), L.net_connectivity(after))

    def test_b_collinear_segments_merge(self):
        text = board(pin(10, 10, "N"), pin(30, 10, "N"),
                     segment((10, 10), (20, 10), "N"), segment((20, 10), (30, 10), "N"))
        _, after, _ = self.simplify(text)
        self.assertEqual(1, len(after.segments))

    def test_c_blocked_straight_path_is_never_taken(self):
        blocker = footprint("U9", 20, 10, 0, {"1": (0, 0, "OTHER")}, lib="Package:Block", size=(2.0, 4.0))
        text = board(pin(10, 10, "N"), pin(30, 10, "N"), blocker,
                     segment((10, 10), (10, 18), "N"), segment((10, 18), (30, 18), "N"), segment((30, 18), (30, 10), "N"))
        before, after, report = self.simplify(text)
        for s in after.segments:
            self.assertIsNone(L._check_segment(after, "N", s.layer, s.a, s.b, s.width, 0.2, 0.01), (s.a, s.b))
        self.assertGreaterEqual(L.metrics(after)["totals"]["copperMm"], 20.0)
        self.assertEqual(L.net_connectivity(before), L.net_connectivity(after))

    def test_d_existing_route_simplifies_without_touching_other_nets(self):
        text = board(pin(10, 10, "N"), pin(30, 20, "N"), pin(10, 30, "M"), pin(30, 30, "M"),
                     segment((10, 10), (10, 20), "N"), segment((10, 20), (30, 20), "N"),
                     segment((10, 30), (30, 30), "M"))
        before, after, report = self.simplify(text)
        other = [s for s in after.segments if s.net == "M"]
        self.assertEqual([((10.0, 30.0), (30.0, 30.0))], [(s.a, s.b) for s in other])
        self.assertLess(L.metrics(after)["totals"]["copperMm"], L.metrics(before)["totals"]["copperMm"])
        self.assertEqual(L.net_connectivity(before), L.net_connectivity(after))

    def test_e_congested_shortcut_that_would_cross_another_net_is_rejected(self):
        text = board(pin(10, 10, "N"), pin(30, 20, "N"), pin(20, 8, "M"), pin(20, 22, "M"),
                     segment((20, 8), (20, 22), "M"),
                     segment((10, 10), (10, 24), "N"), segment((10, 24), (30, 24), "N"), segment((30, 24), (30, 20), "N"))
        before, after, report = self.simplify(text)
        for s in after.segments:
            if s.net == "N":
                self.assertGreater(L.segment_segment(s.a, s.b, (20, 8), (20, 22)), 0.2)
        self.assertEqual(L.net_connectivity(before), L.net_connectivity(after))

    def test_f_protected_nets_keep_intentional_routing(self):
        zigzag = [segment((10, 10), (14, 12), "USB_DP"), segment((14, 12), (18, 8), "USB_DP"),
                  segment((18, 8), (22, 12), "USB_DP"), segment((22, 12), (30, 10), "USB_DP")]
        text = board(pin(10, 10, "USB_DP"), pin(30, 10, "USB_DP"), *zigzag)
        _, after, report = self.simplify(text)
        self.assertEqual(4, len(after.segments))
        self.assertTrue(any(k["net"] == "USB_DP" for k in report["kept"]))
        text2 = board(pin(10, 10, "TUNE"), pin(30, 10, "TUNE"), *[z.replace("USB_DP", "TUNE") for z in zigzag])
        _, after2, _ = self.simplify(text2, {"protectedNets": ["TUNE"]})
        self.assertEqual(4, len(after2.segments))

    def test_i_second_run_changes_nothing(self):
        text = board(pin(10, 10, "N"), pin(30, 20, "N"),
                     segment((10, 10), (10, 20), "N"), segment((10, 20), (30, 20), "N"))
        _, once, _ = self.simplify(text)
        b = once
        edits, _ = L.simplify(b, None, "")
        self.assertEqual([], edits)

    def test_geometry_uses_track_width_and_clearance(self):
        text = board(pin(10, 10, "N"), pin(30, 10, "N"), footprint("U9", 20, 11.1, 0, {"1": (0, 0, "X")}, lib="P:B", size=(1.0, 1.0)))
        b = L.Board(text)
        # the straight line clears the 1 mm pad by 0.6 mm centre to edge: 0.6 < 0.2 + 0.125 would pass, 0.35 wide fails
        self.assertIsNotNone(L._check_segment(b, "N", "F.Cu", (10, 10), (30, 10), 1.2, 0.2, 0.0))
        self.assertIsNone(L._check_segment(b, "N", "F.Cu", (10, 10), (30, 10), 0.25, 0.2, 0.0))

    def test_metrics_report_detour_and_bends(self):
        text = board(pin(10, 10, "N"), pin(30, 10, "N"),
                     segment((10, 10), (10, 20), "N"), segment((10, 20), (30, 20), "N"), segment((30, 20), (30, 10), "N"))
        m = L.metrics(L.Board(text))
        self.assertEqual(40.0, m["totals"]["copperMm"])
        self.assertEqual(2, m["totals"]["bends"])
        self.assertEqual(["N"], m["totals"]["avoidableDetours"])


class OrientationTests(unittest.TestCase):
    def crossed(self, rot=0):
        # R1 sits between two connectors; its pad 1 goes right and pad 2 goes left, so 0 degrees crosses.
        return board(pin(40, 20, "A"), pin(5, 20, "B"),
                     footprint("R1", 22, 20, rot, {"1": (-0.8, 0, "B") if rot else (-0.8, 0, "A"), "2": (0.8, 0, "A") if rot else (0.8, 0, "B")}))

    def test_b_unfavourable_orientation_is_rotated_by_180(self):
        text = board(pin(40, 20, "A"), pin(5, 20, "B"),
                     footprint("R1", 22, 20, 0, {"1": (-0.8, 0, "A"), "2": (0.8, 0, "B")}))
        plan = L.orientation_plan(L.Board(text))
        item = next(p for p in plan if p["ref"] == "R1")
        self.assertEqual((0, 180), (item["from"], item["to"]))
        self.assertGreater(item["gain"], 1.0)

    def test_small_gain_keeps_uniform_orientation(self):
        text = board(pin(40, 20, "A"), pin(5, 20, "B"),
                     footprint("R1", 22, 20, 0, {"1": (-0.8, 0, "B"), "2": (0.8, 0, "A")}))
        plan = L.orientation_plan(L.Board(text))
        self.assertEqual(0, next(p for p in plan if p["ref"] == "R1")["to"])

    def test_same_type_parts_keep_one_axis_unless_the_gain_is_large(self):
        def r(ref, y, rot, a, b):
            return footprint(ref, 22, y, rot, {"1": (-0.8, 0, a), "2": (0.8, 0, b)})
        # R1 and R2 are horizontal; R3 is vertical and would gain only slightly by staying vertical.
        text = board(pin(40, 20, "A"), pin(5, 20, "B"), r("R1", 20, 0, "A", "B"), r("R2", 24, 0, "A", "B"),
                     r("R3", 28, 90, "A", "B"))
        plan = {p["ref"]: p for p in L.orientation_plan(L.Board(text))}
        self.assertEqual(0, plan["R1"]["to"] % 180)
        self.assertEqual(0, plan["R3"]["to"] % 180)  # back onto the shared axis
        # a very large gain still justifies leaving the shared axis (flexible, not a hard rule)
        far = board(pin(50, 5, "A"), pin(50, 60, "B"), r("R1", 20, 0, "X", "Y"), r("R2", 24, 0, "X", "Y"),
                    pin(40, 20, "X"), pin(5, 20, "Y"),
                    footprint("R3", 50, 30, 0, {"1": (-3.0, 0, "A"), "2": (3.0, 0, "B")}))
        item = {p["ref"]: p for p in L.orientation_plan(L.Board(far))}["R3"]
        self.assertEqual(90, item["to"] % 180)
        # a 180 degree turn keeps the axis, so it carries no uniformity penalty
        scores = plan["R1"]["scores"]
        self.assertEqual(scores["0"]["score"] - scores["0"]["airwireMm"] - 0.5 * scores["0"]["crossings"],
                         scores["180"]["score"] - scores["180"]["airwireMm"] - 0.5 * scores["180"]["crossings"])

    def test_any_movable_part_may_turn_but_connectors_and_locked_parts_never(self):
        led = footprint("D1", 22, 20, 0, {"1": (-0.8, 0, "A"), "2": (0.8, 0, "B")}, lib="LED_SMD:LED_0603")
        locked = footprint("R2", 22, 30, 0, {"1": (-0.8, 0, "A"), "2": (0.8, 0, "B")}).replace('(layer "F.Cu")', '(layer "F.Cu") (locked yes)', 1)
        header = footprint("J5", 22, 35, 0, {"1": (-1.27, 0, "A"), "2": (1.27, 0, "B")}, lib="Connector_PinHeader_2.54mm:PinHeader_1x02")
        b = L.Board(board(pin(40, 20, "A"), pin(5, 20, "B"), led, locked, header))
        plan = {p["ref"]: p for p in L.orientation_plan(b)}
        self.assertEqual("twoPad", plan["D1"]["class"])
        self.assertEqual(180, plan["D1"]["to"])
        self.assertIn("bloqueada", plan["R2"]["excluded"])
        self.assertIn("obligatoria", plan["J5"]["excluded"])
        self.assertEqual(0, plan["R2"]["to"] - plan["R2"]["from"])

    def test_multi_pad_parts_need_a_larger_gain_and_keep_pad_identity(self):
        def ic(rot, nets):
            return footprint("U7", 22, 20, rot, {str(i + 1): (-3.0 + 3.0 * i, 0.0, n) for i, n in enumerate(nets)},
                             lib="Package_TO_SOT_SMD:SOT-23-5")
        # three pads: nets A (right connector), B (left connector), C (left connector)
        plan = L.orientation_plan(L.Board(board(pin(40, 20, "A"), pin(5, 20, "B"), pin(5, 24, "C"), ic(0, ["A", "B", "C"]))))
        item = next(p for p in plan if p["ref"] == "U7")
        self.assertEqual("multiPad", item["class"])
        self.assertGreater(item["gain"], 4.0)
        self.assertEqual(180, item["to"])
        strict = L.orientation_plan(L.Board(board(pin(40, 20, "A"), pin(5, 20, "B"), pin(5, 24, "C"), ic(0, ["A", "B", "C"]))),
                                    {"rotationGainMultiPadMm": 1000})
        self.assertEqual(0, next(p for p in strict if p["ref"] == "U7")["to"])

    def test_module_and_usb_footprints_with_project_library_names_are_fixed(self):
        mod = footprint("U3", 22, 20, 0, {"1": (-1, 0, "A"), "2": (1, 0, "B")}, lib="proyecto:ESP32-C3-WROOM-02")
        usb = footprint("J1", 22, 30, 0, {"1": (-1, 0, "A"), "2": (1, 0, "B")}, lib="proyecto:USB_C_Receptacle_16P")
        plan = {p["ref"]: p for p in L.orientation_plan(L.Board(board(pin(40, 20, "A"), pin(5, 20, "B"), mod, usb)))}
        self.assertIn("excluded", plan["U3"])
        self.assertIn("excluded", plan["J1"])

    def test_rotation_into_a_neighbour_or_outside_the_board_is_not_offered(self):
        wall = footprint("U8", 1.0, 20, 0, {"1": (-0.8, 0, "A"), "2": (6.0, 0, "B")}, lib="Package:Wide", size=(0.8, 0.9))
        b = L.Board(board(pin(40, 20, "A"), pin(30, 20, "B"), wall))
        item = next(p for p in L.orientation_plan(b) if p["ref"] == "U8")
        self.assertNotIn("180", item["scores"])

    def test_routed_parts_are_reported_not_changed(self):
        text = board(pin(40, 20, "A"), pin(5, 20, "B"),
                     footprint("R1", 22, 20, 0, {"1": (-0.8, 0, "A"), "2": (0.8, 0, "B")}),
                     segment((21.2, 20), (40, 20), "A"))
        item = L.orientation_plan(L.Board(text))[0]
        self.assertEqual(0, item["to"])
        self.assertIn("note", item)

    def test_i_rotated_result_is_stable(self):
        text = board(pin(40, 20, "A"), pin(5, 20, "B"),
                     footprint("R1", 22, 20, 180, {"1": (-0.8, 0, "A"), "2": (0.8, 0, "B")}))
        item = L.orientation_plan(L.Board(text))[0]
        self.assertEqual(item["from"], item["to"])

    def test_pad_transform_matches_kicad_convention(self):
        b = L.Board(board(footprint("R1", 10, 10, 90, {"1": (-0.8, 0, "A"), "2": (0.8, 0, "B")})))
        pads = {p.number: p.pos for p in b.pads}
        self.assertAlmostEqual(10.0, pads["1"][0], 4)
        self.assertAlmostEqual(10.8, pads["1"][1], 4)


def symbol_lib():
    return ('(lib_symbols (symbol "Device:R" (symbol "R_0_1" (rectangle (start -1 -2.5) (end 1 2.5))) '
            '(symbol "R_1_1" (pin passive line (at 0 3.8 270) (length 1.3) (name "~") (number "1")) '
            '(pin passive line (at 0 -3.8 90) (length 1.3) (name "~") (number "2")))))')


def placed(ref, value, x, y, rot=0, mirror="", fx=None, fy=None):
    fx = x if fx is None else fx
    fy = y if fy is None else fy
    fonts = '(effects (font (size 1.27 1.27)))'
    return (f'(symbol (lib_id "Device:R") (at {x} {y} {rot}) {mirror} (unit 1) '
            f'(property "Reference" "{ref}" (at {fx} {fy} 0) {fonts}) '
            f'(property "Value" "{value}" (at {fx} {fy + (2 if fx != x else 0)} 0) {fonts}))')


def sheet(*items):
    return "(kicad_sch (version 20260101) " + symbol_lib() + " " + " ".join(items) + ")"


class SchematicTests(unittest.TestCase):
    def test_g_overlapping_fields_are_moved_without_touching_anything_else(self):
        text = sheet(placed("R1", "10k", 50, 50), placed("R2", "4.7k", 53, 50),
                     '(wire (pts (xy 50 46.2) (xy 50 40)))')
        s = S.Sheet(text)
        self.assertGreater(S.metrics(s)["collisions"]["total"], 0)
        edits, moved = S.place_fields(s)
        new = sexp.splice(text, edits)
        after = S.Sheet(new)
        self.assertEqual(0, S.metrics(after)["collisions"]["total"])
        self.assertTrue(moved)
        # only property position/justify spans changed: removing every property node leaves identical text
        strip = lambda t, root: sexp.splice(t, [(n.start, n.end, "") for sym in root.nodes("symbol") for n in sym.nodes("property")])
        self.assertEqual(strip(text, s.root), strip(new, after.root))
        self.assertEqual([("R1", "10k"), ("R2", "4.7k")], [(sym.ref, [f.value for f in sym.fields if f.name == "Value"][0]) for sym in after.symbols])

    def test_h_rotated_and_mirrored_symbols_get_legible_collision_free_fields(self):
        text = sheet(placed("R1", "10k", 50, 50, rot=90), placed("R2", "22k", 60, 50, rot=270, mirror="(mirror x)"),
                     placed("R3", "1M", 70, 50, rot=180, mirror="(mirror y)"))
        s = S.Sheet(text)
        edits, _ = S.place_fields(s)
        after = S.Sheet(sexp.splice(text, edits) if edits else text)
        self.assertEqual(0, S.metrics(after)["collisions"]["total"])
        for sym in after.symbols:
            for f in sym.visible():
                self.assertEqual(0, round(f.angle) % 180)

    def test_symbol_extent_follows_rotation(self):
        flat = S.Sheet(sheet(placed("R1", "1", 50, 50, rot=0))).symbols[0].body
        turned = S.Sheet(sheet(placed("R1", "1", 50, 50, rot=90))).symbols[0].body
        self.assertAlmostEqual(flat[2] - flat[0], turned[3] - turned[1], 3)
        self.assertAlmostEqual(flat[3] - flat[1], turned[2] - turned[0], 3)

    def test_i_second_run_changes_nothing(self):
        text = sheet(placed("R1", "10k", 50, 50), placed("R2", "4.7k", 53, 50))
        s = S.Sheet(text)
        edits, _ = S.place_fields(s)
        again, _ = S.place_fields(S.Sheet(sexp.splice(text, edits)))
        self.assertEqual([], again)

    def test_clean_sheet_is_left_alone(self):
        text = sheet(placed("R1", "10k", 50, 50, fx=54, fy=50))
        edits, _ = S.place_fields(S.Sheet(text))
        self.assertEqual([], edits)

    def test_metrics_count_wires_labels_and_subsheets(self):
        extra = ('(wire (pts (xy 0 0) (xy 5 0))) (wire (pts (xy 5 0) (xy 5 5))) (label "A" (at 0 0 0)) '
                 '(hierarchical_label "B" (shape bidirectional) (at 5 5 0)) (sheet (at 10 10) (size 20 10))')
        connections = S.metrics(S.Sheet(sheet(placed("R1", "10k", 50, 50, fx=54, fy=50)).replace(
            "(sheet_instances", extra + " (sheet_instances", 1) if "(sheet_instances" in sheet(
            placed("R1", "10k", 50, 50)) else sheet(placed("R1", "10k", 50, 50)).rstrip()[:-1] + extra + ")"))["connections"]
        self.assertEqual((2, 1, 1, 1), (connections["wires"], connections["localLabels"],
                                        connections["hierarchicalLabels"], connections["subsheets"]))
        self.assertEqual(0.5, connections["labelsPerWire"])


class ParserTests(unittest.TestCase):
    def test_spans_allow_exact_text_splices(self):
        text = '(a (b "x y" 1) (c 2))'
        root = sexp.parse(text)
        b = root.find("b")
        self.assertEqual(["x y", "1"], b.atoms())
        self.assertEqual('(a (b 9) (c 2))', sexp.splice(text, [(b.start, b.end, "(b 9)")]))
        with self.assertRaises(ValueError):
            sexp.parse("(a (b)")


if __name__ == "__main__":
    unittest.main()
