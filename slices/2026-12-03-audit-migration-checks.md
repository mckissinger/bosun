# Audit flags migrations deploys without the order and lint checks (2026-12-03)

Status: open
Mode: opus (Opus 5.5 leads and implements).

## Decisions

Michael, 2026-12-03, approving item 2 of the follow-up list: "yes to 2 and 3" (item 2: the bosun-ci audit flags a project that deploys migrations without the order and Squawk checks).

## Brief

Outcome: `scripts/ci-conformance.py`, which the `bosun-ci` audit and weekly report run, flags any repository whose workflows apply migrations without the "Migration order" and "Migration lint" checks the skill's "Migrations deploy" requires, so drift shows up in the monthly audit.

Done-conditions:
M1. `pending` A workflow that applies migrations (a `supabase db push` or `supabase migration up` line without `--dry-run`, or `prisma migrate deploy`, `alembic upgrade`, `flyway migrate`, `knex migrate:latest`, `drizzle-kit migrate`, `rails db:migrate`) with no job named like "Migration order" gives a FAIL, and the same for "Migration lint" (a job named like it, or one that runs Squawk). A dry-run-only workflow and a repository with no such workflow give no migrations finding.
M2. `pending` A found check whose workflow lacks `pull_request` is a FAIL; one lacking `merge_group` is a FAIL unless the repository is known to have no queue.
M3. `pending` With repository settings read, a found check that is not a required check on the default branch (by any name its job reports under) is a WARN.
M4. `pending` The skill's "Conformance check" FAIL and WARN lists, the script's docstring and the README describe M1–M3; version 0.46.0 in both manifests and the README.

Size: about 40 lines of Python, 3 lines of text.
Out of scope: adding the checks to any project (each project's own slice); reading the checks' contents (that they really compare versions or lint only changed files).
Assumptions: projects name the jobs as the skill does ("Migration order", "Migration lint"); the detection is a heuristic the audit confirms, like selection.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`; the script run on cre-list, skipline, rv-rez and doc-ai (all FAIL both today) and on a fixture repository for the passing, trigger and required cases.
Branch: audit-migration-checks

## Verify

## Follow-ups

## Log
