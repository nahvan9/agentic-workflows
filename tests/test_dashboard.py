"""Exercise dashboard report projection without opening a listener."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".agents/skills/integration/dashboard"))
import desk


class ReportTests(unittest.TestCase):
    def project(self, steps, status="passed"):
        with tempfile.TemporaryDirectory() as folder:
            revision = "a" * 40
            report = dict(id=Path(folder).name, commit=revision, task="CI", status=status, steps=steps)
            (Path(folder) / "results.json").write_text(json.dumps(report), encoding="utf-8")
            return desk.verification(dict(folder=folder, revision=revision), revision)

    def test_invalid_steps_cannot_confirm_a_pass(self):
        for steps in ([], {}, "bad", [None], [{"step": "unit.tests", "status": "failed"}]):
            with self.subTest(steps=steps):
                self.assertEqual(self.project(steps)["status"], "stale")

    def test_inconsistent_pass_retains_valid_evidence(self):
        for state in ("failed", "running", "blocked", "pending", "stale", "unknown"):
            with self.subTest(state=state):
                steps = [dict(step="unit_tests", status=state)]
                result = self.project(steps)
                self.assertEqual(result["status"], "stale")
                self.assertEqual(result["steps"][0]["status"], state if state != "unknown" else "stale")
        mixed = self.project([None, dict(step="unit_tests", status="failed")])
        self.assertEqual(mixed["steps"], [dict(name="unit_tests", status="failed")])

    def test_consistent_reports(self):
        steps = [dict(step="lint", status="passed"), dict(step="unit_tests", status="reused")]
        self.assertEqual(self.project(steps)["status"], "passed")
        self.assertEqual(self.project([dict(step="lint", status="failed")], "failed")["status"], "failed")


if __name__ == "__main__":
    unittest.main()
