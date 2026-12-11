## Summary
This is part B of AI-DLC: an agent council and a judge now review the plan and the code before your approval. Seats run in parallel with read-only tools, one lens each (correctness and security/privacy on lite; tests/QA and simplicity/cost added on full), and are anonymised as A–D. The judge runs only when a seat says REVISE or raises an important finding. It is Sonnet on lite, and Opus at medium effort on full.

`sdlc.py council record` derives the verdict itself (APPROVE, REVISE, or ESCALATED after round 3). It accepts a round only if:
- every important finding cites a `path:line` or a command;
- the activity ledger shows that the seats, and the judge when needed, really ran after the plan or code last changed.

After an escalation, you can accept the work with `council override --note`.

## Acceptance criteria
- **AC1:** adds the `sdlc-seat` and `sdlc-judge` agents. Their routes carry track lenses, and the Opus rule is unchanged.
- **AC2:** `references/council.md` holds the lenses and the fixed seat, judge and round formats.
- **AC3:** `council record` refuses a round if:
  - an important finding is uncited;
  - there are too few seats;
  - the judge is missing when it was needed;
  - the round number is above 3 or out of sequence.
- **AC4:** the ledger must show `ok` seat and judge runs for that phase, after the last change and after the last verdict.
- **AC5:** `approve plan` and `approve review` need a verdict bound to the plan's sha or to the code head (only code outside `docs/sdlc` counts), and to the feature's track. Features created before this version are unaffected.
- **AC6:** `council diff` gives rounds 2 and 3 a delta-only view; `docs/sdlc` is excluded from the review diff.
- **AC7:** the skills run the council (the code council replaces `sdlc-reviewer`), and the README has a "Council and judge" section.
- **AC8:** `marks.json` gets an `fcntl` lock and pruning to 50; there are no regressions.

## Docs
[spec](spec.md) · [plan](plan.md) · [review](review.md)

## Evidence
- Tests: `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q`: 245 OK (1 skipped).
- `claude plugin validate`: passed.
- Review: 13 findings fixed in one round; the re-review passed. The security review found no high-confidence vulnerabilities.
- Version 0.5.0.
- Still pending: a live council run once 0.5.0 is installed (the ledger hooks supply the proof).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
