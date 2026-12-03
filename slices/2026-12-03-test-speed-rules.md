# Test-speed rules (2026-12-03)

Status: implemented 2026-12-03, verify pending
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Test-speed rules" (2026-12-03).

## Brief

Outcome: a `bosun-ci` audit or speed-up of any project finds and fixes slow full-suite unit and database test jobs the way rv-rez's are being fixed.

Done-conditions:
T1. `implemented` "Establish the baseline" records, for each critical-path test job, cores beside workers, the test runner's phase summary, and the share of tests a typical PR runs, and names a full-suite job that holds the queue ten minutes or more as a finding.
T2. `implemented` "Choose a change" covers: unit suites sharded by recorded durations from a committed timings file, with a proof that the shards ran every file and the runner-minute cost stated; a throwaway database per shard and a shrinking serial group.
T3. `implemented` "Choose a change" has bullets for workers matched to cores, the test environment (Node for pure-logic tests), and a job-level timeout set from the budget.
T4. `implemented` Selection quality is checked (tests nearly every change pulls in), and a test runner swap or deleting tests is left to the user.
T5. `implemented` The source posts are in References, marked unverified; version 0.54.0 in both manifests.

Out of scope: applying the rules in rv-rez, crelaunch or ruthie (their hubs were briefed); self-hosted runners; a runner swap.
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: test-speed-rules

## Verify

## Follow-ups

## Log
