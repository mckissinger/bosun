#!/usr/bin/env python3
"""Bosun usage watcher: keep a box's hubs and lanes running across Claude account limits.

Box-wide, for a machine where several of your own Claude accounts are stored with
`claude-account` (one shared ~/.claude, logins under ~/.claude-accounts/<name>/).

  tick [--dry-run]   The timer's job (every few minutes). Reads the account in use and its
                     usage, writes ~/.claude/bosun/usage-status.json with the phase
                     (ok, wind-down, checkpoint, switching, exhausted), and once every Claude
                     session on the box has checkpointed and marked itself: stops those
                     sessions, switches to the stored account with the most room, and
                     restarts each marked hub in tmux. Stopping, switching and restarting
                     happen only when armed; --dry-run prints them instead and writes nothing.
  dry-run            Walks the whole loop against the box as it is (wind-down, checkpoint,
                     every live session marked, pick, switch, restarts) and prints each step.
                     Writes, stops, switches and starts nothing.
  mark --role R      A session marks itself checkpointed (role hub, lane or other). Its
                     Claude process, tmux session, title and permission mode are found.
  restart-lanes --project DIR [--dry-run]
                     Run by a restarted hub: starts its lanes marked before the switch, in tmux.
  request-switch [--to NAME]
                     A switch asked for by hand (from a hub, on the user's word): the next tick
                     enters checkpoint whatever the usage, and the loop runs as at 95%, switching
                     to NAME or to the stored account with the most room other than this one.
  cancel-switch      Withdraws that request. A completed switch clears it.
  sessions [--project DIR]
                     Lists the box's live Claude sessions: marked or not, idle or why not, whether
                     they have Bosun 0.57.0's hooks, their tmux session and title; and the message
                     a hub sends sessions that have no hooks to tell them.
  status             Prints the status file.
  arm | disarm       Allow or forbid the real stop, switch and restart.
  install            Installs a systemd user timer running `tick` every 3 minutes.

Usage source: Claude Code gives subscription usage (rate_limits) only to the status line
command; Bosun's status line (usage-handoff.py statusline) records it per session under
~/.claude/bosun/usage/. This watcher reads those records for the account in use and keeps
the last reading of every other account. It never reads or prints a login token.

Thresholds: BOSUN_WIND_DOWN (default 90) and BOSUN_CHECKPOINT (default 95), in percent,
applied to both the 5-hour and the weekly window. BOSUN_NOTIFY_CMD, when set, is run with
a message as its one argument on a switch, on exhaustion and on a failed step.
"""
import argparse
import fcntl
import glob
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
BASE = os.path.join(HOME, ".claude", "bosun")
STATUS = os.path.join(BASE, "usage-status.json")
USAGE_DIR = os.path.join(BASE, "usage")
MARKS = os.path.join(BASE, "usage-sessions")
RESTART_DIR = os.path.join(BASE, "restart")
ARMED = os.path.join(BASE, "usage-watch.armed")
REQUEST = os.path.join(BASE, "usage-switch-request.json")
LOG = os.path.join(BASE, "usage-watch.log")
LOCK = os.path.join(BASE, ".usage-watch.lock")
ACCOUNTS = os.path.join(HOME, ".claude-accounts")
STATE = os.path.join(HOME, ".claude.json")
BIN = os.path.join(BASE, "bin", "usage-watch.py")

WINDOWS = ("five_hour", "seven_day")
LABEL = {"five_hour": "5-hour", "seven_day": "weekly"}
FRESH = 30 * 60        # a status-line record older than this is not a current reading
MARK_GRACE = 60        # seconds after marking before a session counts as stopped at a safe point
LEGACY_GRACE = 5 * 60  # a session without the activity hooks must be this quiet to count as idle
BLOCKED_NOTICE = 20 * 60  # notify once when the switch has waited this long on unmarked or busy sessions
RANK = {"ok": 0, "wind-down": 1, "checkpoint": 2, "switching": 3, "exhausted": 3}


def threshold(name, default):
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return float(default)


def limits():
    return threshold("BOSUN_WIND_DOWN", 90), threshold("BOSUN_CHECKPOINT", 95)


# ---------- pure logic (tests/test_usage_watch.py) ----------

def effective(window, now):
    """Used percent of one window, 0 once its reset time has passed, None when unknown."""
    if not isinstance(window, dict) or not isinstance(window.get("used"), (int, float)):
        return None
    resets = window.get("resets_at")
    if isinstance(resets, (int, float)) and resets <= now:
        return 0.0
    return float(window["used"])


def worst(usage, now):
    """(percent, window key, resets_at) of the fuller window, or (None, None, None)."""
    best = (None, None, None)
    for key in WINDOWS:
        used = effective((usage or {}).get(key), now)
        if used is not None and (best[0] is None or used > best[0]):
            best = (used, key, usage[key].get("resets_at"))
    return best


def phase_for(used, wind, ckpt):
    if used is None or used < wind:
        return "ok"
    return "checkpoint" if used >= ckpt else "wind-down"


def next_phase(prev, used, wind, ckpt):
    """Phase after a reading. Checkpoint and later hold until the switch step resolves them,
    since usage only falls at a reset and checkpointed sessions still need restarting."""
    if prev in ("checkpoint", "switching", "exhausted"):
        return prev
    return phase_for(used, wind, ckpt)


def release_held(prev, armed, hand_switch, used, wind):
    """Whether a held phase (checkpoint and later) ends outside the armed switch: on a switch by
    hand, or, unarmed, once the account in use is back under the wind-down mark (a reset)."""
    if prev not in ("checkpoint", "switching", "exhausted"):
        return False
    return hand_switch or (not armed and used is not None and used < wind)


def reading(records, since, now, exclude=()):
    """Merge status-line records into {window: {used, resets_at}, recorded_at}: the newest value
    per window from records written after `since` and within FRESH, leaving out the sessions in
    `exclude` (sessions that ran on the previous login). None when there is none."""
    out, newest = {}, None
    for rec in sorted(records, key=lambda r: r.get("recorded_at", 0)):
        at = rec.get("recorded_at", 0)
        if at < since or now - at > FRESH or rec.get("_sid") in exclude:
            continue
        for key in WINDOWS:
            w = (rec.get("rate_limits") or {}).get(key) or {}
            if isinstance(w.get("used_percentage"), (int, float)):
                out[key] = {"used": w["used_percentage"], "resets_at": w.get("resets_at")}
                newest = at
    if not out:
        return None
    out["recorded_at"] = newest
    return out


