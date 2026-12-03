# Migration green PRs and permission-prompt approval (2026-12-03)

Status: in progress
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Green PRs and the permission-prompt button" (2026-12-03).

## Brief

Outcome: a migration reaches production by hand before merging only when the user runs it from a green, verified, up-to-date PR, with splitting the change as the usual answer; and chat approval uses Claude Code's permission prompt as the button, under an `ask` rule only the user sets, never working around a deny.

Done-conditions:
G1. `skills/bosun-ci/SKILL.md` "App and migration order" says: where the app needs the migration, split the change (the migration merges first and goes through the workflow); a hand push before merging is an exception the user runs, sandbox first, only with the PR's required checks green on its latest commit, the slice verified and the branch up to date; a project's hand-push script refuses otherwise; a verified PR with red or pending checks never goes by hand.
G2. "Approving from chat" says:
- the button is Claude Code's permission prompt under an `ask` rule in the user's settings, which only the user changes;
- the lead reads the settings files and runs the command only when an `ask` rule covers it, no `allow` rule does, and the mode prompts; when it is denied or would run unprompted, it doesn't run it, doesn't look for another way, and points to GitHub Mobile;
- the waiting run is a batched user-only item (once per attempt);
- the report gives the run, its attempt and the migrations with their reasons;
- the precheck uses `gh run view --json status,attempt`, and the environment id comes from the environments API;
- the exact `-F` approval command carries a comment naming run and attempt;
- only the user's Allow counts, one Allow per run; Deny sends nothing and the command isn't re-run for that attempt;
- a rejection is sent only on the user's own words;
- the stale-run, commit-bound and records clauses stay.
G3. The Approval mode's sentence and core "Watching open PRs" match G2 (no question card, no "rests on the rule" left for chat approval).
G4. README matches; version 0.45.0 in both manifests and README; the spec decision quotes Michael.

Size: about 15 lines of rule text; no code.
Out of scope: changing anyone's settings (Michael changes his own three lines); rv-rez's push script (its hub's slice).
Assumptions: an `ask` rule prompts in every permission mode except one that skips prompts, which the lead checks for; reading the settings files is read-only and allowed.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: migration-green-prompt

## Verify

- Run 1 (high, ecb3d85): PASS WITH FOLLOW-UPS. G1–G4 met. Findings, fixed in the next commit:
  - 1, a draft PR's skipped checks would pass as green: now a ready PR whose latest run after ready finished with every check passing.
  - 2, a hand-pushed migration could be renumbered: now never renumbered, other migration PRs wait, and the lead asks the user (core "Migrations." too).
  - 3, the prompt stalled work: now run only as the last step before reporting.
  - 4, the attempt was checked before the Allow: now chained with `&&` into the prompted command.
  - 5, the permission mode was unknowable: now the command doesn't run unless a prompt is confirmed.
  - 6, two thresholds for green: now every check.
  - 7, README missing clauses: added.
  - 8, "only the user runs it": a session never runs it, even when asked or under a prompt.
  - The nit (technical block only once `ask` is set) is fixed too.

## Follow-ups

## Log
