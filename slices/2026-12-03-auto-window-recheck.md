# Auto window: the automatic job re-checks; guarded check covers the running workflow (2026-12-03)

Status: briefed
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Tiered dropped; Approval with an auto window" (2026-12-03). Found by Factory's C2 verify (mckissinger/factory#63): a re-run of failed jobs reuses the plan job's outputs, and a `workflow_run` run executes the default branch's newest workflow file.

## Brief

Outcome: no push goes through the automatic job after the window closes, whatever re-run or queue path started it, and the guarded-file check covers the workflow actually running.

Done-conditions:
R1. `skills/bosun-ci/SKILL.md` ("Auto window") has the automatic job re-check the window by its own clock at start and end red without pushing when it is closed, says why (re-run of failed jobs reuses plan outputs; queued pushes), and has the guarded-file check cover both the deployed commit and the default branch's head when the workflow runs from `workflow_run`.
R2. Version 0.52.1 in both manifests.

Size: one paragraph.
Out of scope: project workflows (told by message).
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: auto-window-recheck

## Verify

## Follow-ups

## Log
