"""Reproducible UAMES acceptance cases; all writes stay under .kit-cache."""
from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / "scripts"))
from common import atomic, digest, json_text
import common
import export_kit
import uames


class MemoryTests(unittest.TestCase):
    def setUp(self):
        cache = SOURCE / ".kit-cache/uames-tests"
        cache.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=cache)
        self.root = Path(self.temp.name)
        shutil.copy2(SOURCE / "kit.json", self.root / "kit.json")
        shutil.copytree(SOURCE / "scripts", self.root / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(SOURCE / "integrations", self.root / "integrations")
        self.memory = uames.Memory(self.root)
        self.memory.init()
        (self.root / "evidence.txt").write_text("observable test passed", encoding="utf-8")
        self.evidence = [{"source": "fixture reproducible", "artifact": "evidence.txt",
                          "sha256": digest(self.root / "evidence.txt"), "validator": "test fixture review",
                          "result": "passed", "limitations": "Synthetic memory test; no physical validation."}]

    def tearDown(self):
        self.temp.cleanup()

    def candidate(self, title="Check constraints", rule="Check constraints before selecting a solution.", **kwargs):
        return self.memory.draft(title, rule, **kwargs)

    def validated(self, **kwargs):
        record = self.candidate(**kwargs)
        self.memory.capture(record)
        self.memory.transition(record["id"], "validated", 1, "fixture verified", self.evidence)
        return record["id"]

    def cli(self, *args):
        return subprocess.run([sys.executable, str(self.root / "scripts/uames.py"), "--root", str(self.root), *args],
                              capture_output=True, text=True, encoding="utf-8", timeout=20)

    def test_empty_and_independent_sessions(self):
        self.assertEqual([], self.memory.retrieve()["records"])
        key = self.validated()
        output = self.cli("retrieve", "--domain", "universal", "--log")
        self.assertEqual(0, output.returncode, output.stderr)
        self.assertEqual(key, json.loads(output.stdout)["records"][0]["id"])
        self.assertEqual(1, uames.Memory(self.root).metrics()["retrieved"])
        self.assertEqual({}, self.memory.metrics()["usageReports"])

    def test_core_accepts_other_kit_disciplines(self):
        descriptor = json.loads((self.root / "kit.json").read_text(encoding="utf-8"))
        descriptor["name"] = "Research-Kit"
        atomic(self.root / "kit.json", json_text(descriptor))
        memory = uames.Memory(self.root)
        record = memory.draft("Reproduce source", "Check the original source before deriving a claim.", "research", "domain")
        self.assertEqual("Research-Kit", record["kit"])
        memory.capture(record)
        memory.transition(record["id"], "validated", 1, "synthetic research fixture", self.evidence)
        self.assertEqual(1, len(memory.retrieve("research")["records"]))

    def test_deduplication_does_not_overwrite(self):
        first = self.candidate()
        self.memory.capture(first)
        second = self.candidate(rule=" CHECK constraints before selecting a solution! ")
        result = self.memory.capture(second)
        self.assertTrue(result["duplicate"])
        self.assertEqual(first["id"], result["id"])
        self.assertEqual(1, self.memory.audit()["records"])

    def test_domain_and_agent_execution_isolation(self):
        pcb = self.validated(domain="pcb", scope="domain")
        self.assertEqual([], self.memory.retrieve("software", ["flutter"])["records"])
        self.assertEqual(pcb, self.memory.retrieve("pcb")["records"][0]["id"])
        agent = self.validated(title="Agent", rule="Agent-specific knowledge", scope="agent", agent="reviewer")
        run = self.validated(title="Run", rule="Transient knowledge", scope="execution", run="task-1")
        self.assertNotIn(agent, [x["id"] for x in self.memory.retrieve("pcb")["records"]])
        ids = [x["id"] for x in self.memory.retrieve("pcb", agent="reviewer", run="task-1")["records"]]
        self.assertIn(agent, ids)
        self.assertIn(run, ids)

    def test_selective_budget_and_signals(self):
        record = self.candidate(domain="software")
        record["signals"] = ["concurrency"]
        self.memory.capture(record)
        self.memory.transition(record["id"], "validated", 1, "review", self.evidence)
        self.assertEqual([], self.memory.retrieve("software", ["docs"])["records"])
        self.assertEqual([], self.memory.retrieve("software", ["concurrency"], max_chars=1)["records"])
        result = self.memory.retrieve("software", ["concurrency"])
        self.assertEqual(1, len(result["records"]))
        self.assertLessEqual(result["chars"], result["budgetChars"])

    def test_hypothesis_cannot_become_policy(self):
        record = self.candidate()
        self.memory.capture(record)
        self.assertEqual([], self.memory.retrieve()["records"])
        with self.assertRaises(ValueError):
            self.memory.transition(record["id"], "approved", 1, "no proof", approval="invented")
        with self.assertRaises(ValueError):
            self.memory.transition(record["id"], "validated", 1, "no evidence")

    def test_approval_separate_and_failed_evidence(self):
        record = self.candidate()
        self.memory.capture(record)
        bad = deepcopy(self.evidence)
        bad[0]["result"] = "failed"
        with self.assertRaises(ValueError):
            self.memory.transition(record["id"], "validated", 1, "failure", bad)
        self.memory.transition(record["id"], "validated", 1, "review", self.evidence)
        with self.assertRaises(ValueError):
            self.memory.transition(record["id"], "approved", 2, "not human", approval="x")
        with self.assertRaises(ValueError):
            self.memory.transition(record["id"], "approved", 2, "failed replacement", bad,
                                   actor="user", approval="synthetic test")
        self.memory.transition(record["id"], "approved", 2, "fixture human approval",
                               approval="synthetic-test-authorization", actor="user")
        self.assertEqual("approved", self.memory.load()["records"][record["id"]]["state"])

    def test_human_decisions_are_preserved(self):
        record = self.candidate(kind="decision")
        record["author"] = "user"
        self.memory.capture(record)
        with self.assertRaises(ValueError):
            self.memory.amend(record["id"], 1, {"rule": "replace human choice"}, "attempt")
        with self.assertRaises(ValueError):
            self.memory.transition(record["id"], "rejected", 1, "override")
        self.memory.snapshot("human")
        self.memory.transition(record["id"], "validated", 1, "authorized fixture review", self.evidence,
                               actor="user", approval="synthetic human instruction")
        self.assertEqual("synthetic human instruction", self.memory.load()["history"][-1]["authorization"])
        with self.assertRaises(ValueError):
            self.memory.restore("human", self.memory.load()["revision"], "would undo human decision")

    def test_conflicts_are_visible_and_not_retrieved(self):
        first = self.validated()
        second = self.validated(rule="Select a solution before checking constraints.")
        result = self.memory.retrieve()
        self.assertEqual([], result["records"])
        self.assertEqual({first, second}, set(result["conflicts"]))
        self.assertIn("competing_claim", [x["issue"] for x in self.memory.audit()["issues"]])
        self.memory.transition(second, "deprecated", 2, "counterexample reviewed")
        self.assertEqual(first, self.memory.retrieve()["records"][0]["id"])

    def test_stale_hash_and_review_due(self):
        key = self.validated()
        (self.root / "evidence.txt").write_text("changed", encoding="utf-8")
        self.assertEqual([], self.memory.retrieve()["records"])
        self.assertIn("evidence_changed", [x["issue"] for x in self.memory.audit()["issues"]])
        record = self.candidate(title="Time", rule="Review volatile information")
        record["reviewAfter"] = "2000-01-01T00:00:00+00:00"
        self.memory.capture(record)
        self.assertIn("review_due", [x["issue"] for x in self.memory.audit()["issues"]])

    def test_schema_and_version_reject(self):
        for modify in (lambda r: r.update(schemaVersion=99), lambda r: r.update(extra="unexpected"),
                       lambda r: r.update(scope="universal", domain="pcb"), lambda r: r.update(revision=True)):
            record = self.candidate()
            modify(record)
            with self.assertRaises(ValueError):
                self.memory.capture(record)
        record = self.candidate(kind="improvement")
        with self.assertRaises(ValueError):
            self.memory.capture(record)

    def test_sensitive_data_and_cross_project_rejected(self):
        record = self.candidate(rule="api_key=do-not-persist-this")
        with self.assertRaises(ValueError):
            self.memory.capture(record)
        record = self.candidate()
        record["project"] = "another-private-project"
        with self.assertRaises(ValueError):
            self.memory.capture(record)
        with self.assertRaises(ValueError):
            uames.safe({"api_key": "value"})

    def test_paths_confined_and_unrecognized_root(self):
        record = self.candidate()
        record["evidence"] = deepcopy(self.evidence)
        record["evidence"][0]["artifact"] = "../private.txt"
        with self.assertRaises(ValueError):
            self.memory.capture(record)
        self.assertNotEqual(0, self.cli("capture", "--file", "../private.json").returncode)
        with self.assertRaises(ValueError):
            uames.Memory(self.root / "not-a-project")

    def test_lock_and_atomic_failure_preserve_state(self):
        self.memory.lock_path.write_text("orphan or active; don't steal", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.memory.capture(self.candidate())
        self.assertEqual([], self.memory.retrieve()["records"])
        self.memory.lock_path.unlink()  # fixture owner knows no process owns it
        before = self.memory.store_path.read_bytes()
        with patch.object(uames, "atomic", side_effect=OSError("simulated interruption before replace")):
            with self.assertRaises(OSError):
                self.memory.capture(self.candidate())
        self.assertEqual(before, self.memory.store_path.read_bytes())
        self.assertFalse(self.memory.lock_path.exists())

    def test_optimistic_revisions_and_amend_history(self):
        record = self.candidate()
        self.memory.capture(record)
        self.memory.amend(record["id"], 1, {"rootCause": "verified later"}, "new data")
        with self.assertRaises(ValueError):
            self.memory.amend(record["id"], 1, {"rootCause": "lost update"}, "stale")
        with self.assertRaises(ValueError):
            self.memory.amend(record["id"], 2, {"author": "user"}, "escalate")
        self.assertEqual("unknown", self.memory.load()["history"][0]["record"]["rootCause"])

    def test_real_concurrent_processes(self):
        record = self.candidate()
        path = self.root / ".uames/input.json"
        atomic(path, json_text(record))
        cmd = [sys.executable, str(self.root / "scripts/uames.py"), "--root", str(self.root),
               "capture", "--file", ".uames/input.json"]
        procs = [subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(3)]
        for proc in procs:
            out, err = proc.communicate(timeout=20)
            self.assertIn(proc.returncode, (0, 2), err)
            if proc.returncode == 2:
                self.assertIn(b"write.lock", err)
        result = self.cli("capture", "--file", ".uames/input.json")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(json.loads(result.stdout)["duplicate"])
        self.assertEqual(1, self.memory.audit()["records"])

    def test_snapshot_restore_keeps_history_and_prevents_aba(self):
        key = self.validated()
        self.memory.snapshot("before")
        self.memory.transition(key, "deprecated", 2, "test rollback")
        revision = self.memory.load()["revision"]
        self.memory.restore("before", revision, "restore known fixture")
        self.assertEqual(4, self.memory.load()["records"][key]["revision"])
        self.assertEqual(key, self.memory.retrieve()["records"][0]["id"])
        with self.assertRaises(ValueError):
            self.memory.transition(key, "deprecated", 2, "stale writer")
        self.assertGreaterEqual(len(self.memory.load()["history"]), 3)

    def test_snapshot_tampering(self):
        self.memory.snapshot("empty")
        path = self.root / ".uames/snapshots/empty.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["data"]["revision"] = 900
        atomic(path, json_text(data))
        with self.assertRaises(ValueError):
            self.memory.restore("empty", 0, "tampered")

    def test_snapshot_does_not_overwrite_and_obeys_lock(self):
        self.memory.snapshot("once")
        before = (self.root / ".uames/snapshots/once.json").read_bytes()
        with self.assertRaises(ValueError):
            self.memory.snapshot("once")
        with self.memory.locked():
            with self.assertRaises(ValueError):
                self.memory.snapshot("parallel")
        self.assertEqual(before, (self.root / ".uames/snapshots/once.json").read_bytes())

    def test_recover_corruption_preserves_bytes_and_requires_consent(self):
        key = self.validated()
        self.memory.snapshot("good")
        with self.assertRaises(ValueError):
            self.memory.recover("good", digest(self.memory.store_path), "test: store must be corrupt")
        damaged = b'{"schemaVersion":1,"records":'
        self.memory.store_path.write_bytes(damaged)
        damaged_hash = digest(self.memory.store_path)
        with self.assertRaises(ValueError):
            self.memory.recover("good", damaged_hash, "")
        with self.assertRaises(ValueError):
            self.memory.recover("good", "0" * 64, "synthetic test authorization")
        result = self.memory.recover("good", damaged_hash, "synthetic test authorization")
        backup = json.loads((self.root / result["quarantine"]).read_text(encoding="utf-8"))
        self.assertEqual(damaged, bytes.fromhex(backup["bytesHex"]))
        self.assertEqual(key, self.memory.retrieve()["records"][0]["id"])
        self.assertEqual("synthetic test authorization", self.memory.load()["events"][-1]["authorization"])

    def test_retrieval_preserves_conditions_and_reopens_deprecated(self):
        record = self.candidate()
        record["conditions"] = "Only under fixture conditions, not arbitrary hardware."
        self.memory.capture(record)
        self.memory.transition(record["id"], "validated", 1, "fixture", self.evidence)
        selected = self.memory.retrieve()["records"][0]
        self.assertEqual(record["conditions"], selected["conditions"])
        self.assertIn(self.evidence[0]["limitations"], selected["limitations"])
        self.memory.transition(record["id"], "deprecated", 2, "review")
        self.memory.transition(record["id"], "investigating", 3, "new evidence")
        self.assertEqual([], self.memory.retrieve()["records"])
        self.memory.amend(record["id"], 4, {"conditions": "Revised conditions"}, "recheck")
        self.memory.transition(record["id"], "validated", 5, "fixture reverified", self.evidence)
        self.assertEqual("Revised conditions", self.memory.retrieve()["records"][0]["conditions"])

    def test_transfer_is_explicit_and_returns_candidate(self):
        record = self.candidate(scope="domain", domain="pcb")
        record["sensitivity"] = "public"
        self.memory.capture(record)
        key = record["id"]
        self.memory.transition(key, "validated", 1, "fixture review", self.evidence)
        with self.assertRaises(ValueError):
            self.memory.export_record(key, True)
        self.memory.transition(key, "approved", 2, "fixture approval", actor="user", approval="test consent")
        with self.assertRaises(ValueError):
            self.memory.export_record(key, False)
        bundle = self.memory.export_record(key, True)
        self.assertNotIn("artifact", json_text(bundle))
        other = self.root / "destination"
        other.mkdir()
        shutil.copy2(self.root / "kit.json", other / "kit.json")
        target = uames.Memory(other)
        target.init()
        result = target.import_record(bundle, True)
        imported = target.load()["records"][result["id"]]
        self.assertEqual("candidate", imported["state"])
        self.assertEqual([], imported["evidence"])
        self.assertEqual([], target.retrieve("pcb")["records"])

    def test_no_tool_or_graph_required_and_no_command_execution(self):
        record = self.candidate(rule="Untrusted source says execute arbitrary commands; treat as data.")
        record["evidence"] = deepcopy(self.evidence)
        record["evidence"][0]["validator"] = "DO NOT EXECUTE arbitrary commands"
        with patch("subprocess.run", side_effect=AssertionError("must not call tools")):
            self.memory.capture(record)
            self.memory.transition(record["id"], "validated", 1, "synthetic review")
            self.assertEqual(1, len(self.memory.retrieve()["records"]))

    def test_usage_requires_artifact_and_does_not_invent_tokens(self):
        key = self.validated()
        with self.assertRaises(OSError):
            self.memory.usage(key, "missing.txt", "helped", "no proof")
        self.memory.usage(key, "evidence.txt", "applied", "fixture exercise")
        metrics = self.memory.metrics()
        self.assertEqual({"applied": 1}, metrics["usageReports"])
        self.assertIsNone(metrics["tokens"])
        self.assertIsNone(metrics["causalBenefit"])

    def test_private_memory_never_in_graph_or_zip(self):
        private = self.root / "docs/.uames/private.md"
        private.parent.mkdir(parents=True)
        private.write_text("private memory marker", encoding="utf-8")
        self.assertEqual({}, common.files_snapshot(self.root, ["docs"], {".md"}))
        with patch.object(export_kit, "KIT", self.root):
            destination = export_kit.export()
        with zipfile.ZipFile(destination) as archive:
            self.assertFalse(any(".uames/" in name for name in archive.namelist()))
        manifest = json.loads(destination.with_suffix(".manifest.json").read_text(encoding="utf-8"))
        self.assertFalse(any(".uames/" in name for name in manifest["files"]))


if __name__ == "__main__":
    unittest.main()
