# SDLC cost modes: economy and auto (jb-sdlc-plugin 0.7.0)

Each feature now picks a mode when it starts. `economy` is the cheap, fast path: no plan council, one correctness seat and no judge at review, no conformance gate, Sonnet at low effort. `auto` keeps the full councils and chains build, review, up to 2 fix rounds and ship-prep without pausing. The mode is stored in `state.json`, shown in `status` and the router line, and survives `/clear`.

- Economy on the full track, or on risky work (money, auth, migration), needs the user's recorded ack; auto to economy is refused once the plan is approved; council verdicts are bound to their mode.
- Decision to review: in `auto`, review fix rounds run without a separate fix-list approval. Plan approval and push/PR confirmation stay in both modes.
- Token trimming: `skills/sdlc/SKILL.md` 12.6 KB to 9.5 KB, with parallelism moved to `references/parallel.md`. Real spend was not measured.

## Acceptance criteria
AC1 mode required, stored, announced. AC2 economy gates. AC3 auto unchanged. AC4 ack rules and amount filter. AC5 mode switching. AC6/6b routes and ship check. AC7-AC9 skills, size limit, docs and version. All met, see [review.md](review.md).

Plan: [plan.md](plan.md). Review: [review.md](review.md).
Evidence: `python3 -m pytest plugins/jb-sdlc-plugin/tests -q`: 375 passed, 1 skipped.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

## Council and cost

- mode: auto
- plan council: APPROVE, round 2, lite track, plan sha256 0eace301
- review council: APPROVE, round 2, lite track, head 574d604f
- conformance: no gaps at head 574d604f
- accepted by user, not in the plan: plugins/jb-sdlc-plugin/tests/test_conformance.py, plugins/jb-sdlc-plugin/tests/test_docs.py, plugins/jb-sdlc-plugin/tests/test_vault.py

| Phase | Tokens | Cost USD |
|---|---|---|
| spec | null | null |
| plan | 1923464 | null |
| build | 4166744 | null |
| review | 4064676 | null |
| ship | null | null |
| total | 10154884 | null |
