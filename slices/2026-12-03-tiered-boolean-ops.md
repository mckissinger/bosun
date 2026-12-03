# Tiered: boolean logic allowed; operator rule by argument types (2026-12-03)

Status: open
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Boolean logic in Tiered checks" (2026-12-03).

## Brief

Outcome: ordinary checks using boolean logic stay additive, and an extension's operator for unrelated types no longer sends every comparison to approval, with no path to project code opened.

Done-conditions:
B1. `pending` The expression allowlist in `skills/bosun-ci/SKILL.md` (Tiered) includes `AND`, `OR`, `NOT` and `IS [NOT] NULL`, with why they need no lookup.
B2. `pending` The resolution rule counts every function or operator of that name outside `pg_catalog` except an identical-signature copy and one that a typed argument provably cannot reach (a concrete, non-polymorphic, non-domain parameter that the argument's known type neither is nor reaches by an implicit or binary-coercible cast); untyped literals and `NULL` never rule a candidate out; pgvector's `=` against a text column does not count, a project `abs(text)` against `abs('-5')` and a polymorphic `=` do. The boolean additions are named as `BoolExpr` and `NullTest`, with the `NOT`-prefixed operator forms excluded.
B3. `pending` Version 0.49.0 in both manifests and README; the spec decision quotes Michael.

Size: 3 lines of rule text.
Out of scope: project classifiers (told by message).
Assumptions: `BoolExpr`, `NullTest` and `BooleanTest` (not added) involve no operator or function resolution in Postgres.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: tiered-boolean-ops

## Verify

- Run 1 (high, 2681b22): FAIL on B2. The boolean additions open no path (row-wise `IS NULL`, project functions named `not`/`and`, prefix operators: payments untouched). But "could accept by implicit cast" misses untyped literals, domains and polymorphic parameters, which match with no `pg_cast` entry; a project `abs(text)`, `+(text,text)`, `abs(domain)`, `lower(anyelement)`, `length(anyelement)` and `=(anyelement,anyelement)` each deleted every row on Postgres 17. Follow-up: `NOT LIKE`, `NOT BETWEEN` and similar keyword forms look up operators. Both fixed in the next commit; a delta run checks.

## Follow-ups

## Log
