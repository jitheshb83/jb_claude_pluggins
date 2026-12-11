# fix(sdlc): council round numbering must start at 1 (0.5.1)

`council record` now refuses a first round that isn't round 1, and after an APPROVE or OVERRIDDEN at round k it accepts only round k or k+1. Without this, ESCALATED and `council override` could be reached after one real round (part B follow-up N-1). `sdlc.py track` now archives each council file as `council-<phase>.<old track>.<n>.md`, so the new track's council starts again at round 1 and no earlier archive is overwritten.

## Acceptance criteria
- AC1: with no stored verdict, a round other than 1 is refused and nothing is stored.
- AC2: after APPROVE or OVERRIDDEN at round k, only round k or k+1 is accepted.
- AC3: `track` archives the council files with a number and refuses an unknown stored track before changing anything.
- AC4: the REVISE (+1), ESCALATED and cap rules are unchanged, and the suite passes.

## Links
- Plan: `docs/sdlc/2026-12-11-council-round-numbering-must-start-at-1/plan.md` (plan council: APPROVE at round 3)
- Review: `docs/sdlc/2026-12-11-council-round-numbering-must-start-at-1/review.md` (code council: APPROVE at round 1; 5 nits deferred to part C)

## Evidence
`python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q`: 248 passed, 1 skipped; `claude plugin validate plugins/jb-sdlc-plugin`: passed.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
