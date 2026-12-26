"""Exercise dashboard projections with synthetic boards and session records."""

import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".agents/skills/integration/dashboard"))
import desk


class IntegrationMilestoneTests(unittest.TestCase):
    def test_explicit_board_start_excludes_prior_turn(self):
        history = desk.TokenHistory()
        history.starts = [desk.milliseconds("2026-01-01T09:00:00Z")]
        owner = dict(startedAt="2026-01-01T10:00:00Z")
        self.assertEqual(desk.integration_start(owner, history), desk.milliseconds(owner["startedAt"]))

    def test_manual_model_update_and_effort_have_independent_clocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = Path(tmp) / "board.json"
            owner = desk.project("integration", "Integration", "integration")
            owner.update(threadStatusUpdated="2026-01-01T09:00:00Z", effort="low",
                         effortUpdated="2026-01-01T09:00:00Z")
            board.write_text(json.dumps([owner]), encoding="utf-8")
            args = ["desk.py", str(board), "update", "integration", "--model", "manual"]
            with patch.object(sys, "argv", args), patch.object(desk, "now", return_value="2026-01-01T11:00:00Z"):
                desk.main()
            path = Path(tmp) / "synthetic.jsonl"
            events = [dict(type="turn_context", timestamp="2026-01-01T10:00:00Z",
                           payload=dict(model="old", effort="medium")),
                      dict(type="turn_context", timestamp="2026-01-01T12:00:00Z",
                           payload=dict(effort="high"))]
            path.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
            activity = desk.read_activity(path, path.stat().st_size, path.stat().st_mtime_ns, {})
            with patch.object(desk, "local_activity", return_value=activity):
                row = desk.public_board(board)["projects"][0]
            self.assertEqual((row["model"], row["effort"]), ("manual", "high"))

    def test_later_steps_require_completed_predecessors(self):
        steps = desk.project("integration", "Integration", "integration")["objectives"][0]["steps"]
        for status in ("running", "passed", "reused"):
            with self.subTest(status=status), self.assertRaises(ValueError):
                desk.update_integration_step(steps, 2, status, "")
        self.assertEqual(steps[2]["status"], "pending")
        for index in range(len(steps)):
            desk.update_integration_step(steps, index, "passed", "")
        self.assertTrue(all(step["status"] == "passed" for step in steps))

    def test_reopening_invalidates_later_progress(self):
        steps = desk.project("integration", "Integration", "integration")["objectives"][0]["steps"]
        for index in range(4):
            desk.update_integration_step(steps, index, "passed", "")
        desk.update_integration_step(steps, 1, "running", "")
        self.assertEqual([step["status"] for step in steps],
                         ["passed", "running", "stale", "stale", "pending"])
        with self.assertRaises(ValueError):
            desk.update_integration_step(steps, 3, "running", "")


class CombinedDashboardTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.first = self.root / "first.json"
        self.second = self.root / "second.json"
        self.owner = desk.project("integration", "Integration", "integration")
        self.owner["thread"] = "11111111-1111-4111-8111-111111111111"
        self.feature = desk.project("same", "Feature", "feature")
        self.first.write_text(json.dumps([self.owner, self.feature]), encoding="utf-8")
        self.other_owner = dict(self.owner, thread="22222222-2222-4222-8222-222222222222")
        session = patch.object(desk, "session_path", return_value=None)
        session.start()
        self.addCleanup(session.stop)

    def combine(self):
        self.second.write_text(json.dumps([self.other_owner, self.feature]), encoding="utf-8")
        return desk.Dashboard(self.first, "First", [("Second", self.second)])

    def test_matching_keys_are_isolated_and_original_boards_refresh(self):
        self.feature["mode"] = "tracked"
        dashboard = self.combine()
        rows = dashboard.read()["projects"]
        self.assertEqual(len({row["id"] for row in rows}), 4)
        self.assertEqual([row["title"] for row in rows if row["owner"]], ["First", "Second"])
        self.assertEqual(rows[2]["group"] + ":same", rows[3]["id"])
        self.assertEqual(rows[3]["mode"], "tracked")
        self.feature.update(mode="active", current="Checking")
        self.second.write_text(json.dumps([self.other_owner, self.feature]), encoding="utf-8")
        updated = dashboard.read(force=True)["projects"]
        self.assertEqual(updated[3]["current"], "Checking")
        self.assertEqual(updated[1]["current"], "Queued")
        self.assertNotIn("group", desk.read(self.first)[0])
        self.assertNotIn(str(self.root), repr(updated))

    def test_media_rechecks_membership_and_owner_identity(self):
        name = "a" * 64 + ".png"
        self.feature["media"] = [{"id": name}]
        dashboard = self.combine()
        capture = desk.media_folder(self.second) / name
        capture.parent.mkdir()
        capture.touch()
        self.assertEqual(dashboard.media_path(name), capture)
        self.second.write_text(json.dumps([self.other_owner, dict(self.feature, mode="removed")]),
                               encoding="utf-8")
        self.assertIsNone(dashboard.media_path(name))
        self.second.write_text(json.dumps([self.owner, self.feature]), encoding="utf-8")
        self.assertIsNone(dashboard.media_path(name))
        with self.assertRaisesRegex(ValueError, "different integration owners"):
            desk.Dashboard(self.first, "First", [("Duplicate", self.second)])

    def test_serving_defaults_to_loopback_and_private_access_requires_opt_in(self):
        command = ["desk.py", str(self.first), "serve"]
        with patch.object(desk, "listener") as local, patch.object(desk, "private_link") as private, \
                patch("builtins.print"), patch.object(sys, "argv", command):
            desk.main()
            local.return_value.serve_forever.assert_called_once()
            private.assert_not_called()
            command.append("--tailscale")
            desk.main()
            private.assert_called_once()


