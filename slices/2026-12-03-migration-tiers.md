# Migration tiers (2026-12-03)

Status: verified 2026-12-03 (PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Migration tiers" (2026-12-03).

## Brief

Outcome: Bosun's migrations flow offers a Tiered production mode (additive migrations automatic, the rest behind the user's approval), adds required migration-order and migration-lint checks on PRs and in the queue, and has sessions write migrations expand then contract.

Done-conditions:
M1. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta), runs PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS; HEAD 1a2ba66 plus drift fixes` `skills/bosun-ci/SKILL.md` "Migrations deploy" has a "Migration order" check: a required check on `pull_request` and `merge_group`, green on changes with no migration change, comparing every added migration's version with the greatest on the base (the PR's base commit; the queue's `base_sha`), refusing changes to migrations already on the base, naming the newest version in its failure, and covering made-up slot versions.
M2. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta), runs PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS; HEAD 1a2ba66 plus drift fixes` The same section has a "Migration lint" check: Squawk at a pinned version, run only on the files the order check found added or changed, `assume_in_transaction` matching the project's CLI, error findings failing, suppressions carrying a reason and needing approval under Tiered, and a non-Postgres project's fallback.
M3. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta), runs PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS; HEAD 1a2ba66 plus drift fixes` The section has three production modes. Tiered: a plan job with no reviewer that classifies every pending migration with a real Postgres parser; exactly one of an automatic push job and an approved one; each push job's dry run must match the plan, or it pushes nothing; any approval-class file sends the whole push to approval; holds apply in both; a job summary with each file's class and reason; the additive list; the needs-approval list ending in "anything the parser can't read or the classifier doesn't recognize"; a committed approval-table list that only the user shortens; and classifier tests on both sides of each rule. Approval and Automatic stay as before, and a session never approves the approved job.
M4. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta), runs PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS; HEAD 1a2ba66 plus drift fixes` `rules/core.md` has a "Migrations" paragraph: a migration works with the app already in production, expand then contract with the contract step in a later slice that says so, no edits to a migration on the default branch, and renumbering after an order-check refusal. "App and migration order" in the skill points to it.
M5. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta), runs PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS; HEAD 1a2ba66 plus drift fixes` README describes the three modes and the two checks; version 0.43.0 in both manifests and the README; the spec's decision "Migration tiers" quotes Michael.

Size: about 30 lines of rule text; no code.
Out of scope: rolling any of this out in rv-rez, ruthie or crelaunch (each hub's work after this merges, with the decision recorded in its spec); Factory's generated migrations workflow (the existing hygiene-1 deferral); writing the classifier or the order check as code in Bosun.
Assumptions: the classifier and the checks are each project's code, since project runners don't have the plugin; Bosun states the rules. An index on an existing table needs approval even though it is additive, because building it locks writes and the push runs inside a transaction, so `CONCURRENTLY` is not an option there. `CREATE OR REPLACE` of a function an earlier migration defines needs approval, because it changes behavior that already exists (ruthie's `export_my_data()` case).
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: migration-tiers

## Verify

- Run 1 (high, 936d3d9): PASS WITH FOLLOW-UPS. M1–M5 met. Findings: 1 bug, the additive and needs-approval lists overlap with no precedence (a `public` table without row level security, an approval-list table, inline constraints on `ADD COLUMN`); 2 bug, risky additive statements (a new overload of an existing function name, `CREATE TABLE … PARTITION OF/INHERITS/AS`, `INSERT … SELECT` copying data out); 3 drift, a push job's mismatch outcome unstated; 4 drift, the classifier guarded by rule only; 5 drift, setup statements (`SET lock_timeout` and similar) made any file need approval; three nits. All fixed in the next commit: approval wins on overlap; plain `CREATE TABLE` only; `ADD COLUMN` with no constraint, identity or generated expression; literal `INSERT … VALUES` only; a function name new to migrations and the catalog; reads from approval-list tables need approval; a mismatch ends red; a change to the classifier, its tests, the list or the workflow since production's last deployment sends the push to approval; named setup statements are neutral.
- Run 2 (high delta, 1a2ba66): PASS WITH FOLLOW-UPS. Findings 1, 2, 3, 5 and the nits resolved. 4 partly resolved (drift: a two-PR split could reset the guard through an automatic no-op deployment; which environment; first run) and new 6 (drift: the Squawk configuration was not guarded). Both fixed by the lead with no further run: the guard compares with the approved job's environment, a first run or any guarded change goes to the approved job even with nothing pending, and the lint configuration is guarded.

## Follow-ups

## Log

Log: 2026-12-03, migration-tiers, opus (implemented by lead), first verify PASS WITH FOLLOW-UPS (kinds: classes that overlap with no order; additive cases that copy data or shadow an existing function; a guard that rested on the rule alone), second PASS WITH FOLLOW-UPS (a guard reset by a no-op deployment; an unguarded lint config); bosun-verifier on claude-opus-5-5, high then high; M1–M5 verified; route-or-screen done-conditions: 0 of 0.
