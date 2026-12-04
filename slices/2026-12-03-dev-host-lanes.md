# Hub and lanes on the dev host; lane cap per project (2026-12-03)

Status: verified 2026-12-03 (PASS WITH FOLLOW-UPS, fixed)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Hub and lanes on the dev host; lane cap per project; archive at every turn" (2026-12-03).

## Brief

Outcome: a project whose spec names its dev host runs its hub and the sessions the hub starts on that machine, a project can run more than two lanes when the user allows it, and finished sessions stop holding worktrees.

Done-conditions:
H1. `verified 2026-12-03 bosun-verifier (claude-opus-5-5), PASS WITH FOLLOW-UPS, fixed` Core rules "Dev host": the `Dev host: <connection> <folder>` line; the hub is opened on that machine and the sessions it starts run beside it; Mac-only work (iOS Simulator, signed-in browser, a desktop app such as the design tool, attached hardware) is printed for the user to start on their machine, with the reason; a session on another machine says once that the spec names a dev host; line, connection and sign-ins are the user's.
H2. `verified 2026-12-03 bosun-verifier (claude-opus-5-5), PASS WITH FOLLOW-UPS, fixed` "Sessions a session starts" checks at the start of each turn and before starting another session, and `bosun-brief` and the README say the same.
H3. `verified 2026-12-03 bosun-verifier (claude-opus-5-5), PASS WITH FOLLOW-UPS, fixed` "Shapes" allows one lane per independent area; "Lane count" caps lanes at the spec's `Lanes: max N` (the user's; two without it), counts running one-off sessions, and never splits an area to fill the cap; the README matches.
H4. `verified 2026-12-03 bosun-verifier (claude-opus-5-5), PASS WITH FOLLOW-UPS, fixed` `bosun-brief` starts lanes beside the hub and prints hand-start prompts for the dev host; the spec's older deferrals on remote lanes and the lane cap say what this met; version 0.55.0 in both manifests and the README.

Not rules: "hubs in auto mode" is the user's own session setting (in auto mode an archive Claude starts needs no approval card); "shorter lanes archived at once" is met by the per-turn archive check (H2) and the existing "Lane end".

Out of scope: preparing a project on the box (the dev box session); the box's own worktree clean-up (`mckissinger/devbox`); Factory's new-app setup (next); `hub-watch.py` and `lane-gaps.py` (they run beside the hub, so unchanged).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: dev-host-lanes

## Verify

- Run 1 (bosun-verifier, claude-opus-5-5), on the first draft (hub on the Mac, lanes on the box over SSH): PASS WITH FOLLOW-UPS. Its two main findings (the hub's watcher reads transcripts locally and cannot see remote lanes; the pre-archive worktree checks cannot reach a remote worktree) led to the redesign with the hub on the box. Also taken: design sessions and other-repository sessions swept in (now: Mac-only work includes a desktop app; the rule covers this project's work), `bosun-brief` and README summaries, the older deferrals, the `<folder>` placeholder.

- Run 2 (same verifier, delta on the redesign): PASS WITH FOLLOW-UPS; H1–H4 met; run 1's findings resolved except a Mac-only lane the hub cannot watch or check. Fixed by the lead: that lane now reports through its own reports and is listed for the user to archive; `bosun-brief` steps 1, 2 and 4 and the lane template follow "Lane count" and Mac-only lanes; "both areas" and "the other lane" wording made general in the core rules, `bosun-brief` and README; areas beyond the cap wait for a lane to end, a one-off session waits when the cap is full, and a raised cap extends the `Stack isolation:` command; the two approved recommendations that are not rules are recorded above; README Mac-only list and two spec nits.
- Not exercised: a real hub on the dev host starting lanes beside it; that is the rv-rez pilot once the app's SSH connection exists.

## Follow-ups

- dev-host-lanes, 2026-12-03, deferral: run the rv-rez hub on the box and confirm the start-session tool starts lanes there and `hub-watch.py` sees them.

## Log

Log: 2026-12-03, dev-host-lanes, opus (implemented by lead), two verify runs PASS WITH FOLLOW-UPS (kinds: design gap, a new rule contradicts another file, a case left open, doc drift); redesigned after run 1, fixed by the lead after run 2; route-or-screen done-conditions: 0 of 0.
