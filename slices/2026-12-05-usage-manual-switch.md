# Usage manual switch (2026-12-05)

Status: built 2026-12-05; verify pending
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Account switch by hand from chat" (2026-12-05).

## Brief

Outcome: Michael can tell any hub in chat to switch accounts, and the box checkpoints and switches through the usage watcher's normal loop.

Done-conditions:
M1. `usage-watch.py request-switch [--to NAME] [--by TITLE]` writes `~/.claude/bosun/usage-switch-request.json`. It refuses an unknown account, the account in use, and a box with no other stored account, and says whether the watcher is armed. The next tick enters `checkpoint` whatever the usage, starting a new episode so hubs and sessions are told. It names the request in the phase message and targets NAME, or the stored account with the most room other than the one in use; with none, `exhausted`. A completed switch, or a switch by hand, removes the request.
M2. `usage-watch.py cancel-switch` removes the request. Below the checkpoint mark, the next tick leaves the held phase in a new cycle; at or above it, the hold stays. A requested hold is not released by a reset while unarmed.
M3. `usage-watch.py sessions [--project DIR]` lists live sessions: marked or not, idle or why not, activity hooks or not, tmux session, title, folder. It also prints the message hubs send to sessions without hooks. The PreToolUse hook touches `usage-sessions/<pid>.hooks` (its guard is now the status file), and `mark` records `hooks` and, when not given, the session's own transcript. A mark without hooks and without any `stopped_at` counts as idle once its mark and transcript are 5 minutes old.
M4. The core rules ("Switching by hand") tell a hub told in chat to request, tell the other hubs, checkpoint its lanes and itself, message lanes without hooks, and cancel when the user takes it back. The README documents the commands.
M5. Tests cover request, cancel, the target, leaving the account in use, holds, a switch by hand meeting the request, a completed switch clearing it, and the legacy idle rule. `dry-run --request [--to NAME]` walks the path and writes nothing. Version 0.57.0.

Out of scope: a real request or switch on the box (the watcher there is armed and live).
Checks: `bash -n scripts/*.sh`, JSON parse, `py_compile`, `python3 -m unittest discover -s tests`, `git diff --check`, `claude plugin validate .`, sandbox-HOME runs of `request-switch`, `cancel-switch`, `sessions` and a tick through request and cancel; `dry-run --request` on the box.
Branch: usage-manual-switch

## Verify

- Lead's checks, 2026-12-05:
  - Unit tests: 43 pass.
  - Sandbox HOME, holding only the stored accounts' `account.json` email files, a copy of the status, and the usage records:
    - `request-switch --to ultra4` (the account in use) and `--to nope` were refused.
    - `--to ultra2` wrote the request and warned that the sandbox watcher is not armed.
    - `tick --dry-run` showed checkpoint with next ultra2.
    - A real tick in the sandbox, unarmed, entered checkpoint (episode 1). After `cancel-switch`, the next tick released into cycle 2 at wind-down (91%).
    - `sessions --project ~/crelaunch` listed its 4 sessions and the message.
  - On the box: `dry-run --request --to ultra1` showed checkpoint, the 16 sessions that would hold the switch, and the switch step. The real `~/.claude/bosun` listing was unchanged.

## Follow-ups

## Log