def pick_account(names, known, current, now, wind, leave=False):
    """Stored account to run on next: the current one if it has room again, else the known
    account with the most room, else one with no reading yet. Returns (name or None, why).
    With `leave` (a switch asked for by hand) the current account is never picked."""
    room, unknown, full = [], [], []
    for name in sorted(names):
        if leave and name == current:
            continue
        used = worst(known.get(name), now)[0]
        if used is None:
            unknown.append(name)
        elif used < wind:
            room.append((used, name))
        else:
            full.append(name)
    room.sort()
    if any(n == current for _, n in room):
        used = worst(known.get(current), now)[0]
        return current, "the account in use has room again (%d%%)" % used
    if room:
        return room[0][1], "most room: %d%% used" % room[0][0]
    if unknown:
        return unknown[0], "no reading yet (never seen by this watcher)"
    resets = [r for n in full for r in [earliest_reset(known.get(n), now, wind)] if r]
    when = min(resets) if resets else None
    return None, "every stored account is at %d%% or more%s" % (
        wind, "; the earliest reset is %s" % stamp(when) if when else "")


def earliest_reset(usage, now, wind):
    """When an account full now gets back under `wind`: the latest reset among its full windows."""
    times = []
    for key in WINDOWS:
        w = (usage or {}).get(key) or {}
        used = effective(w, now)
        if used is not None and used >= wind:
            if not isinstance(w.get("resets_at"), (int, float)):
                return None
            times.append(w["resets_at"])
    return max(times) if times else None


def idle_why(m, now, grace=MARK_GRACE):
    """None when a marked session is idle: it ended a turn (Stop hook, `stopped_at`) after it
    marked itself and after its last tool call (PreToolUse hook, `busy_at`), and neither that nor
    its transcript has moved for `grace` seconds. A session without those hooks (Bosun before
    0.57.0, `hooks` false) counts as idle once its mark and its transcript are LEGACY_GRACE old.
    Otherwise the reason it is not."""
    if m.get("hooks") is False and not m.get("stopped_at") and not m.get("busy_at"):
        if not m.get("transcript"):
            return "has no activity hooks and no transcript was found, so it cannot be seen to be idle"
        quiet = now - max(m.get("marked_at", now), m.get("transcript_mtime", 0))
        if quiet < LEGACY_GRACE:
            return "has no activity hooks; idle once its transcript is quiet for %d min" % (LEGACY_GRACE // 60)
        return None
    stopped = m.get("stopped_at")
    if not stopped or stopped < max(m.get("marked_at", 0), m.get("busy_at", 0)):
        return "has not ended its turn since it marked itself or since its last tool call"
    last = max(stopped, m.get("busy_at", 0), m.get("transcript_mtime", 0))
    if now - last < grace:
        return "active under %ds ago" % grace
    return None


def switch_ready(live, marks, cycle, now, grace=MARK_GRACE):
    """Every live Claude process must have marked itself in this cycle and be idle (idle_why).
    Returns (ready, blockers): blockers are the live processes that are not."""
    blockers = []
    for proc in live:
        m = marks.get(proc["pid"])
        if not m or m.get("cycle") != cycle:
            blockers.append(dict(proc, why="not marked"))
            continue
        why = idle_why(m, now, grace)
        if why:
            blockers.append(dict(proc, why=why))
    return not blockers, blockers


def is_claude_cmd(argv):
    """A Claude Code session process: the `claude` binary, the desktop app's ccd-cli, or the
    npm cli.js under node. Not the desktop app's remote server, and not tools named claude-*."""
    if not argv:
        return False
    exe = os.path.basename(argv[0])
    if exe == "claude" or "/ccd-cli/" in argv[0]:
        return True
    if exe in ("node", "bun") and any(a.endswith("@anthropic-ai/claude-code/cli.js") for a in argv[1:2]):
        return True
    return False


def account_for_email(email, accounts):
    for name, mail in sorted(accounts.items()):
        if email and mail == email:
            return name
    return None


def stamp(epoch):
    try:
        return time.strftime("%a %b %d %H:%M UTC", time.gmtime(float(epoch)))
    except (TypeError, ValueError):
        return "unknown"


def slug(path):
    # Same slug as session-start.sh and bosun-checkpoint.
    return path.lstrip("/").replace("/", "-").replace(" ", "-")


def describe_phase(status):
    used, key = status.get("used"), status.get("window")
    req = status.get("request")
    head = ("a switch was asked for by hand%s; " % (" (to %s)" % req["to"] if req.get("to") else "")) if req else ""
    head += "account %s at %s%% of its %s limit (resets %s)" % (
        status.get("account") or "unknown", "?" if used is None else round(used),
        LABEL.get(key, "usage"), stamp(status.get("resets_at")))
    nxt = status.get("next_account")
    tail = "next account: %s" % nxt if nxt else "no stored account has room"
    if not status.get("armed"):
        tail += "; the watcher is not armed, so it will not switch by itself"
    return "%s; %s" % (head, tail)


# ---------- box state ----------

def read_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2, sort_keys=True)
    os.replace(tmp, path)


def log(msg):
    try:
        os.makedirs(BASE, exist_ok=True)
        with open(LOG, "a") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), msg))
    except OSError:
        pass


def notify(msg, dry):
    cmd = os.environ.get("BOSUN_NOTIFY_CMD")
    if dry:
        print("  would notify: %s%s" % (msg, "" if cmd else " (BOSUN_NOTIFY_CMD unset: log only)"))
        return
    log("notify: " + msg)
    if cmd:
        try:
            subprocess.run(shlex.split(cmd) + [msg], timeout=30, capture_output=True)
        except (OSError, subprocess.SubprocessError) as e:
            log("notify failed: %s" % e)


