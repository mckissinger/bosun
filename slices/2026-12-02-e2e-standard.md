# E2E standard (2026-12-02)

Status: verified 2026-12-02 (PASS WITH FOLLOW-UPS, FAIL, then PASS)
Mode: opus (Opus 5.5 leads and implements).

## Decisions

The spec's decision "Thin end-to-end suites" (2026-12-02).

## Brief

Outcome: every Bosun project keeps end-to-end Playwright specs to the critical journeys its spec lists, puts every other check in the cheapest layer that can see it, and has a recipe and an audit to thin a suite that has outgrown that.

Done-conditions:
E1. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high then medium deltas), runs PASS WITH FOLLOW-UPS, FAIL, PASS; HEAD 3f072c2` `rules/core.md`: a "Test layers" paragraph (unit/integration/DB for logic, data and permissions; browser component tests, Vitest Browser Mode or equivalent, for components; Playwright only for journeys on the spec's `E2E journeys:` line; a slice adds or changes an end-to-end spec only for a listed journey or when the user asks; route-or-screen checks and design screenshots taken with the browser tool and kept as evidence, never committed specs; a project with UI and no line gets one proposed for the user to approve, with no new end-to-end spec until then; thinning only through `bosun-ci`'s recipe, which records where each removed check lives). "While working" says its "already keeps tests for this kind of change" reason never applies to end-to-end tests. "Design" says screenshots come from the browser tool or a scratch script, not committed specs.
E2. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high then medium deltas), runs PASS WITH FOLLOW-UPS, FAIL, PASS; HEAD 3f072c2` `skills/bosun-brief/SKILL.md` "No spec yet": a project with UI gets an `E2E journeys:` line proposed for approval.
E3. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high then medium deltas), runs PASS WITH FOLLOW-UPS, FAIL, PASS; HEAD 3f072c2` `skills/bosun-ci/SKILL.md`: a "Thin the end-to-end suite" outcome; an "End-to-end weight" baseline measure (specs, lines, runner-minute share, specs outside the journeys, how often PR selection ran full/subset/none; findings for each); an "End-to-end shape" change (journeys plus affected specs on PRs, full suite in the queue, nightly full on deferred runners such as Blacksmith flex, never a required check; selection maps from recorded dependencies preferred, widened on the unknown; database suites keep import-graph selection); a "Thinning an end-to-end suite" section (journeys approved first; a ledger per spec with keep/fold/move/delete and where each assertion goes; screenshot-only specs deleted; component layer set up first; slices of about twenty specs, replacements before removal, sampled failing proof, auth/permissions/money/private-data checks never leave without a replacement in the same slice, the queue running the remaining suite; ends with the journey line, ledger and CI shape in place); the WARN list names the new check.
E4. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high then medium deltas), runs PASS WITH FOLLOW-UPS, FAIL, PASS; HEAD 3f072c2` `scripts/ci-conformance.py` WARNs `e2e-journeys` when the repository tracks end-to-end spec files (`.spec`, `.test` or `.cy` scripts and Python `test_*.py` under `e2e/`, `playwright/`, `cypress/` or a Playwright config's `testDir`; or any `*.e2e.*` script that is not a config file) and the spec has no approved `E2E journeys:` line (a `(proposed)` or empty line does not count), and reports INFO with the count and the journeys when it has one.
E5. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high then medium deltas), runs PASS WITH FOLLOW-UPS, FAIL, PASS; HEAD 3f072c2` README carries the layering, the thinning recipe and the CI shape; the spec decision entry; version 0.41.0 in both manifests and the README.
E6. `verified 2026-12-02 bosun-verifier (claude-opus-5-5, high then medium deltas), runs PASS WITH FOLLOW-UPS, FAIL, PASS; HEAD 3f072c2` Checks: `bash -n scripts/*.sh`; JSON parse; `python3 -m py_compile scripts/*.py`; `git diff --check`; `claude plugin validate .`; conformance dry runs: rv-rez's checkout and crelaunch's give the WARN, a temp repo with one `e2e/*.spec.ts` and an `E2E journeys:` line gives the INFO.

Size: about 60 lines of rule and skill text, 15 of script.
Out of scope: thinning any project's suite (each project's own slices, after Michael approves its journeys); setting up component tests in a project; moving nightly runs to flex in a project.
Assumptions: Vitest's docs recommend Browser Mode for component testing; Blacksmith flex scheduling starts within 24 hours at 60% of the price and is unsuited to required checks; Blacksmith's selective execution covers Vitest, Jest and Mocha and does not track network calls (docs read 2026-12-02).
Decisions: ask (no line). Effort assumed: high. Verifier effort: high.
Checks: as E6. Branch: e2e-standard

## Evidence

Conformance dry runs: `/Users/michaelkissinger/rv-rez` (local checkout, behind origin/main) `WARN e2e-journeys 140 end-to-end spec file(s) and no E2E journeys: line`; `cre-list` `WARN e2e-journeys 199 ...`; temp repo `INFO e2e-journeys 1 end-to-end spec file(s); journeys: sign in, book a site`.

## Verify

- Run 1 (high, 84c914d): PASS WITH FOLLOW-UPS. E1–E6 met. Findings: 1 the rule froze changes to existing e2e specs a behavior change needs; 2 journey approval missing from the never-decide list, no proposed-line state, the check counting an empty or proposed line; 3 verifiers would flag every thinning removal, and "Corrections become checks" could need an unlisted e2e spec; 4 the end-to-end shape bullet disagreed with the selection, path-gate and flake-hunt bullets; 5 detection missed `tests/`, `.test.`, Python and Cypress layouts and counted a jest config; 6 Playwright- and web-only wording; 7 README copy missing clauses. All fixed in c35ae66.
- Run 2 (medium delta, c35ae66): FAIL. 1–7 resolved, but narrowing detection dropped `*.e2e.*` scripts (E4 as written; finding 8), and a tracked but missing Playwright config crashed the check (9). Fixed in 3f072c2.
- Run 3 (medium delta, 3f072c2): PASS. E4 met; 8 and 9 resolved. Noted: a config named outside the exclusion list (`vite.e2e.ts`) still counts as a spec, a minor over-count.

## Follow-ups

- e2e-standard, 2026-12-02, drift: `ci-conformance.py` counts a config file with an unlisted name (`vite.e2e.ts`) as an end-to-end spec; widen the config exclusion if a project hits it.

## Log

Log: 2026-12-02, e2e-standard, opus (implemented by lead), first verify PASS WITH FOLLOW-UPS (kinds: a new rule contradicting an existing one; an agent instruction leaving cases open; a check message and detection narrower than the rule; a README copy missing clauses), second FAIL (a fix narrowing a check below its done-condition), third PASS; bosun-verifier on claude-opus-5-5, high then medium; E1–E6 verified; route-or-screen done-conditions: 0 of 0.
