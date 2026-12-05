"""Phase logic of the usage watcher and its signals (scripts/usage-watch.py, hub-watch.py, usage-handoff.py).

Run: python3 -m unittest discover -s tests
"""
import importlib.util
import os
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "scripts", file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


uw = load("usage_watch", "usage-watch.py")
hw = load("hub_watch", "hub-watch.py")
uh = load("usage_handoff", "usage-handoff.py")

NOW = 1_800_000_000.0
DAY = 86400


def win(used, resets=NOW + DAY):
    return {"used": used, "resets_at": resets}


class Phases(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(uw.phase_for(None, 90, 95), "ok")
        self.assertEqual(uw.phase_for(89.9, 90, 95), "ok")
        self.assertEqual(uw.phase_for(90, 90, 95), "wind-down")
        self.assertEqual(uw.phase_for(94.9, 90, 95), "wind-down")
        self.assertEqual(uw.phase_for(95, 90, 95), "checkpoint")

    def test_checkpoint_and_later_hold_until_the_switch(self):
        for held in ("checkpoint", "switching", "exhausted"):
            self.assertEqual(uw.next_phase(held, 10, 90, 95), held)
        self.assertEqual(uw.next_phase("wind-down", 96, 90, 95), "checkpoint")
        self.assertEqual(uw.next_phase("wind-down", 50, 90, 95), "ok")

    def test_fuller_window_counts_and_a_passed_reset_is_zero(self):
        usage = {"five_hour": win(97, NOW - 1), "seven_day": win(91)}
        self.assertEqual(uw.worst(usage, NOW)[:2], (91.0, "seven_day"))
        self.assertEqual(uw.effective(win(99, NOW - 1), NOW), 0.0)
        self.assertIsNone(uw.effective({}, NOW))
        self.assertEqual(uw.worst({}, NOW), (None, None, None))


class Reading(unittest.TestCase):
    def rec(self, at, **windows):
        return {"recorded_at": at, "rate_limits": {k: {"used_percentage": v[0], "resets_at": v[1]}
                                                   for k, v in windows.items()}}

    def test_newest_value_per_window(self):
        r = uw.reading([self.rec(NOW - 60, five_hour=(40, 1), seven_day=(80, 2)),
                        self.rec(NOW - 10, seven_day=(81, 2))], 0, NOW)
        self.assertEqual(r["seven_day"]["used"], 81)
        self.assertEqual(r["five_hour"]["used"], 40)
        self.assertEqual(r["recorded_at"], NOW - 10)

    def test_records_before_a_switch_or_stale_are_ignored(self):
        self.assertIsNone(uw.reading([self.rec(NOW - 100, seven_day=(99, 2))], NOW - 50, NOW))
        self.assertIsNone(uw.reading([self.rec(NOW - uw.FRESH - 1, seven_day=(99, 2))], 0, NOW))
        self.assertIsNone(uw.reading([{"recorded_at": NOW, "rate_limits": None}], 0, NOW))


class Pick(unittest.TestCase):
    names = ["a", "b", "c", "d"]

    def test_most_room_first(self):
        known = {"a": {"seven_day": win(96)}, "b": {"seven_day": win(40)}, "c": {"seven_day": win(20)}}
        self.assertEqual(uw.pick_account(self.names, known, "a", NOW, 90)[0], "c")

    def test_unknown_after_known_room(self):
        known = {"a": {"seven_day": win(96)}, "b": {"seven_day": win(92)}, "c": {"seven_day": win(85)}}
        self.assertEqual(uw.pick_account(self.names, known, "a", NOW, 90)[0], "c")
        known["c"] = {"seven_day": win(91)}
        self.assertEqual(uw.pick_account(self.names, known, "a", NOW, 90)[0], "d")

    def test_current_account_stays_when_its_reset_passed(self):
        known = {"a": {"seven_day": win(99, NOW - 5)}, "b": {"seven_day": win(10)}}
        self.assertEqual(uw.pick_account(["a", "b"], known, "a", NOW, 90)[0], "a")

    def test_every_account_full_names_the_earliest_reset(self):
        known = {"a": {"seven_day": win(96, NOW + 3 * DAY)}, "b": {"seven_day": win(93, NOW + DAY),
                                                                  "five_hour": win(99, NOW + 3600)}}
        name, why = uw.pick_account(["a", "b"], known, "a", NOW, 90)
        self.assertIsNone(name)
        self.assertIn(uw.stamp(NOW + DAY), why)  # b is free once its later full window resets

    def test_reset_frees_an_account(self):
        known = {"a": {"seven_day": win(96)}, "b": {"seven_day": win(97, NOW - 1)}}
        self.assertEqual(uw.pick_account(["a", "b"], known, "a", NOW, 90)[0], "b")


class SwitchGate(unittest.TestCase):
    live = [{"pid": 10, "cwd": "/p"}, {"pid": 11, "cwd": "/p/.claude/worktrees/x"}]

    def test_refuses_while_any_session_is_unmarked(self):
        marks = {10: {"cycle": 3, "marked_at": NOW - 600, "stopped_at": NOW - 300}}
        ready, blockers = uw.switch_ready(self.live, marks, 3, NOW)
        self.assertFalse(ready)
        self.assertEqual([(b["pid"], b["why"]) for b in blockers], [(11, "not marked")])

    def test_marks_from_an_earlier_cycle_do_not_count(self):
        marks = {10: {"cycle": 3, "marked_at": NOW - 600, "stopped_at": NOW - 300}, 11: {"cycle": 2, "marked_at": NOW - 600, "stopped_at": NOW - 300}}
        self.assertFalse(uw.switch_ready(self.live, marks, 3, NOW)[0])

    def test_a_marked_session_must_be_idle(self):
        done = {"cycle": 3, "marked_at": NOW - 600, "stopped_at": NOW - 300}
        cases = [
            ({"cycle": 3, "marked_at": NOW - 600}, "has not ended its turn"),                       # never stopped
            (dict(done, busy_at=NOW - 200), "has not ended its turn"),                            # woken: a tool call after the stop
            (dict(done, stopped_at=NOW - 10, busy_at=NOW - 20), "active under"),                   # ended a turn seconds ago
            (dict(done, transcript_mtime=NOW - 5), "active under"),                                # still writing its transcript
        ]
        for mark, why in cases:
            ready, blockers = uw.switch_ready(self.live, {10: done, 11: mark}, 3, NOW)
            self.assertFalse(ready, mark)
            self.assertEqual(blockers[0]["pid"], 11)
            self.assertIn(why, blockers[0]["why"], mark)
        self.assertTrue(uw.switch_ready(self.live, {10: done, 11: dict(done, busy_at=NOW - 400)}, 3, NOW)[0])

    def test_ready_when_all_marked(self):
        marks = {10: {"cycle": 3, "marked_at": NOW - 600, "stopped_at": NOW - 300}, 11: {"cycle": 3, "marked_at": NOW - 600, "stopped_at": NOW - 300}}
        self.assertEqual(uw.switch_ready(self.live, marks, 3, NOW), (True, []))
        self.assertEqual(uw.switch_ready([], {}, 3, NOW), (True, []))

    def test_claude_processes(self):
        yes = [["claude", "--remote-control", "x"], ["/home/u/.local/bin/claude"],
               ["/home/u/.claude/remote/ccd-cli/2.1.334-abc", "--output-format", "stream-json"],
               ["node", "/usr/lib/node_modules/@anthropic-ai/claude-code/cli.js"]]
        no = [[], ["/home/u/.claude/remote/srv/abc/server", "--serve"], ["claude-account", "use", "a"],
              ["python3", "hub-watch.py"], ["bash", "-c", "claude"]]
        for argv in yes:
            self.assertTrue(uw.is_claude_cmd(argv), argv)
        for argv in no:
            self.assertFalse(uw.is_claude_cmd(argv), argv)


class Observe(unittest.TestCase):
    def setUp(self):
        self.env = dict(os.environ)
        os.environ.pop("BOSUN_WIND_DOWN", None)
        os.environ.pop("BOSUN_CHECKPOINT", None)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.env)

    def run_observe(self, status, used, email="a@x", live=(), marks=None, at=None):
        recs = [{"recorded_at": at or NOW - 30, "rate_limits": {"seven_day": {"used_percentage": used,
                                                                             "resets_at": NOW + DAY}}}]
        return uw.observe(status, NOW, recs, {"a": "a@x", "b": "b@x"}, email, list(live), marks or {}, False)

    def test_walks_ok_wind_down_checkpoint(self):
        s = uw.default_status()
        self.assertEqual(self.run_observe(s, 50)["phase"], "ok")
        self.assertEqual(self.run_observe(s, 91)["phase"], "wind-down")
        self.assertEqual(self.run_observe(s, 95)["phase"], "checkpoint")
        self.assertEqual(s["next_account"], "b")
        recs = [{"recorded_at": NOW - 30, "rate_limits": {"seven_day": {"used_percentage": 20, "resets_at": NOW + DAY}}}]
        uw.observe(s, NOW, recs, {"a": "a@x", "b": "b@x"}, "a@x", [], {}, True)
        self.assertEqual(s["phase"], "checkpoint")  # armed: held until the switch step

    def test_first_run_keeps_existing_records_and_a_hand_switch_drops_them(self):
        s = uw.default_status()
        self.assertEqual(self.run_observe(s, 88, at=NOW - 600)["used"], 88)
        self.run_observe(s, 88, email="b@x", at=NOW - 600)
        self.assertEqual(s["account"], "b")
        self.assertIsNone(s["used"])  # b has no reading of its own yet
        self.assertEqual(s["accounts"]["a"]["seven_day"]["used"], 88)

    def test_unarmed_hold_ends_at_a_reset_and_on_a_switch_by_hand(self):
        s = uw.default_status()
        self.run_observe(s, 96)
        s["phase"] = "switching"  # unarmed, all marked
        self.run_observe(s, 96)
        self.assertEqual(s["phase"], "switching")
        cycle = s["cycle"]
        s["updated_at"] = NOW - 100
        self.run_observe(s, 0, email="b@x", at=NOW - 50)  # switched by hand; b's first record
        self.assertEqual((s["phase"], s["cycle"], s["account"]), ("ok", cycle + 1, "b"))
        self.assertEqual(s["used"], 0)  # b's record after the last tick counts
        self.run_observe(s, 97, email="b@x")
        self.assertEqual(s["phase"], "checkpoint")
        s["accounts"]["b"]["seven_day"]["resets_at"] = NOW - 1  # b's week resets, unarmed
        s2 = uw.observe(s, NOW, [], {"a": "a@x", "b": "b@x"}, "b@x", [], {}, False)
        self.assertEqual((s2["phase"], s2["cycle"]), ("ok", cycle + 2))

    def test_armed_hold_waits_for_the_switch_step_across_a_reset(self):
        s = uw.default_status()
        self.run_observe(s, 96)
        s["accounts"]["a"]["seven_day"]["resets_at"] = NOW - 1
        s2 = uw.observe(s, NOW, [], {"a": "a@x", "b": "b@x"}, "a@x", [], {}, True)
        self.assertEqual(s2["phase"], "checkpoint")
        self.assertEqual(s2["next_account"], "a")  # the switch step restarts hubs on a

    def test_sessions_on_the_old_login_are_not_credited_to_the_new_account(self):
        accts = {"a": "a@x", "b": "b@x"}
        s = uw.default_status()
        old = {"recorded_at": NOW - 500, "_sid": "old", "rate_limits": {"seven_day": {"used_percentage": 90, "resets_at": NOW + DAY}}}
        uw.observe(s, NOW - 400, [old], accts, "a@x", [], {}, False)
        s["updated_at"] = NOW - 400
        # One file per session: the old-login session overwrites its record after the switch.
        old_now = dict(old, recorded_at=NOW - 10, rate_limits={"seven_day": {"used_percentage": 92, "resets_at": NOW + DAY}})
        new = {"recorded_at": NOW - 20, "_sid": "new", "rate_limits": {"seven_day": {"used_percentage": 3, "resets_at": NOW + DAY}}}
        uw.observe(s, NOW, [old_now, new], accts, "b@x", [], {}, False)
        self.assertEqual((s["account"], s["used"]), ("b", 3))
        uw.observe(s, NOW + 200, [dict(old_now, recorded_at=NOW + 190), new], accts, "b@x", [], {}, False)
        self.assertEqual(s["used"], 3)  # still excluded on later ticks

    def test_an_unreadable_login_is_not_a_switch(self):
        s = uw.default_status()
        self.run_observe(s, 96)
        cycle = s["cycle"]
        uw.observe(s, NOW, [], {"a": "a@x", "b": "b@x"}, None, [], {}, True)
        self.assertEqual((s["account"], s["phase"], s["cycle"]), ("a", "checkpoint", cycle))

    def test_a_second_wind_down_is_a_new_episode(self):
        s = uw.default_status()
        self.run_observe(s, 91)
        first = s["episode"]
        self.run_observe(s, 91)
        self.assertEqual(s["episode"], first)
        self.run_observe(s, 40)
        self.run_observe(s, 92)
        self.assertEqual(s["episode"], first + 1)

    def test_threshold_overrides(self):
        os.environ["BOSUN_WIND_DOWN"] = "80"
        os.environ["BOSUN_CHECKPOINT"] = "85"
        self.assertEqual(self.run_observe(uw.default_status(), 86)["phase"], "checkpoint")


