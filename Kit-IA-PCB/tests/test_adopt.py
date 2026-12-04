"""adopt.py: audit and copy of a KiCad project that predates the kit."""
from __future__ import annotations
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import adopt  # noqa: E402

LEGACY = ('(kicad_pcb (version 20240108) (generator "pcbnew") (net 0 "") (net 1 "GND") '
          '(segment (start 0 0) (end 1 0) (width 0.2) (layer "F.Cu") (net 1)))')


def started_project():
    root = Path(tempfile.mkdtemp(prefix="adopt-test-"))
    (root / "demo").mkdir()
    (root / "demo/demo.kicad_pcb").write_text(LEGACY, encoding="utf-8")
    (root / "demo/demo.kicad_pro").write_text("{}", encoding="utf-8")
    (root / "demo/demo.kicad_sch").write_text('(kicad_sch (version 20231120) (generator "eeschema"))', encoding="utf-8")
    (root / "demo/demo-backups").mkdir()
    (root / "demo/demo-backups/old.kicad_pcb").write_text(LEGACY, encoding="utf-8")
    (root / "demo/_autosave-demo.kicad_pcb").write_text(LEGACY, encoding="utf-8")
    return root


class AdoptTests(unittest.TestCase):
    def test_inspect_reports_legacy_format_and_writes_nothing(self):
        root = started_project()
        before = sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))
        report = adopt.inspect(root)
        self.assertEqual(before, sorted(p.relative_to(root).as_posix() for p in root.rglob("*")))
        paths = [f["path"] for f in report["files"]]
        self.assertEqual(["demo/demo.kicad_pcb", "demo/demo.kicad_pro", "demo/demo.kicad_sch"], paths)
        board = next(f for f in report["files"] if f["path"].endswith(".kicad_pcb"))
        self.assertEqual((20240108, True), (board["formatVersion"], board["numericNetTable"]))
        self.assertTrue(any("formato anterior" in n for n in report["notes"]))
        self.assertTrue(any("fuera de hardware" in n for n in report["notes"]))

    def test_copy_is_a_dry_run_until_applied_and_keeps_bytes(self):
        root = started_project()
        plan = adopt.copy(root, "demo")
        self.assertEqual(3, len(plan["wouldCopy"]))
        self.assertFalse((root / "hardware").exists())
        done = adopt.copy(root, "demo", apply=True)
        self.assertEqual(3, len(done["copied"]))
        self.assertEqual(LEGACY, (root / "hardware/demo.kicad_pcb").read_text(encoding="utf-8"))
        self.assertFalse((root / "hardware/demo-backups").exists())
        self.assertEqual(LEGACY, (root / "demo/demo.kicad_pcb").read_text(encoding="utf-8"))

    def test_copy_never_overwrites_a_different_file(self):
        root = started_project()
        (root / "hardware").mkdir()
        (root / "hardware/demo.kicad_pcb").write_text("(kicad_pcb)", encoding="utf-8")
        with self.assertRaises(ValueError):
            adopt.copy(root, "demo", apply=True)
        self.assertEqual("(kicad_pcb)", (root / "hardware/demo.kicad_pcb").read_text(encoding="utf-8"))

    def test_source_outside_the_root_is_refused(self):
        with self.assertRaises(ValueError):
            adopt.inspect(started_project(), "../x")


if __name__ == "__main__":
    unittest.main()
