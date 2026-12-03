# Migration green PRs and permission-prompt approval (2026-12-03)

Status: verified 2026-12-03 (PASS WITH FOLLOW-UPS, PASS WITH FOLLOW-UPS)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Green PRs and the permission-prompt button" (2026-12-03).

## Brief

Outcome: a migration reaches production by hand before merging only when the user runs it from a green, verified, up-to-date PR, with splitting the change as the usual answer; and chat approval uses Claude Code's permission prompt as the button, under an `ask` rule only the user sets, never working around a deny.

Done-conditions:
G1. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta), PASS WITH FOLLOW-UPS twice; HEAD 5be775a plus drift fixes` `skills/bosun-ci/SKILL.md` "App and migration order" says: where the app needs the migration, split the change (the migration merges first and goes through the workflow); a hand push before merging is an exception the user runs, sandbox first, only with the PR's required checks green on its latest commit, the slice verified and the branch up to date; a project's hand-push script refuses otherwise; a verified PR with red or pending checks never goes by hand.
G2. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta), PASS WITH FOLLOW-UPS twice; HEAD 5be775a plus drift fixes` "Approving from chat" says:
- the button is Claude Code's permission prompt under an `ask` rule in the user's settings, which only the user changes;
- the lead reads the settings files and runs the command only when an `ask` rule covers it, no `allow` rule does, and the mode prompts; when it is denied or would run unprompted, it doesn't run it, doesn't look for another way, and points to GitHub Mobile;
- the waiting run is a batched user-only item (once per attempt);
- the report gives the run, its attempt and the migrations with their reasons;
- the precheck uses `gh run view --json status,attempt`, and the environment id comes from the environments API;
- the exact `-F` approval command carries a comment naming run and attempt;
- only the user's Allow counts, one Allow per run; Deny sends nothing and the command isn't re-run for that attempt;
- a rejection is sent only on the user's own words;
- the stale-run, commit-bound and records clauses stay.
G3. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta), PASS WITH FOLLOW-UPS twice; HEAD 5be775a plus drift fixes` The Approval mode's sentence and core "Watching open PRs" match G2 (no question card, no "rests on the rule" left for chat approval).
G5. `human-check` With the `ask` rule set, the compound approval command raises Claude Code's permission prompt, and Allow approves the run.
G4. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high then high delta), PASS WITH FOLLOW-UPS twice; HEAD 5be775a plus drift fixes` README matches; version 0.45.0 in both manifests and README; the spec decision quotes Michael.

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
- Run 2 (high delta, 5be775a): PASS WITH FOLLOW-UPS. 1 and 4–8 and the nit resolved; 2 and 3 partly. New: 9, the report could come after the prompt; 10, the scope of "every check"; 11, the order check's renumber text lacked the exception. All drift or low, fixed by the lead with no further run:
  - report first, then the approval as the last tool call; a hub with lanes running leaves approval to GitHub Mobile unless the user asks;
  - every check across all workflows and apps; path-gated skips never cover the order and lint checks;
  - a `hand-pushed` label and record;
  - the exception in the order check's text.
  - Not checked live: that the compound command hits the `ask` rule's prompt. This is part of A5-style human checking on first use (G5 below).

## Follow-ups

## Log

Log: 2026-12-03, migration-green-prompt, opus (implemented by lead), first verify PASS WITH FOLLOW-UPS (kinds: a draft's skipped checks read as green; a host behavior the rule assumed it could see; a blocking prompt mid-work), second PASS WITH FOLLOW-UPS (an order that put the prompt before its explanation; an unscoped "every check"; a renumber rule missing the new exception); bosun-verifier on claude-opus-5-5, high then high; G1–G4 verified, G5 human-check; route-or-screen done-conditions: 0 of 0.