class Request(unittest.TestCase):
    accts = {"a": "a@x", "b": "b@x", "c": "c@x"}

    def obs(self, s, used, req, armed=True, email="a@x"):
        recs = [{"recorded_at": NOW - 30, "_sid": "s", "rate_limits": {"seven_day": {"used_percentage": used,
                                                                                     "resets_at": NOW + DAY}}}]
        return uw.observe(s, NOW, recs, self.accts, email, [], {}, armed, req)

    def test_a_request_enters_checkpoint_at_any_usage(self):
        s = uw.default_status()
        self.obs(s, 20, None)
        self.assertEqual(s["phase"], "ok")
        self.obs(s, 20, {"at": NOW})
        self.assertEqual(s["phase"], "checkpoint")
        self.assertEqual(s["episode"], 1)
        self.assertIn("asked for by hand", uw.describe_phase(s))
        self.assertNotEqual(s["next_account"], "a")  # never the account it leaves

    def test_named_account_is_the_target(self):
        s = uw.default_status()
        s["accounts"] = {"b": {"seven_day": win(10)}, "c": {"seven_day": win(50)}}
        self.obs(s, 20, {"at": NOW, "to": "c"})
        self.assertEqual(s["next_account"], "c")
        self.assertIn("50% used", s["next_why"])
        self.obs(s, 20, {"at": NOW})
        self.assertEqual(s["next_account"], "b")

    def test_leaving_with_no_other_room_is_exhausted(self):
        self.assertEqual(uw.pick_account(["a", "b"], {"b": {"seven_day": win(97)}}, "a", NOW, 90, leave=True)[0], None)
        self.assertEqual(uw.pick_account(["a"], {}, "a", NOW, 90, leave=True)[0], None)
        self.assertEqual(uw.pick_account(["a", "b"], {"a": {"seven_day": win(5)}}, "a", NOW, 90)[0], "a")

    def test_a_requested_hold_survives_a_reset_unarmed(self):
        s = uw.default_status()
        self.obs(s, 20, {"at": NOW}, armed=False)
        self.obs(s, 20, {"at": NOW}, armed=False)
        self.assertEqual(s["phase"], "checkpoint")

    def test_withdrawing_the_request_releases_the_hold(self):
        s = uw.default_status()
        self.obs(s, 20, {"at": NOW})
        cycle = s["cycle"]
        self.obs(s, 20, None)
        self.assertEqual((s["phase"], s["cycle"], s["released"]["why"]), ("ok", cycle + 1, "switch request withdrawn"))

    def test_withdrawing_above_the_checkpoint_mark_keeps_the_hold(self):
        s = uw.default_status()
        self.obs(s, 96, {"at": NOW})
        self.obs(s, 96, None)
        self.assertEqual(s["phase"], "checkpoint")

    def test_a_switch_by_hand_meets_the_request(self):
        s = uw.default_status()
        self.obs(s, 20, {"at": NOW})
        s["updated_at"] = NOW - 100
        self.obs(s, 20, {"at": NOW}, email="b@x")
        self.assertTrue(s["request_done"])
        self.assertIsNone(s["request"])
        self.assertEqual(s["phase"], "ok")

    def test_a_request_made_after_a_switch_by_hand_stands(self):
        s = uw.default_status()
        self.obs(s, 20, None)
        s["updated_at"] = NOW - 100
        self.obs(s, 20, {"at": NOW, "to": "c", "from": "b"}, email="b@x")
        self.assertEqual((s["phase"], s["next_account"]), ("checkpoint", "c"))
        self.assertFalse(s.get("request_done"))

    def test_completed_switch_clears_the_request(self):
        s = dict(uw.default_status(), phase="checkpoint", account="a", next_account="b", armed=True,
                 request={"at": NOW})
        marks = {10: {"pid": 10, "cycle": 1, "marked_at": NOW - 600, "stopped_at": NOW - 300, "role": "other"}}
        with mock.patch.object(uw, "load_marks", return_value=marks), mock.patch.object(uw.time, "time", return_value=NOW), \
                mock.patch.object(uw, "stop_session", return_value=True), mock.patch.object(uw, "live_sessions", return_value=[]), \
                mock.patch.object(uw, "notify"), mock.patch.object(uw, "log"), \
                mock.patch.object(uw.subprocess, "run", return_value=mock.Mock(returncode=0, stdout="", stderr="")):
            uw.settle(s, [{"pid": 10, "cwd": "/p"}], marks, NOW, False)
        self.assertEqual((s["account"], s["phase"], s["request"], s["request_done"]), ("b", "ok", None, True))


