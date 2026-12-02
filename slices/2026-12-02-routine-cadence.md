# Routine cadence (2026-12-02)

Status: verified 2026-12-02 (FAIL, PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Recurring routines" (2026-12-02).

## Brief

Outcome: every project runs one documented set of recurring routines, nightly data and weekly decisions, including the end-to-end journey review, with a saved prompt for each cloud routine.

Done-conditions:
R1. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high then medium delta), runs FAIL, PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS; HEAD 358e880` `skills/bosun-ci/SKILL.md` has a "Recurring routines" section: the cadence table (nightly hunt with end-to-end weight; daily flake-fix loop; hourly and on-label PR watcher; weekly checks triage with journey review; weekly CI report with cost; monthly full audit, or when the weekly report flags a regression; milestone-end `/bosun-triage`), nightly-data-weekly-decisions, what a schedule-only task needs against a GitHub event trigger (Claude GitHub App on the repository, GitHub connected at claude.ai/code), usage, deferred runners only for runs nothing waits on with the flake hunt kept on standard runners, and where to record each routine.
R2. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high then medium delta), runs FAIL, PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS; HEAD 358e880` The nightly flake hunt's bullet adds end-to-end weight to its report where the spec has a journey line; the weekly CI report adds cost (runner minutes at the provider's rates, and Vercel build CPU minutes and cost by project) and the weekly change; the flake-fix loop and weekly CI report name their templates.
R3. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high then medium delta), runs FAIL, PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS; HEAD 358e880` `templates/weekly-checks-triage.md` gains a journey review step (flows added on no journey, production-bug fixes in flows on no journey, journey specs that flaked or grew, from the week's records and the hunt's reports) whose changes go only on an `E2E journeys (proposed):` line, never the approved line; its write step, no-change condition, PR body and "Never" carry it; the skill's triage section describes it.
R4. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high then medium delta), runs FAIL, PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS; HEAD 358e880` New `templates/flake-fix-loop.md` and `templates/weekly-ci-report.md`, self-contained saved prompts with placeholders, consistent with the skill's sections (flake-fix: at most three tests, one verified slice each, the not-a-fix list, quarantine when no cause, repeat offenders to the user, draft PRs and arm-after-green; CI report: read-only, metrics, cost, budget findings, standing-issue comment).
R5. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high then medium delta), runs FAIL, PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS; HEAD 358e880` `rules/core.md` "Test layers": a fix for a bug found in production in a flow on no journey proposes that flow as a journey.
R6. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high then medium delta), runs FAIL, PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS; HEAD 358e880` README: the recurring set and the two templates in the components table; the spec decision; version 0.42.0. Checks: `bash -n scripts/*.sh`, JSON parse, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.

Size: about 140 lines, mostly the two templates.
Out of scope: creating or updating the routines in any project (done by the lead after this merges, the PR watcher after Michael's GitHub steps); Factory's provisioning of them.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high.
Checks: as R6. Branch: routine-cadence

## Verify

- Run 1 (high, 6cb6037): FAIL. R3 (triage "Never" silent on journeys) and R4 (templates drifted from the skill) unmet. Findings: 1 the flake-fix template let the loop renew its own quarantine entries, which core reserves to the user; 2 it dropped the missing-shard rule, repeat counts with retries off, removing a fixed test's quarantine entry, skipping files an open PR holds, the quarantine PR's own verify and the loop's run policy; 3 the CI report template left out half the skill's measures and last week's Vercel cost; 4 "every project runs the set" against "set up when the user asks"; 5 the journey review could overwrite pending proposals and had no hunt placeholders; 6 README copy missing clauses. All fixed in 3fb6e95.
- Run 2 (medium delta, 3fb6e95): PASS WITH FOLLOW-UPS. All resolved; new 7, the CI report's conformance path pointed into the project, not the plugin: fixed by the lead.
- Run 3 (medium delta, 358e880, after cloud routines were found to run without the Bosun plugin and the flake-fix template gained a plugin-less path with a fresh read-only subagent check): PASS WITH FOLLOW-UPS. 7 resolved; new 8, the plugin-less path did not stop after a third failing check: the template now leaves the PR a draft and names the test and findings on the issue (wording, within the verify limit, no further run).

## Follow-ups

## Log

Log: 2026-12-02, routine-cadence, opus (implemented by lead), first verify FAIL (kinds: templates drifting from the skill sections they copy; an agent instruction overriding a user-only approval; copies missing clauses), second PASS WITH FOLLOW-UPS (a script path relative to the wrong root), third PASS WITH FOLLOW-UPS (a fallback path missing the verify limit's stop); bosun-verifier on claude-opus-5-5, high then medium; R1–R6 verified; route-or-screen done-conditions: 0 of 0.
