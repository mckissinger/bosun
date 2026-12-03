# Tiered dropped; Approval with an auto window (2026-12-03)

Status: briefed
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Tiered dropped; Approval with an auto window" (2026-12-03).

## Brief

Outcome: production migrations wait for the user's approval, except inside a time-limited auto window only the user opens; no SQL classifier remains anywhere in Bosun.

Done-conditions:
W1. `skills/bosun-ci/SKILL.md` has two production modes, Approval (recommended once there are real users or money) and Automatic; Tiered, its classifier, needs-approval list and approval-list file are gone, and no text in the plugin (skills, rules, agents, scripts, templates, README) still refers to them.
W2. Approval keeps the plan job, an approved push job (required reviewer, admin bypass off) and an automatic push job (no reviewer, default branch only), each push job re-matching the dry run, holds in both, and the rule that a session never approves except through "Approving from chat".
W3. The auto window: a repository variable `MIGRATIONS_AUTO_UNTIL` with a UTC end time; the automatic job runs only while it is open (run started before it, end at most 24 hours after the run started), no pending file carries a Squawk suppression, Squawk's drop, rename, type-change and truncate-cascade rules stay on, and the workflow and lint configuration have not changed since the approved environment's last successful deployment. It closes itself; only the user opens or extends it, and a session sets it only on the user's own request that turn through the permission prompt as "Approving from chat" requires; a session deletes it on request or after a window push broke something; the lead reports migrations taken inside a window.
W4. "App and migration order", "Migration lint" and "Approving from chat" read consistently with W1–W3; README describes the new modes; version 0.52.0 in both manifests; the spec decision quotes Michael.

Size: one section rewritten.
Out of scope: project workflows (Factory, ruthie, rv-rez, crelaunch; told by message).
Assumptions: Squawk's default rules include ban-drop-table, ban-drop-column, ban-drop-database, renaming-table, renaming-column, changing-column-type and ban-truncate-cascade; `${{ vars.* }}` is read when the run starts.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: approval-auto-window

## Verify

## Follow-ups

## Log
