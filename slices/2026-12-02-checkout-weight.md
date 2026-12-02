# Checkout weight (2026-12-02)

Status: verified 2026-12-02 (PASS WITH FOLLOW-UPS)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

Under the spec's decision "CI cost: draft PRs" (2026-12-01): Michael asked for CI to be optimized hard overnight, without losing protection.

## Brief

Outcome: `bosun-ci` audits measure how much of the checkout is a folder no job reads, and offer a recipe to leave it out, from rv-rez's CI.11.

Why: in rv-rez, `design/review` was 1,306 MB of a 1,393 MB tree; each e2e shard spent about 47 s on checkout. With CI.11 (amdg-org/rv-rez#1863) the build and 9 shards checked out in 4–6 s on run 46835406598 against 24–37 s for the jobs left unchanged, and every shard passed. ruthie's `design/review` is 778 MB of 981 MB; crelaunch's design and spec images about 300 MB of 399 MB.

Done-conditions:
W1. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high); HEAD eb4d495` `skills/bosun-ci/SKILL.md` "Establish the baseline" has a "Checkout weight" measure (tree size by folder, checkout step time per job; an unread large folder is a finding).
W2. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high); HEAD eb4d495` "Choose a change" has a "Heavy folders out of checkouts" item: `filter: blob:none` with a non-cone sparse checkout, shown first that no job it applies to reads the folder, full checkouts kept for jobs that diff file contents or run `git show` (lazy blob fetches need credentials), tests writing into the folder create it, judged on a real run's step times.
W3. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high); HEAD eb4d495` Version 0.40.0 in both manifests and the README; checks: `bash -n scripts/*.sh`, JSON parse, `python3 -m py_compile scripts/*.py`, `git diff --check`, `claude plugin validate .`.

Size: about 10 lines.
Out of scope: a conformance-script check (the tree size needs the checkout, and which jobs read a folder needs judgment); applying it to ruthie or crelaunch (their own slices).
Decisions: ask (no line). Effort assumed: high. Verifier effort: high.
Checks: as W3. Branch: checkout-weight

## Verify

- Run 1 (high, eb4d495): PASS WITH FOLLOW-UPS. W1–W3 met; checkout v4's source confirms `filter`, non-cone `!` patterns and cone-mode off combine. Finding 1: the recipe did not say to record the exclusion, so a later glob over the folder stays green; a clause now points to "Implement through Bosun". Nits fixed: `filter: blob:none` named as implied, patterns written as lines. Lead fixes, no further run.

## Follow-ups

- checkout-weight, 2026-12-02, drift: rv-rez's CI.11 excludes `design/review` from the build and shards but no CLAUDE.md or lesson records it yet; add it in rv-rez's next CI slice.

- checkout-weight, 2026-12-02, deferral: ruthie's `design/review` (778 MB of 981 MB) and crelaunch's design and spec images (about 300 MB of 399 MB) are candidates for this recipe; ruthie's checkouts measured about 20 s per job, so run it there when its next CI slice is briefed.
- checkout-weight, 2026-12-02, deferral (needs Michael): rv-rez runs the full e2e suite (9 shards, about 7.7 min each on 4 vCPU) on both the PR's ready run and the merge queue run; crelaunch runs its production walk (4 shards, about 10 min of tests each) on both too. Dropping e2e from the PR run would roughly halve what is left, at the cost of e2e failures surfacing in the queue (ejections, rebuilt groups) instead of on the PR. A product decision, not taken overnight.

## Log

Log: 2026-12-02, checkout-weight, opus (implemented by lead), first verify PASS WITH FOLLOW-UPS (kind: a recipe that leaves a later silent pass open); bosun-verifier on claude-opus-5-5 / high; W1–W3 verified; route-or-screen done-conditions: 0 of 0.
