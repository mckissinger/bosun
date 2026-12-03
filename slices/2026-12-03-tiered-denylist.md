# Tiered: needs-approval denylist replaces the additive allowlist (2026-12-03)

Status: briefed
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Tiered by denylist" (2026-12-03).

## Brief

Outcome: under Tiered, a migration goes to production automatically unless a statement in it is on a short needs-approval list; the expression allowlist, search_path rules and same-pending-set rules are gone.

Done-conditions:
D1. `skills/bosun-ci/SKILL.md` (Tiered) lists exactly what needs approval: `DROP`, `TRUNCATE`, `DELETE`, `UPDATE`, `INSERT … ON CONFLICT DO UPDATE`; `ALTER COLUMN … TYPE` and any `RENAME`; `CREATE [OR REPLACE] FUNCTION`, `PROCEDURE`, `TRIGGER` and `DO` blocks; access loosening (`DISABLE ROW LEVEL SECURITY`, `ALTER POLICY`, `REVOKE`, a new API-exposed table without row level security); any statement naming an approval-list table; a suppressed lint finding; an unparseable statement. Nested statements count. Everything else is automatic.
D2. The plan job, the two push jobs, the dry-run match, the cumulative push and the guarded-files rule are unchanged; the text says the list targets honest mistakes and names review, sandbox and backups as the rest.
D3. No text elsewhere in the plugin still describes an additive allowlist; README describes the new rule; version 0.50.0 in both manifests; the spec decision quotes Michael.

Size: one section of rule text.
Out of scope: project classifiers (Factory, ruthie, rv-rez, crelaunch; told by message to their hubs).
Assumptions: a session may add to the needs-approval list (stricter), only Michael removes from it.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: tiered-denylist

## Verify

## Follow-ups

## Log
