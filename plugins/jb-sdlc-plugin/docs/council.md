# Council reference

Part of the [jb-sdlc-plugin README](../README.md).

## Council and judge

Before you see a plan, and before the review gate, a council reviews it.

- Read-only `sdlc-seat` agents (`Read`, `Grep`, `Glob`: no shell) run in
  parallel, one per lens.
- An `sdlc-judge` agent reconciles them when they disagree.
- Lenses, blocks, the round template and the round rules are in [references/council.md](../references/council.md).

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart LR
    C(["plan.md or code ready"]):::actor --> S["seats A-D in parallel"]:::core
    S --> U{"all APPROVE,<br/>nothing important?"}:::gate
    U -- yes --> R["council record"]:::local
    U -- no --> J["judge sees A-D only"]:::core
    J -- APPROVE --> R
    J -- "REVISE, round < 3" --> F["fix, council diff"]:::core
    F --> S
    J -- "REVISE at round 3" --> E["ESCALATED"]:::gate
    R --> H(["you approve"]):::actor
    E --> H
    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    classDef gate fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef local fill:#DCFCE7,stroke:#16A34A,color:#14532D
```

| Option | Lite | Full |
|---|---|---|
| Seats (`sdlc.py route seat` → `lenses`) | 2: correctness, security/privacy | 4: adds tests/QA, simplicity/cost |
| Seat model | sonnet, `medium` | sonnet, `high` |
| Judge model (`route judge`) | sonnet, `high` | opus, `medium` |
| Extra judge inputs | — | `code-review`, `security-review` findings (review only) |

- **Use.** The `sdlc-plan` and `sdlc-review` skills run it. Each round is
  appended to `docs/sdlc/<feature>/council-<plan|review>.md`. Then
  `sdlc.py council record <plan|review>` checks it and stores the verdict in
  `state.json`.
- **What `council record` refuses:**
  - an important finding or must-fix item without a `path:line` or
    `command`, unless the judge dropped it;
  - fewer seats than the track's lenses;
  - no judge when a seat said REVISE or raised an important finding;
  - a round above 3;
  - a ledger without that many `sdlc-seat` runs (plus an `sdlc-judge` run
    when judged) since plan.md or the code last changed. An empty ledger
    means the ledger hooks aren't active.
- **Verdict** is derived, never passed in: the judge's, or APPROVE when no
  judge was needed.
  - `approve plan` needs APPROVE, ESCALATED or OVERRIDDEN, recorded on the
    feature's current track, for the current plan.md sha.
  - `approve review` needs the same for HEAD; commits under `docs/sdlc/`
    keep it valid.
  - `sdlc.py track` clears the verdicts.
  - A new round can't be below the recorded one, and after REVISE it must be
    the next.
  - Features created before 0.5.0 keep their old gates.
- **Delta rounds.** `council diff plan` diffs plan.md against the snapshot
  from the last recorded round (kept in the local ledger dir).
  `council diff review` prints `git diff <recorded head>..HEAD`. Rounds 2
  and 3 brief the seats with only that diff and the open must-fix list.
- **Seat input files.** Seats have no shell, so for a code council the
  coordinator runs `council diff review --write`, which saves the diff as
  `review-input.diff` under the local ledger dir and prints its path, and
  redirects the test output into `review-tests.txt` beside it. Seats `Read`
  both. They live under `.git`, are never committed and are overwritten each
  round. Plan seats `Read` `plan.md`.
- **Citations.** A finding cites `path:line`, a path with a file extension,
  or a command shown in the brief. A bare `and/or` or a directory doesn't
  count. This also applies to `## Evidence` and the `--why` rationale.
- **After APPROVE at round 3.** How a later change is reviewed is in
  [references/council.md](../references/council.md) (round numbering).
- **Escalation.** A judge REVISE at round 3 records `ESCALATED`. You get the
  open must-fix list and decide:
  - accept it as it stands with `approve ... --note "<your words>"`
    (required);
  - or abandon.

  If you fix it yourself, the change invalidates the verdict and round 4 is
  over the cap. So `sdlc.py council override <plan|review> --note "<your
  words>"` records `OVERRIDDEN` for the current plan.md or HEAD; `approve`
  still needs `--note`.
