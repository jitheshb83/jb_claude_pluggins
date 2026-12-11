# Spec: AI-DLC part B: council and judge

## Problem
Plans and code each get a single reviewer before the user's approval, and nothing proves that any review actually ran. Part B adds an agent council (independent seats plus a judge) in front of the plan gate and the review gate. `sdlc.py` accepts a verdict only when it cites evidence and the ledger shows the agents really ran.

## User flow
```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart LR
    C(["Coordinator: plan or code ready"]):::actor --> S["Seats review in parallel"]:::new
    S --> U{"All APPROVE, no important?"}:::risk
    U -- yes --> R["council record"]:::new
    U -- no --> J["Judge: anonymised seats"]:::new
    J -- APPROVE --> R
    J -- "REVISE, round < 3" --> F["Fix, then council diff"]:::changed
    F --> S
    J -- "REVISE at round 3" --> E["ESCALATED"]:::risk
    R --> H{"User approves?"}:::actor
    E --> H
    classDef new fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef risk fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
```

## Context
- The `seat`, `judge` and `conformance` routes exist, but they all point at `sdlc-reviewer` as a stand-in.
- `approve plan` checks the content, the diagrams and a `--note`, and binds the approval to plan.md's sha256. `approve review` only looks for a `Verdict: PASS` line.
- The review phase runs one `sdlc-reviewer`, plus `code-review` (high) and `security-review` on the full track.
- The ledger (part A) records the agent type and timestamp of every subagent run in `<git-dir>/sdlc-vault/<feature>/activity.jsonl`.
- Part A left two follow-ups: `marks.json` has no lock, and its keys are never pruned.

## Evidence
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:43-45`: the seat, judge and conformance routes all use `sdlc-reviewer`.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1093-1124`: `cmd_approve` checks content and binds `sha256`, and clears later approvals when the artifact changes.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1104-1105`: the review gate is a regex for `Verdict: PASS`.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:904-914`: `approval_valid` compares the stored sha with the file.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:396`: `EVIDENCE_REF`, reused to require citations on findings.
- `plugins/jb-sdlc-plugin/agents/sdlc-reviewer.md:52-69`: the existing findings-table and verdict-line output format.
- `plugins/jb-sdlc-plugin/tests/test_sdlc.py:2067-2068`: `gate.py` must stay under 260 lines (currently 259).
- `docs/sdlc/2026-12-11-ai-dlc-council-coordinator-and-context-vault/review.md` (Follow-ups): the missing `marks.json` lock and pruning.

## Acceptance criteria
- AC1 **Agents and routes:** `agents/sdlc-seat.md` (read-only: Read, Grep, Glob, Bash) and `agents/sdlc-judge.md` (Read, Grep, Glob) exist. `ROUTES` seat and judge point at them. `route seat` also returns the track's lenses: correctness and security/privacy on lite, plus tests/QA and simplicity/cost on full. Frontmatter equals the lite route, and the Opus rule still holds (only the full judge, at medium).
- AC2 **Formats:** `references/council.md` defines each lens, the seat output (a findings table where every row cites `path:line` or a `command`, then `Seat verdict: APPROVE|REVISE`) and the judge output (`Judge verdict: APPROVE|REVISE`, a cited must-fix list, a `Dropped (uncited)` list). Seats are labelled A, B, C, D. Seat and judge get no author names and no other seat's identity.
- AC3 **Round validation:** `sdlc.py council record <plan|review>` reads the latest round in `council-<phase>.md` and refuses when:
  - an important finding or must-fix item lacks a citation (outside `Dropped (uncited)`);
  - there are fewer seats than the track requires;
  - the judge section is missing although some seat said REVISE or raised an important finding;
  - the round number is above 3.

  On success it stores `{round, verdict, sha256 (plan) or head (review)}` in `state.json`.
- AC4 **Ledger proof:** `council record` also refuses unless the ledger shows at least the track's seat count of `sdlc-seat` runs, plus one `sdlc-judge` run when a judge is required, all after the subject last changed (plan.md's mtime, or the HEAD commit time for review). If the feature's ledger is empty, it refuses and says the ledger hooks aren't active.
- AC5 **Gates:** for features created with this version, `approve plan` requires a recorded verdict bound to plan.md's current sha, and `approve review` requires one bound to the current HEAD. The verdict must be `APPROVE`, or `ESCALATED` (allowed only after a round-3 `REVISE`). The user's `--note` is still required. The spec gate, the quick track and features created earlier are unchanged.
- AC6 **Delta re-review:**
  - `council diff plan` prints a unified diff of plan.md against the snapshot taken at the last recorded round, kept in the local ledger directory.
  - `council diff review` prints `git diff <last round head>..HEAD`.
  - Rounds 2 and 3 brief seats with only this diff and the open must-fix list.
- AC7 **Skills and docs:**
  - `sdlc-plan` runs the plan council before asking for the user's approval.
  - `sdlc-review` runs the code council in place of `sdlc-reviewer`. On full, the `code-review` and `security-review` findings go to the judge as extra anonymised inputs.
  - The README gains a "Council and judge" section: how to use it, the options, the diagram, and what an escalation looks like.
- AC8 **Hardening and regressions:** `marks.json` updates hold an exclusive `fcntl` lock, and `agent:` keys are pruned to the most recent 50. The existing suite passes, with review-gate tests updated only where the council requirement applies.

## Non-goals
- A council on spec.md (the user chose plan and code only).
- Part C: `conformance.md`, the coordinator running push and PR itself, verdicts and cost in the PR body, `done` after merge.
- Seats running on other providers, and hard-killing an agent mid-run.

## Constraints
- Standard library only. Model ids are aliases. Opus is only the full judge, at medium effort.
- New council logic lives in `sdlc.py`, because `gate.py` is at 259 of its 260-line limit.
- Council files and notes hold findings about code, never balances, transactions, or loan or employer figures.
- Seats are read-only and never edit the files they review. Only the coordinator, through `sdlc.py`, writes `state.json`.

## Decisions
- How strictly to check that the council ran? → Round file plus ledger proof that the seat and judge agents ran after the last change.
- Where does the council run? → Plan and code. The spec keeps the user's approval only.
- How does the council relate to today's reviewers? → It replaces `sdlc-reviewer`. On full, `code-review` and `security-review` findings feed the judge.
- How are seat agents organised? → One `sdlc-seat` agent with a lens in each brief, plus `sdlc-judge`. The lenses live in `references/council.md`.
- Carried from part A: 2 seats on lite and 4 on full; the judge is skipped when every seat approves with no important finding; at most 3 rounds, then escalate to the user; Opus only for the full judge, at medium effort; delta-only re-review.

## Open questions
None
