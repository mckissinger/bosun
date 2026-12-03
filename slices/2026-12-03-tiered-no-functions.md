# Tiered: no new functions or triggers in the additive set (2026-12-03)

Status: open
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Tiered without new functions" (2026-12-03).

## Brief

Outcome: nothing Tiered sends to production without approval can run project code at migration time.

Done-conditions:
T1. `pending` `skills/bosun-ci/SKILL.md` Tiered's additive list has no `CREATE FUNCTION` and no `CREATE TRIGGER`; the needs-approval list names any `CREATE FUNCTION` or `CREATE PROCEDURE` (new or not) and any `CREATE TRIGGER`, with the reason and the 2026-12-03 reproduction.
T2. `pending` A plain `CREATE TABLE` is additive only when every function its defaults, check constraints and generated columns call is a `pg_catalog` built-in, schema-qualified or under a `search_path` with `pg_catalog` first; `CREATE INDEX` is additive only when its expressions and predicate call only such built-ins.
T3. `pending` Nothing else in the skill, core rules or README still describes a new function or trigger as additive; README and version 0.48.0 in both manifests; the spec decision quotes Michael.

Size: about 6 lines of rule text; no code.
Out of scope: each project's classifier (rv-rez MG.1, ruthie part B, Factory part C, told by message).
Assumptions: none beyond the reproduction the ruthie lane recorded.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: tiered-no-functions

## Verify

## Follow-ups

## Log
