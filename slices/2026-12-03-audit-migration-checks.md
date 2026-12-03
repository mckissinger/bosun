# Audit flags migrations deploys without the order and lint checks (2026-12-03)

Status: verified 2026-12-03 (FAIL, then PASS WITH FOLLOW-UPS)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

Michael, 2026-12-03, approving item 2 of the follow-up list: "yes to 2 and 3" (item 2: the bosun-ci audit flags a project that deploys migrations without the order and Squawk checks).

## Brief

Outcome: `scripts/ci-conformance.py`, which the `bosun-ci` audit and weekly report run, flags any repository whose workflows apply migrations without the "Migration order" and "Migration lint" checks the skill's "Migrations deploy" requires, so drift shows up in the monthly audit.

Done-conditions:
M1. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta), FAIL then PASS WITH FOLLOW-UPS; HEAD f03ad99 plus drift fixes` A workflow that applies migrations to a real database (`supabase db push` or `supabase migration up`, `prisma migrate deploy`, `alembic upgrade`, `flyway migrate`, `knex migrate:latest`, `drizzle-kit migrate`, `rails db:migrate`, read per shell command with continuations joined and comments, echoes, dry runs, local stacks and workflows on PRs or the queue left out) with no job named like "Migration order" gives a FAIL, and the same for "Migration lint" (a job named like it, or one that runs Squawk). A dry-run-only workflow and a repository with no such workflow give no migrations finding.
M2. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta), FAIL then PASS WITH FOLLOW-UPS; HEAD f03ad99 plus drift fixes` A found check whose workflow lacks `pull_request` is a FAIL; one lacking `merge_group` is a FAIL unless the repository is known to have no queue. A check in a reusable workflow is judged by its callers' triggers.
M3. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta), FAIL then PASS WITH FOLLOW-UPS; HEAD f03ad99 plus drift fixes` With repository settings read, a found check that is not a required check on the default branch (by the name its job reports under: `name:` when set, else its id, prefixed by the caller's job for a reusable workflow) is a WARN.
M4. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta), FAIL then PASS WITH FOLLOW-UPS; HEAD f03ad99 plus drift fixes` The skill's "Conformance check" FAIL and WARN lists, the script's docstring and the README describe M1–M3, and the confirm-before-acting sentences include the migration checks; version 0.46.0 in both manifests and the README.

Size: about 40 lines of Python, 3 lines of text.
Out of scope: adding the checks to any project (each project's own slice); reading the checks' contents (that they really compare versions or lint only changed files).
Assumptions: projects name the jobs as the skill does ("Migration order", "Migration lint"); the detection is a heuristic the audit confirms, like selection.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`; the script run on cre-list, skipline, rv-rez and doc-ai (all FAIL both today) and on a fixture repository for the passing, trigger and required cases.
Branch: audit-migration-checks

## Verify

- Run 1 (high, aafd05a): FAIL on M4 only (the docstring covered M1 alone); M1–M3 met on the four real repos and fixtures, no regression in other findings. Follow-ups, all fixed in the next commit:
  - the docstring now covers M1–M3;
  - test-database setup counted as a deploy: workflows on PRs or the queue, `--local`, localhost and dry runs are left out;
  - commands split across lines, several on one line, comments and echoes: read per shell command;
  - checks in a reusable workflow: judged by callers' triggers, required as `caller / name`;
  - loose matching: the deploy workflow's own jobs are not checks, Squawk counts only in a command, plurals match, and a job's id stops counting once it has a `name:`;
  - README "where there is a queue" now matches the script; the confirm sentences cover the migration checks; the `noqa` lambda is gone.
  - Left as a known miss, written in the skill: a check whose job name comes only from a matrix value.

- Run 2 (high delta, f03ad99): PASS WITH FOLLOW-UPS. Findings 1–7 resolved, M1–M4 met, other findings unchanged against main. New, drift-sized, fixed by the lead with no further run and checked on the verifier's fixtures:
  - 8, steps that run through an action: `uses:` and string `with:` inputs are read too (Squawk action, an SSH action running a migrate);
  - 10, an empty `name:` crashed the audit: a job always reports under at least its id;
  - 11, a reusable workflow with its own triggers: judged by its own and its callers' triggers; `rails db:migrate:status` is not a deploy.
  - 9, a workflow that runs on PRs and also deploys is not read as a deploy: kept, because test databases in PR workflows would otherwise FAIL, and written in the skill as a known miss.

## Follow-ups

## Log

Log: 2026-12-03, audit-migration-checks, opus (implemented by lead), first verify FAIL (kinds: a done-condition's doc clause missed; a text heuristic that read lines, not commands; test databases read as deploys), second PASS WITH FOLLOW-UPS (action steps unread; an empty-name crash; a reusable workflow's own triggers ignored); bosun-verifier on claude-opus-5-5, high then high; M1–M4 verified; route-or-screen done-conditions: 0 of 0.
