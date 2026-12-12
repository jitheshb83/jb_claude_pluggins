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
  Seats have no shell, so the coordinator saves their inputs first (see
  [Seat input files](#seat-input-files)).
- **Judge:** the subject plus the seat blocks labelled A–D only. On the full
  review council, `code-review` and `security-review` findings come in as
  extra inputs labelled X and Y.
- **Rounds 2–3:** only `sdlc.py council diff <phase>` and the open must-fix
  list, never the whole subject again. At most 3 rounds; a judge `REVISE` at
  round 3 becomes `ESCALATED` and the user decides.
- The judge runs only when some seat says `REVISE` or raises an important
  finding.

## Seat input files

Seats can `Read`, `Grep` and `Glob` but not run commands. For a plan council
they `Read` `plan.md`. For a code council the coordinator saves two files in
the feature's local ledger dir (under `.git`, never committed, overwritten
each round) and names both in every seat brief. Run both in **one** Bash
call, since the `P=$(...)` capture is lost between calls:

```bash
P=$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" council diff review --write) && [ -n "$P" ] && {
  umask 077; rm -f "$(dirname "$P")/review-tests.txt"
  <test command> 2>&1 | tail -n 200 > "$(dirname "$P")/review-tests.txt"
}
```

`council diff review --write` saves `review-input.diff` (`<base>...HEAD` before
a round is recorded, `<recorded head>..HEAD` after) and prints its path. The
test output goes next to it through a shell redirect, because the edit tools
can't write there. A seat that finds a file missing reports that, and doesn't
invent findings. Plan delta rounds pass `council diff plan` inline instead.

## Seat block

Every row cites a `path:line` or a command shown in the brief (such as the
test command) in the ref column. Uncited important rows must be dropped by
the judge.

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

`council record` refuses when:

- an important row or must-fix item is uncited (unless dropped);
- seats are fewer than the track's lenses;
- a required judge is missing;
- the round is above 3;
- the ledger lacks the `sdlc-seat` runs (and the `sdlc-judge` run) since
  plan.md or the code last changed.

It also refuses:

- an unknown `###` heading inside the round;
- a round number used twice;
- a first round other than round 1;
- a round below the recorded one;
- after a recorded `REVISE`, any round but the next;
- after a recorded `APPROVE` or `OVERRIDDEN` at round k, any round but k or
  k+1.

Verdict: the judge's, else `APPROVE`; a judge `REVISE` at round 3 is
`ESCALATED`.

Round numbering:

- A refused round keeps its number: fix it in place, don't append it as the
  next round.
- Re-recording the stored round replaces its verdict, so a judge `REVISE` on
  a re-recorded round 3 escalates.
- After an `APPROVE` at round 3, a later change is reviewed when you re-record round 3
  (replace the `## Round 3` section in place, with fresh seat runs).
  There is no round 4.
- A heading may carry trailing text (`## Round 2 (delta)`).
- `Must-fix: none` on the heading line means none.

Proof:

- It counts only `ok` seat and judge runs whose ledger `phase` is the
  council's phase. Plan seats run in phase `plan`, code seats in phase
  `review`.
- It counts only runs after the later of the subject's last change and the
  last recorded round, so round N's runs never prove round N+1.
- The subject's last change is plan.md's mtime, or the committer date of the
  last commit outside `docs/sdlc/`.
- Touching plan.md, or amending or rebasing code commits, therefore forces a
  new council round even when the content is the same. This is deliberate:
  cheap to check, and never fails open.

Tracks:

- Each verdict records the track it was run on. `approve` refuses a verdict
  from the other track.
- `sdlc.py track` clears the verdicts and renames each `council-<phase>.md`
  to `council-<phase>.<old track>.<n>.md`, with n the first unused number
  from 1. Earlier archives stay in the PR, and the new track's council
  starts at round 1.
- That also restarts an escalated council, which is acceptable: `track full`
  re-opens every approval and `track lite` needs the user's `--note`.
- Seat runs since plan.md's last change can prove the new track's round 1,
  but it still needs the new track's seat count.

## Escalation and override

After `ESCALATED`, the user decides. To accept the current plan.md or code
as it stands, `approve plan|review --note "<their words>"`. If they fixed it
themselves after the escalation, the old verdict no longer matches and
round 4 is above the cap, so record their decision instead:

```bash
python3 scripts/sdlc.py council override <plan|review> --note "<the user's words>"
```

It works only when the stored verdict is `ESCALATED`. It records
`OVERRIDDEN`, bound to the current plan.md sha or code HEAD, with the track,
round and note, plus a history event. `approve` then accepts it like
`APPROVE`, and still needs `--note`.
