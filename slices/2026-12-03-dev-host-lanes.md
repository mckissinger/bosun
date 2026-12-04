# Hub and lanes on the dev host; lane cap per project (2026-12-03)

Status: implemented 2026-12-03, verify pending
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Hub and lanes on the dev host; lane cap per project; archive at every turn" (2026-12-03).

## Brief

Outcome: a project whose spec names its dev host runs its hub and the sessions the hub starts on that machine, a project can run more than two lanes when the user allows it, and finished sessions stop holding worktrees.

Done-conditions:
H1. `implemented` Core rules "Dev host": the `Dev host: <connection> <folder>` line; the hub is opened on that machine and the sessions it starts run beside it; Mac-only work (iOS Simulator, signed-in browser, a desktop app such as the design tool, attached hardware) is printed for the user to start on their machine, with the reason; a session on another machine says once that the spec names a dev host; line, connection and sign-ins are the user's.
H2. `implemented` "Sessions a session starts" checks at the start of each turn and before starting another session, and `bosun-brief` and the README say the same.
H3. `implemented` "Shapes" allows one lane per independent area; "Lane count" caps lanes at the spec's `Lanes: max N` (the user's; two without it), counts running one-off sessions, and never splits an area to fill the cap; the README matches.
H4. `implemented` `bosun-brief` starts lanes beside the hub and prints hand-start prompts for the dev host; the spec's older deferrals on remote lanes and the lane cap say what this met; version 0.55.0 in both manifests and the README.

Out of scope: preparing a project on the box (the dev box session); the box's own worktree clean-up (`mckissinger/devbox`); Factory's new-app setup (next); `hub-watch.py` and `lane-gaps.py` (they run beside the hub, so unchanged).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: dev-host-lanes

## Verify

- Run 1 (bosun-verifier, claude-opus-5-5), on the first draft (hub on the Mac, lanes on the box over SSH): PASS WITH FOLLOW-UPS. Its two main findings (the hub's watcher reads transcripts locally and cannot see remote lanes; the pre-archive worktree checks cannot reach a remote worktree) led to the redesign with the hub on the box. Also taken: design sessions and other-repository sessions swept in (now: Mac-only work includes a desktop app; the rule covers this project's work), `bosun-brief` and README summaries, the older deferrals, the `<folder>` placeholder.

## Follow-ups

## Log
