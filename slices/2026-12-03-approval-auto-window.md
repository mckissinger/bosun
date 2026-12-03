# Tiered dropped; Approval with an auto window (2026-12-03)

Status: verified 2026-12-03 (PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS, fixed)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Tiered dropped; Approval with an auto window" (2026-12-03).

## Brief

Outcome: production migrations wait for the user's approval, except inside a time-limited auto window only the user opens; no SQL classifier remains anywhere in Bosun.

Done-conditions:
W1. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), then high delta, PASS WITH FOLLOW-UPS both; HEAD 0b7c83e plus follow-up fixes` `skills/bosun-ci/SKILL.md` has two production modes, Approval (recommended once there are real users or money) and Automatic; Tiered, its classifier, needs-approval list and approval-list file are gone, and no text in the plugin (skills, rules, agents, scripts, templates, README) still refers to them.
W2. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), then high delta, PASS WITH FOLLOW-UPS both; HEAD 0b7c83e plus follow-up fixes` Approval keeps the plan job, an approved push job (required reviewer, admin bypass off) and an automatic push job (no reviewer, default branch only), each push job re-matching the dry run, holds in both, and the rule that a session never approves except through "Approving from chat".
W3. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), then high delta, PASS WITH FOLLOW-UPS both; HEAD 0b7c83e plus follow-up fixes` The auto window: a repository variable `MIGRATIONS_AUTO_WINDOW` holding a UTC start/end interval of at most 24 hours (repository level only); the automatic job runs only while the plan job's clock is inside it, no pending file carries a Squawk suppression, Squawk's drop, rename, type-change and truncate-cascade rules stay on, and the workflows, scripts, lint configuration and Squawk pin have not changed since the approved environment's last successful deployment. It closes itself; only the user opens or extends it, and a session sets it only on the user's own request that turn through the permission prompt as "Approving from chat" requires; a session deletes it on request or after a window push broke something; the lead reports migrations taken inside a window.
W4. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), then high delta, PASS WITH FOLLOW-UPS both; HEAD 0b7c83e plus follow-up fixes` "App and migration order", "Migration lint" and "Approving from chat" read consistently with W1–W3; README describes the new modes; version 0.52.0 in both manifests; the spec decision quotes Michael.

Size: one section rewritten.
Out of scope: project workflows (Factory, ruthie, rv-rez, crelaunch; told by message).
Assumptions: Squawk's default rules include ban-drop-table, ban-drop-column, ban-drop-database, renaming-table, renaming-column, changing-column-type and ban-truncate-cascade; the plan job judges the window by its own clock, so when GitHub resolves `vars` does not matter.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: approval-auto-window

## Verify

- Run 1 (high, 6f18c0a): PASS WITH FOLLOW-UPS. W1–W4 met, checks pass, Squawk's seven rule names confirmed on by default, GitHub's deployment sha confirmed; when `vars` resolves on a re-run is undocumented. Five gaps fixed by the lead: a re-run after the end could go automatic (now judged by the plan job's clock each attempt); a far-future end opened a window later (now a start/end interval of at most 24 hours); "error-level finding fails" did not match Squawk, whose rule findings are warnings (now any finding fails); the guarded set now names both workflows, their scripts, the lint config and the Squawk pin; opening covers `gh api` to `actions/variables`, a no-rule fallback, and repository-level only (environment or organization variables override or survive deletion). Nits fixed: the dated note cites the decision; the spec's supersede list is complete.

- Run 2 (high delta, 0b7c83e): PASS WITH FOLLOW-UPS. Findings 1–5 and the nits confirmed resolved, checks pass. New: "plan job runs with no environment" left it without production's secret for the dry run, inviting a repository-level secret; the plan job now runs in the automatic job's environment (no reviewer, default branch only). Nits fixed: the variable renamed `MIGRATIONS_AUTO_WINDOW` since it holds an interval; "one mistyped date" (both wrong in the same way still schedules a later window, accepted); the spec quotes "Stay on tiered" as written.

## Follow-ups

## Log

Log: 2026-12-03, approval-auto-window, opus (implemented by lead), two verify runs PASS WITH FOLLOW-UPS (kinds: plan job environment, window timing, lint exit semantics, guarded set, command coverage); fixed by the lead; bosun-verifier on claude-opus-5-5, high then high; route-or-screen done-conditions: 0 of 0.
