# Auto window: the automatic job re-checks; guarded check covers the running workflow (2026-12-03)

Status: verified 2026-12-03 (PASS WITH FOLLOW-UPS, fixed)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Tiered dropped; Approval with an auto window" (2026-12-03). Found by Factory's C2 verify (mckissinger/factory#63): a re-run of failed jobs reuses the plan job's outputs, and a `workflow_run` run executes the default branch's newest workflow file.

## Brief

Outcome: no push goes through the automatic job after the window closes, whatever re-run or queue path started it, and the guarded-file check covers the workflow actually running.

Done-conditions:
R1. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS; HEAD 499fb17 plus wording fixes` `skills/bosun-ci/SKILL.md` ("Auto window") has the automatic job re-check the window by its own clock right before pushing and end red without pushing when it is closed, says why (re-run of failed jobs reuses plan outputs; queued pushes), and has the guarded-file check cover both the deployed commit and the run's own commit (`github.sha`) when the workflow runs from `workflow_run`.
R2. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS; HEAD 499fb17 plus wording fixes` Version 0.52.1 in both manifests.

Size: one paragraph.
Out of scope: project workflows (told by message).
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: auto-window-recheck

## Verify

- Run 1 (high, 499fb17): PASS WITH FOLLOW-UPS. R1, R2 met; GitHub's docs confirm re-run of failed jobs keeps earlier outputs and `workflow_run` runs the default branch's file. Fixed by the lead: the re-check moved to right before the push; the second commit named as the run's `github.sha`; "a full re-run" at both places that said re-runs plan again. Accepted and written down: when `vars` resolves is undocumented, and `GITHUB_TOKEN` cannot read variables through the API, so deleting the variable stops new plans but a push already planned may go; the text says to cancel its run.

## Follow-ups

## Log

Log: 2026-12-03, auto-window-recheck, opus (implemented by lead), one verify run PASS WITH FOLLOW-UPS (kinds: wording, early close by deletion); fixed by the lead; bosun-verifier on claude-opus-5-5, high; route-or-screen done-conditions: 0 of 0.
