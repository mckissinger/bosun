# Usage account switch (2026-12-04)

Status: built 2026-12-04; verify pending
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Automatic account switching on the dev box" (2026-12-04).

## Brief

Outcome: every project's hub and lanes on the dev box keep running across Claude account limits: they wind down, checkpoint, and come back on a fresh account without Michael switching by hand.

Done-conditions:
S1. `scripts/usage-watch.py tick` (systemd user timer from `usage-watch.py install`, every 3 minutes) writes `~/.claude/bosun/usage-status.json` with the account in use, its 5-hour and weekly use and reset, the last reading of every stored account, the next account, armed or not, live sessions and the phase (`ok`, `wind-down` at `BOSUN_WIND_DOWN` 90, `checkpoint` at `BOSUN_CHECKPOINT` 95, `switching`, `exhausted`). The reading comes from the status-line records after the current account took over; no token is read or printed. Where no script-side reading exists for a stored account, it is "no reading yet" (documented in the README).
S2. `hub-watch.py --hub` wakes the hub with a `usage:` line when the phase reaches wind-down or later, once per cycle and phase per repo, and prints the phase on startup; a PostToolUse hook and the Stop hook tell every session once per cycle and phase what to do.
S3. The switch refuses while any Claude process on the box (CLI, desktop ccd-cli, npm cli.js) has not marked itself checkpointed in this cycle at least 60 s ago, when the watcher is not armed, and when no stored account has room (`exhausted`, notify). When armed and all are marked, it stops each idle session (`/exit` in its tmux pane, else SIGTERM), re-checks no session started meanwhile, runs `claude-account use <most room>`, starts each marked hub fresh in tmux with Remote Control, and bumps the cycle.
S4. `usage-watch.py dry-run` walks the loop against the box (now, wind-down, checkpoint with the sessions that would block, guessed marks, stop, pick, switch, hub restarts with their prompts, lanes) and writes, stops, switches and starts nothing; `tick --dry-run` and `restart-lanes --dry-run` likewise.
S5. Core rules ("Usage limits"; "Idle hub" names the usage wake), `bosun-checkpoint` and the README ("Usage limits" part 4, plugin table, safety) tell hubs and lanes what to do at each phase, how to mark, and how a restarted hub restarts its lanes (`restart-lanes`).
S6. `tests/test_usage_watch.py` covers the phase logic (thresholds, holding, resets, readings, account pick, switch gate, process match, the switch step with side effects mocked, the once-per-phase signals) and runs in CI; version 0.56.0 in both manifests and the README.

Out of scope: the first real switch (needs Michael's go and `usage-watch.py arm`); reading usage for stored accounts through the OAuth usage endpoint; macOS (the watcher reads `/proc`).
Checks: `bash -n scripts/*.sh`, JSON parse of manifests and hooks, `python3 -m py_compile scripts/*.py`, `python3 -m unittest discover -s tests`, `git diff --check`, `claude plugin validate .`, sandbox-HOME runs of `mark` and `restart-lanes`, the dry run on the box.
Branch: usage-account-switch

## Verify

- Lead's checks, 2026-12-04: see the PR.

## Follow-ups

## Log
