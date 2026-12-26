"""Exercise dashboard evidence and reconciliation using disposable reports."""

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".agents/skills/integration/dashboard"))
import desk


class CostTests(unittest.TestCase):
    usage = dict(input_tokens=1000, cached_input_tokens=600, output_tokens=200,
                 reasoning_output_tokens=150, total_tokens=1200)

    def test_cached_and_uncached_input_and_output_once(self):
        self.assertAlmostEqual(desk.estimate_cost(self.usage, "gpt-6.3-astra"),
                               (400 * 8 + 600 * .4 + 200 * 40) / 1_000_000)
        self.assertAlmostEqual(desk.estimate_cost(self.usage, " GPT-6-LUNA "), .000146)
        self.assertEqual(desk.estimate_cost(dict(input_tokens=0, cached_input_tokens=0,
                                                output_tokens=0, total_tokens=0), "gpt-6-luna"), 0)

    def test_missing_or_inconsistent_pricing_inputs(self):
        for model in (None, "", "unpriced", "gpt-6.3-astra-other"):
            self.assertIsNone(desk.estimate_cost(self.usage, model))
        for change in (dict(cached_input_tokens=1001), dict(output_tokens=-1),
                       dict(total_tokens=1201), dict(input_tokens=True), dict(cached_input_tokens=None)):
            self.assertIsNone(desk.estimate_cost(dict(self.usage, **change), "gpt-6-luna"))

    def test_project_only_exposes_latest_total_and_estimate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.jsonl"
            board = Path(tmp) / "board.json"
            row = desk.project("example", "Example", "feature")
            row.update(thread="a" * 8 + "-0000-4000-8000-000000000001", model="gpt-6-luna",
                       tokens=555, costUsd=999)
            board.write_text(json.dumps([row]), encoding="utf-8")

            def snapshot(usage):
                return json.dumps(dict(type="event_msg", payload=dict(
                    type="token_count", info=dict(total_token_usage=usage)))) + "\n"

            with patch.object(desk, "session_path", return_value=path):
                path.write_text(snapshot(dict(total_tokens=10)) + snapshot(self.usage), encoding="utf-8")
                project = desk.public_board(board)["projects"][0]
                self.assertEqual(project["tokens"], 1200)
                self.assertAlmostEqual(project["costUsd"], .000146)
                self.assertNotIn("input_tokens", json.dumps(project))
                path.write_text(snapshot(dict(total_tokens=1400)), encoding="utf-8")
                project = desk.public_board(board)["projects"][0]
                self.assertEqual(project["tokens"], 1400)
                self.assertNotIn("costUsd", project)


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
                result = self.project([dict(step="unit_tests", status=state)])
                self.assertEqual(result["status"], "stale")
                self.assertEqual(result["steps"][0]["status"], state if state != "unknown" else "stale")
        mixed = self.project([None, dict(step="unit_tests", status="failed")])
        self.assertEqual(mixed["steps"], [dict(name="unit_tests", status="failed")])

    def test_consistent_reports(self):
        steps = [dict(step="lint", status="passed"), dict(step="unit_tests", status="reused")]
        self.assertEqual(self.project(steps)["status"], "passed")
        self.assertEqual(self.project([dict(step="lint", status="failed")], "failed")["status"], "failed")


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.board = self.root / "board.json"
        self.original = self.root / "build-9"
        self.combined = self.root / "build-10"
        self.original.mkdir()
        self.combined.mkdir()
        self.feature_revision = "a" * 40
        self.candidate = "b" * 40
        self.original_report = dict(
            id=self.original.name, commit=self.feature_revision, task="CI", status="failed",
            required=["unit", "lint"], completedAt="2026-01-01T00:00:01Z",
            steps=[dict(step="unit", status="failed"), dict(step="lint", status="passed")])
        self.combined_report = dict(
            id=self.combined.name, commit=self.candidate, task="CI", status="passed",
            required=["unit", "lint", "package"], completedAt="2026-01-01T00:00:02Z",
            steps=[dict(step="unit", status="passed"), dict(step="lint", status="reused"),
                   dict(step="package", status="passed")])
        self.write_report(self.original, self.original_report)
        self.write_report(self.combined, self.combined_report)
        feature = desk.project("feature", "Feature", "feature")
        integration = desk.project("integration", "Integration", "integration")
        feature.update(revision=self.feature_revision, threadStatus="running",
                       runs=[dict(folder=str(self.original), revision=self.feature_revision)])
        integration.update(revision=self.candidate, threadStatus="idle",
                           runs=[dict(folder=str(self.combined), revision=self.candidate)])
        feature["objectives"][0]["steps"][2].update(status="failed", note="Standalone failed")
        self.save([integration, feature])

    def save(self, projects):
        self.board.write_text(json.dumps(projects), encoding="utf-8")

    def write_report(self, folder, report):
        (folder / "results.json").write_text(json.dumps(report), encoding="utf-8")

    def cli(self, *args):
        with patch.object(sys, "argv", ["desk.py", str(self.board), *args]):
            with contextlib.redirect_stderr(io.StringIO()):
                desk.main()

    def reconcile(self, confirm=True, **overrides):
        values = dict(revision=self.feature_revision, candidate=self.candidate,
                      run_id=self.combined.name, scope="Unit and lint in combined candidate")
        values.update(overrides)
        args = ["reconcile", "feature"]
        for key, value in values.items():
            args.extend(["--" + key.replace("_", "-"), value])
        if confirm:
            args.append("--confirm-coverage")
        self.cli(*args)

    def feature(self):
        return next(p for p in desk.public_board(self.board)["projects"] if p["id"] == "feature")

    def milestone(self):
        return self.feature()["objectives"][0]["steps"][2]

    def assert_rejected(self, **kwargs):
        before = self.board.read_bytes()
        with self.assertRaises(SystemExit):
            self.reconcile(**kwargs)
        self.assertEqual(self.board.read_bytes(), before)

    def test_only_explicit_confirmation_credits_scope_and_preserves_history(self):
        self.assertEqual(self.milestone()["status"], "failed")
        self.assert_rejected(confirm=False)
        self.reconcile()
        feature = self.feature()
        step = self.milestone()
        self.assertEqual(step["status"], "passed")
        self.assertTrue(step["integrated"])
        self.assertEqual(step["note"], "Unit and lint in combined candidate")
        self.assertEqual(feature["runs"][0]["status"], "failed")
        self.assertEqual(feature["reconciliations"][0]["previous"]["status"], "failed")
        self.assertEqual(feature["threadStatus"], "running")
        self.assertEqual(desk.public_board(self.board)["projects"][0]["threadStatus"], "idle")

    def test_optional_metrics_do_not_change_existing_credit_snapshot(self):
        steps = [dict(step="unit", status="passed", seconds=2.5),
                 dict(step="lint", status="reused", seconds=0),
                 dict(step="package", status="passed", seconds=1)]
        self.write_report(self.combined, dict(self.combined_report, elapsedSeconds=4, steps=steps))
        self.reconcile()
        feature = self.feature()
        self.assertTrue(feature["integrated"])
        snapshot = feature["reconciliations"][0]["evidence"]["combined"]
        self.assertEqual(set(snapshot), {"id", "task", "status", "steps"})
        self.assertTrue(all(set(step) == {"name", "status"} for step in snapshot["steps"]))

    def test_report_byte_changes_invalidate_even_when_summary_matches(self):
        for folder in (self.original, self.combined):
            with self.subTest(folder=folder.name):
                self.reconcile()
                path = folder / "results.json"
                contents = path.read_bytes()
                path.write_bytes(contents + b"\n")
                self.assertEqual(self.milestone()["status"], "failed")
                path.write_bytes(contents)
                # Start the next case with a fresh board and no prior credit.
                projects = desk.read(self.board)
                projects[1].pop("useIntegration", None)
                self.save(projects)

    def test_changed_revision_invalidates_credit(self):
        self.reconcile()
        self.cli("update", "integration", "--revision", "c" * 40)
        self.assertEqual(self.milestone()["status"], "failed")
        self.assert_rejected()

    def test_new_run_invalidates_credit(self):
        self.reconcile()
        newer = self.root / "build-11"
        newer.mkdir()
        self.write_report(newer, dict(self.combined_report, id=newer.name,
                                      completedAt="2026-01-01T00:00:03Z"))
        self.cli("update", "integration", "--run", str(newer))
        self.assertEqual(self.milestone()["status"], "failed")
        self.assert_rejected()

    def test_reject_wrong_scope_identity_or_candidate(self):
        for changes in (dict(scope=" "), dict(revision="c" * 40),
                        dict(candidate="c" * 40), dict(run_id="build-11")):
            with self.subTest(changes=changes):
                self.assert_rejected(**changes)

    def test_tracked_and_blocked_features_cannot_be_credited(self):
        original_board = self.board.read_bytes()
        for mode, status in (("tracked", "failed"), ("removed", "failed"),
                             ("active", "blocked"), ("active", "running")):
            with self.subTest(mode=mode, status=status):
                self.board.write_bytes(original_board)
                projects = desk.read(self.board)
                projects[1]["mode"] = mode
                projects[1]["objectives"][0]["steps"][2]["status"] = status
                self.save(projects)
                self.assert_rejected()

    def test_incomplete_or_invalid_reports_cannot_credit(self):
        for folder, report in ((self.original, self.original_report),
                               (self.combined, self.combined_report)):
            for field in ("required", "completedAt"):
                with self.subTest(run=folder.name, missing=field):
                    altered = report.copy()
                    del altered[field]
                    self.write_report(folder, altered)
                    self.assert_rejected()
                    self.write_report(folder, report)
            with self.subTest(run=folder.name, invalid="json"):
                (folder / "results.json").write_text("{", encoding="utf-8")
                self.assert_rejected()
                self.write_report(folder, report)

    def test_combined_must_be_fresh_and_cover_both_requirements(self):
        cases = (
            dict(completedAt="2025-12-31T23:59:59Z"),
            dict(completedAt="2026-01-01T00:00:02"),
            dict(testFilter="one test"),
            dict(required=["unit", "lint", "package", "missing"]),
            dict(steps=[dict(step="unit", status="reused"), dict(step="lint", status="passed"),
                        dict(step="package", status="passed")]),
            dict(steps=[dict(step="unit", status="passed"), dict(step="package", status="passed")]),
        )
        for changes in cases:
            with self.subTest(changes=changes):
                self.write_report(self.combined, dict(self.combined_report, **changes))
                self.assert_rejected()
        self.write_report(self.combined, self.combined_report)
        self.write_report(self.original, dict(self.original_report, required=["unit", "uncovered"]))
        self.assert_rejected()

    def release_report(self):
        return dict(id="release-11", commit=self.candidate, task="Release", status="passed",
                    required=["unit", "lint", "package"], completedAt="2026-01-01T00:00:03Z",
                    steps=[dict(step="unit", status="reused", **{"from": self.combined.name},
                                directory=str(self.combined)),
                           dict(step="lint", status="passed"), dict(step="package", status="passed")])

    def record_release(self, report):
        folder = self.root / "release-11"
        folder.mkdir(exist_ok=True)
        self.write_report(folder, report)
        self.cli("update", "integration", "--run", str(folder))

    def test_followup_release_can_reuse_the_credited_run(self):
        initial_board = self.board.read_bytes()
        for task in ("Release", "Final"):
            with self.subTest(task=task):
                self.board.write_bytes(initial_board)
                self.reconcile()
                self.record_release(dict(self.release_report(), task=task))
                feature = self.feature()
                self.assertTrue(feature["integrated"])
                self.assertEqual(feature["creditedRelease"], "release-11")
                evidence = feature["reconciliations"][0]["evidence"]
                self.assertEqual(evidence["original"]["id"], self.original.name)
                self.assertEqual(evidence["original"]["status"], "failed")
                self.assertEqual(evidence["combined"]["id"], self.combined.name)
                board = json.dumps(desk.public_board(self.board))
                self.assertNotIn(json.dumps(str(self.combined)), board)

    def test_release_requires_exact_reuse_and_valid_report(self):
        self.reconcile()
        report = self.release_report()
        valid_steps = report["steps"]
        cases = (
            dict(task="CI"), dict(testFilter="one test"), dict(completedAt="invalid"),
            dict(commit="c" * 40),
            dict(steps=[dict(valid_steps[0], **{"from": "other"}), *valid_steps[1:]]),
            dict(steps=[dict(valid_steps[0], directory=str(self.original)), *valid_steps[1:]]),
            dict(steps=[{k: v for k, v in valid_steps[0].items() if k != "directory"}, *valid_steps[1:]]),
            dict(steps=[dict(step="unit", status="passed"), *valid_steps[1:]]),
        )
        for changes in cases:
            with self.subTest(changes=changes):
                # Rewrite the same release report without adding another attempt.
                self.record_release(dict(report, **changes))
                self.assertFalse(self.feature().get("integrated", False))
                self.assertNotIn("creditedRelease", self.feature())

    def test_intervening_attempt_and_missing_or_changed_source_lose_credit(self):
        self.reconcile()
        self.record_release(self.release_report())
        self.assertTrue(self.feature()["integrated"])
        source = self.combined / "results.json"
        original_bytes = source.read_bytes()
        source.write_bytes(original_bytes + b"\n")
        self.assertFalse(self.feature().get("integrated", False))
        source.unlink()
        self.assertFalse(self.feature().get("integrated", False))
        source.write_bytes(original_bytes)
        self.assertTrue(self.feature()["integrated"])

        intervening = self.root / "build-12"
        intervening.mkdir()
        self.write_report(intervening, dict(self.combined_report, id=intervening.name, status="failed",
                                           completedAt="2026-01-01T00:00:03Z"))
        self.cli("update", "integration", "--run", str(intervening))
        release = self.root / "release-11"
        self.write_report(release, dict(self.release_report(), completedAt="2026-01-01T00:00:04Z"))
        self.cli("update", "integration", "--run", str(release))
        self.assertFalse(self.feature().get("integrated", False))


if __name__ == "__main__":
    unittest.main()
