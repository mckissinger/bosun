# Tiered: needs-approval denylist replaces the additive allowlist (2026-12-03)

Status: verified 2026-12-03 (PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS, fixed)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Tiered by denylist" (2026-12-03).

## Brief

Outcome: under Tiered, a migration goes to production automatically unless a statement in it is on a short needs-approval list; the expression allowlist, search_path rules and same-pending-set rules are gone.

Done-conditions:
D1. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), then high delta, PASS WITH FOLLOW-UPS both; HEAD 7e53fb4 plus follow-up fixes` `skills/bosun-ci/SKILL.md` (Tiered) lists exactly what needs approval: `DROP` (including `DROP COLUMN` and `DROP CONSTRAINT`), `TRUNCATE`, `DELETE`, `UPDATE`, `MERGE`, `INSERT … ON CONFLICT DO UPDATE`; `ALTER COLUMN … TYPE` and any `RENAME`; `CREATE [OR REPLACE] FUNCTION`, `PROCEDURE`, `TRIGGER`, `DO` blocks, `CALL`, any call to a non-`pg_catalog` function (unqualified calls counted unless named like a `pg_catalog` function), `CREATE EXTENSION`; access changes (`REVOKE`, `DISABLE`/`NO FORCE ROW LEVEL SECURITY`, `ALTER POLICY`, `CREATE POLICY` or `GRANT` on an existing table, `ALTER DEFAULT PRIVILEGES`, a view in an API-exposed schema, a new API-exposed table without row level security); any statement naming an approval-list table; a suppressed lint finding; an unparseable statement. Nested statements count. Everything else is automatic.
D2. The plan job, the two push jobs, the dry-run match, the cumulative push and the guarded-files rule are unchanged; the text says the list targets honest mistakes and names review, sandbox and backups as the rest.
D3. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS; HEAD 5f19aea` No text elsewhere in the plugin still describes an additive allowlist; README describes the new rule; version 0.50.0 in both manifests; the spec decision quotes Michael.

Size: one section of rule text.
Out of scope: project classifiers (Factory, ruthie, rv-rez, crelaunch; told by message to their hubs).
Assumptions: a session may add to the needs-approval list (stricter), only Michael removes from it.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: tiered-denylist

## Verify

- Run 1 (high, 5f19aea): PASS WITH FOLLOW-UPS. D1–D3 met, checks pass. Honest-mistake gaps, all stricter additions inside the approved categories, fixed by the lead: `ALTER TABLE … DROP COLUMN`/`DROP CONSTRAINT` named explicitly; `MERGE`; calling existing code (`CALL`, a `SELECT` of a non-`pg_catalog` function such as `cron.schedule`, `CREATE EXTENSION`); access loosening corrected (`GRANT` and `CREATE POLICY` on existing tables, `NO FORCE ROW LEVEL SECURITY`, `ALTER DEFAULT PRIVILEGES` and API-exposed views went on); "same pending set" became "same push". Left as accepted: a new `ON DELETE CASCADE` foreign key on an existing table, `DISABLE TRIGGER ALL`, and rerun seed inserts duplicating rows.

- Run 2 (high delta, 7e53fb4): PASS WITH FOLLOW-UPS. Fixes 1–4 and the nit confirmed, checks pass. Two found and fixed by the lead: removing `REVOKE` had shortened the list, which only Michael does, so it went back on; the call rule now counts unqualified calls not named like a `pg_catalog` function and calls in any statement (a column default calling a project function runs on every existing row).

## Follow-ups

## Log

Log: 2026-12-03, tiered-denylist, opus (implemented by lead), two verify runs PASS WITH FOLLOW-UPS (kinds: denylist gaps for honest mistakes); follow-ups fixed by the lead; bosun-verifier on claude-opus-5-5, high; route-or-screen done-conditions: 0 of 0.
