# Tiered: policy expressions on new tables exempt from the call rule (2026-12-03)

Status: verified 2026-12-03 (PASS WITH FOLLOW-UPS, wording fixed)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Policies exempt from the call rule" (2026-12-03).

## Brief

Outcome: a new table's row level security policies that call `auth.uid()` or project helpers no longer send its migration to approval.

Done-conditions:
P1. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS; HEAD 71423b6 plus wording fix` `skills/bosun-ci/SKILL.md` (Tiered) exempts from the function-call rule exactly the `USING` and `WITH CHECK` expressions of a `CREATE POLICY` on a table created in the same push, and says why; a `CREATE POLICY` on an existing table still needs approval, and defaults, check constraints and index expressions still count.
P2. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS; HEAD 71423b6 plus wording fix` Version 0.51.0 in both manifests; the spec decision quotes Michael.

Size: one sentence of rule text.
Out of scope: project classifiers (told by message).
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: tiered-policy-exempt

## Verify

- Run 1 (high, 71423b6): PASS WITH FOLLOW-UPS. P1, P2 met, checks pass. Two wording findings fixed by the lead: the exception had been inserted before the bullet's own "because" clause, so it moved to its own sentence after it; "never while the migration applies" was not strictly true (a seed insert under `FORCE ROW LEVEL SECURITY` evaluates `WITH CHECK`), so the text now says the expressions touch no existing data and a failing check only fails the migration.

## Follow-ups

## Log

Log: 2026-12-03, tiered-policy-exempt, opus (implemented by lead), one verify run PASS WITH FOLLOW-UPS (kinds: wording); fixed by the lead; bosun-verifier on claude-opus-5-5, high; route-or-screen done-conditions: 0 of 0.
