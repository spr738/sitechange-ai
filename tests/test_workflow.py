import tempfile
import unittest
from pathlib import Path
from engine import Engine, Store
from domain import STEPS


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Store(Path(self.temp.name) / "runs.sqlite3")
        self.engine = Engine(self.store, STEPS)

    def test_normal_and_review(self):
        run = self.engine.create("normal")
        self.assertEqual(run["status"], "pending_review")
        self.assertTrue(run["data"]["validated"])
        self.assertTrue(any("tool" in e for e in run["events"]))
        approved = self.engine.review(run["id"], "approved", "Checked")
        self.assertEqual(self.store.get(run["id"])["status"], "approved")
        self.assertEqual(approved["review_note"], "Checked")
        with self.assertRaises(ValueError):
            self.engine.review(run["id"], "rejected", "")

    def test_missing_evidence_blocks_review(self):
        run = self.engine.create("missing")
        self.assertEqual(run["status"], "blocked")
        with self.assertRaises(ValueError):
            self.engine.review(run["id"], "approved", "")
        repaired = self.engine.repair(run["id"])
        self.assertEqual(repaired["status"], "pending_review")
        self.assertTrue(repaired["data"]["validated"])

    def test_transient_recovery(self):
        run = self.engine.create("transient")
        self.assertEqual(run["status"], "pending_review")
        self.assertTrue(any(e.get("retry") for e in run["events"]))

    def test_invalid_scenario(self):
        with self.assertRaises(ValueError):
            self.engine.create("invalid")

