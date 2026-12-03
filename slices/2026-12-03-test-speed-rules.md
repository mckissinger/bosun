# Test-speed rules (2026-12-03)

Status: verified 2026-12-03 (PASS WITH FOLLOW-UPS, fixed)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Test-speed rules" (2026-12-03).

## Brief

Outcome: a `bosun-ci` audit or speed-up of any project finds and fixes slow full-suite unit and database test jobs the way rv-rez's are being fixed.

Done-conditions:
T1. `verified 2026-12-03 bosun-verifier (claude-opus-5-5), PASS WITH FOLLOW-UPS, fixed` "Establish the baseline" records, for each critical-path test job, cores beside workers, the test runner's phase summary, and the share of tests a typical PR runs, and names a full-suite job that holds the queue ten minutes or more as a finding.
T2. `verified 2026-12-03 bosun-verifier (claude-opus-5-5), PASS WITH FOLLOW-UPS, fixed` "Choose a change" covers: unit suites sharded by recorded durations from a committed timings file, with a proof that the shards ran every file and the runner-minute cost stated; a throwaway database per shard and a shrinking serial group.
T3. `verified 2026-12-03 bosun-verifier (claude-opus-5-5), PASS WITH FOLLOW-UPS, fixed` "Choose a change" has bullets for workers matched to cores, the test environment (Node for pure-logic tests), and a job-level timeout set from the budget.
T4. `verified 2026-12-03 bosun-verifier (claude-opus-5-5), PASS WITH FOLLOW-UPS, fixed` Selection quality is checked (tests nearly every change pulls in), and a test runner swap or deleting tests is left to the user.
T5. `verified 2026-12-03 bosun-verifier (claude-opus-5-5), PASS WITH FOLLOW-UPS, fixed` The source posts are in References, marked unverified; version 0.54.0 in both manifests.

Out of scope: applying the rules in rv-rez, crelaunch or ruthie (their hubs were briefed); self-hosted runners; a runner swap.
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: test-speed-rules

## Verify

- Lead's checks, 2026-12-03: `bash -n`, JSON parse, `py_compile`, `git diff --check` and `claude plugin validate .` pass.
- Run 1 (bosun-verifier, claude-opus-5-5): PASS WITH FOLLOW-UPS, T1–T5 met; sequencer `shard` hook confirmed in Vitest 4.1.9 and 5.0.3. Fixed by the lead: the phase summary is times only in Vitest 4 (shares in 5); the job timeout read as "equals the budget's median" (now from the slowest passing run); the timings refresh did not say it lands by PR; README lacked the new rules and still said 0.49.0; `environmentMatchGlobs` no longer exists; "fixed" for a DOM-leaning test now says its assertions stay.
- Not confirmed: the X post URLs (login wall for the verifier; the lead read them through treg); `timeout-minutes` default against live GitHub docs.

## Follow-ups

## Log

Log: 2026-12-03, test-speed-rules, opus (implemented by lead), one verify run PASS WITH FOLLOW-UPS (kinds: technical accuracy, ambiguity, doc drift); fixed by the lead; route-or-screen done-conditions: 0 of 0.
