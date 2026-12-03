# Tiered: policy expressions on new tables exempt from the call rule (2026-12-03)

Status: briefed
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Policies exempt from the call rule" (2026-12-03).

## Brief

Outcome: a new table's row level security policies that call `auth.uid()` or project helpers no longer send its migration to approval.

Done-conditions:
P1. `skills/bosun-ci/SKILL.md` (Tiered) exempts from the function-call rule exactly the `USING` and `WITH CHECK` expressions of a `CREATE POLICY` on a table created in the same push, and says why; a `CREATE POLICY` on an existing table still needs approval, and defaults, check constraints and index expressions still count.
P2. Version 0.51.0 in both manifests; the spec decision quotes Michael.

Size: one sentence of rule text.
Out of scope: project classifiers (told by message).
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: tiered-policy-exempt

## Verify

## Follow-ups

## Log