class LegacyIdle(unittest.TestCase):
    def test_a_session_without_hooks_is_idle_once_quiet(self):
        m = {"hooks": False, "marked_at": NOW - 400, "transcript": "/t.jsonl", "transcript_mtime": NOW - 350}
        self.assertIsNone(uw.idle_why(m, NOW))
        self.assertIn("quiet for 5 min", uw.idle_why(dict(m, transcript_mtime=NOW - 30), NOW))
        self.assertIn("quiet for 5 min", uw.idle_why(dict(m, marked_at=NOW - 100), NOW))
        self.assertIn("no transcript", uw.idle_why(dict(m, transcript=None), NOW))

    def test_hook_records_win_when_present(self):
        # A 0.56.0 session has the Stop and PreToolUse hooks but not the hooks marker: its records count.
        m = {"hooks": False, "marked_at": NOW - 400, "stopped_at": NOW - 10, "busy_at": NOW - 20}
        self.assertIn("active under", uw.idle_why(m, NOW))
        mid_call = {"hooks": False, "marked_at": NOW - 360, "busy_at": NOW - 330, "transcript": "/t",
                    "transcript_mtime": NOW - 330}  # in a tool call longer than 5 minutes
        self.assertIn("has not ended its turn", uw.idle_why(mid_call, NOW))
        self.assertIsNone(uw.idle_why({"marked_at": NOW - 400, "stopped_at": NOW - 300}, NOW))


