# Gated deploys, hand-push secrets and no apt (2026-12-03)

Status: verified 2026-12-03 (PASS WITH FOLLOW-UPS)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Gated deploys, secrets for hand pushes, no apt" (2026-12-03).

## Brief

Outcome: a project's production app deploy waits for its migrations, so migrations reach production with the app through the workflow (and the approve button) instead of by hand; a hand push, when one is still needed, reads its connection string from the secret manager; and Playwright jobs stop running apt.

Done-conditions:
D1. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS; HEAD 7af880f plus drift fixes` `skills/bosun-ci/SKILL.md` "App and migration order" makes the gate the default: the workflow posts `production-database` (pending, success once production holds the commit's migrations or needed none, failure on a failed or rejected push); the platform's production deploy requires it (Vercel Deployment Check, turned on by the user; elsewhere an equivalent or a deploy step after the push); approval holds the app too; expand then contract still applies and why; the split is the fallback where the platform can't wait; a hand push is an emergency exception.
D2. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS; HEAD 7af880f plus drift fixes` The same section: a hand-push script reads each connection string from the project's secret manager on the user's machine (Doppler example), never asks for a paste where the secret manager can hold it, prints nothing of it; the secret manager is the source of truth for the GitHub environment secrets; only the user sets the value. A hand-pushed migration whose PR won't merge soon lands alone in a migration-only PR.
D3. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS; HEAD 7af880f plus drift fixes` "Playwright's OS packages" no longer points apt at another mirror; it says no apt on the critical path: the Playwright image, test command only in the image where the runner's Docker is needed, browser-only install where the image has the libraries, and a short `timeout-minutes` on any install step.
D4. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS; HEAD 7af880f plus drift fixes` `scripts/ci-conformance.py` WARNs on a migrations deploy that posts no `production-database` status and on any `playwright install --with-deps` or `playwright install-deps` command; the skill's WARN list, the script docstring and README describe both. Core "Migrations." no longer says the app always reaches production first.
D5. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS; HEAD 7af880f plus drift fixes` README and version 0.47.0 in both manifests; the spec decision quotes Michael.

Size: about 20 lines of Python and 10 of rule text.
Out of scope: each project's own change (hub lanes); turning on Vercel Deployment Checks (Michael, in Vercel); putting connection strings in Doppler (Michael).
Assumptions: Vercel Deployment Checks can require a GitHub commit status on production (ruthie's workflow is built on it; not confirmed in Vercel's settings from here).
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`; the script on rv-rez, cre-list (both new WARNs) and ruthie main (neither).
Branch: gated-deploys

## Verify

- Run 1 (high, 7af880f): PASS WITH FOLLOW-UPS. D1–D5 met; rv-rez main and cre-list get both new WARNs, ruthie main neither. Findings, drift-sized, fixed by the lead with no further run and checked on fixtures:
  - 1, a rejected run now holds app deploys with no way out: the lead tells the user at once, and a new migration that makes the rejected one safe is approved with it;
  - 2, detection: a version-pinned `playwright@x install --with-deps` is caught; the status counts only in a command, not a comment; a reusable deploy workflow whose caller posts the status is not flagged;
  - 3, who sets the GitHub secret: the user or the secret manager's own sync; a session never reads, copies or sets a secret value;
  - 4, the migration-only PR carries `hand-pushed` and is the one other migration PRs wait for;
  - nits: the secrets and migration-only sentences moved after the hand-push conditions; "Its setup" now "The setup".
  - Still unconfirmed: that a Vercel Deployment Check can require a GitHub commit status (ruthie's runbook gives the clicks; Michael confirms in Vercel).

## Follow-ups

## Log

Log: 2026-12-03, gated-deploys, opus (implemented by lead), first verify PASS WITH FOLLOW-UPS (kinds: a new hold with no stated way out; text heuristics that read comments and missed pinned versions; a secret's copy step with no actor); bosun-verifier on claude-opus-5-5, high; D1–D5 verified; route-or-screen done-conditions: 0 of 0.
