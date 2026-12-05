#!/usr/bin/env python3
"""Usage-limit handoff for Bosun. One script, five entry points:

  statusline   Status line command (set by the user, see README "Usage limits").
               Records this session's rate_limits to ~/.claude/bosun/usage/<session>.json,
               then prints a short usage line, or passes the input on to BOSUN_STATUSLINE_NEXT.
  stop         Stop hook. Once the recorded 5-hour or weekly use passes its threshold,
               keeps Claude going once per window to write a checkpoint and stop.
  limit-hit    StopFailure hook (matcher rate_limit). Records the stopped session for this
               folder in ~/.claude/bosun/handoffs/<slug>/<session>.json; session-start.sh prints it.
  phase        PostToolUse hook. Where the box's usage watcher runs (usage-watch.py), tells the
               session once per phase (wind-down, checkpoint, back to ok) what to do, mid-turn. The
               Stop hook does the same at the end of a turn instead of its own threshold check.
  activity     PreToolUse hook. For a session that marked itself checkpointed (usage-watch.py
               mark), records the time of each tool call; the Stop hook records each turn's end.
               The watcher stops only sessions whose last turn ended after both.

Thresholds: BOSUN_USAGE_5H (default 85) and BOSUN_USAGE_7D (default 90), in percent.
It never fails a hook: any error exits 0 with no output.
"""
import json
import os
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
BASE = os.path.join(HOME, ".claude", "bosun")
USAGE_DIR = os.path.join(BASE, "usage")
HANDOFF_DIR = os.path.join(BASE, "handoffs")
STALE_SECONDS = 30 * 60  # a usage record older than this is not acted on
BOX_STATUS = os.path.join(BASE, "usage-status.json")
BOX_STALE = 15 * 60  # an older box status means the usage watcher is not running


def slug(path):
    # Same slug as session-start.sh and bosun-checkpoint.
    return path.lstrip("/").replace("/", "-").replace(" ", "-")


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def read_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def safe_id(value):
    return "".join(c for c in str(value or "") if c.isalnum() or c in "-_")


def hhmm(epoch):
    try:
        return time.strftime("%a %H:%M", time.localtime(float(epoch)))
    except (TypeError, ValueError):
        return "unknown"


def threshold(name, default):
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return float(default)


def statusline(raw):
    data = json.loads(raw) if raw.strip() else {}
    sid = safe_id(data.get("session_id"))
    limits = data.get("rate_limits")
    if sid and isinstance(limits, dict):
        try:
            write_json(os.path.join(USAGE_DIR, f"{sid}.json"),
                       {"recorded_at": time.time(), "rate_limits": limits})
        except OSError:
            pass
    nxt = os.environ.get("BOSUN_STATUSLINE_NEXT")
    if nxt:
        out = subprocess.run(nxt, shell=True, input=raw, capture_output=True, text=True, timeout=10)
        sys.stdout.write(out.stdout)
        return
    parts = []
    for key, label in (("five_hour", "5h"), ("seven_day", "7d")):
        window = (limits or {}).get(key) or {}
        if window.get("used_percentage") is not None:
            parts.append(f"{label} {round(window['used_percentage'])}%")
    model = (data.get("model") or {}).get("display_name")
    ctx = (data.get("context_window") or {}).get("used_percentage")
    line = [p for p in (model, f"ctx {round(ctx)}%" if ctx is not None else None) if p] + parts
    print(" · ".join(line))


def over_limit(record):
    """Yield (window key, percent, resets_at) for each window past its threshold."""
    limits = record.get("rate_limits") or {}
    for key, env, default in (("five_hour", "BOSUN_USAGE_5H", 85), ("seven_day", "BOSUN_USAGE_7D", 90)):
        window = limits.get(key) or {}
        used = window.get("used_percentage")
        if isinstance(used, (int, float)) and used >= threshold(env, default):
            yield key, used, window.get("resets_at")