class Settle(unittest.TestCase):
    """The switch step with every side effect mocked: nothing here stops, switches or starts anything."""
    live = [{"pid": 10, "cwd": "/p"}, {"pid": 11, "cwd": "/p/.claude/worktrees/x"}]
    marks = {10: {"pid": 10, "cycle": 1, "marked_at": NOW - 600, "stopped_at": NOW - 300, "role": "hub", "project": "/p", "title": "p hub"},
             11: {"pid": 11, "cycle": 1, "marked_at": NOW - 600, "stopped_at": NOW - 300, "role": "lane", "hub_project": "/p"}}

    def status(self, **kw):
        s = dict(uw.default_status(), phase="checkpoint", account="a", next_account="b", armed=True)
        s.update(kw)
        return s

    def settle(self, status, marks, live=None, on_disk=None):
        calls = []
        with mock.patch.object(uw, "load_marks", return_value=marks if on_disk is None else on_disk), \
                mock.patch.object(uw.time, "time", return_value=NOW), \
                mock.patch.object(uw, "stop_session", side_effect=lambda p, m, d: calls.append(("stop", p["pid"])) or True), \
                mock.patch.object(uw, "live_sessions", return_value=[]), \
                mock.patch.object(uw, "start_in_tmux", side_effect=lambda *a: calls.append(("start", a[1])) or "hub-p"), \
                mock.patch.object(uw, "notify"), mock.patch.object(uw, "log"), \
                mock.patch.object(uw.subprocess, "run", side_effect=lambda argv, **k: calls.append(tuple(argv)) or
                                  mock.Mock(returncode=0, stdout="", stderr="")):
            uw.settle(status, self.live if live is None else live, marks, NOW, False)
        return calls

    def test_refuses_while_any_session_runs_unmarked(self):
        s = self.status()
        calls = self.settle(s, {10: self.marks[10]})
        self.assertEqual(calls, [])
        self.assertEqual(s["phase"], "checkpoint")
        self.assertEqual([w["pid"] for w in s["waiting_on"]], [11])

    def test_a_session_woken_after_the_gate_is_not_stopped(self):
        s = self.status()
        woken = {**self.marks, 11: dict(self.marks[11], busy_at=NOW - 30)}
        calls = self.settle(s, self.marks, on_disk=woken)
        self.assertEqual(calls, [])
        self.assertEqual(s["phase"], "checkpoint")

    def test_unarmed_stops_and_switches_nothing(self):
        s = self.status(armed=False)
        self.assertEqual(self.settle(s, self.marks), [])
        self.assertEqual(s["phase"], "switching")
        self.assertEqual(s["cycle"], 1)

    def test_no_account_with_room_is_exhausted_and_stops_nothing(self):
        s = self.status(next_account=None)
        self.assertEqual(self.settle(s, self.marks), [])
        self.assertEqual(s["phase"], "exhausted")

    def test_armed_and_all_marked_stops_switches_restarts_hubs(self):
        s = self.status()
        calls = self.settle(s, self.marks)
        self.assertEqual(calls, [("stop", 10), ("stop", 11), ("claude-account", "use", "b"), ("start", "/p")])
        self.assertEqual((s["phase"], s["account"], s["cycle"]), ("ok", "b", 2))
        self.assertEqual(s["last_switch"]["from"], "a")

    def test_same_account_after_its_reset_restarts_without_switching(self):
        s = self.status(next_account="a")
        calls = self.settle(s, self.marks)
        self.assertNotIn(("claude-account", "use", "a"), calls)
        self.assertIn(("start", "/p"), calls)


