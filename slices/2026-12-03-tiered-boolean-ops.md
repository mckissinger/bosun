# Tiered: boolean logic allowed; operator rule by argument types (2026-12-03)

Status: verified 2026-12-03 (FAIL, FAIL, then B2 reverted to verified 0.48.0 text)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Boolean logic in Tiered checks" (2026-12-03).

## Brief

Outcome: ordinary checks using boolean logic stay additive, and an extension's operator for unrelated types no longer sends every comparison to approval, with no path to project code opened.

Done-conditions:
B1. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta); B1 and B3 met both runs, B2 reverted to the 0.48.0 rule verified in tiered-no-functions; HEAD 18e5457 plus revert` The expression allowlist in `skills/bosun-ci/SKILL.md` (Tiered) includes `AND`, `OR`, `NOT` and `IS [NOT] NULL`, with why they need no lookup.
B2. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta); B1 and B3 met both runs, B2 reverted to the 0.48.0 rule verified in tiered-no-functions; HEAD 18e5457 plus revert` The resolution rule stays as 0.48.0 had it: any function or operator of that name outside `pg_catalog`, other than an identical-signature copy, counts; the text says why (untyped literals, domains, polymorphic and pseudo-type parameters, arrays, VARIADIC and named arguments reach other types without `pg_cast`) and accepts pgvector's `=` going to approval. The boolean additions are named as `BoolExpr` and `NullTest`, with the `NOT`-prefixed operator forms excluded.
B3. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta); B1 and B3 met both runs, B2 reverted to the 0.48.0 rule verified in tiered-no-functions; HEAD 18e5457 plus revert` Version 0.49.0 in both manifests and README; the spec decision quotes Michael.

Size: 3 lines of rule text.
Out of scope: project classifiers (told by message).
Assumptions: `BoolExpr`, `NullTest` and `BooleanTest` (not added) involve no operator or function resolution in Postgres.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: tiered-boolean-ops

## Verify

- Run 1 (high, 2681b22): FAIL on B2. The boolean additions open no path (row-wise `IS NULL`, project functions named `not`/`and`, prefix operators: payments untouched). But "could accept by implicit cast" misses untyped literals, domains and polymorphic parameters, which match with no `pg_cast` entry; a project `abs(text)`, `+(text,text)`, `abs(domain)`, `lower(anyelement)`, `length(anyelement)` and `=(anyelement,anyelement)` each deleted every row on Postgres 17. Follow-up: `NOT LIKE`, `NOT BETWEEN` and similar keyword forms look up operators. Both fixed in the next commit; a delta run checks.

- Run 2 (high delta, 18e5457): FAIL on B2 again. All run-1 cases now counted, and a pgvector-like `=` still did not; but arrays (`int4[]` reaching `int8[]`, `text[]` reaching `varchar[]`), `record`, `VARIADIC` and named arguments each reach a concrete project parameter with no `pg_cast` row, and each deleted every row on Postgres 17. The lead reverted B2 to 0.48.0's verified rule rather than patch the exclusion again; B1 (boolean logic) stands, verified in both runs.

## Follow-ups

## Log

Log: 2026-12-03, tiered-boolean-ops, opus (implemented by lead), two verify runs FAIL on the operator rule (kinds: Postgres matching argument types without any pg_cast entry: untyped literals, domains, polymorphic and pseudo-type parameters, arrays, VARIADIC, named arguments); B2 reverted to the verified 0.48.0 rule; B1 and B3 verified; bosun-verifier on claude-opus-5-5, high then high; route-or-screen done-conditions: 0 of 0.