def window_id(resets_at):
    # Ten-minute buckets, so a reset time that shifts by seconds is still one window.
    try:
        return str(int(float(resets_at) // 600))
    except (TypeError, ValueError):
        return "unknown"


def prune(directory, days):
    cutoff = time.time() - days * 86400
    try:
        for entry in os.scandir(directory):
            if entry.is_file() and entry.stat().st_mtime < cutoff:
                os.remove(entry.path)
    except OSError:
        pass


def box_status(now=None):
    status = read_json(BOX_STATUS)
    if isinstance(status, dict) and (now or time.time()) - status.get("updated_at", 0) <= BOX_STALE:
        return status
    return None


PHASE_TEXT = {
    "wind-down": (
        "Wind down: start no new slice, lane, verify run or long job, and finish the step you are on. "
        "A hub tells each lane the same and starts no lanes."),
    "ok": "Usage is back under the wind-down mark (a limit reset): the wind-down is over, carry on.",
    "checkpoint": (
        "Checkpoint now, at the next safe point and never mid-edit. A lane: commit and push its work to its "
        "branch, update its slice record, write /bosun-checkpoint, then run "
        "`python3 ~/.claude/bosun/bin/usage-watch.py mark --role lane --hub-project <hub's project folder>` "
        "(plus `--brief <file>` if its prompt came from one) and end its turn. A hub: tell each lane to do this, write its hand-off "
        "checkpoint (run state, open PRs, lanes with worktree, brief, checkpoint and PR, what waits on the user, "
        "next steps), run `python3 ~/.claude/bosun/bin/usage-watch.py mark --role hub` and end its turn. Any other "
        "session: checkpoint, run `... mark --role other` and end its turn. The watcher switches accounts once every "
        "Claude session on the box has marked itself and restarts the hubs, which restart their lanes."),
}


def phase_notice(session_id, status):
    """The once-per-episode-and-phase message for this session, or None. "ok" only follows a wind-down
    this session was told about in the same episode."""
    phase = status.get("phase")
    phase = "checkpoint" if phase in ("switching", "exhausted") else phase
    if phase not in PHASE_TEXT:
        return None
    episode = "%s.%s" % (status.get("cycle"), status.get("episode", 0))
    marker = os.path.join(USAGE_DIR, "%s.box.%s.%s.told" % (session_id, episode, phase))
    if os.path.exists(marker):
        return None
    if phase == "ok" and not os.path.exists(os.path.join(USAGE_DIR, "%s.box.%s.wind-down.told" % (session_id, episode))):
        return None
    os.makedirs(USAGE_DIR, exist_ok=True)
    open(marker, "w").close()
    return "Bosun usage watcher (phase %s): %s. %s (Core rules, \"Usage limits\".)" % (
        phase, status.get("message", ""), PHASE_TEXT[phase])


def phase(raw):
    data = json.loads(raw)
    if data.get("agent_id"):
        return
    sid = safe_id(data.get("session_id"))
    status = box_status()
    if not sid or not status:
        return
    text = phase_notice(sid, status)
    if text:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}))


