#!/usr/bin/env python3
"""Wake a Bosun hub (or a lane) when a watched PR or lane changes.

Run it in the background. It exits, printing one line per event, the first
time any of these happens after it starts:

  - a watched PR merges or closes (or already has when it starts);
  - a watched PR's checks turn red, or it starts to conflict;
  - a watched PR stops merging: it is open, not in the merge queue and its
    auto-merge is off (a queue removal, or green but not merging), or it is
    green with auto-merge on but behind a base that requires up-to-date
    branches; each is confirmed by a second look before it is reported;
  - a watched lane's transcript goes quiet for --stale-minutes;
  - with --hub, the box's usage phase (usage-watch.py's status file) reaches
    wind-down or later, or comes back to ok after a wind-down; once per phase
    and episode for each repo.

A draft PR is never stuck. Once a draft is marked ready, its session arms auto-merge only when the
ready run finishes green, so for --ready-grace minutes after that it is not
reported as stopped merging (red and conflict still are).

With nothing to report it exits after --max-minutes with a heartbeat line, so
the hub looks again. --status prints the current state and exits at once.
With --hub, a new hub watcher for the same repo stops the previous hub
watcher, so a hub never has two running; the stopped one prints that it was
replaced and exits 0. Watchers without --hub (a session's own wait) are
never stopped by another watcher.

Uses only `gh` and the lane's transcript folder under ~/.claude/projects.
No GNU `timeout` is needed, so it runs on macOS as it is.
"""
import argparse
import glob
import tempfile
import json
import os
import re
import signal
import subprocess
import sys
import time

QUERY = """query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){pullRequest(number:$n){
state isDraft isInMergeQueue mergeable mergeStateStatus autoMergeRequest{enabledAt}
commits(last:1){nodes{commit{statusCheckRollup{state}}}}}}}"""


USAGE_STATUS = os.path.expanduser("~/.claude/bosun/usage-status.json")
USAGE_ACK = os.path.expanduser("~/.claude/bosun/usage-ack")
USAGE_STALE = 15 * 60  # an older status means the usage watcher is not running


def usage_event(status, ack, now):
    """(event line or None, ack key). A phase of wind-down or later wakes a hub once per phase in each
    episode (a cycle is one account; an episode, one climb past the wind-down mark), and a return to ok
    after a wind-down in the same episode wakes it once more."""
    if not isinstance(status, dict) or now - status.get("updated_at", 0) > USAGE_STALE:
        return None, ack
    phase = status.get("phase")
    episode = "%s.%s" % (status.get("cycle"), status.get("episode", 0))
    if phase == "ok":
        if ack and ack.startswith(episode + ":") and ack != episode + ":ok":
            return ("usage: phase ok again; %s. Wind-down is over: carry on and tell lanes you told to wind down."
                    % status.get("message", "")), episode + ":ok"
        return None, ack
    if phase not in ("wind-down", "checkpoint", "switching", "exhausted"):
        return None, ack
    key = "%s:%s" % (episode, "wind-down" if phase == "wind-down" else "checkpoint")
    if key == ack:
        return None, ack
    return "usage: phase %s; %s. Follow the core rules, \"Usage limits\"." % (phase, status.get("message", "")), key


def usage_check(repo):
    path = os.path.join(USAGE_ACK, re.sub(r"[^A-Za-z0-9]", "-", repo))
    try:
        status = json.load(open(USAGE_STATUS))
    except (OSError, ValueError):
        return None
    try:
        ack = open(path).read().strip()
    except OSError:
        ack = None
    event, key = usage_event(status, ack, time.time())
    if event:
        os.makedirs(USAGE_ACK, exist_ok=True)
        with open(path, "w") as f:
            f.write(key)
    return event


def usage_line():
    try:
        s = json.load(open(USAGE_STATUS))
    except (OSError, ValueError):
        return None
    if time.time() - s.get("updated_at", 0) > USAGE_STALE:
        return "usage watcher: status is stale (last %s)" % s.get("updated", "?")
    return "usage watcher: phase %s; %s" % (s.get("phase"), s.get("message", ""))


