"""Exercise dashboard activity projections with disposable session logs."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".agents/skills/integration/dashboard"))
import desk


def at(day):
    return f"2025-01-{day:02d}T00:00:00Z"


class ActivityTests(unittest.TestCase):
    def setUp(self):
        home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, CODEX_HOME=str(home)))
        self.addCleanup(desk.clear_metric_caches)
        self.board = home / "board.json"
        self.sessions = home / "sessions/2025/01/01"
        self.sessions.mkdir(parents=True)
        self.parent, self.child = str(uuid4()), str(uuid4())
        self.turn = str(uuid4())
        self.append(self.parent, 1, "task_started", turn_id=self.turn)
        self.delegate(2, "started")
        self.append(self.child, 2, "task_started")

    def append(self, thread, day, kind, **fields):
        event = dict(timestamp=at(day), type="event_msg", payload=dict(type=kind, **fields))
        with (self.sessions / f"rollout-test-{thread}.jsonl").open("a", encoding="utf-8") as log:
            print(json.dumps(event), file=log)

    def delegate(self, day, kind):
        self.append(self.parent, day, "item_completed", item=dict(
            type="SubAgentActivity", agent_thread_id=self.child, agent_path="/root/worker", kind=kind))

    def write_board(self, agents=(), feature_thread=None, feature_status="running", agents_updated=None, feature_mode="active"):
        parent = dict(id="integration", thread=self.parent, projectName="Test", runs=[],
                      revision="", updated=at(1), agents=list(agents))
        if agents_updated:
            parent["agentsUpdated"] = at(agents_updated)
        projects = [parent]
        if feature_thread:
            projects.append(dict(id="feature", thread=feature_thread, mode=feature_mode, runs=[], revision="",
                                 updated=at(4), threadStatusUpdated=at(4), threadStatus=feature_status))
        self.original = json.dumps(projects).encode()
        self.board.write_bytes(self.original)

    def project(self, expected):
        projects = desk.public_board(self.board)["projects"]
        self.assertEqual(self.board.read_bytes(), self.original)
        agents = projects[0]["agents"]
        self.assertEqual(len(agents), len(expected))
        self.assertEqual({a["id"]: a["status"] for a in agents}, expected)
        return projects

    def test_appends_reconcile_each_new_parent_turn(self):
        self.write_board()
        self.project({self.child: "running"})
        signals = [
            ("item_completed", dict(item=dict(type="AgentMessage"))),
            ("token_count", dict(info=dict(total_token_usage=dict(total_tokens=12)))),
            ("task_started", {}),
        ]
        for day, (kind, fields) in enumerate(signals, start=3):
            with self.subTest(kind=kind):
                self.append(self.parent, day * 2, "task_started")
                self.project({self.child: "unknown"})
                self.append(self.child, day * 2 + 1, kind, **fields)
                self.project({self.child: "running"})

    def test_terminal_result_survives_parent_restart(self):
        self.write_board()
        self.delegate(3, "completed")
        self.append(self.parent, 4, "task_started")
        self.append(self.child, 5, "token_count", info=dict(total_token_usage=dict(total_tokens=12)))
        self.project({self.child: "completed"})

    def test_silence_without_restart_preserves_running_child(self):
        self.write_board()
        self.append(self.parent, 30, "item_completed", item=dict(type="AgentMessage"))
        self.project({self.child: "running"})

    def test_repeated_start_for_same_turn_is_not_a_restart(self):
        self.write_board()
        self.project({self.child: "running"})
        self.append(self.parent, 3, "task_started", turn_id=self.turn)
        self.project({self.child: "running"})

    def test_manual_path_resolves_to_one_uuid(self):
        self.write_board([dict(id="/root/worker", name="Worker", task="Test", status="running")])
        self.project({self.child: "running"})

    def test_manual_uuid_label_wins_over_duplicate_path(self):
        self.write_board([dict(id=self.child, name="Verifier", task="Build", status="running"),
                          dict(id="/root/worker", name="Worker", task="Test", status="running")])
        projects = self.project({self.child: "running"})
        self.assertEqual(projects[0]["agents"][0]["name"], "Verifier")

    def test_manual_child_completes_without_parent_lifecycle(self):
        self.parent = str(uuid4())
        self.write_board([dict(id=self.child, name="Worker", task="Test", status="running")])
        self.project({self.child: "running"})
        self.append(self.child, 3, "task_complete")
        self.project({self.child: "completed"})

    def test_feature_owns_child_and_independent_agent_remains(self):
        self.write_board([dict(id=self.child, name="Worker", task="Test", status="running"),
                          dict(id="external:worker", name="External", task="Test", status="running")],
                         feature_thread=self.child)
        expected = {"external:worker": "running"}
        self.assertEqual(self.project(expected)[1]["threadStatus"], "running")
        self.append(self.parent, 5, "task_started")
        feature = self.project(expected)[1]
        self.assertEqual(feature["thread"], self.child)
        self.assertEqual(feature["threadStatus"], "idle")
        self.append(self.child, 6, "task_started")
        self.assertEqual(self.project(expected)[1]["threadStatus"], "running")

    def test_removed_session_is_not_polled_through_a_parent_alias(self):
        alias = dict(id="/root/worker", name="Worker", task="Test", status="running")
        self.write_board([alias], feature_thread=self.child.upper(), feature_mode="removed")
        with patch.object(desk, "session_path", wraps=desk.session_path) as lookup:
            projects = self.project({})
            self.assertEqual(len(projects), 1)
            self.assertNotIn(self.child, [call.args[0].lower() for call in lookup.call_args_list])
            self.assertEqual(list(desk.usage_ids(projects[0])), [self.parent])

        self.write_board([alias], feature_thread=self.child)
        self.assertEqual(self.project({})[1]["threadStatus"], "running")

    def test_registered_restart_wins_over_previous_child_completion(self):
        self.append(self.child, 2, "task_complete")
        self.delegate(3, "started")
        self.write_board(feature_thread=self.child)
        self.assertEqual(self.project({})[1]["threadStatus"], "running")

    def test_registered_idle_child_recovers_on_activity_without_a_new_start(self):
        self.write_board(feature_thread=self.child, feature_status="idle")
        for day, kind in ((5, "token_count"), (7, "item_completed")):
            with self.subTest(kind=kind):
                self.append(self.parent, day, "task_started")
                self.assertEqual(self.project({})[1]["threadStatus"], "idle")
                self.append(self.child, day + 1, kind)
                self.assertEqual(self.project({})[1]["threadStatus"], "running")

    def test_late_activity_preserves_newer_manual_outcomes_until_restart(self):
        def check_outcomes():
            for status in ("completed", "blocked", "failed", "cancelled"):
                with self.subTest(status=status):
                    self.write_board([dict(id=self.child, name="Worker", task="Test", status=status)],
                                     agents_updated=4)
                    self.project({self.child: status})

        check_outcomes()
        self.append(self.parent, 5, "task_started")
        check_outcomes()
        self.append(self.child, 6, "token_count")
        check_outcomes()
        self.append(self.child, 7, "item_completed")
        check_outcomes()
        self.append(self.child, 8, "task_started")
        self.project({self.child: "running"})

    def test_feature_receives_parent_close_when_child_log_ends_early(self):
        self.write_board(feature_thread=self.child)
        self.assertEqual(self.project({})[1]["threadStatus"], "running")
        for day, kind in enumerate(("completed", "failed", "interrupted"), 5):
            with self.subTest(kind=kind):
                self.delegate(day * 2, kind)
                self.assertEqual(self.project({})[1]["threadStatus"], "idle")
                self.append(self.child, day * 2 + 1, "task_started")
                self.assertEqual(self.project({})[1]["threadStatus"], "running")

    def test_registered_terminal_thread_overrides_only_manual_running(self):
        thread = str(uuid4())
        self.append(thread, 2, "task_started")
        self.append(thread, 3, "task_complete")
        for status in ("running", "blocked", "failed", "completed"):
            with self.subTest(status=status):
                self.write_board(feature_thread=thread, feature_status=status)
                feature = self.project({self.child: "running"})[1]
                self.assertEqual(feature["threadStatus"], "idle" if status == "running" else status)


if __name__ == "__main__":
    unittest.main()
