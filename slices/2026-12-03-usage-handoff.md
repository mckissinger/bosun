# Usage-limit handoff (2026-12-03)

Status: verified 2026-12-03 (PASS WITH FOLLOW-UPS, fixed); host hook behavior not yet exercised live
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Usage-limit handoff" (2026-12-03).

## Brief

Outcome: when a session nears or hits a subscription usage limit, the next session, on another account, continues without the user hunting for the transcript.

Done-conditions:
U1. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS, fixed` `scripts/usage-handoff.py statusline` records `rate_limits` per session under `~/.claude/bosun/usage/`, prints a short line or passes the input to `BOSUN_STATUSLINE_NEXT`, and never fails.
U2. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS, fixed` A `Stop` hook asks once per window per session (`decision: block`) for spec update, checkpoint with session id and transcript, a note to the user and a stop, when the record (at most 30 minutes old) shows 5-hour use at `BOSUN_USAGE_5H` (85) or weekly use at `BOSUN_USAGE_7D` (90); never when `stop_hook_active` is set or in a subagent.
U3. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS, fixed` A `StopFailure` hook with matcher `rate_limit` writes `~/.claude/bosun/handoffs/<slug>/<session>.json` with session id, transcript path, branch, last commit and the last usage record.
U4. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS, fixed` `scripts/session-start.sh` prints up to three handoffs younger than 72 hours on startup or clear, and on resume of that same session prints a short note and deletes it; it keeps `~/.claude/bosun/bin/usage-handoff.py` current; compaction and checkpoint behavior unchanged.
U5. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS, fixed` `bosun-checkpoint` has a "Session" heading; README documents setup ("Usage limits"); version 0.53.0 in both manifests.

Out of scope: switching accounts automatically; the account switch itself (dev box script in mckissinger/devbox).
Checks: `bash -n scripts/*.sh`, JSON parse of manifests and hooks, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`, sandbox-HOME runs of each entry point.
Branch: usage-limit-handoff

## Verify

- Lead's checks, 2026-12-03: syntax, JSON, compile, whitespace and `claude plugin validate .` pass. In a sandbox HOME: the status line printed `Opus 5.5 · ctx 12% · 5h 87% · 7d 40%` and wrote the record; with no `rate_limits` it wrote none; with `BOSUN_STATUSLINE_NEXT` it passed the input on. Stop at 87% returned the block once; a second call in the same window, `stop_hook_active`, `BOSUN_USAGE_5H=95`, an unknown session and non-JSON input returned nothing with exit 0. limit-hit wrote the handoff with branch and commit. SessionStart printed it on startup, printed the resume note and deleted it on resume of the same id, and compaction and empty stdin behaved as before.
- Run 1 (bosun-verifier, claude-opus-5-5, high): PASS WITH FOLLOW-UPS, U1–U5 met. Fixed by the lead and retested in a sandbox HOME: a weekly warning was hidden while the 5-hour one stood (now each window past its threshold warns once); one session's handoff overwrote another's in the same folder (now `handoffs/<slug>/<session>.json`, newest three shown, resume deletes only its own); a failed record write blanked `BOSUN_STATUSLINE_NEXT`'s line (write errors now ignored); hooks errored every turn without python3 (`2>/dev/null || true`); the README's safety line named only SessionStart. Also: warning markers keyed on ten-minute buckets of `resets_at` (a 3 s shift no longer repeats; a shift across a bucket edge can repeat once), usage and handoff files older than 8 days pruned, the status line copy replaced atomically, the header names `fork`. Accepted: the checkpoint skill's slug comes from the cwd while the hooks use `CLAUDE_PROJECT_DIR` (pre-existing).
- Not exercised: a live `StopFailure` from a real rate limit, and whether the desktop app's Code tab runs the status line command (if not, U2 is silent there and U1/U3/U4 still apply).

## Follow-ups

- usage-handoff, 2026-12-03, deferral: check on a live session whether the desktop app runs the status line command, and whether `StopFailure` fires on the 5-hour limit, on the dev box after its two accounts are signed in.

## Log

Log: 2026-12-03, usage-handoff, opus (implemented by lead), one verify run PASS WITH FOLLOW-UPS (kinds: edge cases, doc drift); fixed by the lead; bosun-verifier on claude-opus-5-5, high; route-or-screen done-conditions: 0 of 0.