def stored_accounts():
    """{name: email} from ~/.claude-accounts/*/account.json. Never opens credentials.json."""
    out = {}
    for d in sorted(glob.glob(os.path.join(ACCOUNTS, "*", ""))):
        name = os.path.basename(d.rstrip("/"))
        a = read_json(os.path.join(d, "account.json")) or {}
        out[name] = (a.get("oauthAccount") or {}).get("emailAddress")
    return out


def current_email():
    return ((read_json(STATE) or {}).get("oauthAccount") or {}).get("emailAddress")


def usage_records():
    out = []
    for path in glob.glob(os.path.join(USAGE_DIR, "*.json")):
        r = read_json(path)
        if isinstance(r, dict):
            r["_sid"] = os.path.basename(path)[:-5]
            out.append(r)
    return out


def proc_argv(pid):
    try:
        with open("/proc/%d/cmdline" % pid, "rb") as f:
            return [a.decode(errors="replace") for a in f.read().split(b"\0") if a]
    except OSError:
        return []


def proc_ppid(pid):
    try:
        with open("/proc/%d/stat" % pid) as f:
            return int(f.read().rsplit(")", 1)[1].split()[1])
    except (OSError, ValueError, IndexError):
        return 0


def proc_cwd(pid):
    try:
        return os.readlink("/proc/%d/cwd" % pid)
    except OSError:
        return None


def live_sessions():
    """This user's running Claude Code processes: [{pid, cwd, argv0, title}]."""
    out = []
    uid = os.getuid()
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        pid = int(entry)
        try:
            if os.stat("/proc/%d" % pid).st_uid != uid:
                continue
        except OSError:
            continue
        argv = proc_argv(pid)
        if is_claude_cmd(argv):
            out.append({"pid": pid, "cwd": proc_cwd(pid), "argv0": argv[0], "title": arg_value(argv, "--remote-control")})
    return sorted(out, key=lambda p: p["pid"])


def arg_value(argv, flag):
    for i, a in enumerate(argv):
        if a == flag and i + 1 < len(argv):
            return argv[i + 1]
        if a.startswith(flag + "="):
            return a.split("=", 1)[1]
    return None


def load_marks():
    marks = {}
    for path in glob.glob(os.path.join(MARKS, "*.json")):
        m = read_json(path)
        if isinstance(m, dict) and isinstance(m.get("pid"), int):
            m["_path"] = path
            try:
                m["transcript_mtime"] = os.path.getmtime(m["transcript"]) if m.get("transcript") else 0
            except OSError:
                m["transcript_mtime"] = 0
            marks[m["pid"]] = m
    return marks


def tmux_has(name):
    return subprocess.run(["tmux", "has-session", "-t", "=" + name], capture_output=True).returncode == 0


def pane_pid(pane):
    out = subprocess.run(["tmux", "display-message", "-p", "-t", pane, "#{pane_pid}"], capture_output=True, text=True)
    try:
        return int(out.stdout.strip())
    except ValueError:
        return None


def proc_tmux(pid):
    """(pane id, session name) of a process started inside tmux, from its environment."""
    try:
        with open("/proc/%d/environ" % pid, "rb") as f:
            env = dict(e.split(b"=", 1) for e in f.read().split(b"\0") if b"=" in e)
    except OSError:
        return None, None
    pane = env.get(b"TMUX_PANE", b"").decode() or None
    if not pane:
        return None, None
    out = subprocess.run(["tmux", "display-message", "-p", "-t", pane, "#S"], capture_output=True, text=True)
    return pane, out.stdout.strip() or None


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


# ---------- actions ----------

def stop_session(proc, mark, dry):
    """Ask a checkpointed, idle session to exit: /exit in its tmux pane, else SIGTERM."""
    pid, pane = proc["pid"], (mark or {}).get("tmux_pane")
    if dry:
        how = ("type /exit in tmux pane %s (%s) if the pane still runs it, else SIGTERM" % (pane, (mark or {}).get("tmux"))
               if pane else "send SIGTERM")
        print("  would stop pid %d (%s, %s): %s" % (pid, (mark or {}).get("role", "?"), proc.get("cwd"), how))
        return True
    if pane and pane_pid(pane) == pid:
        subprocess.run(["tmux", "send-keys", "-t", pane, "/exit", "Enter"], capture_output=True)
        if wait_gone(pid, 60):
            return True
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        return True
    return wait_gone(pid, 30)


