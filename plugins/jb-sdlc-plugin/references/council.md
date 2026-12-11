# Council and judge

Read-only seats review one subject (plan.md, or the code diff) in parallel,
each through one lens. A judge reconciles them when they disagree.
`sdlc.py council record <plan|review>` validates the round and derives the
verdict; `approve plan|review` refuses without it.

## Lenses

`sdlc.py route seat` returns the track's lenses, one seat per lens.

| Seat | Lens | Track | Looks for |
|---|---|---|---|
| A | correctness | lite, full | Wrong behaviour, edge cases (None, empty, time zones, Decimal money), plan steps that can't work, ACs without proof. |
| B | security/privacy | lite, full | Secrets, private finance data in fixtures/docs/logs, unsafe subprocess or paths, gate bypasses. |
| C | tests/QA | full | Missing or vacuous asserts, flaky timing, network in unit tests, AC-to-test gaps. |
| D | simplicity/cost | full | Speculative abstraction, dead code, scope creep, token waste, wrong model routing. |

## Briefs

- **Seat:** the subject, the feature dir, one lens and its label. Never the
  author's name, the session model, or any other seat's label, lens or output.
- **Judge:** the subject plus the seat blocks labelled A–D only. On the full
  review council, `code-review` and `security-review` findings come in as
  extra inputs labelled X and Y.
- **Rounds 2–3:** only `sdlc.py council diff <phase>` and the open must-fix
  list, never the whole subject again. At most 3 rounds; a judge `REVISE` at
  round 3 becomes `ESCALATED` and the user decides.
- The judge runs only when some seat says `REVISE` or raises an important
  finding.

## Seat block

Every row cites a `path:line` or a `command` in the ref column. Uncited
important rows must be dropped by the judge.

```markdown
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | scripts/app.py:12 | Total sums float amounts; use Decimal. |
| 2 | nit | `python3 -m unittest -q` | One test prints to stdout. |
Seat verdict: REVISE
```

`Seat verdict: APPROVE` when nothing important is open. No findings: an empty
table and `Seat verdict: APPROVE`.

## Judge block

```markdown
Judge verdict: REVISE
Must-fix:
- A1 scripts/app.py:12 float money in total; use Decimal.
Dropped (uncited):
- B2: no file or command cited.
```

`Judge verdict: APPROVE` when no must-fix item remains. Each must-fix item cites a
`path:line` or a `command`; `- none` when empty.
Drop uncited findings by seat label and row (`B2`) under `Dropped (uncited)`.

## Round file

The coordinator appends each round to `docs/sdlc/<feature>/council-<plan|review>.md`
and then runs `council record`. Only the highest `## Round N` is read.

```markdown
# Council: plan

## Round 1

### Seat A
Lens: correctness
<seat block>

### Seat B
Lens: security/privacy
<seat block>

### Seat C
Lens: tests/QA
<seat block, full track>

### Seat D
Lens: simplicity/cost
<seat block, full track>

### Judge
<judge block, when required>
```

`council record` refuses when an important row or must-fix item is uncited
(unless dropped), seats are fewer than the track's lenses, a required judge
is missing, the round is above 3, or the ledger lacks the `sdlc-seat` runs
(and the `sdlc-judge` run) since plan.md or the code last changed. Verdict:
the judge's, else `APPROVE`; a judge `REVISE` at round 3 is `ESCALATED`.
