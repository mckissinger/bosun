# Tiered: no new functions or triggers in the additive set (2026-12-03)

Status: verified 2026-12-03 (PASS WITH FOLLOW-UPS three times)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Tiered without new functions" (2026-12-03).

## Brief

Outcome: nothing Tiered sends to production without approval can run project code at migration time.

Done-conditions:
T1. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then two high deltas), PASS WITH FOLLOW-UPS; HEAD ee4f663 plus drift fixes` `skills/bosun-ci/SKILL.md` Tiered's additive list has no `CREATE FUNCTION` and no `CREATE TRIGGER`; the needs-approval list names any `CREATE FUNCTION` or `CREATE PROCEDURE` (new or not) and any `CREATE TRIGGER`, with the reason and the 2026-12-03 reproduction.
T2. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then two high deltas), PASS WITH FOLLOW-UPS; HEAD ee4f663 plus drift fixes` A plain `CREATE TABLE` is additive only when every function its defaults, check constraints and generated columns call is a `pg_catalog` built-in, schema-qualified or under a `search_path` with `pg_catalog` first; `CREATE INDEX` is additive only when its expressions and predicate call only such built-ins.
T4. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then two high deltas), PASS WITH FOLLOW-UPS; HEAD ee4f663 plus drift fixes` The paths verify 1 reproduced on Postgres 17 are closed in the text: a `WITH` clause or a statement nested in `CREATE SCHEMA` needs approval and the classifier reads nested statements; `CREATE TABLE … LIKE` and `OF` are not plain; columns and `ADD COLUMN` never use an existing domain; defaults, checks and generated columns call only immutable or stable `pg_catalog` built-ins plus a short list of side-effect-free volatile ones, resolved by qualification or a catalog check for same-named functions elsewhere.
T5. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then two high deltas), PASS WITH FOLLOW-UPS; HEAD ee4f663 plus drift fixes` From ruthie part B's verify 4 (reproduced on Postgres 17): `CREATE SCHEMA` always needs approval; names resolve as Postgres does (quoted identifiers keep their case, unqualified names through the actual `search_path` with `$user`), and "created in the same pending set" means that exact schema-qualified object.
T6. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then two high deltas), PASS WITH FOLLOW-UPS; HEAD ee4f663 plus drift fixes` From verify 2 (Postgres 17): every expression in an additive statement comes from an explicit allowlist (constants, casts to built-in or same-set enum/composite types, listed constructs, operators between built-in types, and named `pg_catalog` functions) resolved to `pg_catalog` by qualification or a catalog check that ignores identical-signature extension copies; composites carry only built-in attributes; `INSERT` has no `RETURNING`, no `ON CONFLICT` but bare `DO NOTHING`, and targets only same-set tables; `set_config` takes literals and `SET search_path` keeps `pg_catalog` out or first; only the user widens the allowlist.
T3. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then two high deltas), PASS WITH FOLLOW-UPS; HEAD ee4f663 plus drift fixes` Nothing else in the skill, core rules or README still describes a new function or trigger as additive; README and version 0.48.0 in both manifests; the spec decision quotes Michael.

Size: about 6 lines of rule text; no code.
Out of scope: each project's classifier (rv-rez MG.1, ruthie part B, Factory part C, told by message).
Assumptions: none beyond the reproduction the ruthie lane recorded.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: tiered-no-functions

## Verify

- Run 1 (high, 84f6e31): PASS WITH FOLLOW-UPS on T1–T3, but on a real Postgres 17 the additive list still let statements delete every row of an existing table: findings 1–4 (`CREATE SCHEMA` sub-statements, a closer-matching overload in `public`, `LIKE` copying expressions, volatile built-ins such as `setval`) and pre-existing P1–P3 (data-modifying CTEs in an additive insert or `set_config`, a `GRANT` inside `CREATE SCHEMA`, an existing domain's check on `ADD COLUMN`). All fixed in the next commit as T4, which a delta run checks.

- Run 2 (high delta, e23426a): PASS WITH FOLLOW-UPS on T1–T4, but on Postgres 17 more paths deleted existing rows: a cast to an existing domain (in a composite, a literal or a default), `jsonb_populate_record` and `table_to_xml` (stable built-ins reading a view), operator overloads in `public`, and, pre-existing, `INSERT … RETURNING`, `ON CONFLICT … DO UPDATE` and `set_config` with a function argument; plus a bare-name insert landing in `public.payments`, and Supabase's `extensions.gen_random_uuid()` wrongly sending a common migration to approval. Fixed by turning expressions into an explicit allowlist (T6) and the name rule from ruthie's verify 4 (T5); a delta run checks it.

- Run 3 (high delta, ee4f663): PASS WITH FOLLOW-UPS; T1–T6 met, and every path from runs 1 and 2 lands on approval as written; the common Supabase migration (gen_random_uuid and now() defaults, an FK to an existing table, an index, RLS with an auth.uid() policy, a seed insert) stays additive, checked on a Supabase 17.12 container where pgcrypto sits in `extensions`. Two narrow paths left, fixed by the lead with no further run: a simple `CASE` hides its `=` (only searched `CASE` is allowed), and `set_config('search_path', …)` or a role's own `search_path` could put another schema before `pg_catalog` (the same condition now applies, and a role or database `search_path` like that makes nothing additive).

## Follow-ups

## Log

Log: 2026-12-03, tiered-no-functions, opus (implemented by lead), three verify runs all PASS WITH FOLLOW-UPS but each reproducing data loss on Postgres 17 through statements the additive list allowed (kinds: nested statements and CTEs; expressions reaching project code through functions, casts, operators and stable built-ins; name resolution and search_path); fixed by moving from a denylist to an explicit expression allowlist; bosun-verifier on claude-opus-5-5, high then high, high; T1–T6 verified; route-or-screen done-conditions: 0 of 0.
