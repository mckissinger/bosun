# Routine cadence (2026-12-02)

Status: in progress
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Recurring routines" (2026-12-02).

## Brief

Outcome: every project runs one documented set of recurring routines, nightly data and weekly decisions, including the end-to-end journey review, with a saved prompt for each cloud routine.

Done-conditions:
R1. `done` `skills/bosun-ci/SKILL.md` has a "Recurring routines" section: the cadence table (nightly hunt with end-to-end weight; daily flake-fix loop; hourly and on-label PR watcher; weekly checks triage with journey review; weekly CI report with cost; monthly full audit, or when the weekly report flags a regression; milestone-end `/bosun-triage`), nightly-data-weekly-decisions, what a schedule-only task needs against a GitHub event trigger (Claude GitHub App on the repository, GitHub connected at claude.ai/code), usage, deferred runners only for runs nothing waits on with the flake hunt kept on standard runners, and where to record each routine.
R2. `done` The nightly flake hunt's bullet adds end-to-end weight to its report where the spec has a journey line; the weekly CI report adds cost (runner minutes at the provider's rates, and Vercel build CPU minutes and cost by project) and the weekly change; the flake-fix loop and weekly CI report name their templates.
R3. `done` `templates/weekly-checks-triage.md` gains a journey review step (flows added on no journey, production-bug fixes in flows on no journey, journey specs that flaked or grew, from the week's records and the hunt's reports) whose changes go only on an `E2E journeys (proposed):` line, never the approved line; its write step, no-change condition, PR body and "Never" carry it; the skill's triage section describes it.
R4. `done` New `templates/flake-fix-loop.md` and `templates/weekly-ci-report.md`, self-contained saved prompts with placeholders, consistent with the skill's sections (flake-fix: at most three tests, one verified slice each, the not-a-fix list, quarantine when no cause, repeat offenders to the user, draft PRs and arm-after-green; CI report: read-only, metrics, cost, budget findings, standing-issue comment).
R5. `done` `rules/core.md` "Test layers": a fix for a bug found in production in a flow on no journey proposes that flow as a journey.
R6. `done` README: the recurring set and the two templates in the components table; the spec decision; version 0.42.0. Checks: `bash -n scripts/*.sh`, JSON parse, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.

Size: about 140 lines, mostly the two templates.
Out of scope: creating or updating the routines in any project (done by the lead after this merges, the PR watcher after Michael's GitHub steps); Factory's provisioning of them.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high.
Checks: as R6. Branch: routine-cadence

## Verify

## Follow-ups

## Log