def pr_state(repo, number):
    owner, name = repo.split("/", 1)
    out = subprocess.run(
        ["gh", "api", "graphql", "-f", "query=" + QUERY, "-F", "o=" + owner,
         "-F", "r=" + name, "-F", "n=%d" % number],
        capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or "gh failed")
    pr = json.loads(out.stdout)["data"]["repository"]["pullRequest"]
    nodes = pr["commits"]["nodes"]
    rollup = (nodes[0]["commit"]["statusCheckRollup"] or {}).get("state") if nodes else None
    return {
        "state": pr["state"],                      # OPEN, MERGED, CLOSED
        "draft": bool(pr["isDraft"]),
        "queued": bool(pr["isInMergeQueue"]),
        "auto": pr["autoMergeRequest"] is not None,
        "conflict": pr["mergeable"] == "CONFLICTING",
        "red": rollup in ("FAILURE", "ERROR"),
        "checks": rollup or "NONE",
        "behind": pr["mergeStateStatus"] == "BEHIND",
    }


def stalled(s):
    # A draft is still being finished by its session, so it is not stuck.
    if s["state"] != "OPEN" or s["draft"] or s["red"] or s["conflict"]:
        return False
    if not s["queued"] and not s["auto"]:
        return True
    return s["auto"] and s["behind"] and s["checks"] == "SUCCESS"


def transcript_dir(worktree):
    path = os.path.abspath(os.path.expanduser(worktree))
    return os.path.join(os.path.expanduser("~/.claude/projects"), re.sub(r"[^A-Za-z0-9]", "-", path))


def quiet_minutes(worktree):
    files = glob.glob(os.path.join(transcript_dir(worktree), "*.jsonl"))
    if not files:
        return None
    return (time.time() - max(os.path.getmtime(f) for f in files)) / 60


def describe(n, s):
    flags = [s["state"].lower() + (" draft" if s["draft"] else ""), "checks " + s["checks"].lower()]
    flags.append("queued" if s["queued"] else "not queued")
    flags.append("auto-merge on" if s["auto"] else "auto-merge off")
    if s["conflict"]:
        flags.append("conflicting")
    if s["behind"]:
        flags.append("behind its base")
    return "PR #%d: %s" % (n, ", ".join(flags))


def changes(n, old, new):
    events = []
    if new["state"] != old["state"]:
        events.append("PR #%d %s" % (n, new["state"].lower()))
        return events
    if new["state"] != "OPEN":
        return events
    if new["red"] and not old["red"]:
        events.append("PR #%d checks turned red" % n)
    if new["conflict"] and not old["conflict"]:
        events.append("PR #%d now conflicts with its base" % n)
    if stalled(new) and not stalled(old):
        if new["auto"]:
            events.append("PR #%d is green with auto-merge on but behind its base; update it" % n)
        else:
            events.append("PR #%d stopped merging: open, not queued, auto-merge off (read its timeline for a queue removal)" % n)
    return events


def with_retries(repo, n, tries=3):
    for i in range(tries):
        try:
            return pr_state(repo, n)
        except Exception as e:  # noqa: BLE001
            last = e
            if i < tries - 1:
                time.sleep(5)
    raise RuntimeError("gh failed %d times in a row for PR #%d: %s" % (tries, n, last))


