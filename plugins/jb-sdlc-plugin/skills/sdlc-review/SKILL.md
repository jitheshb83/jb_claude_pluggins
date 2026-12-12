---
name: sdlc-review
description: SDLC phase 4. Independent review of the feature branch against its plan and spec by a code council — parallel read-only sdlc-seat agents, one per lens from `sdlc.py route seat`, and an sdlc-judge when they disagree; the full track feeds code-review (and security-review when relevant) findings to the judge. The verdict is recorded with `sdlc.py council record review`, and results go into review.md with a PASS or FAIL verdict. Use when the active SDLC feature is in the review phase, or the user asks to review the feature before shipping.
---

# Phase 4: Review

Reviewers that didn't write the code, in fresh contexts, each through one
lens, and a judge that sees them only as A–D. Formats, lenses and the round
file: `${CLAUDE_PLUGIN_ROOT}/references/council.md`.

## Steps

**Economy mode:** one `correctness` seat, no judge, no `code-review`, and
step 7 is skipped. The seat's verdict is the round's; a REVISE at round 3
escalates as usual. **Auto mode:** after a REVISE, fix and re-review up to 2
rounds without pausing; fixes need no separate approval, but `ESCALATED`
goes to the user.

**One pass per round.** Every seat reports all its findings at once, and
each round is triaged once.

Steps 1–3 are independent, so **run them concurrently**: spawn the seats
first (subagents run in the background), then invoke the review skills while
they work, and collect everything before step 4.

1. **Code council seats, on every track.** `sdlc.py route seat` gives the
   model, effort and `lenses`. Spawn one `sdlc-seat` per lens **in one
   message**, labelled A, B, ..., each briefed with the feature dir, the
   base branch, the two input file paths below and its lens only: no author,
   no other seat. Commit the code first. Seats have no shell, so save their
   inputs before spawning, in **one** Bash call (the `P=$(...)` capture is
   lost between calls):
   ```bash
   P=$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" council diff review --write) && [ -n "$P" ] && {
     umask 077; rm -f "$(dirname "$P")/review-tests.txt"
     <test command> 2>&1 | tail -n 200 > "$(dirname "$P")/review-tests.txt"
   }
   ```
   The first file is `review-input.diff` (`<base>...HEAD` on round 1, the
   change since the recorded head after it) and the second is
   `review-tests.txt`, next to it under the local ledger dir. Name both
   paths in every seat brief; seats `Read` them. The files stay local under
   `.git` and are overwritten each round.
2. **Correctness, full track only.** Invoke the `code-review` skill on the
   branch at level `high` with `--max-findings all`, so every finding comes
   back in one run. Never use `max` or `ultra` unless the user asks.
3. **Security, when the change touches** auth, tokens, MCP tool exposure,
   input-derived file paths, subprocess calls or network: invoke
   `security-review`, on any track.
4. **Judge and record.** If every seat says APPROVE with no important
   finding and steps 2–3 found nothing important, skip the judge. Otherwise
   spawn `sdlc-judge` (`sdlc.py route judge`) with the seat blocks labelled
   A–D, plus the `code-review` and `security-review` findings as X and Y.
   Append the round to `council-review.md` and run:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" council record review
   ```
   It refuses uncited findings, missing seats or judge, and seat runs the
   ledger doesn't show.
5. **Triage the must-fix list once** into one of these:
   - **bug**: fix it;
   - **false positive**: drop it, with one line on why;
   - **out of scope**: deliberate evasion of the guardrails, which the
     threat model in `docs/security.md` says the gates don't defend against. Document it
     under Follow-ups; don't fix it.

   Write `review.md` from the template.
6. **On `REVISE`, fixes are build work, and the fix plan needs approval**
   (auto: within the 2 rounds, none). List the fixes, one line each with its
   must-fix item, and get the user's yes. Then run `sdlc.py reopen build --note "review fixes"`, re-spawn
   `sdlc-builder` with the list (one builder per lane when the fixes fall in
   disjoint files, as in `sdlc-build`) and re-record the build evidence.
   Run a delta round: save the inputs again (step 1) and brief the seats
   with the two paths and the open must-fix list. **At most 3 rounds.** A judge
   `REVISE` at round 3 records `ESCALATED`: give the user the open list;
   they decide. If they accept code changed after the escalation, record it
   with `sdlc.py council override review --note "<user's words>"`.
7. **Conformance, after the council and any fixes are committed.**
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" conformance
   ```
   It writes `conformance.md` (ACs against tests, changed files against the
   plan's Changes table, and the `## Gaps`). Never write the file yourself.
   Fix a gap in the code or the plan (a plan edit is a re-plan the user
   approves) and regenerate. A file the plan never mentioned can be waived
   only with the user's words: `sdlc.py conformance --accept "<user's words>"`;
   an AC with no test can't be waived, and the words go into the committed
   `state.json`, so they hold no private data.
8. When the verdict is `APPROVE` (or `ESCALATED` and the user accepts), set
   `Verdict: PASS` and record it. Committing docs keeps the council verdict and conformance;
   any code change outside `docs/sdlc/` needs a new round and a new `conformance` run.
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" approve review --note "<n> fixed, <m> deferred"
   ```
   `--note` is required when the council escalated. Continue with `sdlc-ship`.

## Template

```markdown
# Review: <title>

Diff: <base>...<branch> @ <short sha> · council: seats A–<D>[, judge][, code-review, security-review] · round <n>: <verdict>

## Acceptance criteria
| AC | Status | Evidence |
|---|---|---|

## Findings
| # | Severity | Where | Finding | Resolution |
|---|---|---|---|---|

## Verdict: FAIL   <!-- change to PASS only when no important finding is open -->
```

`approve review` refuses unless the file has a `Verdict: PASS` line, the
council verdict matches the code at HEAD and `conformance.md` is current with no gaps. The
approval is tied to the file's contents, so editing `review.md` afterwards
re-opens the gate.