class TokenHistoryTests(unittest.TestCase):
    def test_model_deltas_and_partial_records_keep_series_aligned(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "usage.jsonl"

            def record(second, kind, **values):
                event = dict(timestamp=f"2026-01-01T00:00:{second:02d}Z", type="event_msg",
                             payload=dict(type=kind, **values))
                if kind == "turn_context":
                    event["type"] = kind
                return json.dumps(event) + "\n"

            def tokens(second, total):
                return record(second, "token_count", info=dict(total_token_usage=dict(total_tokens=total)))

            path.write_text(tokens(1, 100) + record(2, "task_started")
                            + record(3, "turn_context", model="model-a", effort="low")
                            + tokens(4, 120) + tokens(5, 120)
                            + record(6, "turn_context", model="model-a", effort="high")
                            + tokens(7, 150) + record(8, "turn_context", model="model-b")
                            + tokens(9, 160).rstrip(), encoding="utf-8")
            history = desk.TokenHistory()
            history.update(path)
            self.assertEqual(history.total, 150)
            with path.open("a", encoding="utf-8") as stream:
                stream.write("\n")
            history.update(path)
            owner = dict(id="integration", thread="owner", events=[dict(at="2026-01-01T00:00:04Z")])
            start = desk.integration_start(owner, history)
            self.assertEqual(start, desk.milliseconds("2026-01-01T00:00:02Z"))
            result = desk.usage_view("", [(start, [owner])], {"owner": history}, start + 10000)
            self.assertEqual(result["models"], {"model-a": 50, "model-b": 10})
            self.assertEqual(result["points"][-1], [start + 10000, 60])
            series = result["modelPoints"]
            self.assertEqual(series["model-a"], [0, 0, 20, 20, 50, 50, 50, 50])
            self.assertEqual(series["model-b"], [0, 0, 0, 0, 0, 0, 10, 10])
            self.assertEqual([sum(row) for row in zip(*series.values())],
                             [point[1] for point in result["points"]])

    def test_shared_sessions_count_once_with_independent_owner_start_times(self):
        first = "11111111-1111-4111-8111-111111111111"
        second = "22222222-2222-4222-8222-222222222222"
        rows = [dict(group="a", id="a:integration", thread=first, owner=True,
                     startedAt="2026-01-01T00:00:01Z"),
                dict(group="b", id="b:integration", thread=second, owner=True,
                     startedAt="2026-01-01T00:00:03Z", agents=[dict(id=first)]),
                dict(group="a", id="a:extra", thread=second, mode="tracked")]
        history = desk.TokenHistory()
        history.samples = [(desk.milliseconds("2026-01-01T00:00:02Z"), 10, "model"),
                           (desk.milliseconds("2026-01-01T00:00:04Z"), 5, "model")]
        usage = desk.Usage()
        usage.histories[first] = history
        with patch.object(desk, "session_path", side_effect=lambda uid: uid if uid == first else None), \
                patch.object(history, "update"):
            combined, a, b = usage.read(rows)["views"]
        self.assertEqual([view["models"]["model"] for view in (combined, a, b)], [15, 15, 5])
        self.assertFalse(a["partial"])
        self.assertEqual(combined["missing"], 1)
        self.assertTrue(b["partial"])


class MetricsAndActivityTests(unittest.TestCase):
    def test_sync_time_advances_only_for_collected_metrics_and_refresh_rereads(self):
        with tempfile.TemporaryDirectory() as folder:
            board = Path(folder) / "board.json"
            board.write_text("[]", encoding="utf-8")
            projection = desk.MetricProjection(board)
            snapshot = dict(projects=[dict(tokens=12, runs=[])], metricsAvailable=True)
            with patch.object(desk, "public_board", return_value=snapshot) as collect, \
                    patch.object(desk, "now", side_effect=["first", "second"]):
                self.assertEqual(projection.read()["metricsSyncedAt"], "first")
                self.assertEqual(projection.read()["metricsSyncedAt"], "first")
                self.assertEqual(collect.call_count, 1)
                self.assertEqual(projection.read(force=True)["metricsSyncedAt"], "second")
                self.assertEqual(collect.call_count, 2)
            with patch.object(desk, "public_board", return_value=dict(projects=[], metricsAvailable=False)):
                self.assertEqual(projection.read(force=True)["metricsSyncedAt"], "second")
            with patch.object(desk, "public_board", side_effect=OSError("unavailable")):
                with self.assertRaises(OSError):
                    projection.read(force=True)
            self.assertEqual(projection.synced_at, "second")

    def test_refresh_finds_new_child_after_cached_miss(self):
        agent_id = "01234567-89ab-cdef-0123-456789abcdef"
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, CODEX_HOME=folder):
            board = Path(folder) / "board.json"
            item = desk.project("integration", "Integration", "integration")
            item["tokens"] = 999
            item["agents"] = [dict(id=agent_id, name="Review", task="Review")]
            board.write_text(json.dumps([item]), encoding="utf-8")
            projection = desk.MetricProjection(board)
            try:
                self.assertIsNone(projection.read()["metricsSyncedAt"])
                path = Path(folder) / "sessions/2026/01/01" / f"rollout-test-{agent_id}.jsonl"
                path.parent.mkdir(parents=True)
                path.write_text(json.dumps(dict(type="event_msg", payload=dict(
                    type="token_count", info=dict(total_token_usage=dict(total_tokens=12))))),
                                encoding="utf-8")
                result = projection.read(force=True)
                self.assertIsNotNone(result["metricsSyncedAt"])
                self.assertEqual(result["projects"][0]["agents"][0]["tokens"], 12)
            finally:
                desk.clear_metric_caches()

    def test_old_delegations_are_recovered_without_exposing_message_text(self):
        agent_id = "01234567-89ab-cdef-0123-456789abcdef"
        events = [
            dict(type="turn_context", timestamp="2026-01-01T00:00:00Z",
                 payload=dict(model="gpt-6-luna", effort="low", secret="private")),
            dict(type="event_msg", timestamp="2026-01-01T00:00:00Z", payload=dict(
                type="item_completed", item=dict(type="SubAgentActivity", kind="started",
                    agent_thread_id=agent_id, agent_path="/root/review", message="private"))),
            dict(type="event_msg", timestamp="2026-01-01T00:01:00Z",
                 payload=dict(type="task_complete", message="private")),
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "session.jsonl"
            path.write_text("\n".join(map(json.dumps, events[:2])) + "\n" + "x" * (4 * 1024 * 1024) + "\n",
                            encoding="utf-8")
            first = path.stat()
            self.assertIn(agent_id, desk.session_activity(path, first.st_size, first.st_mtime_ns)["agents"])
            with path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(events[2]))
            stat = path.stat()
            activity = desk.session_activity(path, stat.st_size, stat.st_mtime_ns)
        self.assertEqual(activity["model"], "gpt-6-luna")
        self.assertEqual(activity["status"], "completed")
        self.assertEqual(activity["agents"][agent_id]["status"], "running")
        self.assertNotIn("private", repr(activity))

    def test_newer_manual_outcome_survives_old_delegation_and_ambiguous_paths(self):
        board = dict(thread="parent", threadStatus="blocked", threadStatusUpdated="2026-01-03T00:00:00Z",
                     agentsUpdated="2026-01-03T00:00:00Z",
                     agents=[dict(id="/root/review", task="Inspect", status="failed")])
        ids = ["11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"]
        agents = {uid: dict(path="/root/review", status="completed", at="2026-01-02T00:00:00Z")
                  for uid in ids}
        activity = dict(status="completed", at="2026-01-02T00:00:00Z", agents=agents)
        with patch.object(desk, "local_activity", side_effect=[activity, {}, {}]):
            desk.project_activity(board)
        self.assertEqual(board["threadStatus"], "blocked")
        self.assertEqual(board["agents"][0]["status"], "failed")
        self.assertEqual([agent["id"] for agent in board["agents"]], ["/root/review", *ids])

    def test_new_child_observation_updates_an_older_manual_snapshot(self):
        agent_id = "01234567-89ab-cdef-0123-456789abcdef"
        board = dict(thread="parent", agentsUpdated="2026-01-01T10:01:00.800000Z",
                     agents=[dict(id="/root/review", task="Inspect", status="running")])
        activity = dict(agents={agent_id: dict(path="/root/review", status="running",
                                               at="2026-01-01T10:01:00.200000Z")})
        child = dict(status="completed", at="2026-01-01T10:02:00Z")
        with patch.object(desk, "local_activity", side_effect=[activity, child]):
            desk.project_activity(board)
        self.assertEqual(board["agents"][0]["status"], "completed")
        self.assertEqual(board["agents"][0]["task"], "Inspect")
        self.assertEqual(board["agents"][0]["id"], agent_id)
        self.assertEqual(desk.timestamp(board["agentsUpdated"]), desk.timestamp(child["at"]))

    def test_invalid_timestamps_are_ignored(self):
        for value in ("private text", {"secret": "text"}, "2026-99-01T00:00:00Z"):
            self.assertEqual(desk.timestamp(value), "")
        self.assertEqual(desk.timestamp("2026-01-01T01:00:00+01:00"),
                         desk.timestamp("2026-01-01T00:00:00Z"))


