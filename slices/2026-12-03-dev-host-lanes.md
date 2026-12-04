# Lanes on the dev host (2026-12-03)

Status: implemented 2026-12-03, verify pending
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Lanes on the dev host; archive at every turn" (2026-12-03).

## Brief

Outcome: a project whose spec names its dev host runs the sessions a hub starts on that machine, and finished sessions stop holding worktrees on the user's Mac.

Done-conditions:
H1. `implemented` Core rules have a "Dev host" paragraph: the `Dev host: <connection> <folder>` line, every started session goes there through the start-session tool's SSH target, local exceptions (iOS Simulator, a browser signed in as the user, attached hardware) said aloud, a local fallback reported once a run, and the line and connection left to the user.
H2. `implemented` "Sessions a session starts" checks at the start of each turn and before starting another session, as well as the existing points, and says why.
H3. `implemented` `bosun-brief` step 4 starts lanes on the `Dev host:` connection.
H4. `implemented` Version 0.55.0 in both manifests and the README.

Out of scope: preparing a project on the box (the dev box session); the box's own worktree clean-up (`mckissinger/devbox`); Factory's new-app setup (next); the "At most three sessions" cap.
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: dev-host-lanes

## Verify

## Follow-ups

## Log
