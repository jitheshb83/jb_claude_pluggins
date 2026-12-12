# docs(sdlc): user guide README and reference split (0.6.2)

Rewrites the jb-sdlc-plugin README as a short user guide for anyone who finds the repo, and moves the reference material into `plugins/jb-sdlc-plugin/docs/`. No code under `scripts/`, `hooks/` or `githooks/` changes.

- **README as guide:** Quick start, a worked example with invented data, how a task flows, what you decide at each step, what it will never do, a refusals table keyed by message text, a 16-term glossary, and update and uninstall steps (1,667 words).
- **Reference split:** `docs/` holds council, conformance and PR body, cost and models (price table, aliases only), vault and ledger, components, and security. Each old README section has a mapped new home.
- **Accuracy fixes:** the docs now say Claude records the build and review gates and the skills run every command; the hook line goes to Claude; the `gh` refusal has its own row; the worked example is consistent with the track table.
- **Dedupe:** the seat-input recipe is stated once in the review skill, the round-3 rule once in `references/council.md`; agent-facing text stays under the baseline.
- **Manifests:** `plugin.json` and `marketplace.json` descriptions refreshed, plugin 0.6.2; the root README row updated.
- **Tests:** new `tests/test_docs.py` (links, coverage of all 14 subcommands, refusal fragments against the source, glossary, dedupe, prices) and repointed existing docs tests.

## Acceptance criteria
- AC1: README has the nine required sections and stays under 2,200 words; six docs files exist.
- AC2: every link resolves and every subcommand, skill and agent is covered.
- AC3: refusal rows match message fragments in the hooks.
- AC4: glossary covers 16 terms.
- AC5: the worked example uses invented data.
- AC6: manifests refreshed and `claude plugin validate` passes.
- AC7: price table uses aliases only.
- AC8: recipe and round-3 rule are stated once.
- AC9: suite green, no code change, version 0.6.2.

## Links
- Spec: `docs/sdlc/2026-12-12-sdlc-docs-accuracy-user-guide-and-reference-spli/spec.md`
- Plan: `docs/sdlc/2026-12-12-sdlc-docs-accuracy-user-guide-and-reference-spli/plan.md` (plan council: overridden at round 3, user approved)
- Review: `docs/sdlc/2026-12-12-sdlc-docs-accuracy-user-guide-and-reference-spli/review.md` (code council: APPROVE at round 2; four factual errors found in round 1 and fixed)

## Evidence
- `python3 -m pytest -q` in `plugins/jb-sdlc-plugin`: 360 passed, 1 skipped; `claude plugin validate plugins/jb-sdlc-plugin`: passed.

## Notes
- `hooks/gate.py:4` still says "README threat model"; fixing it needs a code change, so it is a follow-up.
- Not verified: `claude plugin eval`. After merge, update the installed plugin (cache is 0.5.0).
- Deferred nits are listed under Follow-ups in `review.md`.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

## Council and cost

- plan council: OVERRIDDEN, round 3, full track, plan sha256 8cc2eb41
- review council: APPROVE, round 2, full track, head e5bd6b9c
- conformance: no gaps at head e5bd6b9c
- accepted by user, not in the plan: README.md

| Phase | Tokens | Cost USD |
|---|---|---|
| spec | null | null |
| plan | 20134251 | null |
| build | 8964834 | null |
| review | 11952322 | null |
| ship | null | null |
| total | 41051407 | null |