class RunnerMetricsTests(unittest.TestCase):
    def test_matching_report_projects_only_safe_timing_and_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            revision = "a" * 40
            report = dict(id=path.name, commit=revision, task="CI", status="passed",
                          steps=[dict(step="unit", status="passed", seconds=2.5, log="private")],
                          elapsedSeconds=4, waitSeconds=0, execution="Sequential", secret="private",
                          testCounts=[dict(name="unit", total=3, passed=2, failed=0, skipped=1, log="private"),
                                      dict(name="../private", total=1, passed=1, failed=0, skipped=0),
                                      dict(name="invalid", total=1, passed=2, failed=0, skipped=0)])
            (path / "results.json").write_text(json.dumps(report), encoding="utf-8")
            entry = dict(folder=str(path), revision=revision)
            self.assertNotIn("testCounts", desk.verification(entry, "b" * 40))
            run = desk.verification(entry, revision)
            self.assertEqual(run["testCounts"], [dict(name="unit", total=3, passed=2, failed=0, skipped=1)])
            self.assertEqual(run["steps"][0]["seconds"], 2.5)
            self.assertEqual(run["elapsedSeconds"], 4)
            self.assertEqual(run["waitSeconds"], 0)
            self.assertEqual(run["execution"], "Sequential")
            self.assertNotIn("private", json.dumps(run))


if __name__ == "__main__":
    unittest.main()