class Signals(unittest.TestCase):
    status = {"updated_at": NOW, "phase": "wind-down", "cycle": 2, "episode": 1, "message": "account a at 91%"}

    def test_hub_watch_reports_each_phase_once(self):
        event, ack = hw.usage_event(self.status, None, NOW)
        self.assertIn("phase wind-down", event)
        self.assertEqual(hw.usage_event(self.status, ack, NOW), (None, ack))
        event, ack2 = hw.usage_event(dict(self.status, phase="checkpoint"), ack, NOW)
        self.assertIn("phase checkpoint", event)
        self.assertEqual(hw.usage_event(dict(self.status, phase="switching"), ack2, NOW)[0], None)
        self.assertIsNotNone(hw.usage_event(dict(self.status, cycle=3), ack2, NOW)[0])  # next cycle
        self.assertIsNotNone(hw.usage_event(dict(self.status, episode=2), ack2, NOW)[0])  # a second wind-down

    def test_hub_watch_reports_the_end_of_a_wind_down_once(self):
        _, ack = hw.usage_event(self.status, None, NOW)
        event, ack = hw.usage_event(dict(self.status, phase="ok"), ack, NOW)
        self.assertIn("phase ok again", event)
        self.assertEqual(hw.usage_event(dict(self.status, phase="ok"), ack, NOW)[0], None)
        self.assertEqual(hw.usage_event(dict(self.status, phase="ok"), None, NOW)[0], None)  # never wound down
        self.assertEqual(hw.usage_event(dict(self.status, phase="ok", cycle=3), "2.1:checkpoint", NOW)[0], None)

    def test_hub_watch_ignores_ok_and_a_stale_status(self):
        self.assertEqual(hw.usage_event(dict(self.status, phase="ok"), None, NOW)[0], None)
        self.assertEqual(hw.usage_event(self.status, None, NOW + hw.USAGE_STALE + 1)[0], None)
        self.assertEqual(hw.usage_event(None, None, NOW)[0], None)

    def test_session_hears_each_phase_once(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(uh, "USAGE_DIR", d):
            self.assertIsNone(uh.phase_notice("s1", dict(self.status, phase="ok")))  # not told to wind down
            first = uh.phase_notice("s1", self.status)
            self.assertIn("Wind down", first)
            self.assertIsNone(uh.phase_notice("s1", self.status))
            self.assertIsNotNone(uh.phase_notice("s2", self.status))
            text = uh.phase_notice("s1", dict(self.status, phase="checkpoint"))
            self.assertIn("usage-watch.py mark --role lane", text)
            self.assertIsNone(uh.phase_notice("s1", dict(self.status, phase="switching")))
            self.assertIsNone(uh.phase_notice("s3", dict(self.status, phase="ok")))
            self.assertIn("carry on", uh.phase_notice("s2", dict(self.status, phase="ok")))
            self.assertIsNotNone(uh.phase_notice("s1", dict(self.status, episode=2)))


if __name__ == "__main__":
    unittest.main()
