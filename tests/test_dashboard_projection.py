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


class DashboardBrandTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.board = self.root / "private" / "run.json"
        assets = self.root / "demo-app/.agents/skills/integration/dashboard"
        self.enterContext(patch.object(desk, "ASSETS", assets))

    def cli(self, *args):
        with patch.object(sys, "argv", ["desk.py", str(self.board), *args]):
            desk.main()

    def test_names_survive_activity_and_can_be_renamed_live(self):
        self.cli("init", "--project", " Demo App ", "--task", " CSV export ")
        self.cli("update", "integration", "--current", "Reviewing")
        dashboard = desk.Dashboard(self.board)
        owner = dashboard.read()["projects"][0]
        self.assertEqual((owner["projectName"], owner["taskName"]), ("Demo App", "CSV export"))
        self.cli("update", "integration", "--task", "Filtered export")
        renamed = dashboard.read(force=True)["projects"][0]
        self.assertEqual((renamed["projectName"], renamed["taskName"]), ("Demo App", "Filtered export"))
        self.assertEqual((renamed["title"], renamed["current"]), ("Combined integration", "Reviewing"))

    def test_default_uses_install_name_without_rewriting_legacy_boards(self):
        self.cli("init")
        owner = desk.read(self.board)[0]
        self.assertEqual(owner.pop("projectName"), "demo-app")
        self.board.write_text(json.dumps([owner]), encoding="utf-8")
        self.assertEqual(desk.public_board(self.board)["projects"][0]["projectName"], "demo-app")
        self.assertEqual(desk.read(self.board), [owner])
        with patch.object(desk, "ASSETS", Path.home().resolve() / ".agents/skills/integration/dashboard"):
            self.assertEqual(desk.installed_project_name(), "Project")

    def test_icon_priority_snapshot_and_reset(self):
        root = self.root / "demo-app"
        fallback = root / "public/favicon.svg"
        override = root / ".agents/dashboard-icon.svg"
        for icon in (fallback, override):
            icon.parent.mkdir(parents=True)
            icon.write_bytes(desk.initials_icon(icon.stem))
        self.assertEqual(desk.find_project_icon(), override)
        self.cli("init")
        dashboard = desk.Dashboard(self.board)
        owner = dashboard.read()["projects"][0]
        name = owner["projectIcon"]
        self.assertEqual(dashboard.media_path(name).read_bytes(), override.read_bytes())
        self.assertNotIn(str(root), repr(owner))
        self.assertNotIn("media", owner)
        override.unlink()
        self.assertEqual(desk.find_project_icon(), fallback)
        self.assertTrue(dashboard.media_path(name).is_file())
        self.cli("update", "integration", "--icon", str(fallback))
        self.assertIsNone(dashboard.media_path(name))
        replacement = dashboard.read(force=True)["projects"][0]["projectIcon"]
        self.assertEqual(dashboard.media_path(replacement).read_bytes(), fallback.read_bytes())
        self.cli("update", "integration", "--icon", "merge")
        self.assertIsNone(dashboard.media_path(replacement))
        self.assertNotIn("projectIcon", dashboard.read(force=True)["projects"][0])

    def test_initials_follow_project_name_and_missing_snapshot_falls_back(self):
        self.cli("init", "--icon", "initials", "--project", "Demo App")
        self.cli("update", "integration", "--project", "New & Improved")
        owner = desk.public_board(self.board)["projects"][0]
        icon = desk.media_folder(self.board) / owner["projectIcon"]
        self.assertIn(b">NI</text>", icon.read_bytes())
        icon.unlink()
        self.assertNotIn("projectIcon", desk.public_board(self.board)["projects"][0])

    def test_reset_retains_an_image_also_attached_as_evidence(self):
        source = self.root / "example.png"
        source.write_bytes(b"\x89PNG\r\n\x1a\n" + b"sample")
        self.cli("init", "--icon", str(source))
        self.cli("add", "api", "API")
        self.cli("attach", "api", str(source), "--caption", "Preview")
        owner, feature = desk.public_board(self.board)["projects"]
        name = owner["projectIcon"]
        self.assertEqual(feature["media"][0]["id"], name)
        dashboard = desk.Dashboard(self.board)
        self.cli("update", "integration", "--icon", "merge")
        self.assertEqual(dashboard.media_path(name).read_bytes(), source.read_bytes())
        self.cli("update", "api", "--mode", "removed")
        self.assertIsNone(dashboard.media_path(name))

    def test_invalid_icons_preserve_the_board(self):
        icon = self.root / "demo-app/favicon.svg"
        icon.parent.mkdir()
        icon.write_bytes(b"<html/>")
        with patch("sys.stderr"):
            self.cli("init")
        self.assertNotIn("projectIcon", desk.read(self.board)[0])
        original = self.board.read_bytes()
        for data in (b"<html/>", b"<svg", b" " * (desk.ICON_LIMIT + 1)):
            icon.write_bytes(data)
            with patch("sys.stderr"), self.assertRaises(SystemExit):
                self.cli("update", "integration", "--icon", str(icon))
            self.assertEqual(self.board.read_bytes(), original)

    def test_feature_cannot_change_board_branding(self):
        self.cli("init")
        self.cli("add", "api", "API")
        original = self.board.read_bytes()
        for option in ("--project", "--icon"):
            with patch("sys.stderr"), self.assertRaises(SystemExit):
                self.cli("update", "api", option, "initials")
        self.assertEqual(self.board.read_bytes(), original)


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
    @staticmethod
    def record(second, kind, **values):
        event = dict(timestamp=f"2026-01-01T00:00:{second:02d}Z", type="event_msg",
                     payload=dict(type=kind, **values))
        if kind == "turn_context":
            event["type"] = kind
        return json.dumps(event) + "\n"

    def tokens(self, second, total, inputs=None, cached=None):
        usage = dict(total_tokens=total)
        if inputs is not None:
            usage.update(input_tokens=inputs, cached_input_tokens=cached, output_tokens=total - inputs)
        return self.record(second, "token_count", info=dict(total_token_usage=usage))

    def test_integration_deltas_use_recorded_models_and_resume_partial_lines(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "usage.jsonl"
            path.write_text(self.tokens(1, 100, 80, 40) + self.record(2, "task_started")
                            + self.record(3, "turn_context", model="gpt-6.2-sol", effort="low")
                            + self.tokens(4, 120, 95, 50) + self.tokens(5, 120, 95, 50)
                            + self.record(6, "turn_context", model="gpt-6.2-sol", effort="high")
                            + self.tokens(7, 150, 115, 60)
                            + self.record(8, "turn_context", model="gpt-6.3-astra")
                            + self.tokens(9, 160, 120, 60).rstrip(), encoding="utf-8")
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
            self.assertEqual(result["models"], {"gpt-6.2-sol": 50, "gpt-6.3-astra": 10})
            self.assertEqual(result["points"][-1], [start + 10000, 60])
            # The second model starts late. Both traces must stay aligned across idle gaps.
            series = result["modelPoints"]
            self.assertEqual(series["gpt-6.2-sol"], [0, 0, 20, 20, 50, 50, 50, 50])
            self.assertEqual(series["gpt-6.3-astra"], [0, 0, 0, 0, 0, 0, 10, 10])
            self.assertEqual([sum(row) for row in zip(*series.values())], [p[1] for p in result["points"]])
            costs = result["modelCostPoints"]
            # Sol adds 5 uncached, 10 cached and 5 output, then 10 of each.
            self.assertEqual(costs["gpt-6.2-sol"], [[0, None]] * 2 + [[20, .000061]] * 2 + [[50, .000182]] * 4)
            self.assertEqual(costs["gpt-6.3-astra"], [[0, None]] * 6 + [[10, .00024]] * 2)

    def test_missing_and_invalid_splits_leave_only_fully_observed_intervals_priced(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "usage.jsonl"
            path.write_text(self.record(0, "turn_context", model="gpt-6.2-sol")
                            + self.tokens(1, 10) + self.tokens(2, 20, 10, 0)
                            + self.tokens(3, 30, 15, 0) + self.tokens(4, 40, 20, 21)
                            + self.tokens(5, 50, 25, 0) + self.tokens(6, 60, 30, 0)
                            + self.record(7, "turn_context", model="unlisted")
                            + self.tokens(8, 70, 35, 0), encoding="utf-8")
            history = desk.TokenHistory()
            history.update(path)
            start = desk.milliseconds("2026-01-01T00:00:01Z")
            result = desk.usage_view("", [(start, [dict(id="feature", thread="owner")])],
                                     {"owner": history}, start + 8000)
            costs = result["modelCostPoints"]
            self.assertEqual(costs["gpt-6.2-sol"][1:7], [[0, None]] * 2 + [[10, .00006]] * 3 + [[20, .00012]])
            self.assertEqual(costs["unlisted"][-1], [0, None])
            self.assertEqual(result["models"], {"gpt-6.2-sol": 60, "unlisted": 10})

    def test_counter_reset_skips_pricing_across_the_previous_high_water_mark(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "usage.jsonl"
            path.write_text(self.record(0, "turn_context", model="gpt-6.2-sol")
                            + self.tokens(1, 100, 50, 0) + self.tokens(2, 10, 5, 0)
                            + self.tokens(3, 110, 55, 0) + self.tokens(4, 120, 60, 0), encoding="utf-8")
            history = desk.TokenHistory()
            history.update(path)
            self.assertTrue(history.partial)
            self.assertEqual([(delta, cost) for _, delta, _, cost in history.samples[1:]],
                             [(10, None), (10, .00006)])

    def test_shared_sessions_are_counted_once_with_independent_start_times(self):
        first = "11111111-1111-4111-8111-111111111111"
        second = "22222222-2222-4222-8222-222222222222"
        rows = [dict(group="a", id="a:integration", thread=first, owner=True, startedAt="2026-01-01T00:00:01Z"),
                dict(group="b", id="b:integration", thread=second, owner=True, startedAt="2026-01-01T00:00:03Z",
                     agents=[dict(id=first)]),
                dict(group="a", id="a:extra", thread=second, mode="tracked")]
        history = desk.TokenHistory()
        history.samples = [(desk.milliseconds("2026-01-01T00:00:02Z"), 10, "model", .25),
                           (desk.milliseconds("2026-01-01T00:00:04Z"), 5, "model", .125)]
        usage = desk.Usage()
        usage.histories[first] = history
        with patch.object(desk, "session_path", side_effect=lambda uid: uid if uid == first else None), \
                patch.object(history, "update"):
            combined, a, b = usage.read(rows)["views"]
        self.assertEqual([v["models"]["model"] for v in (combined, a, b)], [15, 15, 5])
        self.assertEqual([v["modelCostPoints"]["model"][-1] for v in (combined, a, b)],
                         [[15, .375], [15, .375], [5, .125]])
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
        with patch.object(desk, "local_activity", side_effect=lambda uid: activity if uid == "parent" else {}):
            desk.reconcile_roster([board])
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
            desk.reconcile_roster([board])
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
