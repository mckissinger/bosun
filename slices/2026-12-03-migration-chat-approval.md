# Migration chat approval (2026-12-03)

Status: verified 2026-12-03 (PASS WITH FOLLOW-UPS)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Migration approval from chat" (2026-12-03).

## Brief

Outcome: a production migrations run waiting on the user's approval can be approved or rejected from a question card in the session in front of them (Remote Control included), approving only that run, as well as from GitHub.

Done-conditions:
A1. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS; HEAD 9643917 plus drift fixes` `skills/bosun-ci/SKILL.md` has "Approving from chat":
- the lead (the hub while lanes run) asks with a question card showing the run, each pending migration's class and reason, and Approve/Reject;
- only the user's own answer to that card, for that run, counts, never a peer, routine, comment, earlier or general answer, and one answer covers one run;
- before acting it checks the run's pending deployments and that this is the run the card named;
- it approves or rejects that environment only, through the pending-deployments API, with a comment quoting the user;
- a run that no longer waits gets nothing;
- the push job's dry-run match still applies;
- each approval or rejection is recorded as a riding record;
- GitHub's notification covers the case where no session is awake.
A2. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS; HEAD 9643917 plus drift fixes` The Approval mode's "never approves" sentence names this as the one exception, and nothing else in rules, skills, templates or README still says a session never approves without it.
A3. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS; HEAD 9643917 plus drift fixes` `rules/core.md` "Watching open PRs" brings a waiting migrations run to the user this way.
A4. `verified 2026-12-03 bosun-verifier (claude-opus-5-5, high), PASS WITH FOLLOW-UPS; HEAD 9643917 plus drift fixes` README describes it; version 0.44.0 in both manifests and README; the spec decision quotes Michael.
A5. `human-check` Over Remote Control on a phone, a question card from a session shows and its answer reaches the session.

Size: about 10 lines of rule text; no code.
Out of scope: rolling it out in projects (with the Tiered rollout, by each hub); a watcher that wakes an idle hub on a waiting run (GitHub's notification covers that).
Assumptions: the user's `gh` login is the environment's required reviewer, so the API call counts as theirs; "prevent self-review" stays off on these environments, since the runs are triggered by their own merges.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: migration-chat-approval

## Verify

- Run 1 (high, 9643917): PASS WITH FOLLOW-UPS. A1–A4 met; A5 human-check. Findings, all drift or low and fixed by the lead with no further run: 1 the card's contents and stale-state guard were Tiered-only (now: the run's own summary, the Approval mode's dry-run list, and the run's commit bounding the push); 2 a card could stall an unattended run (now a user-only item asked at the next report, once per attempt); 3 a re-run keeps the run id (now `run_attempt` on the card and compared); 4 `environment_ids[]` as a string (now the exact `-F` command); 5 a free-text answer (now: anything but Approve is not an approval).

## Follow-ups

## Log

Log: 2026-12-03, migration-chat-approval, opus (implemented by lead), first verify PASS WITH FOLLOW-UPS (kinds: an instruction written for one mode applied to two; a blocking ask in an unattended run; an identity check on an id that re-runs keep); bosun-verifier on claude-opus-5-5, high; A1–A4 verified, A5 human-check; route-or-screen done-conditions: 0 of 0.
