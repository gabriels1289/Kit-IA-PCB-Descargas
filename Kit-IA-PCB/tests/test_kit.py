"""Behavioral tests for installation, confinement, continuity and release gating."""
from __future__ import annotations
import asyncio
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
import zipfile
from unittest.mock import patch
import tomllib

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / "scripts"))
import bootstrap
import install
import common
import context
import hooks
import journal
import mailpack
import pcb
import pcb_edit
import preflight
import smoke


class KitTests(unittest.TestCase):
    def setUp(self):
        cache = SOURCE / ".kit-cache" / "tests"
        cache.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix="pcb-test-", dir=cache)
        self.root = Path(self.temp.name)
        self.kit = self.root / "Kit-IA-PCB"
        shutil.copytree(SOURCE, self.kit, ignore=shutil.ignore_patterns(
            ".git", ".kit-cache", "dist", "__pycache__", "*.pdf", ".pcb-local", ".pcb-context"))
        self.patched = patch.object(bootstrap, "KIT", self.kit)
        self.patched.start()

    def tearDown(self):
        self.patched.stop()
        self.temp.cleanup()

    def init(self):
        p = bootstrap.make_plan(self.root, ["codex", "claude", "gemini"])
        p.apply()
        return p

    def edit_fixture(self, two=False):
        self.init()
        hardware = self.root / "hardware"
        hardware.mkdir(exist_ok=True)
        sch = hardware / "unit.kicad_sch"
        board = hardware / "unit.kicad_pcb"
        sch.write_text("old schematic\n", encoding="utf-8")
        board.write_text("old board\n", encoding="utf-8")
        candidates = self.root / ".pcb-local/edit-candidates/case"
        candidates.mkdir(parents=True)
        (candidates / "unit.kicad_sch").write_text("new schematic\n", encoding="utf-8")
        changes = [{"source": ".pcb-local/edit-candidates/case/unit.kicad_sch",
                    "target": "hardware/unit.kicad_sch"}]
        if two:
            (candidates / "unit.kicad_pcb").write_text("new board\n", encoding="utf-8")
            changes.append({"source": ".pcb-local/edit-candidates/case/unit.kicad_pcb",
                            "target": "hardware/unit.kicad_pcb"})
        manifest = candidates / "edit.json"
        common.atomic(manifest, common.json_text({"changes": changes}))
        return pcb_edit.plan(self.root, manifest.relative_to(self.root),
                             "hardware/unit.kicad_sch", "hardware/unit.kicad_pcb")

    def test_kicad_report_summary_is_bounded_and_rejects_missing_groups(self):
        erc = self.root / "erc.json"
        sheets = [{"violations": [{"type": "pin", "severity": "error"},
                                   {"type": "pin", "severity": "warning"}]}]
        common.atomic(erc, common.json_text({"sheets": sheets}))
        self.assertEqual({"total": 2, "byGroup": {"violations": 2},
                          "bySeverity": {"error": 1, "warning": 1},
                          "topTypes": [{"type": "pin", "count": 2}], "moreTypes": 0},
                         pcb.report_summary("erc", erc))
        drc = self.root / "drc.json"
        common.atomic(drc, common.json_text({"violations": [
            {"type": f"rule-{index}", "severity": "error"} for index in range(12)],
            "unconnected_items": [{"type": "unconnected", "severity": "warning"}],
            "schematic_parity": []}))
        result = pcb.report_summary("drc", drc)
        self.assertEqual(13, result["total"])
        self.assertEqual(3, result["moreTypes"])
        self.assertEqual(10, len(result["topTypes"]))
        common.atomic(drc, common.json_text({"violations": []}))
        with self.assertRaisesRegex(ValueError, "unconnected_items"):
            pcb.report_summary("drc", drc)

    @staticmethod
    def edit_inspection(findings=None):
        return {"stable": True, "version": "fixture", "commands": {},
                "findings": findings or {}, "report": "docs/verification/runs/fixture/result.json"}

    def test_kicad_edit_plan_apply_and_restore(self):
        planned = self.edit_fixture(two=True)
        self.assertEqual("old schematic\n", (self.root / "hardware/unit.kicad_sch").read_text())
        self.assertIn("-old schematic", planned["changes"][0]["diffPreview"])
        with patch.object(pcb_edit, "inspect_check", return_value=self.edit_inspection()) as checked:
            applied = pcb_edit.apply(self.root, planned["plan"])
        self.assertEqual("applied", applied["status"])
        self.assertEqual(2, checked.call_count)
        self.assertEqual("new board\n", (self.root / "hardware/unit.kicad_pcb").read_text())
        self.assertEqual("restored", pcb_edit.restore(self.root, planned["plan"])["status"])
        self.assertEqual("old schematic\n", (self.root / "hardware/unit.kicad_sch").read_text())
        self.assertEqual("old board\n", (self.root / "hardware/unit.kicad_pcb").read_text())
        with self.assertRaisesRegex(ValueError, "consumido"):
            pcb_edit.apply(self.root, planned["plan"])

    def test_kicad_edit_creates_a_new_sheet_and_restore_removes_it(self):
        self.edit_fixture()
        candidates = self.root / ".pcb-local/edit-candidates/case"
        (candidates / "alimentacion.kicad_sch").write_text("new sheet\n", encoding="utf-8")
        manifest = candidates / "edit.json"
        common.atomic(manifest, common.json_text({"changes": [
            {"source": ".pcb-local/edit-candidates/case/unit.kicad_sch", "target": "hardware/unit.kicad_sch"},
            {"source": ".pcb-local/edit-candidates/case/alimentacion.kicad_sch", "target": "hardware/alimentacion.kicad_sch"}]}))
        planned = pcb_edit.plan(self.root, manifest.relative_to(self.root),
                                "hardware/unit.kicad_sch", "hardware/unit.kicad_pcb")
        self.assertIsNone(planned["changes"][1]["beforeSha256"])
        with patch.object(pcb_edit, "inspect_check", return_value=self.edit_inspection()):
            pcb_edit.apply(self.root, planned["plan"])
        self.assertEqual("new sheet\n", (self.root / "hardware/alimentacion.kicad_sch").read_text())
        pcb_edit.restore(self.root, planned["plan"])
        self.assertFalse((self.root / "hardware/alimentacion.kicad_sch").exists())
        self.assertEqual("old schematic\n", (self.root / "hardware/unit.kicad_sch").read_text())

    def test_kicad_edit_rejects_changed_source_and_candidate(self):
        planned = self.edit_fixture()
        board = self.root / "hardware/unit.kicad_pcb"
        board.write_text("concurrent\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "hardware cambió"):
            pcb_edit.apply(self.root, planned["plan"])
        self.assertEqual("old schematic\n", (self.root / "hardware/unit.kicad_sch").read_text())
        board.write_text("old board\n", encoding="utf-8")
        (self.root / planned["changes"][0]["source"]).write_text("different\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Candidato"):
            pcb_edit.apply(self.root, planned["plan"])

    def test_kicad_edit_rolls_back_failed_validation_and_mid_write(self):
        planned = self.edit_fixture(two=True)
        with patch.object(pcb_edit, "inspect_check", side_effect=[
                self.edit_inspection({"old": 1}), self.edit_inspection({"old": 1}),
                self.edit_inspection({"old": 1, "new": 1})]):
            with self.assertRaisesRegex(ValueError, "reverted"):
                pcb_edit.apply(self.root, planned["plan"])
        self.assertEqual("old schematic\n", (self.root / "hardware/unit.kicad_sch").read_text())
        self.assertEqual("old board\n", (self.root / "hardware/unit.kicad_pcb").read_text())
        self.assertEqual("reverted", common.read_json(self.root / planned["plan"])["status"])
        planned = pcb_edit.plan(self.root, ".pcb-local/edit-candidates/case/edit.json",
                                "hardware/unit.kicad_sch", "hardware/unit.kicad_pcb")
        original = pcb_edit.replace_bytes
        calls = []
        def fail_second(source, target):
            calls.append(target)
            if len(calls) == 2:
                raise OSError("injected")
            return original(source, target)
        with patch.object(pcb_edit, "replace_bytes", side_effect=fail_second), \
             patch.object(pcb_edit, "inspect_check", return_value=self.edit_inspection()):
            with self.assertRaisesRegex(ValueError, "reverted"):
                pcb_edit.apply(self.root, planned["plan"])
        self.assertEqual("old schematic\n", (self.root / "hardware/unit.kicad_sch").read_text())
        self.assertEqual("old board\n", (self.root / "hardware/unit.kicad_pcb").read_text())

    def test_kicad_edit_allows_unchanged_preexisting_findings(self):
        planned = self.edit_fixture()
        with patch.object(pcb_edit, "inspect_check", side_effect=[
                self.edit_inspection({"existing": 3}), self.edit_inspection({"existing": 3}),
                self.edit_inspection({"existing": 3})]):
            applied = pcb_edit.apply(self.root, planned["plan"])
        self.assertEqual(3, applied["validation"]["baselineFindings"])
        self.assertEqual(3, applied["validation"]["afterFindings"])
        self.assertEqual(0, applied["validation"]["newFindings"])

    def test_kicad_edit_rejects_replaced_violation_even_with_same_count(self):
        planned = self.edit_fixture()
        with patch.object(pcb_edit, "inspect_check", side_effect=[
                self.edit_inspection({"old": 1}), self.edit_inspection({"old": 1}),
                self.edit_inspection({"different": 1})]):
            with self.assertRaisesRegex(ValueError, "reverted"):
                pcb_edit.apply(self.root, planned["plan"])
        self.assertEqual("old schematic\n", (self.root / "hardware/unit.kicad_sch").read_text())

    def test_kicad_edit_rechecks_candidate_after_initial_kicad_run(self):
        planned = self.edit_fixture()
        candidate = self.root / planned["changes"][0]["source"]
        def change_candidate(*_):
            candidate.write_text("changed while checking\n", encoding="utf-8")
            return self.edit_inspection()
        with patch.object(pcb_edit, "inspect_check", side_effect=change_candidate):
            with self.assertRaisesRegex(ValueError, "reverted"):
                pcb_edit.apply(self.root, planned["plan"])
        self.assertEqual("old schematic\n", (self.root / "hardware/unit.kicad_sch").read_text())

    def test_kicad_edit_rejects_unstable_baseline_before_writing(self):
        planned = self.edit_fixture()
        with patch.object(pcb_edit, "inspect_check", side_effect=[
                self.edit_inspection({"old": 1}), self.edit_inspection({"old": 2})]):
            with self.assertRaisesRegex(ValueError, "no son reproducibles"):
                pcb_edit.apply(self.root, planned["plan"])
        self.assertEqual("old schematic\n", (self.root / "hardware/unit.kicad_sch").read_text())
        self.assertFalse((self.root / ".pcb-local/edit-backups" / planned["id"]).exists())
        record = common.read_json(self.root / planned["plan"])
        self.assertEqual("baseline-unstable", record["status"])
        self.assertEqual(2, record["validation"]["secondFindings"])
        with self.assertRaisesRegex(ValueError, "consumido"):
            pcb_edit.apply(self.root, planned["plan"])

    def test_kicad_edit_reads_all_kicad_report_groups(self):
        self.edit_fixture()
        folder = self.root / "docs/verification/runs/fixture"
        folder.mkdir(parents=True)
        erc = {"kicad_version": "10.0.6", "ignored_checks": [], "included_severities": ["error"],
               "sheets": [{"uuid_path": "/sheet", "violations": [{"type": "pin"}]}]}
        drc = {"kicad_version": "10.0.6", "ignored_checks": [], "included_severities": ["error"],
               "violations": [{"type": "clearance"}], "unconnected_items": [{"type": "unconnected"}],
               "schematic_parity": [{"type": "extra_footprint"}]}
        for name, data in (("erc", erc), ("drc", drc)):
            common.atomic(folder / (name + ".json"), common.json_text(data))
        result = {"stable": True, "sources": common.hardware_snapshot(self.root),
                  "kicadVersion": "10.0.6", "report": "docs/verification/runs/fixture/result.json",
                  "checks": {name: {"exitCode": 5, "reportHash": common.digest(folder / (name + ".json")),
                                    "command": ["kicad-cli", name]}
                             for name in ("erc", "drc")}}
        with patch.object(pcb_edit.pcb, "check", return_value=result):
            observed = pcb_edit.inspect_check(self.root, "hardware/unit.kicad_sch", "hardware/unit.kicad_pcb")
        self.assertEqual(4, sum(observed["findings"].values()))
        self.assertEqual("10.0.6", observed["version"])
        drc["schematic_parity"] = None
        common.atomic(folder / "drc.json", common.json_text(drc))
        result["checks"]["drc"]["reportHash"] = common.digest(folder / "drc.json")
        with patch.object(pcb_edit.pcb, "check", return_value=result):
            with self.assertRaisesRegex(ValueError, "schematic_parity"):
                pcb_edit.inspect_check(self.root, "hardware/unit.kicad_sch", "hardware/unit.kicad_pcb")

    def test_kicad_edit_never_restores_over_later_change(self):
        planned = self.edit_fixture()
        with patch.object(pcb_edit, "inspect_check", return_value=self.edit_inspection()):
            pcb_edit.apply(self.root, planned["plan"])
        target = self.root / "hardware/unit.kicad_sch"
        target.write_text("later work\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "cambió después"):
            pcb_edit.restore(self.root, planned["plan"])
        self.assertEqual("later work\n", target.read_text())

    def test_kicad_edit_failed_check_preserves_concurrent_work(self):
        planned = self.edit_fixture()
        target = self.root / "hardware/unit.kicad_sch"
        def concurrent_change(*_):
            if target.read_text(encoding="utf-8") == "new schematic\n":
                target.write_text("external change\n", encoding="utf-8")
            return self.edit_inspection()
        with patch.object(pcb_edit, "inspect_check", side_effect=concurrent_change):
            with self.assertRaisesRegex(ValueError, "no se sobrescribió"):
                pcb_edit.apply(self.root, planned["plan"])
        self.assertEqual("external change\n", target.read_text())
        self.assertEqual("needs-manual-review", common.read_json(self.root / planned["plan"])["status"])

    def test_kicad_edit_records_incomplete_backup_without_writing_hardware(self):
        planned = self.edit_fixture(two=True)
        with patch.object(pcb_edit.shutil, "copy2", side_effect=OSError("backup denied")), \
             patch.object(pcb_edit, "inspect_check", return_value=self.edit_inspection()):
            with self.assertRaisesRegex(ValueError, "Copia previa incompleta"):
                pcb_edit.apply(self.root, planned["plan"])
        self.assertEqual("backup-failed", common.read_json(self.root / planned["plan"])["status"])
        self.assertEqual("old schematic\n", (self.root / "hardware/unit.kicad_sch").read_text())
        self.assertEqual("old board\n", (self.root / "hardware/unit.kicad_pcb").read_text())

    def test_kicad_edit_marks_interrupted_restore_for_manual_review(self):
        planned = self.edit_fixture(two=True)
        with patch.object(pcb_edit, "inspect_check", return_value=self.edit_inspection()):
            pcb_edit.apply(self.root, planned["plan"])
        original = pcb_edit.replace_bytes
        calls = []
        def fail_second(source, target):
            calls.append(target)
            if len(calls) == 2:
                raise OSError("restore denied")
            return original(source, target)
        with patch.object(pcb_edit, "replace_bytes", side_effect=fail_second):
            with self.assertRaisesRegex(OSError, "restore denied"):
                pcb_edit.restore(self.root, planned["plan"])
        self.assertEqual("needs-manual-review", common.read_json(self.root / planned["plan"])["status"])
        self.assertEqual("old schematic\n", (self.root / "hardware/unit.kicad_sch").read_text())
        self.assertEqual("new board\n", (self.root / "hardware/unit.kicad_pcb").read_text())

    def test_kicad_edit_checks_every_backup_before_restoring_any_file(self):
        planned = self.edit_fixture(two=True)
        with patch.object(pcb_edit, "inspect_check", return_value=self.edit_inspection()):
            pcb_edit.apply(self.root, planned["plan"])
        backup = self.root / ".pcb-local/edit-backups" / planned["id"]
        (backup / "hardware/unit.kicad_pcb").write_text("damaged backup\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Copia previa dañada"):
            pcb_edit.restore(self.root, planned["plan"])
        self.assertEqual("new schematic\n", (self.root / "hardware/unit.kicad_sch").read_text())
        self.assertEqual("new board\n", (self.root / "hardware/unit.kicad_pcb").read_text())
        self.assertEqual("needs-manual-review", common.read_json(self.root / planned["plan"])["status"])

    def test_kicad_edit_verifies_restored_bytes_before_reporting_success(self):
        planned = self.edit_fixture(two=True)
        with patch.object(pcb_edit, "inspect_check", return_value=self.edit_inspection()):
            pcb_edit.apply(self.root, planned["plan"])
        original = pcb_edit.replace_bytes
        def changed_after_restore(source, target):
            original(source, target)
            if target.suffix == ".kicad_pcb":
                target.write_text("external work during restore\n", encoding="utf-8")
        with patch.object(pcb_edit, "replace_bytes", side_effect=changed_after_restore):
            with self.assertRaisesRegex(ValueError, "no coincide con las fuentes originales"):
                pcb_edit.restore(self.root, planned["plan"])
        self.assertEqual("external work during restore\n",
                         (self.root / "hardware/unit.kicad_pcb").read_text())
        self.assertEqual("needs-manual-review", common.read_json(self.root / planned["plan"])["status"])

    def test_kicad_edit_rejects_paths_outside_staging_and_hardware(self):
        planned = self.edit_fixture()
        manifest = self.root / ".pcb-local/edit-candidates/case/edit.json"
        for target in ("../outside.kicad_sch", "docs/other.kicad_sch"):
            common.atomic(manifest, common.json_text({"changes": [
                {"source": planned["changes"][0]["source"], "target": target}]}))
            with self.assertRaisesRegex(ValueError, "Ruta no permitida"):
                pcb_edit.plan(self.root, manifest.relative_to(self.root),
                              "hardware/unit.kicad_sch", "hardware/unit.kicad_pcb")

    def test_installer_inspection_is_pure_and_repeated_plan_is_empty(self):
        before = {p.relative_to(self.root) for p in self.root.rglob("*")}
        with patch.object(install.bootstrap, "KIT", self.kit), patch.object(install, "kicad_cli", return_value=None):
            first = install.inspect(self.root, ["codex"])
            self.assertEqual("new", first["mode"])
            self.assertIn(".pcb-kit/project.json", first["fileChanges"])
            self.assertEqual(before, {p.relative_to(self.root) for p in self.root.rglob("*")})
            bootstrap.make_plan(self.root, ["codex"]).apply()
            second = install.inspect(self.root, ["codex"])
            self.assertEqual("existing", second["mode"])
            self.assertEqual([], second["fileChanges"])

    def test_installer_cli_check_in_product_copy(self):
        before = {p.relative_to(self.root) for p in self.root.rglob("*")}
        result = subprocess.run([sys.executable, str(self.kit / "scripts/install.py"), "check",
                                 "--root", str(self.root), "--providers", "codex"],
                                cwd=self.root, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(0, result.returncode, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual("new", report["mode"])
        self.assertNotIn("root", report)
        self.assertEqual(before, {p.relative_to(self.root) for p in self.root.rglob("*")})

    def test_verify_reports_missing_managed_configuration(self):
        bootstrap.make_plan(self.root, ["codex"]).apply()
        missing = self.root / ".codex/config.toml"
        missing.unlink()
        report = install.inspect(self.root, ["codex"])
        self.assertIn(".codex/config.toml", report["fileChanges"])
        self.assertEqual("WARNING", next(item["status"] for item in report["checks"]
                                         if item["name"] == "configurationSync"))
        output = io.StringIO()
        with patch.object(sys, "argv", ["install.py", "verify", "--root", str(self.root),
                                        "--providers", "codex"]), contextlib.redirect_stdout(output):
            self.assertEqual(2, install.main())
        verified = json.loads(output.getvalue())
        self.assertEqual("ERROR", next(item["status"] for item in verified["checks"]
                                       if item["name"] == "configurationSync"))
        self.assertFalse(missing.exists())

    def test_apply_and_repair_report_missing_kicad_as_incomplete(self):
        self.init()
        common.atomic(self.root / ".pcb-local/smoke.json", common.json_text({
            "tools": {name: {"connected": True, "tools": ["fixture"]}
                      for name in ("kicad", "crg", "graphify")}}))
        original_run = subprocess.run
        def launch(command, *args, **kwargs):
            if isinstance(command, list) and str(self.kit / "scripts/bootstrap.py") in command:
                return SimpleNamespace(returncode=0)
            return original_run(command, *args, **kwargs)
        for mode in ("apply", "repair"):
            output = io.StringIO()
            with self.subTest(mode=mode), \
                 patch.object(install, "kicad_cli", return_value=None), \
                 patch.object(install, "uv_executable", return_value=Path("uv")), \
                 patch.object(install.subprocess, "run", side_effect=launch), \
                 patch.object(sys, "argv", ["install.py", mode, "--root", str(self.root), "--providers", "codex,claude,gemini"]), \
                 contextlib.redirect_stdout(output):
                self.assertEqual(2, install.main())
            report = json.loads(output.getvalue())
            self.assertEqual("ERROR", report["status"])
            self.assertEqual("ERROR", next(item["status"] for item in report["checks"] if item["name"] == "kicad"))

    def test_installer_rejects_kicad_version_when_command_failed(self):
        self.init()
        with patch.object(install, "kicad_cli", return_value=Path("kicad-cli")), \
             patch.object(install, "run", return_value=SimpleNamespace(returncode=1, stdout="10.0.6", stderr="failed")):
            report = install.inspect(self.root, ["codex", "claude", "gemini"])
        self.assertEqual("WARNING", next(item["status"] for item in report["checks"] if item["name"] == "kicad"))

    def test_large_kicad_source_can_be_hashed_without_relaxing_context_limit(self):
        board = self.root / "hardware/large.kicad_pcb"
        board.parent.mkdir(parents=True)
        board.write_bytes(b"x" * (2 * 1024 * 1024 + 1))
        self.assertEqual(common.digest(board), common.hardware_snapshot(self.root)["hardware/large.kicad_pcb"])
        with self.assertRaisesRegex(ValueError, "Fuente demasiado grande"):
            common.files_snapshot(self.root, ["hardware"], {".kicad_pcb"})

    def test_first_context_build_keeps_status_map_after_worker(self):
        self.init()
        def fake_worker(command, root, timeout=120):
            Path(command[-1]).write_text("artifact", encoding="utf-8")
            return subprocess.CompletedProcess(command, 0, "", "")
        statuses = ({"crg": {"fresh": False}}, {"graphify": {"fresh": False}},
                    {"crg": {"fresh": True}, "graphify": {"fresh": True}})
        with patch.object(context, "status", side_effect=statuses), \
             patch.object(context, "snapshot", return_value={"files": {}}), \
             patch.object(context, "venv_python", return_value=Path(sys.executable)), \
             patch.object(context, "run", side_effect=fake_worker), \
             patch.object(context, "publish_crg", side_effect=lambda source, output: shutil.copyfile(source, output)), \
             patch.object(context, "artifact_hash", return_value="test"):
            self.assertEqual({"crg": {"fresh": True}, "graphify": {"fresh": True}}, context.build(self.root))

    def test_installer_rejects_kit_as_product_and_preserves_conflict(self):
        with patch.object(install.bootstrap, "KIT", self.kit), patch.object(install, "kicad_cli", return_value=None):
            self.assertEqual("ERROR", install.inspect(self.kit, ["codex"])["status"])
            foreign = self.root / ".agents/skills/pcb-intake/SKILL.md"
            foreign.parent.mkdir(parents=True)
            foreign.write_text("foreign = true\n", encoding="utf-8")
            report = install.inspect(self.root, ["codex"])
            self.assertEqual("ERROR", report["status"])
            self.assertEqual("foreign = true\n", foreign.read_text(encoding="utf-8"))

    def test_installer_reuses_compatible_tools_and_repairs_bad_version(self):
        for name in ("kicad", "crg", "graphify"):
            python = common.venv_python(self.root, name)
            python.parent.mkdir(parents=True, exist_ok=True)
            python.touch()
            spec = common.read_json(self.kit / "kit.json")["tools"][name]
            common.venv_entry(self.root, name, spec["entry"]).touch()
        calls = []
        def fake_run(command, root, timeout=120):
            calls.append([str(x) for x in command])
            name = next((part for part in ("kicad", "crg", "graphify") if part in str(command[0])), "")
            version = common.read_json(self.kit / "kit.json")["tools"].get(name, {}).get("version", "")
            if name == "crg" and "-c" in command:
                version = "0.0.0"
            return SimpleNamespace(returncode=0, stdout=version, stderr="")
        with patch.object(bootstrap.shutil, "which", return_value="uv"), patch.object(bootstrap, "run", side_effect=fake_run):
            bootstrap.install_tools(self.root)
        syncs = [cmd for cmd in calls if len(cmd) > 2 and cmd[1:3] == ["pip", "sync"]]
        self.assertEqual(1, len(syncs))
        self.assertIn("crg.lock", syncs[0][-1])
        calls.clear()
        with patch.object(bootstrap.shutil, "which", return_value="uv"), patch.object(bootstrap, "run", side_effect=fake_run):
            bootstrap.install_tools(self.root, force=True)
        self.assertEqual(3, sum(cmd[1:3] == ["pip", "sync"] for cmd in calls))

    def test_edit_gate_ignores_item_order_in_findings(self):
        a = {"type": "silk_overlap", "items": [{"description": "A", "pos": {"x": 1, "y": 2}, "uuid": "u1"},
                                               {"description": "B", "pos": {"x": 1, "y": 3}, "uuid": "u2"}]}
        b = {"type": "silk_overlap", "items": [{"description": "B", "pos": {"x": 1, "y": 3}, "uuid": "u9"},
                                               {"description": "A", "pos": {"x": 1, "y": 2}, "uuid": "u8"}]}
        self.assertEqual(pcb_edit.stable_issue("violations", a), pcb_edit.stable_issue("violations", b))

    def test_edit_stage_copies_sources_into_candidate_folder(self):
        (self.root / "hardware").mkdir(exist_ok=True)
        (self.root / "hardware" / "a.kicad_pcb").write_text("x", encoding="utf-8")
        (self.root / "hardware" / "notes.txt").write_text("y", encoding="utf-8")
        result = pcb_edit.stage(self.root, "caso")
        self.assertEqual(["a.kicad_pcb"], result["files"])
        self.assertTrue((self.root / ".pcb-local/edit-candidates/caso/a.kicad_pcb").is_file())
        with self.assertRaises(ValueError):
            pcb_edit.stage(self.root, "../fuera")

    def test_edit_stage_preserves_nested_project_and_local_libraries(self):
        files = {"fuente/a.kicad_sch": b"sheet", "fuente/a.kicad_pro": b"project",
                 "fuente/hojas/potencia.kicad_sch": b"child",
                 "fuente/fp-lib-table": b"table", "fuente/sym-lib-table": b"symbols",
                 "fuente/local.pretty/pad.kicad_mod": b"footprint",
                 "fuente/local.kicad_sym": b"library"}
        ignored = ["fuente/production/old.kicad_pcb", "fuente/a-backups/old.kicad_sch",
                   "fuente/.private/old.kicad_sch", "fuente/notes.txt"]
        for relative, content in {**files, **dict.fromkeys(ignored, b"ignored")}.items():
            path = self.root / "hardware" / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        result = pcb_edit.stage(self.root, "nested")
        self.assertEqual(set(files), set(result["files"]))
        for relative, content in files.items():
            self.assertEqual(content, (self.root / result["folder"] / relative).read_bytes())
            self.assertEqual(content, (self.root / "hardware" / relative).read_bytes())
        with self.assertRaises(ValueError):
            pcb_edit.stage(self.root, "nested")

    def test_edit_stage_rejects_linked_source_before_copying(self):
        hardware = self.root / "hardware"
        hardware.mkdir()
        outside = self.root / "outside.kicad_sch"
        outside.write_text("private", encoding="utf-8")
        try:
            (hardware / "linked.kicad_sch").symlink_to(outside)
        except OSError:
            self.skipTest("Crear enlaces requiere permisos en este Windows")
        with self.assertRaises(ValueError):
            pcb_edit.stage(self.root, "linked")
        self.assertFalse((self.root / ".pcb-local/edit-candidates/linked").exists())

    def test_router_install_verifies_checksums_and_exposes_environment(self):
        spec = common.read_json(self.kit / "kit.json")["router"]
        self.assertEqual(25, spec["freerouting"]["javaMajor"])
        self.assertTrue(all(len(item["sha256"]) == 64 for item in spec["jre"].values()))
        self.assertEqual({}, bootstrap.router_env(self.root))
        source = self.root / "source.bin"
        source.write_bytes(b"jar")
        good = bootstrap.hashlib.sha256(b"jar").hexdigest()
        target = self.root / "downloads" / "freerouting.jar"
        with self.assertRaises(ValueError):
            bootstrap.fetch_verified(source.as_uri(), "0" * 64, target)
        self.assertFalse(target.exists())
        self.assertFalse(target.with_name(target.name + ".part").exists())
        bootstrap.fetch_verified(source.as_uri(), good, target)
        self.assertEqual(b"jar", target.read_bytes())
        router = bootstrap.router_dir(self.root)
        java = router / "jre" / "jdk-25" / "bin" / ("java.exe" if os.name == "nt" else "java")
        java.parent.mkdir(parents=True)
        java.touch()
        (router / "freerouting.jar").write_bytes(b"jar")
        env = bootstrap.router_env(self.root)
        self.assertTrue(env["PATH"].startswith(str(java.parent)))
        self.assertEqual(str(router / "freerouting.jar"), env["FREEROUTING_JAR"])

    def test_router_archive_rejects_paths_outside_destination(self):
        archive = self.root / "bad.zip"
        with zipfile.ZipFile(archive, "w") as bundle:
            bundle.writestr("../escape.txt", "x")
        with self.assertRaises(ValueError):
            bootstrap.extract_archive(archive, self.root / "out")
        self.assertFalse((self.root / "escape.txt").exists())

    def test_installer_resumes_dependency_failure_without_overwriting_configuration(self):
        personal = self.root / ".mcp.json"
        original = '{"mcpServers":{"personal":{"command":"my-server"}}}\n'
        personal.write_text(original, encoding="utf-8")
        specifications = common.read_json(self.kit / "kit.json")["tools"]
        installed, syncs = set(), []
        fail_once = True
        def fake_run(command, root, timeout=120):
            nonlocal fail_once
            args = [str(value) for value in command]
            if len(args) > 2 and args[1] == "venv":
                folder = Path(args[-1])
                python = folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
                python.parent.mkdir(parents=True, exist_ok=True)
                python.touch()
            elif args[1:3] == ["pip", "sync"]:
                name = Path(args[-1]).stem
                syncs.append(name)
                if name == "crg" and fail_once:
                    fail_once = False
                    return SimpleNamespace(returncode=1, stdout="", stderr="injected offline failure")
                installed.add(name)
                common.venv_entry(root, name, specifications[name]["entry"]).touch()
            elif "-c" in args:
                name = next(name for name in specifications if str(common.venv_python(root, name)) == args[0])
                return SimpleNamespace(returncode=0 if name in installed else 1,
                                       stdout=specifications[name]["version"] if name in installed else "", stderr="")
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        argv = ["bootstrap.py", "init", "--root", str(self.root), "--providers", "claude", "--install"]
        with patch.object(sys, "argv", argv), patch.object(bootstrap, "uv_executable", return_value=Path("uv")), \
             patch.object(bootstrap, "install_router", return_value=False), \
             patch.object(bootstrap, "run", side_effect=fake_run), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(2, bootstrap.main())
            self.assertEqual(original, personal.read_text(encoding="utf-8"))
            self.assertFalse((self.root / ".pcb-kit/project.json").exists())
            self.assertEqual(0, bootstrap.main())
        self.assertEqual(["kicad", "crg", "crg", "graphify"], syncs)
        self.assertEqual("my-server", common.read_json(personal)["mcpServers"]["personal"]["command"])
        self.assertFalse((self.root / ".git").exists())
        self.assertEqual({}, bootstrap.make_plan(self.root, ["claude"]).files)

    def test_installer_preserves_user_edit_made_while_dependencies_install(self):
        personal = self.root / ".mcp.json"
        personal.write_text('{"mcpServers":{"personal":{"command":"before"}}}\n', encoding="utf-8")
        changed = '{"mcpServers":{"personal":{"command":"edited-during-download"}}}\n'
        def dependencies(*args, **kwargs):
            personal.write_text(changed, encoding="utf-8")
        argv = ["bootstrap.py", "init", "--root", str(self.root), "--providers", "claude", "--install"]
        error = io.StringIO()
        with patch.object(sys, "argv", argv), patch.object(bootstrap, "install_tools", side_effect=dependencies), \
             patch.object(bootstrap, "install_router", return_value=False), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(error):
            self.assertEqual(2, bootstrap.main())
        self.assertIn("cambió desde el plan", error.getvalue())
        self.assertEqual(changed, personal.read_text(encoding="utf-8"))
        self.assertFalse((self.root / ".pcb-kit/project.json").exists())
        self.assertFalse((self.root / ".pcb-local/install-manifest.json").exists())
        self.assertFalse((self.root / ".pcb-local/install.lock").exists())

    def test_installer_rejects_plan_after_another_installer_changed_manifest(self):
        first = bootstrap.make_plan(self.root, ["codex"])
        stale = bootstrap.make_plan(self.root, ["claude"])
        first.apply()
        before = (self.root / ".pcb-local/install-manifest.json").read_bytes()
        with self.assertRaisesRegex(ValueError, "install-manifest.json cambió desde el plan"):
            stale.apply()
        self.assertEqual(before, (self.root / ".pcb-local/install-manifest.json").read_bytes())
        self.assertFalse((self.root / ".mcp.json").exists())

    def test_installer_does_not_remove_an_existing_writer_lock(self):
        plan = bootstrap.make_plan(self.root, ["codex"])
        guard = self.root / ".pcb-local/install.lock"
        guard.parent.mkdir(parents=True)
        guard.write_text("other writer", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Otra configuración"):
            plan.apply()
        self.assertEqual("other writer", guard.read_text())
        self.assertFalse((self.root / ".pcb-kit/project.json").exists())

    def test_installer_can_resume_file_write_failure_without_losing_ownership(self):
        plan = bootstrap.make_plan(self.root, ["codex"])
        original = bootstrap.atomic
        written_skills = []
        def fail_next_skill(path, text):
            path = Path(path)
            if path.name == "SKILL.md":
                if written_skills:
                    raise PermissionError("injected file write denial")
                written_skills.append(path.relative_to(self.root).as_posix())
            return original(path, text)
        with patch.object(bootstrap, "atomic", side_effect=fail_next_skill):
            with self.assertRaisesRegex(PermissionError, "injected file write denial"):
                plan.apply()
        self.assertTrue(written_skills)
        partial = common.read_json(self.root / ".pcb-local/install-manifest.json", {"files": {}})
        self.assertIn(written_skills[0], partial["files"])
        resumed = bootstrap.make_plan(self.root, ["codex"])
        resumed.apply()
        complete = common.read_json(self.root / ".pcb-local/install-manifest.json")
        self.assertTrue(set(plan.files).issubset(complete["files"]))
        relative = Path(written_skills[0]).relative_to(".agents/skills")
        source = self.kit / "skills" / relative
        source.write_text(source.read_text(encoding="utf-8") + "\nCambio de prueba.\n", encoding="utf-8")
        next_plan = bootstrap.make_plan(self.root, ["codex"])
        self.assertIn(written_skills[0], next_plan.files)

    def test_mcp_smoke_reports_timeout_type_and_continues_with_other_servers(self):
        self.init()
        observed = []
        async def fake_probe(root, name, spec):
            observed.append(name)
            if name == "crg":
                raise TimeoutError()
            return {"connected": True, "tools": ["fixture"]}
        with patch.object(smoke, "probe", side_effect=fake_probe), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(2, asyncio.run(smoke.smoke(self.root)))
        result = common.read_json(self.root / ".pcb-local/smoke.json")
        self.assertEqual(["kicad", "crg", "graphify"], observed)
        self.assertEqual("TimeoutError", result["tools"]["crg"]["errorType"])
        self.assertEqual("TimeoutError", result["tools"]["crg"]["error"])
        self.assertEqual(45, result["tools"]["crg"]["timeoutSeconds"])
        self.assertTrue(result["tools"]["graphify"]["connected"])

    @unittest.skipUnless(os.name == "nt", "Windows uv discovery")
    def test_installer_finds_existing_winget_uv_outside_path(self):
        link = self.root / "Microsoft/WinGet/Links/uv.exe"
        link.parent.mkdir(parents=True)
        link.touch()
        with patch.object(common.shutil, "which", return_value=None), \
             patch.dict(os.environ, {"LOCALAPPDATA": str(self.root), "USERPROFILE": str(self.root)}):
            self.assertEqual(link, common.uv_executable())

    def test_dry_run_is_pure(self):
        before = {p.relative_to(self.root) for p in self.root.rglob("*")}
        self.assertTrue(bootstrap.make_plan(self.root, ["codex", "claude", "gemini"]).files)
        self.assertEqual(before, {p.relative_to(self.root) for p in self.root.rglob("*")})

    @unittest.skipUnless(os.name == "nt", "Windows console selector")
    def test_console_agent_selection(self):
        self.init()
        launchers = self.root / "CLI con espacios"
        launchers.mkdir()
        capture = self.root / "agent.txt"
        for name in ("codex", "claude", "gemini"):
            (launchers / f"{name}.cmd").write_text(
                f'@echo off\necho {name}> "%PCB_TEST_CAPTURE%"\n'
                'cd>> "%PCB_TEST_CAPTURE%"\necho %*>> "%PCB_TEST_CAPTURE%"\nexit /b 0\n',
                encoding="ascii")
        env = {**os.environ, "PATH": str(launchers) + os.pathsep + str(Path(os.environ["SystemRoot"]) / "System32"),
               "PCB_TEST_CAPTURE": str(capture)}
        powershell = str(Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe")
        command = [powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                   str(self.kit / "scripts/select-agent.ps1"), "-ProjectRoot", str(self.root)]
        for number, name in enumerate(("codex", "claude", "gemini"), 1):
            result = subprocess.run(command, input=f"invalido\n{number}\n", text=True,
                                    capture_output=True, env=env, timeout=30)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            lines = capture.read_text().splitlines()
            self.assertEqual(name, lines[0])
            self.assertEqual(str(self.root), lines[1])
            self.assertIn("retoma el proyecto", lines[2])
            self.assertEqual(name == "gemini", lines[2].startswith("-i "))
            self.assertIn("1. Codex (OpenAI)", result.stdout)
            self.assertIn("2. Claude Code (Anthropic)", result.stdout)
            self.assertIn("3. Gemini CLI (Google)", result.stdout)
            self.assertNotIn(str(launchers), result.stdout)
        capture.unlink()
        for answer in ("0\n", "\n"):
            result = subprocess.run(command, input=answer, text=True, capture_output=True, env=env, timeout=30)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertFalse(capture.exists())
        # Installed but unconfigured clients must not be launched.
        cfg = common.read_json(self.root / ".pcb-kit/project.json")
        cfg["providers"] = []
        common.atomic(self.root / ".pcb-kit/project.json", common.json_text(cfg))
        result = subprocess.run(command, input="", text=True, capture_output=True, env=env, timeout=30)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("no configurado", result.stdout)
        self.assertNotIn("Abrir la guia", result.stdout)
        self.assertFalse(capture.exists())
        # Redirected input must finish without asking or opening the guide.
        env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
        result = subprocess.run(command, input="", text=True, capture_output=True, env=env, timeout=30)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("No se encontro una aplicacion", result.stdout)
        self.assertNotIn("Abrir la guia", result.stdout)

    @unittest.skipUnless(os.name == "nt", "Windows installation guide")
    def test_installation_guide_requires_choice(self):
        # Load the production helper through its AST. Mock only user input and the
        # browser launch, so this test never opens the user's browser.
        powershell = str(Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe")
        harness = self.root / "guide-test.ps1"
        harness.write_text('''param([string]$Selector, [string]$KitRoot, [string]$Answers, [string]$Capture, [switch]$FailOpen)
$ErrorActionPreference = "Stop"
$tokens = $null; $errors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($Selector, [ref]$tokens, [ref]$errors)
if ($errors.Count) { throw "Selector parse error" }
$helper = $ast.Find({param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq "Offer-InstallationGuide"}, $true)
. ([scriptblock]::Create($helper.Extent.Text))
$script:answersQueue = [Collections.Generic.Queue[string]]::new()
foreach ($answer in $Answers.Split(',')) { $script:answersQueue.Enqueue($answer) }
function Read-Host { param($Prompt) if (-not $script:answersQueue.Count) { throw "Unexpected question" }; return $script:answersQueue.Dequeue() }
function Start-Process { param($FilePath, $ErrorAction) if ($FailOpen) { throw "Browser unavailable" }; Set-Content -LiteralPath $Capture -Value $FilePath -Encoding UTF8 }
Offer-InstallationGuide -KitRoot $KitRoot
''', encoding="ascii")
        capture = self.root / "opened-guide.txt"
        command = [powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(harness),
                   "-Selector", str(self.kit / "scripts/select-agent.ps1"),
                   "-KitRoot", str(self.kit), "-Capture", str(capture)]
        for answers in ("0", ""):
            result = subprocess.run(command + ["-Answers", answers], text=True, capture_output=True, timeout=30)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertFalse(capture.exists())
            self.assertIn("INICIAR.cmd otra vez", result.stdout)
        result = subprocess.run(command + ["-Answers", "invalido,1"], text=True, capture_output=True, timeout=30)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual((self.kit / "README.html").as_uri() + "#instalar-tu-agente",
                         capture.read_text(encoding="utf-8-sig").strip())
        self.assertIn("Escribi 1", result.stdout)
        capture.unlink()
        result = subprocess.run(command + ["-Answers", "1", "-FailOpen"], text=True, capture_output=True, timeout=30)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertFalse(capture.exists())
        self.assertIn("Hace doble clic en README.html", result.stdout)
        (self.kit / "README.html").unlink()
        result = subprocess.run(command + ["-Answers", ""], text=True, capture_output=True, timeout=30)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertFalse(capture.exists())
        self.assertIn("Consulta README.md", result.stdout)

    @unittest.skipUnless(os.name == "nt", "Windows console selector")
    def test_console_agent_failure_and_wrong_kit(self):
        self.init()
        launchers = self.root / "fake-cli"
        launchers.mkdir()
        (launchers / "codex.cmd").write_text("@exit /b 9\n", encoding="ascii")
        env = {**os.environ, "PATH": str(launchers) + os.pathsep + str(Path(os.environ["SystemRoot"]) / "System32")}
        powershell = str(Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe")
        command = [powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                   str(self.kit / "scripts/select-agent.ps1"), "-ProjectRoot", str(self.root)]
        result = subprocess.run(command, input="1\n", text=True, capture_output=True, env=env, timeout=30)
        self.assertEqual(9, result.returncode, result.stderr)
        self.assertTrue((self.root / ".pcb-kit/project.json").exists())
        cfg = common.read_json(self.root / ".pcb-kit/project.json")
        cfg["kitPath"] = "."
        common.atomic(self.root / ".pcb-kit/project.json", common.json_text(cfg))
        result = subprocess.run(command, input="1\n", text=True, capture_output=True, env=env, timeout=30)
        self.assertNotEqual(0, result.returncode)

    @unittest.skipUnless(os.name == "nt", "Windows initializer")
    def test_powershell_initializer_in_product_copy(self):
        self.init()
        powershell = str(Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe")
        command = [powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                   str(self.kit / "iniciar.ps1"), "-ProjectRoot", str(self.root)]
        # Keep the existing product and use a real bootstrap dry-run/SkipInstall.
        req = self.root / "docs/project/requirements.json"
        req.write_text('{"name":"Mi producto","userDecisions":[1]}', encoding="utf-8")
        before = {p.relative_to(self.root): common.digest(p) for p in self.root.rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts}
        result = subprocess.run(command + ["-DryRun"], capture_output=True, text=True,
                                encoding="utf-8", timeout=60)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        after = {p.relative_to(self.root): common.digest(p) for p in self.root.rglob("*")
                 if p.is_file() and "__pycache__" not in p.parts}
        self.assertEqual(before, after)
        result = subprocess.run(command + ["-SkipInstall", "-NoAgent"], capture_output=True,
                                text=True, encoding="utf-8", timeout=60)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertNotIn("En que aplicacion", result.stdout)
        self.assertEqual("Mi producto", common.read_json(req)["name"])
        # A failing setup must preserve its exit code and never offer an agent.
        fake_bin = self.root / "fake-bin"
        fake_bin.mkdir()
        (fake_bin / "uv.cmd").write_text("@exit /b 7\n", encoding="ascii")
        env = {**os.environ, "PATH": str(fake_bin) + os.pathsep + os.environ["PATH"]}
        result = subprocess.run(command + ["-NoAgent"], capture_output=True, text=True,
                                encoding="utf-8", env=env, timeout=30)
        self.assertEqual(7, result.returncode, result.stderr)
        self.assertNotIn("En que aplicacion", result.stdout)

    def test_repeatable_and_documents_survive(self):
        self.init()
        req = self.root / "docs/project/requirements.json"
        req.write_text('{"schemaVersion":1,"name":"Mi producto","userDecisions":[1]}', encoding="utf-8")
        self.assertEqual({}, bootstrap.make_plan(self.root, ["codex", "claude", "gemini"]).files)
        self.assertEqual("Mi producto", common.read_json(req)["name"])

    def test_foreign_configuration_survives(self):
        (self.root / ".claude").mkdir()
        (self.root / ".codex").mkdir()
        other = {"command": "existing", "args": ["x"]}
        common.atomic(self.root / ".mcp.json", common.json_text({"mcpServers": {"other": other}}))
        common.atomic(self.root / ".claude/settings.json", common.json_text({
            "permissions": {"deny": ["Bash(rm *)"]},
            "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "original"}]}]}}))
        common.atomic(self.root / ".codex/config.toml", 'model = "selected"\n[agents]\nmax_threads = 1\n')
        self.init()
        self.assertEqual(other, common.read_json(self.root / ".mcp.json")["mcpServers"]["other"])
        cfg = common.read_json(self.root / ".claude/settings.json")
        self.assertEqual(["Bash(rm *)"], cfg["permissions"]["deny"])
        self.assertEqual("original", cfg["hooks"]["SessionStart"][0]["hooks"][0]["command"])
        codex = tomllib.loads((self.root / ".codex/config.toml").read_text())
        self.assertEqual("selected", codex["model"])
        self.assertEqual(1, codex["agents"]["max_threads"])

    def test_conflicting_mcp_is_not_replaced(self):
        common.atomic(self.root / ".mcp.json", '{"mcpServers":{"pcb-kicad":{"command":"mine"}}}')
        with self.assertRaises(ValueError):
            bootstrap.make_plan(self.root, ["claude"])
        self.assertEqual("mine", common.read_json(self.root / ".mcp.json")["mcpServers"]["pcb-kicad"]["command"])

    def test_edited_skill_is_not_replaced(self):
        self.init()
        skill = self.root / ".agents/skills/pcb-intake/SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "\nPersonalización\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            bootstrap.make_plan(self.root, ["codex"])

    def test_path_confinement_and_symlinks(self):
        with self.assertRaises(ValueError):
            common.inside(self.root, "../outside")
        other = self.root.parent / ("pcb-outside-" + self.root.name)
        other.mkdir()
        try:
            try:
                (self.root / "escape").symlink_to(other, target_is_directory=True)
            except OSError:
                self.skipTest("El sistema no permite symlinks.")
            with self.assertRaises(ValueError):
                common.inside(self.root, "escape/file.json")
        finally:
            other.rmdir()

    def test_restore_preserves_bytes_and_rejects_later_edits(self):
        original = b'{"mcpServers":{"other":{"command":"mine"}}}\r\n'
        (self.root / ".mcp.json").write_bytes(original)
        self.init()
        with contextlib.redirect_stdout(io.StringIO()):
            bootstrap.restore(self.root, execute=True)
        self.assertEqual(original, (self.root / ".mcp.json").read_bytes())
        self.assertFalse((self.root / ".pcb-kit/project.json").exists())
        self.init()
        (self.root / "AGENTS.md").write_text("edited", encoding="utf-8")
        with self.assertRaises(ValueError):
            bootstrap.restore(self.root, execute=True)
        self.assertEqual("edited", (self.root / "AGENTS.md").read_text())

    def test_hooks_require_closeout_without_loop(self):
        self.init()
        hooks.handle(self.root, "codex", "UserPromptSubmit", {"session_id": "x", "prompt": "Producto"})
        self.assertEqual("block", hooks.handle(self.root, "codex", "Stop", {"session_id": "x"})["decision"])
        self.assertEqual({}, hooks.handle(self.root, "codex", "Stop", {"session_id": "x", "stop_hook_active": True}))
        journal.close(self.root, "Esperando alimentación", "Preguntar fuente", "Sin diseño", "waiting_for_user")
        self.assertEqual({}, hooks.handle(self.root, "codex", "Stop", {"session_id": "x"}))
        self.assertTrue(list((self.root / "docs/sessions").glob("*.json")))
        hooks.handle(self.root, "codex", "UserPromptSubmit", {"session_id": "x", "prompt": "Segundo pedido"})
        self.assertEqual("block", hooks.handle(self.root, "codex", "Stop", {"session_id": "x"})["decision"])

    def test_hardware_query_is_bounded_and_rejects_stale_graph(self):
        self.init()
        common.atomic(self.root / "hardware/a.kicad_sch", "fixture")
        graph = {"sources": common.hardware_snapshot(self.root), "schematic": "hardware/a.kicad_sch",
                 "authority": "fixture",
                 "components": [{"ref": f"U{i}", "value": "fixture"} for i in range(100)],
                 "nets": [{"name": "VCC", "pins": [{"ref": f"U{i}", "pin": "1"} for i in range(100)]}]}
        common.atomic(self.root / ".pcb-context/pcb-graph.json", common.json_text(graph))
        result = pcb.query(self.root, component="U99")
        self.assertLessEqual(len(result["nets"][0]["pins"]), 12)
        self.assertEqual(88, result["nets"][0]["morePins"])
        self.assertTrue(any(p["ref"] == "U99" for p in result["nets"][0]["pins"]))
        common.atomic(self.root / "hardware/a.kicad_sch", "changed")
        with self.assertRaises(ValueError):
            pcb.query(self.root, component="U99")

    def test_context_invalidation(self):
        self.init()
        for tool, rel in context.OUT.items():
            output = self.root / rel
            if tool == "crg":
                output.parent.mkdir(parents=True, exist_ok=True)
                with contextlib.closing(sqlite3.connect(output)) as db:
                    db.execute("CREATE TABLE sources(name TEXT)")
                    db.commit()
            else:
                common.atomic(output, "{}")
            common.atomic(output.parent / "provenance.json", common.json_text(
                {"snapshot": context.snapshot(self.root, self.kit, tool), "artifactHash": context.artifact_hash(tool, output)}))
        self.assertTrue(all(x["fresh"] for x in context.status(self.root).values()))
        with patch.object(context, "run") as worker, \
                patch.object(context, "snapshot", wraps=context.snapshot) as snapshots:
            self.assertTrue(all(x["fresh"] for x in context.build(self.root).values()))
        worker.assert_not_called()
        self.assertEqual(len(context.OUT), snapshots.call_count)
        common.atomic(self.root / "firmware/new.py", "def new(): return 1\n")
        self.assertTrue(all(not x["fresh"] for x in context.status(self.root).values()))
        with self.assertRaises(ValueError):  # stale indexes are rebuilt (here: no tools installed), never reused
            context.build(self.root)

    def test_private_corpus_is_excluded(self):
        self.init()
        common.atomic(self.root / "docs/private/customer.md", "private")
        common.atomic(self.root / "docs/sources/licensed/norm.md", "licensed")
        common.atomic(self.root / "firmware/credential.py", "secret")
        files = context.snapshot(self.root, self.kit, "graphify")["files"]
        self.assertFalse(any("private/" in p or "licensed/" in p or "credential" in p for p in files))

    def test_release_requires_supplier_and_successful_checks(self):
        self.init()
        with self.assertRaises(ValueError):
            pcb.release(self.root, "hardware/a.kicad_sch", "hardware/a.kicad_pcb", "docs/manufacturing/supplier.json")
        common.atomic(self.root / "docs/manufacturing/supplier.json", common.json_text({
            "name": "Chosen", "sourceUrl": "https://example.test/capabilities",
            "verifiedAt": "2026-10-07", "projectApproved": True, "gerberLayers": ["F.Cu", "Edge.Cuts"]}))
        with patch.object(pcb, "check", return_value={"passed": False}):
            with self.assertRaises(ValueError):
                pcb.release(self.root, "hardware/a.kicad_sch", "hardware/a.kicad_pcb", "docs/manufacturing/supplier.json")
        self.assertFalse((self.root / "releases").exists())

    def test_all_clients_preserve_existing_servers_and_reinstall(self):
        common.atomic(self.root / ".vscode/mcp.json", '{"servers":{"other":{"command":"mine"}}}')
        common.atomic(self.root / ".cursor/hooks.json",
                      '{"version":1,"hooks":{"beforeSubmitPrompt":[{"command":"original"}]}}')
        p = bootstrap.make_plan(self.root, ["all"])
        p.apply()
        self.assertEqual("mine", common.read_json(self.root / ".vscode/mcp.json")["servers"]["other"]["command"])
        self.assertEqual("original", common.read_json(self.root / ".cursor/hooks.json")["hooks"]["beforeSubmitPrompt"][0]["command"])
        self.assertEqual({}, bootstrap.make_plan(self.root, ["all"]).files)
        self.assertTrue((self.root / ".github/agents/pcb-revision.agent.md").is_file())
        for rel in (".github/agents/pcb-exploracion.agent.md", ".cursor/agents/pcb-investigacion.md"):
            self.assertTrue((self.root / rel).is_file(), rel)
        self.assertTrue((self.root / ".cursor/agents/pcb-revision.md").is_file())
        self.assertTrue((self.root / ".opencode/plugins/pcb-preflight.js").is_file())

    def test_manufacturer_protocol_templates(self):
        self.init()
        self.assertTrue((self.root / "docs/manufacturing/ALTERNATIVES.md").is_file())
        supplier = common.read_json(self.root / "docs/manufacturing/supplier.json")
        self.assertEqual({"fabrication", "assembly", "componentSourcing"}, set(supplier["services"]))
        self.assertIs(supplier["projectApproved"], False)
        self.assertIn("language", supplier["contact"])
        self.assertIn("surfaceFinish", supplier["request"]["specs"])
        self.assertIn("authorizedSha256", supplier["request"]["order"])
        self.assertIn("releases/*-mail-*/", (self.root / ".gitignore").read_text(encoding="utf-8"))
        # The reviewer must not be pinned to a model the downloader's account may lack.
        self.assertEqual("gpt-6.1-sol", common.read_json(self.root / ".pcb-kit/models.json")["roles"]["revision"]["codex"]["model"])
        design = (self.root / ".claude/skills/pcb-design/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("supplier.json", design)
        self.assertIn("ALTERNATIVES.md", design)

    SUPPLIER = {
        "name": "Chosen", "sourceUrl": "https://example.test/capabilities", "verifiedAt": "2026-10-07",
        "projectApproved": True, "gerberLayers": ["F.Cu", "B.Cu", "Edge.Cuts"], "quantity": 25,
        "services": {"fabrication": True, "assembly": False, "componentSourcing": False},
        "contact": {"email": "ventas@example.test", "emailSource": "https://example.test/contact",
                    "language": "zh", "languageSource": "usuario"},
        "request": {"boardName": "Destellador Ñ", "shipTo": "Córdoba, Argentina", "specs": {
            "layers": 2, "dimensionsMm": "40 x 30", "thicknessMm": 1.6, "material": "FR-4", "copper": "1 oz",
            "surfaceFinish": "HASL lead-free", "solderMask": "green", "silkscreen": "white"}}}

    def candidate(self, supplier):
        self.init()
        common.atomic(self.root / "docs/manufacturing/supplier.json", common.json_text(supplier))
        folder = self.root / "releases/20261010T120000000000Z-candidate"
        files = {"gerbers/a-F_Cu.gtl": "G04 cu*", "gerbers/a-Edge_Cuts.gm1": "G04 edge*",
                 "drill/a-PTH.drl": "M48 pth", "drill/a-NPTH.drl": "M48 npth", "schematic.pdf": "%PDF",
                 "bom.csv": '"Reference","Value","MPN"\n"R1","1k","X1"\n',
                 "positions.csv": "Ref,Val,Package,PosX,PosY,Rot,Side\nR1,1k,R_0603,1,2,90,top\n",
                 "gerbers.log": "C:/Users/someone/kicad", "supplier.json": common.json_text(supplier),
                 "verification/result.json": '{"git": {"dirty": " M secreto.txt"}}', "README.md": "No enviado"}
        for rel, text in files.items():
            common.atomic(folder / rel, text)
        common.atomic(folder / "manifest.json", common.json_text({
            "schemaVersion": 1, "status": "candidate-not-sent", "supplier": supplier["name"],
            "sources": common.hardware_snapshot(self.root),
            "files": {rel: common.digest(folder / rel) for rel in files},
            "commands": [{"command": ["C:/Users/someone/kicad-cli.exe"]}]}))
        return folder

    def test_mail_draft_sends_nothing_and_minimizes_content(self):
        folder = self.candidate(self.SUPPLIER)
        result = mailpack.draft(self.root, "releases/" + folder.name, sender={"name": "Ana Pérez"})
        out = self.root / result["folder"]
        self.assertEqual("draft-not-sent", common.read_json(out / "mail-manifest.json")["status"])
        self.assertEqual([], result["problems"])
        self.assertRegex(result["attachment"], "^destellador-n-20261010T120000-[0-9a-f]{8}[.]zip$")
        with zipfile.ZipFile(out / result["attachment"]) as archive:
            names = set(archive.namelist())
            content = b"".join(archive.read(n) for n in names)
        self.assertEqual({"gerbers/a-F_Cu.gtl", "gerbers/a-Edge_Cuts.gm1", "drill/a-PTH.drl",
                          "drill/a-NPTH.drl", "README.txt", "SHA256SUMS.txt"}, names)
        self.assertNotIn(b"Users", content)
        self.assertNotIn(b"secreto", content)
        for lang in ("es", "en"):
            text = (out / f"email.{lang}.txt").read_text(encoding="utf-8")
            for fact in (result["attachment"], result["sha256"], "25", "HASL lead-free", "40 x 30", "Ana Pérez"):
                self.assertIn(fact, text)
            self.assertNotIn("[PEND", text)
        self.assertIn("Solicitud de cotización", (out / "email.es.txt").read_text(encoding="utf-8"))
        self.assertIn("not a purchase order", (out / "email.en.txt").read_text(encoding="utf-8"))
        # The supplier language cannot be translated offline: the pack is not ready until the agent does it.
        self.assertFalse(result["complete"])
        self.assertEqual("pending-translation", result["languages"]["zh"])
        self.assertFalse(mailpack.verify(self.root, result["folder"])["passed"])
        english = (out / "email.en.txt").read_text(encoding="utf-8")
        facts = common.read_json(out / "mail-manifest.json")["facts"]
        translated = ("您好\n" + "\n".join(facts["identifiers"]) + "\n" +
                      "\n".join("数据:" + value for value in facts["values"]) + "\n如有差异,以英文版本为准。\n\n")
        for wrong in ("您好 25 2 1.6 FR-4\n",                                  # no English reference
                      "您好\n如有差异,以英文版本为准。\n\n" + english,           # nothing kept by the translation
                      translated.replace("数据:25", "数据:250") + english,    # wrong quantity, right English
                      translated.replace("数据:2\n", "数据:4\n") + english):  # wrong layer count
            common.atomic(out / "email.zh.txt", wrong)
            self.assertFalse(mailpack.verify(self.root, result["folder"])["passed"], wrong[:30])
        common.atomic(out / "email.zh.txt", translated + english)
        self.assertTrue(mailpack.verify(self.root, result["folder"])["passed"])
        again = mailpack.draft(self.root, "releases/" + folder.name, sender={"name": "Ana Pérez"})
        self.assertEqual(result["sha256"], again["sha256"])  # reproducible attachment
        common.atomic(folder / "gerbers/a-F_Cu.gtl", "changed")
        with self.assertRaises(ValueError):
            mailpack.draft(self.root, "releases/" + folder.name)

    def test_mail_draft_gates_approval_assembly_and_missing_data(self):
        folder = self.candidate({**self.SUPPLIER, "projectApproved": False})
        with self.assertRaises(ValueError):
            mailpack.draft(self.root, "releases/" + folder.name)
        supplier = {**self.SUPPLIER, "quantity": None, "contact": {"language": "en", "languageSource": "usuario"},
                    "services": {"fabrication": True, "assembly": True, "componentSourcing": False}}
        common.atomic(self.root / "docs/manufacturing/supplier.json", common.json_text(supplier))
        result = mailpack.draft(self.root, "releases/" + folder.name)
        out = self.root / result["folder"]
        self.assertEqual({"es": "generated", "en": "generated"}, result["languages"])
        self.assertFalse(result["complete"])
        self.assertIn("[PENDING: quantity]", (out / "email.en.txt").read_text(encoding="utf-8"))
        self.assertIn(mailpack.ASK["quantity"], result["askUser"])  # plain question for the person
        self.assertNotIn("quantity", result["completeYourself"])
        self.assertIn("[PENDIENTE: contact.email]", (out / "email.es.txt").read_text(encoding="utf-8"))
        self.assertTrue(any("BOM" in p for p in result["problems"]))
        with zipfile.ZipFile(out / result["attachment"]) as archive:
            self.assertNotIn("bom.csv", archive.namelist())
        self.assertFalse(mailpack.verify(self.root, result["folder"])["passed"])
        supplier.update(bomMapping={"Reference": "Designator", "MPN": "Part #"},
                        positionMapping={"Ref": "Designator", "PosX": "Mid X", "PosY": "Mid Y",
                                         "Rot": "Rotation", "Side": "Layer"})
        common.atomic(self.root / "docs/manufacturing/supplier.json", common.json_text(supplier))
        result = mailpack.draft(self.root, "releases/" + folder.name, include_schematic=True)
        with zipfile.ZipFile(self.root / result["folder"] / result["attachment"]) as archive:
            self.assertEqual("Designator,Part #\nR1,X1\n", archive.read("bom.csv").decode("utf-8"))
            self.assertTrue(archive.read("positions.csv").decode("utf-8").startswith(
                "Designator,Mid X,Mid Y,Rotation,Layer\n"))
            self.assertIn("schematic.pdf", archive.namelist())
        # A product initialized before contact/request existed degrades to pending data, not to an error.
        bare = {k: self.SUPPLIER[k] for k in ("name", "sourceUrl", "verifiedAt", "projectApproved", "gerberLayers")}
        common.atomic(self.root / "docs/manufacturing/supplier.json", common.json_text(bare))
        result = mailpack.draft(self.root, "releases/" + folder.name)
        self.assertFalse(result["passed"])
        self.assertIn("request.specs.layers", result["completeYourself"])  # the agent knows it
        self.assertIn("[PENDIENTE: request.specs.layers]",
                      (self.root / result["folder"] / "email.es.txt").read_text(encoding="utf-8"))
        # The stated layer count must match the copper layers actually exported in the candidate.
        specs = {**self.SUPPLIER["request"]["specs"], "layers": 4}
        common.atomic(self.root / "docs/manufacturing/supplier.json", common.json_text(
            {**self.SUPPLIER, "request": {**self.SUPPLIER["request"], "specs": specs}}))
        result = mailpack.draft(self.root, "releases/" + folder.name, sender={"name": "Ana Pérez"})
        self.assertTrue(any("capas de cobre" in p for p in result["problems"]))

    def test_purchase_order_needs_the_quote_and_an_authorization_for_the_same_files(self):
        base = {**self.SUPPLIER, "contact": {**self.SUPPLIER["contact"], "language": "en"}}
        folder = self.candidate(base)
        candidate = "releases/" + folder.name
        quote = mailpack.draft(self.root, candidate, sender={"name": "Ana Pérez"})
        self.assertTrue(quote["complete"])
        sender = {"name": "Ana Pérez", "address": "Av. Siempre Viva 742\n5000 Córdoba\nArgentina"}
        result = mailpack.draft(self.root, candidate, sender=sender, purpose="order")  # nothing on record yet
        self.assertFalse(result["passed"])
        self.assertIn(mailpack.ASK["authorization"], result["askUser"])
        self.assertIn(mailpack.ASK["request.order.total"], result["askUser"])
        self.assertFalse(mailpack.verify(self.root, result["folder"])["passed"])
        order = {"quoteReference": "Q-1042", "quoteDate": "2026-10-12", "quantity": 25, "unitPrice": "3.10",
                 "total": "92.50", "currency": "USD", "leadTime": "10 working days",
                 "authorizedBy": "usuario", "authorizedAt": "2026-10-13", "authorizedSha256": "0" * 64}

        def attempt(**changes):
            request = {**self.SUPPLIER["request"], "order": {**order, **changes}}
            common.atomic(self.root / "docs/manufacturing/supplier.json", common.json_text({**base, "request": request}))
            return mailpack.draft(self.root, candidate, sender=sender, purpose="order", quote_mail=quote["folder"])

        self.assertTrue(any("autorización" in p for p in attempt()["problems"]))  # authorized other files
        self.assertTrue(any("no coincide con quantity" in p
                            for p in attempt(authorizedSha256=quote["sha256"], quantity=30)["problems"]))
        result = attempt(authorizedSha256=quote["sha256"])
        self.assertEqual([], result["problems"])
        self.assertEqual(quote["sha256"], result["sha256"])  # the very files that were quoted
        out = self.root / result["folder"]
        english = (out / "email.en.txt").read_text(encoding="utf-8")
        for fact in ("Purchase order", "Q-1042", "2026-10-12", "92.50 USD", "3.10 USD", "10 working days",
                     "5000 Córdoba", result["sha256"]):
            self.assertIn(fact, english)
        self.assertNotIn("not a purchase order", english)
        self.assertIn("Orden de compra", (out / "email.es.txt").read_text(encoding="utf-8"))
        record = common.read_json(out / "mail-manifest.json")
        self.assertEqual(("draft-not-sent", "order"), (record["status"], record["purpose"]))
        self.assertTrue(mailpack.verify(self.root, result["folder"])["passed"])
        unlinked = mailpack.draft(self.root, candidate, sender=sender, purpose="order")
        self.assertTrue(any("--quote-mail" in p for p in unlinked["problems"]))

    def test_hook_speaks_utf8_whatever_the_platform_default(self):
        self.init()
        env = {**os.environ, "PYTHONIOENCODING": "cp1252"}  # what a Windows pipe hands to a hook
        env.pop("PYTHONUTF8", None)
        payload = json.dumps({"session_id": "s", "prompt": "ÁREA ÍNDICE señal"}, ensure_ascii=False).encode("utf-8")
        result = subprocess.run([sys.executable, str(self.kit / "scripts/hooks.py"), "--root", str(self.root),
                                 "--provider", "claude", "--event", "SessionStart"],
                                input=payload, capture_output=True, env=env, timeout=120)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(result.stdout.isascii())
        message = json.loads(result.stdout.decode("utf-8"))["hookSpecificOutput"]["additionalContext"]
        self.assertIn("diseño", message)

    @unittest.skipUnless(os.name == "nt", "Windows generated hook commands")
    def test_generated_codex_and_claude_prompt_hooks_run_in_product_copy(self):
        self.init()
        payload = json.dumps({"session_id": "client-hook-test", "prompt": "probe"}).encode("utf-8")
        for provider, path in (("codex", ".codex/hooks.json"),
                               ("claude", ".claude/settings.json")):
            with self.subTest(provider=provider):
                config = common.read_json(self.root / path)
                command = config["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"]
                self.assertNotIn(self.root.resolve().as_posix(), command.replace("\\", "/"))
                # Claude Code define esta variable; se sustituye para no depender del shell.
                command = command.replace("$CLAUDE_PROJECT_DIR", self.root.resolve().as_posix())
                result = subprocess.run(command, cwd=self.root, shell=True, input=payload,
                                        capture_output=True, timeout=120)
                self.assertEqual(0, result.returncode, result.stderr)
                response = json.loads(result.stdout.decode("utf-8"))
                self.assertIn("additionalContext", response["hookSpecificOutput"])
                preflight = common.read_json(self.root / ".pcb-local/preflight.json")
                self.assertEqual(provider, preflight["provider"])
                self.assertEqual("failed", preflight["status"])  # no MCP installed in fixture

    def test_command_records_no_machine_paths(self):
        self.init()
        root = self.root.resolve()
        code = "import sys; print(sys.argv[1]); print(sys.argv[2])"
        record = pcb.command(sys.executable, root, root / ".pcb-local/sample.log",
                             ["-c", code, root / "hardware/a.kicad_sch", str(root / "releases") + "/"])
        self.assertEqual(0, record["exitCode"])
        self.assertEqual(["kicad-cli", "-c", code, "hardware/a.kicad_sch", "releases/"], record["command"])
        log = (root / ".pcb-local/sample.log").read_text(encoding="utf-8")
        self.assertNotIn(str(root), log)
        self.assertIn("a.kicad_sch", log)

    def test_exploration_roles_for_claude_and_codex(self):
        (self.root / ".claude/agents").mkdir(parents=True)
        common.atomic(self.root / ".claude/agents/Explore.md", "mio")
        bootstrap.make_plan(self.root, ["claude", "codex"]).apply()
        self.assertEqual("mio", (self.root / ".claude/agents/Explore.md").read_text(encoding="utf-8"))
        research = (self.root / ".claude/agents/pcb-investigacion.md").read_text(encoding="utf-8")
        self.assertIn("tools: Read, Glob, Grep, WebSearch, WebFetch", research)
        self.assertIn("nunca pegues esquemas", research)
        self.assertNotIn("client-default", research)
        self.assertIn('sandbox_mode = "read-only"', (self.root / ".codex/agents/pcb-exploracion.toml").read_text(encoding="utf-8"))

    def test_prompt_and_subagent_refresh_before_any_context(self):
        self.init()
        calls = []
        def refreshed(root, provider, event):
            calls.append(event)
            return {"ok": True}
        with patch.object(hooks, "refresh", side_effect=refreshed):
            hooks.handle(self.root, "cursor", "beforeSubmitPrompt", {"conversation_id": "c"})
            self.assertEqual(["UserPromptSubmit"], calls)
            hooks.handle(self.root, "copilot", "subagentStart", {"sessionId": "c"})
            self.assertEqual(["UserPromptSubmit", "SubagentStart"], calls)
        self.assertTrue((self.root / ".pcb-local/active-session.json").is_file())

    def test_failed_preflight_is_reported_and_never_marked_ready(self):
        self.init()
        with patch.object(preflight.context, "build", side_effect=ValueError("fixture failure")):
            result = preflight.refresh(self.root, "codex", "UserPromptSubmit")
        self.assertFalse(result["ok"])
        self.assertEqual("failed", result["status"])
        saved = common.read_json(self.root / ".pcb-local/preflight.json")
        self.assertEqual("fixture failure", saved["error"])
        self.assertFalse(saved["ok"])

    def test_live_sqlite_reader_sees_refreshed_index(self):
        output, src = self.root / "graph.db", self.root / "new.db"
        for p, value in ((output, "old"), (src, "new")):
            with contextlib.closing(sqlite3.connect(p)) as db:
                db.execute("CREATE TABLE source(value TEXT)")
                db.execute("INSERT INTO source VALUES(?)", (value,))
                db.commit()
        with contextlib.closing(sqlite3.connect(output)) as reader:
            reader.execute("PRAGMA journal_mode=WAL")
            old_hash = context.artifact_hash("crg", output)
            self.assertEqual("old", reader.execute("SELECT value FROM source").fetchone()[0])
            context.publish_crg(src, output)
            self.assertEqual("new", reader.execute("SELECT value FROM source").fetchone()[0])
            refreshed_hash = context.artifact_hash("crg", output)
            self.assertNotEqual(old_hash, refreshed_hash)
            reader.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            self.assertEqual(refreshed_hash, context.artifact_hash("crg", output))

    def test_stages_require_order_and_explicit_approval(self):
        import stages
        self.init()
        self.assertEqual("kicad", common.read_json(self.root / ".pcb-kit/project.json")["cad"])
        self.assertTrue((self.root / "docs/design/COMPONENTS.md").is_file())
        self.assertEqual("schematic", stages.view(stages.load(self.root)[1]["stages"])["current"])
        with self.assertRaises(ValueError):
            stages.approve(self.root, "pcb", "usuario")
        with self.assertRaises(ValueError):
            stages.approve(self.root, "schematic", None)
        stages.approve(self.root, "schematic", "usuario")
        stages.approve(self.root, "components", "usuario")
        with self.assertRaises(ValueError):
            stages.approve(self.root, "simulation", "usuario", skip=True)
        with self.assertRaises(ValueError):
            stages.approve(self.root, "components", "usuario", skip=True, reason="x")
        state = stages.approve(self.root, "simulation", "usuario", skip=True, reason="Sin modelo confiable")
        self.assertEqual("skipped", state["stages"]["simulation"])
        self.assertEqual("pcb", state["current"])
        state = stages.reopen(self.root, "components")
        self.assertEqual("approved", state["stages"]["schematic"])
        self.assertEqual(["pending"] * 4, [state["stages"][n] for n in stages.STAGES[1:]])
        data = common.read_json(self.root / "docs/project/requirements.json")
        self.assertEqual("approved", data["stages"]["schematic"]["status"])

    def test_edit_gate_ignores_volatile_ids_in_findings(self):
        def pads(a, b, uuid_a, uuid_b):
            return {"description": "Missing connection between items", "type": "unconnected_items", "items": [
                {"description": f"Pad {a} [/GND] de J1 en F.Cu", "pos": {"x": 1, "y": 2}, "uuid": uuid_a},
                {"description": f"Pad 2 [/GND] de R1 en F.Cu", "pos": {"x": 3, "y": 4}, "uuid": uuid_b}]}
        old = {"type": "missing_footprint", "description": "Huella faltante Q2 (PMOS a definir)", "items": []}
        new = {"type": "missing_footprint", "description": "Huella faltante Q2 (IRF9540N)", "items": []}
        self.assertEqual(pcb_edit.stable_issue("schematic_parity", old), pcb_edit.stable_issue("schematic_parity", new))
        other = {"type": "missing_footprint", "description": "Huella faltante Q3 (IRF9540N)", "items": []}
        self.assertNotEqual(pcb_edit.stable_issue("schematic_parity", new), pcb_edit.stable_issue("schematic_parity", other))
        self.assertEqual(pcb_edit.stable_issue("unconnected_items", pads("A1", "x", "u1", "u2")),
                         pcb_edit.stable_issue("unconnected_items", pads("B12", "x", "u3", "u4")))
        silk = lambda uuid: {"type": "silk_overlap", "items": [{"description": "Campo de J2", "pos": {"x": 1}, "uuid": uuid}]}
        self.assertEqual(pcb_edit.stable_issue("violations", silk("a")), pcb_edit.stable_issue("violations", silk("b")))
        other = {"description": "Pad 2 [/VBUS] de R1 en F.Cu", "pos": {"x": 3, "y": 4}}
        changed = pads("A1", "x", "u1", "u2")
        changed["items"][1] = other
        self.assertNotEqual(pcb_edit.stable_issue("unconnected_items", pads("A1", "x", "u1", "u2")),
                            pcb_edit.stable_issue("unconnected_items", changed))

    def test_backup_copies_hardware_with_hashes(self):
        self.init()
        (self.root / "hardware").mkdir(exist_ok=True)
        (self.root / "hardware/a.kicad_sch").write_text("sch\n", encoding="utf-8")
        result = pcb.backup(self.root)
        folder = self.root / result["backup"]
        manifest = common.read_json(folder / "manifest.json")
        self.assertEqual("sch\n", (folder / "hardware/a.kicad_sch").read_text(encoding="utf-8"))
        self.assertEqual(common.digest(folder / "hardware/a.kicad_sch"), manifest["files"]["hardware/a.kicad_sch"])

    def test_release_bom_includes_lcsc_field(self):
        source = (SOURCE / "scripts/pcb.py").read_text(encoding="utf-8")
        self.assertIn("Manufacturer,LCSC,QUANTITY,DNP", source)


if __name__ == "__main__":
    unittest.main()