def wait_gone(pid, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if not alive(pid):
            return True
        time.sleep(2)
    return not alive(pid)


def write_launcher(name, cwd, title, mode, prompt):
    """A launcher script and prompt file under ~/.claude/bosun/restart/; returns the script path.
    The script runs in a login shell so tmux started from a timer gets the user's PATH."""
    os.makedirs(RESTART_DIR, exist_ok=True)
    pfile = os.path.join(RESTART_DIR, name + ".prompt.md")
    sfile = os.path.join(RESTART_DIR, name + ".sh")
    with open(pfile, "w") as f:
        f.write(prompt)
    with open(sfile, "w") as f:
        f.write("#!/bin/bash -l\ncd %s || exit 1\nexec claude --remote-control %s --permission-mode %s \"$(cat %s)\"\n" % (
            shlex.quote(cwd), shlex.quote(title), shlex.quote(mode), shlex.quote(pfile)))
    os.chmod(sfile, 0o755)
    return sfile


def tmux_name(base):
    base = re.sub(r"[^A-Za-z0-9_-]", "-", base)[:40] or "bosun"
    name, n = base, 2
    while tmux_has(name):
        name, n = "%s-%d" % (base, n), n + 1
    return name


def start_in_tmux(tmux, cwd, title, mode, prompt, dry):
    name = tmux_name(tmux)
    if dry:
        print("  would start tmux session %s in %s: claude --remote-control %s --permission-mode %s \"<prompt>\"" % (
            name, cwd, shlex.quote(title), mode))
        print("    prompt: " + prompt.replace("\n", "\n    "))
        return name
    script = write_launcher(name, cwd, title, mode, prompt)
    out = subprocess.run(["tmux", "new-session", "-d", "-s", name, "-c", cwd, "bash -l " + shlex.quote(script)],
                         capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError("tmux new-session %s failed: %s" % (name, out.stderr.strip()))
    return name


def hub_prompt(mark, frm, to):
    project = mark["project"]
    ckpt = os.path.join(BASE, "checkpoints", slug(project) + ".md")
    lines = [
        "You are the Bosun hub for %s, restarted by Bosun's usage watcher after an account switch "
        "(%s to %s, %s). This is a fresh session, not a resumed one." % (project, frm or "?", to, stamp(time.time())),
        "1. Read the spec, then your hand-off checkpoint, which the SessionStart hook prints (%s)." % ckpt,
        "2. Send the user a push notification: \"%s hub restarted on %s after the usage switch.\"" % (os.path.basename(project), to),
        "3. Restart your lanes from their checkpoints: `python3 %s restart-lanes --project %s`. Check each one it "
        "starts is running and tell each lane you are back." % (BIN, shlex.quote(project)),
        "4. Start your hub watcher again and continue the run from the checkpoint's next steps.",
    ]
    if mark.get("transcript"):
        lines.append("Your previous transcript (%s) is only for looking up a specific detail the checkpoint lacks; "
                     "do not resume it." % mark["transcript"])
    return "\n".join(lines) + "\n"


def lane_prompt(mark):
    ckpt = os.path.join(BASE, "checkpoints", slug(mark["cwd"]) + ".md")
    lines = [
        "You are a Bosun lane for the hub in %s, restarted after a usage-limit account switch. This is a fresh "
        "session, not a resumed one." % mark.get("hub_project", "?"),
        "Read the spec, then your checkpoint, which the SessionStart hook prints (%s), and continue from where it stops." % ckpt,
    ]
    if mark.get("brief"):
        lines.append("Your original brief is %s: read it and keep its rules (how to reach the hub, shared rules, how "
                     "to finish)." % mark["brief"])
    lines.append("Tell the hub you are back.")
    return "\n".join(lines) + "\n"


# ---------- commands ----------

def default_status():
    return {"cycle": 1, "phase": "ok", "accounts": {}, "account": None, "account_since": 0}


def observe(status, now, records, accounts, email, live, marks, armed, request=None):
    """Fold a new reading, any switch request and the box's sessions into the status. No side effects."""
    wind, ckpt = limits()
    had_request = bool(status.get("request"))
    status["request"] = request
    account = account_for_email(email, accounts)
    if account is None and status.get("account"):
        account = status["account"]  # ~/.claude.json unreadable or mid-write: not a switch
    hand_switch = bool(status.get("account")) and account != status.get("account")
    if account != status.get("account"):
        # A switch by hand happened after the last tick: from then on, records belong to the new
        # account, except from sessions seen reporting before it (they keep the login they started with).
        status["account_since"] = status.get("updated_at", now) if hand_switch else 0
        status["old_sessions"] = sorted(set(status.get("seen_sessions") or ())) if hand_switch else []
        status["account"] = account
    status["seen_sessions"] = sorted(set(status.get("old_sessions") or ()) | {
        r.get("_sid") for r in records if r.get("_sid") and now - r.get("recorded_at", 0) <= FRESH})
    r = reading(records, status.get("account_since", 0), now, set(status.get("old_sessions") or ()))
    known = status.setdefault("accounts", {})
    if account and r:
        known[account] = r
    used, key, resets = worst(known.get(account), now)
    status.update(used=used, window=key, resets_at=resets, reading_at=(known.get(account) or {}).get("recorded_at"))
    prev = status.get("phase", "ok")
    if hand_switch and request and request.get("from") != account:
        status["request_done"] = True  # switched by hand: the request is met
        status["request"] = request = None
    cancelled = had_request and not request and not hand_switch and prev in ("checkpoint", "switching", "exhausted") \
        and phase_for(used, wind, ckpt) != "checkpoint"
    if cancelled or (not request and release_held(prev, armed, hand_switch, used, wind)):
        # Sessions that marked themselves before this stay stopped: the watcher restarts hubs only
        # after its own switch. A new cycle means their marks no longer count.
        status["cycle"] = status.get("cycle", 1) + 1
        status["released"] = {"at": now, "from_phase": prev, "why": "switch by hand" if hand_switch else
                              "switch request withdrawn" if cancelled else "reset, unarmed"}
        prev = "ok"
    status["phase"] = next_phase(prev, used, wind, ckpt)
    if request and RANK[status["phase"]] < RANK["checkpoint"]:
        status["phase"] = "checkpoint"
    if RANK[status["phase"]] >= 1 and RANK.get(prev, 0) == 0:
        status["episode"] = status.get("episode", 0) + 1  # a new wind-down within this cycle
        status["checkpoint_since"] = None
    if status["phase"] == "checkpoint" and not status.get("checkpoint_since"):
        status["checkpoint_since"] = now
    if request and request.get("to"):
        used_to = worst(known.get(request["to"]), now)[0]
        status["next_account"] = request["to"]
        status["next_why"] = "asked for by hand (%s)" % ("no reading yet" if used_to is None else "%d%% used" % used_to)
    else:
        status["next_account"], status["next_why"] = pick_account(accounts.keys(), known, account, now, wind,
                                                                  leave=bool(request))
    status["armed"] = armed
    status["thresholds"] = {"wind_down": wind, "checkpoint": ckpt}
    status["live"] = [{"pid": p["pid"], "cwd": p["cwd"], "title": p.get("title"),
                       "marked": (marks.get(p["pid"]) or {}).get("cycle") == status["cycle"]} for p in live]
    status["checkpointed"] = [{k: m.get(k) for k in ("pid", "role", "project", "cwd", "title", "tmux", "hub_project")}
                              for m in marks.values() if m.get("cycle") == status["cycle"]]
    status["updated_at"] = now
    status["updated"] = stamp(now)
    return status


def prune_marks(now, days=8):
    for path in glob.glob(os.path.join(MARKS, "*")):
        try:
            if now - os.path.getmtime(path) > days * 86400:
                os.remove(path)
        except OSError:
            pass


def tick(dry, armed=None):
    now = time.time()
    if not dry:
        prune_marks(now)
    status = read_json(STATUS) or default_status()
    armed = os.path.exists(ARMED) if armed is None else armed
    live, marks = live_sessions(), load_marks()  # live is sorted by pid
    prev = status.get("phase")
    observe(status, now, usage_records(), stored_accounts(), current_email(), live, marks, armed, read_json(REQUEST))
    if status["phase"] != prev and not dry:
        log("phase %s -> %s: %s" % (prev, status["phase"], describe_phase(status)))
    if RANK.get(status["phase"], 0) >= RANK["checkpoint"]:
        settle(status, live, marks, now, dry)
    status["message"] = describe_phase(status)
    if dry:
        print(json.dumps({k: status.get(k) for k in ("phase", "account", "used", "window", "next_account", "armed",
                                                   "request", "waiting_on")}, indent=2, default=str))
    else:
        if status.pop("request_done", False):
            try:
                os.remove(REQUEST)
            except OSError:
                pass
            log("switch request met")
        write_json(STATUS, status)
    return status


def settle(status, live, marks, now, dry):
    """Checkpoint and later: switch once every live session has marked itself."""
    ready, blockers = switch_ready(live, marks, status["cycle"], now)
    status["waiting_on"] = [{"pid": b["pid"], "cwd": b["cwd"], "title": b.get("title"), "why": b["why"]} for b in blockers]
    if not ready:
        status["phase"] = "checkpoint" if status["phase"] == "switching" else status["phase"]
        key = "%s.%s" % (status.get("cycle"), status.get("episode"))
        since = status.get("checkpoint_since") or now
        if now - since >= BLOCKED_NOTICE and status.get("blocked_notified") != key:
            status["blocked_notified"] = key
            notify("Bosun: the account switch has waited %d min on %d Claude session(s) that have not checkpointed "
                   "and gone idle: %s" % ((now - since) // 60, len(blockers), "; ".join(
                       "pid %d %s (%s)" % (b["pid"], b["cwd"], b["why"]) for b in blockers[:6])), dry)
        return
    target = status.get("next_account")
    if not target:
        if status["phase"] != "exhausted":
            notify("Bosun: every Claude account on the box is near its limit; the checkpointed sessions stay idle "
                   "and nothing is switched. %s" % status.get("next_why", ""), dry)
        status["phase"] = "exhausted"
        return
    status["phase"] = "switching"
    if not status.get("armed") and not dry:
        status["waiting_on"] = [{"why": "not armed: run `usage-watch.py arm` (or switch by hand) to let it switch"}]
        return
    if dry:
        print("Every live Claude session has marked itself. The armed watcher would now:")
    if not dry:
        # Re-read every mark just before stopping any: a session woken since the gate is busy again.
        fresh = load_marks()
        for proc in live:
            m = fresh.get(proc["pid"])
            why = "mark gone" if not m else idle_why(m, time.time())
            if why:
                status["phase"] = "checkpoint"
                status["waiting_on"] = [{"pid": proc["pid"], "cwd": proc["cwd"], "why": why}]
                log("stop postponed: pid %d %s" % (proc["pid"], why))
                return
    for proc in live:
        if not dry:  # and again right before each stop, since each can take up to 90 s
            m = load_marks().get(proc["pid"])
            why = "mark gone" if not m else idle_why(m, time.time())
            if why:
                status["phase"] = "checkpoint"
                status["waiting_on"] = [{"pid": proc["pid"], "cwd": proc["cwd"], "why": why}]
                log("stop postponed: pid %d %s" % (proc["pid"], why))
                return
        if not stop_session(proc, marks.get(proc["pid"]), dry):
            notify("Bosun: pid %d (%s) did not exit; switch postponed." % (proc["pid"], proc["cwd"]), dry)
            return
    if not dry:
        left = live_sessions()
        if left:
            status["waiting_on"] = [{"pid": p["pid"], "cwd": p["cwd"], "why": "started after the stop"} for p in left]
            return
    frm = status.get("account")
    if target != frm:
        if dry:
            print("  would run: claude-account use %s   (%s)" % (target, status.get("next_why")))
        else:
            out = subprocess.run(["claude-account", "use", target], capture_output=True, text=True)
            if out.returncode != 0:
                notify("Bosun: claude-account use %s failed: %s" % (target, out.stderr.strip()[:200]), dry)
                return
            log(out.stdout.strip())
    elif dry:
        print("  would stay on %s (%s)" % (target, status.get("next_why")))
    hubs = [m for m in marks.values() if m.get("cycle") == status["cycle"] and m.get("role") == "hub"]
    started = []
    for m in hubs:
        try:
            started.append(start_in_tmux("hub-" + os.path.basename(m["project"]), m["project"], m["title"],
                                         m.get("permission_mode") or "auto", hub_prompt(m, frm, target), dry))
        except (RuntimeError, OSError) as e:
            notify("Bosun: could not restart the hub for %s: %s" % (m["project"], e), dry)
    if not hubs and dry:
        print("  no hub marked itself, so no hub would be restarted")
    if dry:
        return
    status["last_switch"] = {"at": now, "from": frm, "to": target, "hubs": [m["project"] for m in hubs],
                             "tmux": started}
    status["cycle"] += 1
    status["account"], status["account_since"], status["phase"] = target, now, "ok"
    if status.get("request"):
        status["request"], status["request_done"] = None, True
    status["waiting_on"] = []
    log("switched %s -> %s; restarted hubs: %s" % (frm, target, ", ".join(started) or "none"))
    notify("Bosun: switched Claude account %s to %s; restarted %d hub(s)." % (frm, target, len(started)), dry)


def has_hooks(pid, now):
    """Whether this session runs Bosun 0.57.0's activity hook: its PreToolUse hook has touched <pid>.hooks
    (pruned with the marks after 8 days, so a reused pid is unlikely to inherit one)."""
    return os.path.exists(os.path.join(MARKS, "%d.hooks" % pid))


def own_transcript(cwd):
    """The newest transcript in this folder's project directory, when written in the last 2 minutes:
    the calling session's own, since it just ran the tool that runs this."""
    files = glob.glob(os.path.join(HOME, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", cwd), "*.jsonl"))
    if not files:
        return None
    newest = max(files, key=os.path.getmtime)
    return newest if time.time() - os.path.getmtime(newest) <= 120 else None


def find_claude_pid():
    pid = os.getppid()
    for _ in range(12):
        if pid <= 1:
            return None
        if is_claude_cmd(proc_argv(pid)):
            return pid
        pid = proc_ppid(pid)
    return None


def cmd_mark(a):
    pid = find_claude_pid()
    if not pid:
        print("usage-watch: no Claude Code process above this shell; run mark from the session's own Bash tool")
        return 1
    argv = proc_argv(pid)
    cwd = proc_cwd(pid) or os.getcwd()
    status = read_json(STATUS) or default_status()
    pane, tmux = proc_tmux(pid)
    project = os.path.abspath(os.path.expanduser(a.project or cwd))
    title = a.title or arg_value(argv, "--remote-control") or (
        "%s hub (dev box)" % os.path.basename(project) if a.role == "hub" else "Lane: %s" % os.path.basename(cwd))
    mark = {
        "pid": pid, "role": a.role, "cycle": status.get("cycle", 1), "marked_at": time.time(),
        "project": project, "cwd": cwd, "title": title, "tmux": tmux, "tmux_pane": pane,
        "permission_mode": a.permission_mode or arg_value(argv, "--permission-mode") or "auto",
        "hub_project": os.path.abspath(os.path.expanduser(a.hub_project)) if a.hub_project else None,
        "brief": os.path.abspath(os.path.expanduser(a.brief)) if a.brief else None,
        "session_id": a.session_id, "transcript": a.transcript or own_transcript(cwd),
        "transcript_guessed": not a.transcript,
        "hooks": has_hooks(pid, time.time()),
    }
    if a.role == "lane" and not mark["hub_project"]:
        print("usage-watch: a lane gives --hub-project (its hub's project folder) so the hub can restart it")
        return 2
    write_json(os.path.join(MARKS, "%d.json" % pid), mark)
    print("marked pid %d as a checkpointed %s (cycle %d, %s). End your turn now; the watcher stops this session "
          "once every Claude session on the box has marked itself and gone idle." % (pid, a.role, mark["cycle"], title))
    if not mark["hooks"]:
        print("This session has no Bosun activity hooks (started before 0.57.0), so the watcher counts it idle "
              "once its transcript has been quiet for %d minutes. Do not start more work." % (LEGACY_GRACE // 60))
    return 0


def cmd_restart_lanes(a):
    project = os.path.abspath(os.path.expanduser(a.project))
    status = read_json(STATUS) or default_status()
    cycle = status.get("cycle", 1)
    lanes = [m for m in load_marks().values()
             if m.get("role") == "lane" and m.get("hub_project") == project and m.get("cycle") == cycle - 1
             and not m.get("restarted")]
    if not lanes:
        print("no lanes of %s were marked before the last switch" % project)
        return 0
    for m in sorted(lanes, key=lambda m: m["cwd"]):
        if not os.path.isdir(m["cwd"]):
            print("skipped %s: worktree %s is gone" % (m["title"], m["cwd"]))
            continue
        name = start_in_tmux(m.get("tmux") or "lane-" + os.path.basename(m["cwd"]), m["cwd"], m["title"],
                             m.get("permission_mode") or "auto", lane_prompt(m), a.dry_run)
        if not a.dry_run:
            m["restarted"] = {"at": time.time(), "tmux": name}
            path = m.pop("_path")
            m.pop("transcript_mtime", None)
            write_json(path, m)
            print("started %s in tmux session %s (%s)" % (m["title"], name, m["cwd"]))
    return 0


def cmd_request(a):
    accounts = stored_accounts()
    current = account_for_email(current_email(), accounts)
    if a.to and a.to not in accounts:
        print("usage-watch: no stored account %s; stored: %s" % (a.to, ", ".join(sorted(accounts)) or "none"))
        return 2
    if a.to and a.to == current:
        print("usage-watch: %s is the account in use already" % a.to)
        return 2
    if not a.to and len([n for n in accounts if n != current]) == 0:
        print("usage-watch: no other stored account to switch to")
        return 2
    write_json(REQUEST, {"at": time.time(), "to": a.to, "from": current, "by": a.by})
    log("switch requested%s by %s" % (" to " + a.to if a.to else "", a.by or "?"))
    armed = os.path.exists(ARMED)
    print("Switch requested%s. At its next tick (within about 3 minutes) the watcher enters checkpoint: every "
          "session is told to checkpoint and mark itself, and once every live Claude session has marked itself and "
          "gone idle it switches and restarts the marked hubs.%s Withdraw with `usage-watch.py cancel-switch`."
          % (" to " + a.to if a.to else " to the stored account with the most room",
             " The watcher is armed, so it will switch by itself." if armed else " The watcher is NOT armed, so it will stop at that point and switch nothing until "
             "`usage-watch.py arm`."))
    return 0


def cmd_cancel(_a):
    if not os.path.exists(REQUEST):
        print("no switch request to withdraw")
        return 0
    os.remove(REQUEST)
    log("switch request withdrawn")
    print("Switch request withdrawn. Below 95% the next tick leaves checkpoint and starts a new cycle; sessions that "
          "already marked themselves and stopped stay stopped, so tell each to carry on (or restart it).")
    return 0


def cmd_sessions(a):
    now = time.time()
    status = read_json(STATUS) or default_status()
    cycle, marks = status.get("cycle", 1), load_marks()
    project = os.path.abspath(os.path.expanduser(a.project)) if a.project else None
    rows = []
    for p in live_sessions():
        if project and (p["cwd"] or "") != project and not (p["cwd"] or "").startswith(project + os.sep):
            continue
        m = marks.get(p["pid"])
        marked = bool(m and m.get("cycle") == cycle)
        state = ("idle" if not idle_why(m, now) else "busy: " + idle_why(m, now)) if marked else "not marked"
        hooks = has_hooks(p["pid"], now) or bool(m and m.get("stopped_at"))
        pane, tmux = proc_tmux(p["pid"])
        rows.append((p, state, hooks, tmux, pane))
        print("pid %-8d %-10s %-12s tmux %-16s %s\n             %s" % (
            p["pid"], "marked" if marked else "unmarked", "hooks" if hooks else "no hooks", tmux or "-",
            p.get("title") or "(no title)", p["cwd"]) + ("" if state in ("not marked",) else "\n             " + state))
    print("\n%d live session(s); phase %s, cycle %d." % (len(rows), status.get("phase"), cycle))
    if any(not h for _, _, h, _, _ in rows):
        print("\nSessions marked \"no hooks\" started before Bosun 0.57.0: those before 0.56.0 hear no phase at all, and "
              "the watcher can see none of them go idle except by a quiet transcript. Send each this message "
              "(SendMessage to its title; for one you cannot reach, tell the user its tmux session):\n")
        print(LEGACY_MESSAGE)
    return 0


LEGACY_MESSAGE = (
    "Bosun usage switch: checkpoint now, at the next safe point and never mid-edit. Commit and push your work to "
    "your branch, bring your slice record up to date, write /bosun-checkpoint, then run "
    "`python3 ~/.claude/bosun/bin/usage-watch.py mark --role lane --hub-project <your hub's project folder>` "
    "(add `--brief <file>` if your prompt came from one; a hub or other session uses `--role hub` or `--role other`) "
    "and end your turn. Start nothing new. The watcher switches accounts once every session has marked itself and "
    "gone idle, and your hub restarts you from your checkpoint.")


def guess_marks(live, cycle, now):
    """Dry run only: what marks would look like if every live session marked itself now."""
    marks, hubs = {}, set()
    for p in live:  # oldest first, so a project's longest-running root session is taken as its hub
        cwd = p["cwd"] or "?"
        hub_project = cwd.split("/.claude/worktrees/")[0] if "/.claude/worktrees/" in cwd else None
        role = "lane" if hub_project else ("hub" if os.path.exists(os.path.join(cwd, "SPEC.md")) and cwd not in hubs
                                           else "other")
        if role == "hub":
            hubs.add(cwd)
        pane, tmux = proc_tmux(p["pid"])
        marks[p["pid"]] = {"pid": p["pid"], "role": role, "cycle": cycle, "marked_at": now - 3 * MARK_GRACE,
                           "stopped_at": now - 2 * MARK_GRACE, "tmux_pane": pane, "tmux": tmux,
                           "project": hub_project or cwd, "cwd": cwd, "hub_project": hub_project,
                           "title": p.get("title") or ("%s hub (dev box)" % os.path.basename(cwd) if role == "hub" else cwd),
                           "permission_mode": "auto"}
    return marks


def cmd_dry_run(a):
    wind, ckpt = limits()
    now = time.time()
    status = read_json(STATUS) or default_status()
    accounts, live = stored_accounts(), live_sessions()
    real_marks = load_marks()
    print("Dry run: nothing is written, stopped, switched or started.\n")
    if a.request:
        return dry_run_request(a, status, now, accounts, live, real_marks)
    observe(status, now, usage_records(), accounts, current_email(), live, real_marks, True, read_json(REQUEST))
    print("1. Now: %s; phase %s." % (describe_phase(status), status["phase"]))
    known = status["accounts"]
    for name in sorted(accounts):
        used, key, resets = worst(known.get(name), now)
        print("   %s %s: %s" % ("*" if name == status["account"] else " ", name,
                                "no reading yet" if used is None else "%d%% %s, resets %s" % (used, LABEL[key], stamp(resets))))
    used_now = dict(known)
    if status.get("account"):
        used_now[status["account"]] = {"seven_day": {"used": ckpt, "resets_at": status.get("resets_at") or now + 86400}}
    nxt, why = pick_account(accounts.keys(), used_now, status.get("account"), now, wind)
    sim = dict(status, phase="wind-down", used=max(wind, status.get("used") or 0), next_account=nxt, next_why=why)
    print("\n2. At %d%%: phase wind-down. A hub's watcher wakes it with:\n   %s\n   and each session is told once: %s"
          % (wind, hub_line(sim), PHASE_DO["wind-down"]))
    sim = dict(sim, phase="checkpoint", used=max(ckpt, status.get("used") or 0))
    print("\n3. At %d%%: phase checkpoint. hub-watch wakes the hub with:\n   %s\n   and each session is told once: %s"
          % (ckpt, hub_line(sim), PHASE_DO["checkpoint"]))
    ready, blockers = switch_ready(live, real_marks, status["cycle"], now)
    print("   Live Claude sessions: %d. Not yet marked (the switch waits for these):" % len(live))
    for b in blockers:
        print("     pid %d  %s  %s  (%s)" % (b["pid"], b["cwd"], b.get("title") or "", b["why"]))
    print("\n4. Supposing every one of them marks itself (roles guessed from their folders):")
    marks = dict(guess_marks(live, status["cycle"], now))
    marks.update({p: m for p, m in real_marks.items() if m.get("cycle") == status["cycle"]})
    for m in sorted(marks.values(), key=lambda m: (m["role"], m["cwd"])):
        print("     %-5s pid %d  %s" % (m["role"], m["pid"], m["cwd"]))
    print("\n5. Switch step (as the armed timer would run it):")
    settle(sim, live, marks, now, True)
    print("\n6. Each restarted hub then runs restart-lanes for its project. Lanes it would start:")
    for m in sorted(marks.values(), key=lambda m: m["cwd"]):
        if m["role"] == "lane":
            print("   %s in %s" % (m["title"], m["cwd"]))
    print("\nArmed now: %s (%s)." % (os.path.exists(ARMED), ARMED))
    return 0


def dry_run_request(a, status, now, accounts, live, real_marks):
    """The loop after `request-switch [--to NAME]`, from the usage as it is now."""
    if a.to and a.to not in accounts:
        print("no stored account %s" % a.to)
        return 2
    if a.to and a.to == account_for_email(current_email(), accounts):
        print("%s is the account in use; request-switch refuses that" % a.to)
        return 2
    observe(status, now, usage_records(), accounts, current_email(), live, real_marks, True, read_json(REQUEST))
    print("1. Now: %s; phase %s." % (describe_phase(status), status["phase"]))
    req = {"at": now, "to": a.to, "from": status.get("account"), "by": "dry run"}
    sim = observe(json.loads(json.dumps(status)), now, usage_records(), accounts, current_email(), live, real_marks,
                  True, req)
    sim["message"] = describe_phase(sim)
    print("\n2. After `request-switch%s`, the next tick: phase %s (episode %s). hub-watch wakes each hub with:\n   %s"
          % (" --to " + a.to if a.to else "", sim["phase"], sim.get("episode"), hub_line(sim)))
    print("   Next account: %s (%s)." % (sim.get("next_account"), sim.get("next_why")))
    ready, blockers = switch_ready(live, real_marks, sim["cycle"], now)
    print("\n3. The switch waits for these %d live sessions to mark themselves and go idle:" % len(blockers))
    for b in blockers:
        pane, tmux = proc_tmux(b["pid"])
        print("     pid %d  %s  %s  tmux %s  (%s)" % (b["pid"], b["cwd"], b.get("title") or "", tmux or "-", b["why"]))
    print("\n4. Supposing every one of them marks itself, the switch step:")
    marks = dict(guess_marks(live, sim["cycle"], now))
    marks.update({p: m for p, m in real_marks.items() if m.get("cycle") == sim["cycle"]})
    settle(sim, live, marks, now, True)
    print("   and the request file is removed, so the next cycle runs on usage alone.")
    print("\nArmed now: %s (%s)." % (os.path.exists(ARMED), ARMED))
    return 0


PHASE_DO = {"wind-down": "start no new slice, lane or long job; finish the step you are on",
            "checkpoint": "lanes commit, push, checkpoint and mark; the hub writes its hand-off, marks itself and "
                          "ends its turn"}


def hub_line(status):
    """The line hub-watch.py prints for this status (its usage_event)."""
    return "usage: phase %s; %s. Follow the core rules, \"Usage limits\"." % (status.get("phase"), describe_phase(status))


def cmd_install(_a):
    unit_dir = os.path.join(HOME, ".config", "systemd", "user")
    os.makedirs(unit_dir, exist_ok=True)
    with open(os.path.join(unit_dir, "bosun-usage-watch.service"), "w") as f:
        f.write("[Unit]\nDescription=Bosun usage watcher (one tick)\n\n[Service]\nType=oneshot\n"
                # Hubs it restarts may start a tmux server inside this unit: let them outlive the tick.
                "KillMode=process\n"
                "Environment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin:/bin\n"
                "EnvironmentFile=-%h/.claude/bosun/usage-watch.env\n"
                "ExecStart=/usr/bin/env python3 %h/.claude/bosun/bin/usage-watch.py tick\n")
    with open(os.path.join(unit_dir, "bosun-usage-watch.timer"), "w") as f:
        f.write("[Unit]\nDescription=Run the Bosun usage watcher every 3 minutes\n\n[Timer]\n"
                "OnBootSec=2min\nOnUnitActiveSec=3min\nAccuracySec=30s\n\n[Install]\nWantedBy=timers.target\n")
    for args in (["daemon-reload"], ["enable", "--now", "bosun-usage-watch.timer"]):
        out = subprocess.run(["systemctl", "--user"] + args, capture_output=True, text=True)
        if out.returncode != 0:
            print("systemctl --user %s failed: %s" % (" ".join(args), out.stderr.strip()))
            return 1
    print("installed bosun-usage-watch.timer (every 3 minutes). It is %s; `usage-watch.py arm` lets it switch."
          % ("armed" if os.path.exists(ARMED) else "not armed"))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tick")
    t.add_argument("--dry-run", action="store_true")
    d = sub.add_parser("dry-run")
    d.add_argument("--request", action="store_true", help="walk the loop after request-switch")
    d.add_argument("--to", help="with --request: the account asked for")
    q = sub.add_parser("request-switch")
    q.add_argument("--to", help="stored account to switch to (default: the one with the most room)")
    q.add_argument("--by", help="who asked, for the log (a hub's title)")
    sub.add_parser("cancel-switch")
    se = sub.add_parser("sessions")
    se.add_argument("--project", help="only sessions under this folder")
    m = sub.add_parser("mark")
    m.add_argument("--role", choices=("hub", "lane", "other"), required=True)
    m.add_argument("--title", help="session title (default: its --remote-control title)")
    m.add_argument("--project", help="hub: its project folder (default: the session's folder)")
    m.add_argument("--hub-project", help="lane: its hub's project folder")
    m.add_argument("--brief", help="lane: its brief file")
    m.add_argument("--permission-mode", help="default: the session's own, else auto")
    m.add_argument("--session-id")
    m.add_argument("--transcript")
    r = sub.add_parser("restart-lanes")
    r.add_argument("--project", required=True)
    r.add_argument("--dry-run", action="store_true")
    sub.add_parser("status")
    sub.add_parser("arm")
    sub.add_parser("disarm")
    sub.add_parser("install")
    a = ap.parse_args()
    if a.cmd == "dry-run" and a.to and not a.request:
        ap.error("--to needs --request")
    if a.cmd == "tick" and a.dry_run:
        tick(True)
        return 0
    if a.cmd == "tick":
        os.makedirs(BASE, exist_ok=True)
        with open(LOCK, "w") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                print("another tick is running")
                return 0
            tick(a.dry_run)
        return 0
    if a.cmd == "status":
        s = read_json(STATUS)
        print(json.dumps(s, indent=2) if s else "no status yet (%s)" % STATUS)
        return 0
    if a.cmd == "arm":
        os.makedirs(BASE, exist_ok=True)
        open(ARMED, "w").close()
        log("armed")
        print("armed: the watcher may now stop checkpointed sessions, switch accounts and restart hubs")
        return 0
    if a.cmd == "disarm":
        if os.path.exists(ARMED):
            os.remove(ARMED)
        log("disarmed")
        print("disarmed: the watcher reports phases but never stops, switches or restarts")
        return 0
    return {"dry-run": cmd_dry_run, "mark": cmd_mark, "restart-lanes": cmd_restart_lanes, "install": cmd_install,
            "request-switch": cmd_request, "cancel-switch": cmd_cancel, "sessions": cmd_sessions}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