def replace_previous(repo):
    pidfile = os.path.join(tempfile.gettempdir(), "bosun-hub-watch-hub-%s.pid" % re.sub(r"[^A-Za-z0-9]", "-", repo))
    try:
        old = int(open(pidfile).read().strip())
        cmd = subprocess.run(["ps", "-p", str(old), "-o", "command="], capture_output=True, text=True).stdout
        if old != os.getpid() and "hub-watch.py" in cmd and "--hub" in cmd:
            os.kill(old, 15)
            print("stopped the previous watcher (pid %d)" % old)
    except (OSError, ValueError):
        pass
    with open(pidfile, "w") as f:
        f.write(str(os.getpid()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True, help="owner/name")
    ap.add_argument("--pr", type=int, action="append", default=[], help="PR number to watch (repeatable)")
    ap.add_argument("--lane", action="append", default=[], help="NAME=WORKTREE_PATH of a lane to watch (repeatable)")
    ap.add_argument("--stale-minutes", type=float, default=45)
    ap.add_argument("--interval", type=float, default=90, help="seconds between looks")
    ap.add_argument("--max-minutes", type=float, default=120)
    ap.add_argument("--ready-grace", type=float, default=45, help="minutes after a draft is marked ready before auto-merge off counts as stopped")
    ap.add_argument("--status", action="store_true", help="print the current state and exit")
    ap.add_argument("--hub", action="store_true", help="this is the hub's watcher: stop the previous hub watcher for this repo")
    a = ap.parse_args()
    if "/" not in a.repo:
        ap.error("--repo must be owner/name")
    lanes = []
    for item in a.lane:
        if "=" not in item:
            ap.error("--lane takes NAME=WORKTREE_PATH")
        lanes.append(tuple(item.split("=", 1)))
    if not a.pr and not lanes:
        ap.error("give at least one --pr or --lane")
    if a.interval < 15 or a.stale_minutes <= 0 or a.max_minutes <= 0:
        ap.error("--interval must be at least 15 seconds, and --stale-minutes and --max-minutes above 0")

    try:
        base = {n: with_retries(a.repo, n) for n in a.pr}
    except Exception as e:  # noqa: BLE001 - report and stop
        print("error: %s" % e)
        return 1
    for n in a.pr:
        print(describe(n, base[n]))
    done = ["PR #%d already %s" % (n, base[n]["state"].lower()) for n in a.pr if base[n]["state"] != "OPEN"]
    done += ["PR #%d is green with auto-merge on but behind its base; update it" % n for n in a.pr
             if stalled(base[n]) and base[n]["auto"]]
    active = set()
    for name, wt in lanes:
        q = quiet_minutes(wt)
        print("lane %s: %s" % (name, "no transcript found" if q is None else "last activity %d min ago" % q))
        if q is not None and q < a.stale_minutes:
            active.add(name)
    line = usage_line()
    if line:
        print(line)
    if a.status:
        return 0
    if a.hub:
        event = usage_check(a.repo)
        if event:
            done.append(event)
    if done:
        print("\n".join(done))
        return 0
    if a.hub:
        replace_previous(a.repo)
    signal.signal(signal.SIGTERM, lambda *_: (print("replaced by a newer watcher; nothing to do"), sys.exit(0)))
    sys.stdout.flush()

    start, failures, ready_since = time.time(), {n: 0 for n in a.pr}, {}
    while True:
        time.sleep(a.interval)
        events = []
        for n in a.pr:
            if base[n]["state"] != "OPEN":
                continue
            try:
                new = pr_state(a.repo, n)
                failures[n] = 0
            except Exception as e:  # noqa: BLE001
                failures[n] += 1
                if failures[n] >= 3:
                    print("error: gh failed three times in a row for PR #%d: %s" % (n, e))
                    return 1
                continue
            if base[n]["draft"] and new["state"] == "OPEN" and not new["draft"] and not new["auto"] and not new["queued"]:
                # Marked ready and waiting for its ready run to finish green: keep the draft as the base until the
                # session arms auto-merge or the grace runs out, reporting only red or conflict meanwhile.
                since = ready_since.setdefault(n, time.time())
                if (time.time() - since) / 60 < a.ready_grace:
                    events += [e for e in changes(n, base[n], new) if "stopped merging" not in e]
                    continue
            found = changes(n, base[n], new)
            if found and stalled(new):
                time.sleep(15)  # a merging PR leaves the queue a moment before it merges
                try:
                    new = pr_state(a.repo, n)
                except Exception:  # noqa: BLE001
                    pass
                found = changes(n, base[n], new)
            events += found
            base[n] = new
        for name, wt in lanes:
            q = quiet_minutes(wt)
            if q is None:
                continue
            if q < a.stale_minutes:
                active.add(name)
            elif name in active:
                active.discard(name)
                events.append("lane %s quiet for %d min" % (name, q))
        if a.hub:
            event = usage_check(a.repo)
            if event:
                events.append(event)
        if events:
            print("\n".join(events))
            return 0
        if (time.time() - start) / 60 >= a.max_minutes:
            print("heartbeat: no change in %g min; run --status and look again" % a.max_minutes)
            return 0


if __name__ == "__main__":
    sys.exit(main())
