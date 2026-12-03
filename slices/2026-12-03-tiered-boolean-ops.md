# Tiered: boolean logic allowed; operator rule by argument types (2026-12-03)

Status: open
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Boolean logic in Tiered checks" (2026-12-03).

## Brief

Outcome: ordinary checks using boolean logic stay additive, and an extension's operator for unrelated types no longer sends every comparison to approval, with no path to project code opened.

Done-conditions:
B1. `pending` The expression allowlist in `skills/bosun-ci/SKILL.md` (Tiered) includes `AND`, `OR`, `NOT`, `IS [NOT] NULL` and `IS [NOT] TRUE`/`FALSE`, with why they need no lookup.
B2. `pending` The resolution rule counts a function or operator outside `pg_catalog` only when it could accept the expression's actual argument types, exactly or by implicit cast; identical-signature copies still lose; pgvector's `=` is the example that does not count.
B3. `pending` Version 0.49.0 in both manifests and README; the spec decision quotes Michael.

Size: 3 lines of rule text.
Out of scope: project classifiers (told by message).
Assumptions: `BoolExpr`, `NullTest` and `BooleanTest` involve no operator or function resolution in Postgres.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: tiered-boolean-ops

## Verify

## Follow-ups

## Log
