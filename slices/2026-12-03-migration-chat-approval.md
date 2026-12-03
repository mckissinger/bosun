# Migration chat approval (2026-12-03)

Status: in progress
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Migration approval from chat" (2026-12-03).

## Brief

Outcome: a production migrations run waiting on the user's approval can be approved or rejected from a question card in the session in front of them (Remote Control included), approving only that run, as well as from GitHub.

Done-conditions:
A1. `skills/bosun-ci/SKILL.md` has "Approving from chat":
- the lead (the hub while lanes run) asks with a question card showing the run, each pending migration's class and reason, and Approve/Reject;
- only the user's own answer to that card, for that run, counts, never a peer, routine, comment, earlier or general answer, and one answer covers one run;
- before acting it checks the run's pending deployments and that this is the run the card named;
- it approves or rejects that environment only, through the pending-deployments API, with a comment quoting the user;
- a run that no longer waits gets nothing;
- the push job's dry-run match still applies;
- each approval or rejection is recorded as a riding record;
- GitHub's notification covers the case where no session is awake.
A2. The Approval mode's "never approves" sentence names this as the one exception, and nothing else in rules, skills, templates or README still says a session never approves without it.
A3. `rules/core.md` "Watching open PRs" brings a waiting migrations run to the user this way.
A4. README describes it; version 0.44.0 in both manifests and README; the spec decision quotes Michael.
A5. `human-check` Over Remote Control on a phone, a question card from a session shows and its answer reaches the session.

Size: about 10 lines of rule text; no code.
Out of scope: rolling it out in projects (with the Tiered rollout, by each hub); a watcher that wakes an idle hub on a waiting run (GitHub's notification covers that).
Assumptions: the user's `gh` login is the environment's required reviewer, so the API call counts as theirs; "prevent self-review" stays off on these environments, since the runs are triggered by their own merges.
Decisions: ask (no line). Effort assumed: high. Verifier effort: high (project default).
Checks: `bash -n scripts/*.sh`, JSON parse of both manifests, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.
Branch: migration-chat-approval

## Verify

## Follow-ups

## Log
