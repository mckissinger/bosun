# Usage account switch (2026-12-04)

Status: verified 2026-12-05 (delta re-check PASS WITH FOLLOW-UPS, fixed); live switch not yet exercised
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Automatic account switching on the dev box" (2026-12-04).

## Brief

Outcome: every project's hub and lanes on the dev box keep running across Claude account limits: they wind down, checkpoint, and come back on a fresh account without Michael switching by hand.

Done-conditions:
S1. `scripts/usage-watch.py tick` (systemd user timer from `usage-watch.py install`, every 3 minutes) writes `~/.claude/bosun/usage-status.json` with the account in use, its 5-hour and weekly use and reset, the last reading of every stored account, the next account, armed or not, live sessions and the phase (`ok`, `wind-down` at `BOSUN_WIND_DOWN` 90, `checkpoint` at `BOSUN_CHECKPOINT` 95, `switching`, `exhausted`). The reading comes from the status-line records after the current account took over; no token is read or printed. Where no script-side reading exists for a stored account, it is "no reading yet" (documented in the README).
S2. `hub-watch.py --hub` wakes the hub with a `usage:` line when the phase reaches wind-down or later, once per cycle and phase per repo, and prints the phase on startup; a PostToolUse hook and the Stop hook tell every session once per cycle and phase what to do.
S3. The switch refuses while any Claude process on the box (CLI, desktop ccd-cli, npm cli.js) has not marked itself checkpointed in this cycle and been idle since (its last turn end, from the Stop hook, after its mark and its last tool call, from a PreToolUse hook, and 60 s quiet including its transcript), when the watcher is not armed, and when no stored account has room (`exhausted`, notify). When armed and all are idle, it re-checks every mark, stops each session (`/exit` in its own tmux pane, else SIGTERM), re-checks no session started meanwhile, runs `claude-account use <most room>`, starts each marked hub fresh in tmux with Remote Control, and bumps the cycle.
S4. `usage-watch.py dry-run` walks the loop against the box (now, wind-down, checkpoint with the sessions that would block, guessed marks, stop, pick, switch, hub restarts with their prompts, lanes) and writes, stops, switches and starts nothing; `tick --dry-run` and `restart-lanes --dry-run` likewise.
S5. Core rules ("Usage limits"; "Idle hub" names the usage wake), `bosun-checkpoint` and the README ("Usage limits" part 4, plugin table, safety) tell hubs and lanes what to do at each phase, how to mark, and how a restarted hub restarts its lanes (`restart-lanes`).
S6. `tests/test_usage_watch.py` covers the phase logic (thresholds, holding, resets, readings, account pick, switch gate, process match, the switch step with side effects mocked, the once-per-phase signals) and runs in CI; version 0.56.0 in both manifests and the README.

Out of scope: the first real switch (needs Michael's go and `usage-watch.py arm`); reading usage for stored accounts through the OAuth usage endpoint; macOS (the watcher reads `/proc`).
Checks: `bash -n scripts/*.sh`, JSON parse of manifests and hooks, `python3 -m py_compile scripts/*.py`, `python3 -m unittest discover -s tests`, `git diff --check`, `claude plugin validate .`, sandbox-HOME runs of `mark` and `restart-lanes`, the dry run on the box.
Branch: usage-account-switch

## Verify

- Lead's checks, 2026-12-04: syntax, JSON, compile, whitespace and `claude plugin validate .` pass; unit tests pass. In a sandbox HOME: the PostToolUse `phase` entry told a session once per phase, the Stop hook in box mode blocked once for a new session and not for one already told, subagent input was silent, `hub-watch.py --hub` printed the phase, fired one `usage:` event and kept watching on the next run, and `mark` found its own Claude process and refused a lane without `--hub-project`; `restart-lanes --dry-run` printed the tmux start. On the box, `dry-run` and `tick --dry-run` read ultra4 at 88% weekly (reset Mon Dec 7 23:00 UTC) and 16 live sessions, and wrote nothing. Installing the timer on the box was refused in this session (a persistent service), so it is not installed.
- Run 1 (bosun-verifier, claude-opus-5-5, high), 2026-12-05: FAIL. S1, S2, S4, S5, S6 met; S3 unmet. Fixed by the lead:
  - F1, a held checkpoint never ended without the armed switch: a switch by hand, or unarmed the account's reset, now ends it and starts a new cycle (`release_held`).
  - F2, hubs restarted from the oneshot timer unit died with its cgroup: the unit has `KillMode=process`.
  - F3, a mark was taken as idle: marks now carry `busy_at` (PreToolUse hook) and `stopped_at` (Stop hook), and the transcript time; the gate needs the last turn end after both and 60 s quiet, and every mark is re-read before any session is stopped.
  - F4, a blocked switch was silent: notified once after 20 minutes.
  - F5, a second wind-down in one cycle went unsignalled and the return to ok was never told: phases are keyed per episode, and hubs and sessions told to wind down are told once when it ends.
  - F6, usage was credited to the wrong account around a switch by hand: records after the last tick count, except from sessions that reported before the switch.
  - F7, `/exit` went to a session's active pane: marks record the pane, and keys go only to a pane whose process is that session.
  - F8, dry-run text: the hub line matches hub-watch's, and lanes in tmux show `/exit`.
  - F9: the unit-test step adds about a second to the checks job (the suite runs in under 0.01 s).
  - F10: README "Four parts", and the safety section names `usage-ack`, `usage-watch.armed` and the PreToolUse hook. Nits fixed: the exhausted notice no longer says sessions were stopped; the test restores `USAGE_DIR`.
- Run 2 (bosun-verifier, claude-opus-5-5, high, delta re-check of 57e726b..260a2d5), 2026-12-05: PASS WITH FOLLOW-UPS; S1–S6 met. Fixed by the lead, with tests:
  - F6 was still open: a session's record file is overwritten, so its last time could not tell old-login sessions. Each tick now keeps the sessions seen reporting, and a switch by hand excludes those sessions for the rest of the cycle.
  - F11: an unreadable `~/.claude.json` counted as a switch by hand and dropped every mark. It now keeps the previous account.
  - F12: sessions on Bosun before 0.56.0 never record turn ends, so they hold the switch. The README says to restart every session on 0.56.0 before arming.
  - F13: every mark is re-read before each stop, not only once before the loop. A woken turn that has made no tool call and written no transcript for 60 s is still unseen; the core rules ask a marked session that is woken to end its turn quickly.
  - Nits fixed: the docstring's entry-point count, the README plugin-table row, and the dry run's pane wording.
- Not exercised live: a real switch (it needs Michael's go and `arm`), `/exit` through tmux, SIGTERM of a desktop-app session, a hub started by the timer, and PostToolUse `additionalContext` reaching the model. A session woken in the seconds between the last re-check and its stop is still possible.

## Follow-ups

- usage-account-switch, 2026-12-05, deferral: install the timer on the box (`python3 ~/.claude/bosun/bin/usage-watch.py install`) after merge, and arm it only on Michael's go; then watch the first real switch.

## Log

Log: 2026-12-05, usage-account-switch, opus (implemented by lead). Two verify runs: FAIL (kinds: a state that never clears, process lifetime under systemd, an idle check missing, silent waits, rules drift), then delta PASS WITH FOLLOW-UPS (kinds: account attribution, an edge in reading the account, rollout order), both fixed by the lead. bosun-verifier on claude-opus-5-5, high. Route-or-screen done-conditions: 0 of 0.