def claude_pid():
    """The Claude Code process running this hook (walking up from the hook's parent)."""
    pid = os.getppid()
    for _ in range(6):
        try:
            argv = open("/proc/%d/cmdline" % pid, "rb").read().split(b"\0")
            ppid = int(open("/proc/%d/stat" % pid).read().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            return None
        exe = argv[0].decode(errors="replace") if argv else ""
        if os.path.basename(exe) == "claude" or "/ccd-cli/" in exe or any(
                a.endswith(b"@anthropic-ai/claude-code/cli.js") for a in argv[1:2]):
            return pid
        if ppid <= 1:
            return None
        pid = ppid
    return None


def touch_mark(field, data, pid=None):
    """Record `field` = now on this session's checkpoint mark, if it has one (usage-watch.py mark)."""
    pid = pid or claude_pid()
    path = os.path.join(BASE, "usage-sessions", "%d.json" % pid) if pid else None
    mark = read_json(path) if path else None
    if not isinstance(mark, dict):
        return
    mark[field] = time.time()
    if data.get("transcript_path") and (not mark.get("transcript") or mark.get("transcript_guessed")):
        mark["transcript"], mark["transcript_guessed"] = data["transcript_path"], False
    if data.get("session_id") and not mark.get("session_id"):
        mark["session_id"] = data["session_id"]
    write_json(path, mark)


def activity(raw):
    # A subagent's tool call counts too: its session is busy.
    data = json.loads(raw)
    pid = claude_pid()
    if pid:  # tells `usage-watch.py mark` and `sessions` that this session runs the activity hooks
        marks = os.path.join(BASE, "usage-sessions")
        os.makedirs(marks, exist_ok=True)
        with open(os.path.join(marks, "%d.hooks" % pid), "w"):
            pass
    touch_mark("busy_at", data, pid)


def stop(raw):
    data = json.loads(raw)
    if not data.get("agent_id"):
        try:
            touch_mark("stopped_at", data)
        except Exception:
            pass
    if data.get("stop_hook_active") or data.get("agent_id"):
        return
    status = box_status()
    if status:
        # The box's watcher decides; this session hears its phase once, as in `phase`.
        sid = safe_id(data.get("session_id"))
        text = phase_notice(sid, status) if sid else None
        if text:
            print(json.dumps({"decision": "block", "reason": text}))
        return
    sid = safe_id(data.get("session_id"))
    record = read_json(os.path.join(USAGE_DIR, f"{sid}.json")) if sid else None
    if not record or time.time() - record.get("recorded_at", 0) > STALE_SECONDS:
        return
    prune(USAGE_DIR, 8)
    for key, used, resets_at in over_limit(record):
        marker = os.path.join(USAGE_DIR, f"{sid}.{key}.{window_id(resets_at)}.warned")
        if not os.path.exists(marker):
            break
    else:
        return
    open(marker, "w").close()
    label = "5-hour" if key == "five_hour" else "weekly"
    reason = (
        f"Bosun usage check: this account's {label} limit is {round(used)}% used "
        f"(resets {hhmm(resets_at)}). Hand off now, before the limit stops you mid-step. "
        "Leave the working tree in a state you can describe: finish only what takes a minute, "
        "and do not push anything half-done. Bring the spec up to date, then write the checkpoint "
        "as /bosun-checkpoint describes, and under its \"Session\" heading record this session: "
        f"id {data.get('session_id')}, transcript {data.get('transcript_path')}. "
        "Then tell the user in two lines that the limit is near, where the checkpoint is, and that "
        f"the next account can continue with `claude --resume {data.get('session_id')}` or a new "
        "session in this folder, which loads the checkpoint. Then stop."
    )
    print(json.dumps({"decision": "block", "reason": reason}))


def limit_hit(raw):
    data = json.loads(raw)
    if data.get("agent_id"):
        return
    cwd = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()

    def git(*args):
        try:
            return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True,
                                  timeout=5).stdout.strip() or None
        except (OSError, subprocess.SubprocessError):
            return None

    sid = safe_id(data.get("session_id"))
    record = read_json(os.path.join(USAGE_DIR, f"{sid}.json")) if sid else None
    prune(os.path.join(HANDOFF_DIR, slug(cwd)), 8)
    write_json(os.path.join(HANDOFF_DIR, slug(cwd), f"{sid or 'unknown'}.json"), {
        "stopped_at": time.time(),
        "session_id": data.get("session_id"),
        "transcript_path": data.get("transcript_path"),
        "cwd": cwd,
        "error": data.get("error"),
        "error_details": data.get("error_details"),
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "head": git("log", "-1", "--format=%h %s"),
        "rate_limits": (record or {}).get("rate_limits"),
    })


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    raw = sys.stdin.read()
    try:
        {"statusline": statusline, "stop": stop, "limit-hit": limit_hit, "phase": phase,
         "activity": activity}[mode](raw)
    except Exception:  # a broken hook must never block a session
        if mode == "statusline":
            print("")
    return 0


if __name__ == "__main__":
    sys.exit(main())
