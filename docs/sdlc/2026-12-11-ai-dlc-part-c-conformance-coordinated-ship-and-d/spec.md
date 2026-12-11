# Spec: AI-DLC part C1: conformance, generated PR body, merged marker

## Problem
Review approves code without proving it matches the plan: nothing maps each acceptance criterion to a test or flags files the plan never mentioned, so scope creep and unproven ACs slip through. The PR body is written by hand and omits the council verdicts and cost, and `status` reports `done` right after ship approval, before anything is merged. Part A and B left these three gaps (`README.md` Roadmap, part C).

## User flow
```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart LR
    CR["code council: APPROVE"]:::core --> CF["sdlc.py conformance<br/>writes conformance.md"]:::new
    CF --> G{"Gaps: none?"}:::risk
    G -- no --> FX["fix code or re-plan,<br/>then regenerate"]:::core
    FX --> CF
    G -- yes --> AR["approve review"]:::changed
    AR --> PB["sdlc.py pr-body<br/>verdicts + cost"]:::new
    PB --> PR["pr.md, approve ship,<br/>you confirm push + PR"]:::changed
    PR --> M(["PR merged"]):::actor
    M --> ST["status: done, merged #N"]:::new
    classDef new fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef core fill:#F3F4F6,stroke:#6B7280,color:#111827
    classDef risk fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
```

## Context
- `PHASES` ends at `ship`, and `phase()` returns `done` as soon as every gate is approved, so `done` precedes any merge. `approve review` checks only the council verdict and `review.md`.
- `ROUTES` has `reviewer` and `conformance` roles, both pointing at the `sdlc-reviewer` agent, which no skill uses. No conformance step or file exists, though the README Roadmap promises one.
- `approve ship` needs a non-empty `pr.md`, and nothing generates its content. `status` with no active feature already lists the last five features, finished ones included.
- Merge detection exists for the branch gate: `_merged_pr` uses `gh pr list`, and `check_branch` also reads a `[gone]` upstream and base containment.

## Evidence
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:28`: `PHASES` ends at `ship`; `:924-932`: `phase()` returns `done` when all are approved.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1284-1303`: `approve ship` only needs a non-empty `pr.md`; `:1296-1300`: `approve review` checks the council gate.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:45-53`: `reviewer` and `conformance` routes use `sdlc-reviewer`; no skill spawns the agent (`grep -rn sdlc-reviewer plugins/jb-sdlc-plugin/skills` finds nothing; `skills/sdlc/SKILL.md:48` only lists the role names). The agent is named in `README.md`, `agents/sdlc-reviewer.md`, `scripts/sdlc.py`, `tests/test_vault.py` and `tests/test_council.py`.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:189-206`: `_merged_pr`; `:239-272`: `check_branch`. Used only by the branch gate.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1218-1245`: `_status` and `cmd_status` list recent features including `done` ones.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1518`: verdicts stored per phase; `:612-691`: ledger totals and `spend`; no code formats text for a PR.
- `plugins/jb-sdlc-plugin/README.md:449-456`: the Roadmap promises `conformance.md` before the review gate.
- `plugins/jb-sdlc-plugin/githooks/githook.py:92`: hooks treat `phase == done` as inactive, so `phase()` must not change.
- `plugins/jb-sdlc-plugin/tests/test_vault.py:106,113`: tests pin the `reviewer` and `conformance` routes and agent-frontmatter parity.
- Features created before 0.5.0 keep their old gates (`README.md:188`), switched by a flag set at creation (`scripts/sdlc.py:1208` sets `"council": True`; `:1267`, `:1274` read it); the same mechanism applies here.

## Acceptance criteria
- AC1: Given a feature in review, when `sdlc.py conformance` runs, then it writes `conformance.md` in the feature dir, with one row per acceptance criterion (from `spec.md`, or `plan.md` on lite) naming its test from the plan's Test plan table, and one row per changed file outside `docs/sdlc/` (`git diff <base>...HEAD`) naming its plan Changes row. It lists every unmapped AC and every unplanned file under `## Gaps`, and records the HEAD sha it was generated at.
- AC2: Given a feature created from this version, when `sdlc.py approve review` runs, then it refuses if `conformance.md` is missing, was generated at another HEAD, or has Gaps other than `None`, and names the fix (regenerate, change the code, re-plan, or for unplanned files `sdlc.py conformance --accept "<user's words>"`). Accepting needs non-empty words, covers only the files unplanned at that moment, never an unmapped AC, and stores the words in `state.json` only: `conformance.md` and the PR body show the file names and "accepted by user". Features created earlier are unaffected.
- AC3: Given recorded verdicts and a ledger, when `sdlc.py pr-body` runs, then it prints a `## Council and cost` section: per phase the verdict, round, track and short head, then tokens and cost per phase from the ledger, with `null` where the ledger has no figure. It holds metadata only: no prompts, outputs, or finance data.
- AC4: Given a feature created from this version, when `sdlc.py approve ship` runs, then it refuses unless `pr.md` contains the `## Council and cost` section with the current council, conformance and accepted-deviation lines that `pr-body` prints. The token and cost lines are not compared, because they change with every agent turn. `sdlc-ship` step 4 tells the coordinator to append it and then run push and `gh pr create` as plain commands behind the permission prompt.
- AC5: Given a shipped feature, when `sdlc.py status` shows it, then it has a `merge` field: `awaiting` before a merge, `merged #<n>` once its PR is merged (or its branch is contained in the base), and `unknown` when `gh` is unavailable or `SDLC_NO_GH` is set. `phase`, the gates, and `active_feature` behave exactly as before.
- AC6: Given the repo, when the `reviewer` and `conformance` routes and the `sdlc-reviewer` agent are removed, then `sdlc.py route reviewer` and `route conformance` fail with the unknown-role error, no file under `plugins/jb-sdlc-plugin` other than historical `docs/sdlc` folders names `sdlc-reviewer`, and the README, `skills/sdlc/SKILL.md` and the tests describe the new commands.
- AC7: Given the change, when the full test suite runs, then it passes, the code uses only the standard library, and the commands are documented in the README.

## Non-goals
- C2, a separate spec: N-2 (round 4 after APPROVE at round 3), tightening `EVIDENCE_REF`, dropping Bash from `sdlc-seat`, and the deferred review nits.
- Changing `phase()` or what `done` means to hooks; automating the push and PR sequence; any new publish-path or gate rule for `git push` and `gh pr create`.
- Comparing conformance against code semantics: it maps names, not behaviour.
- OpenTelemetry export, a dashboard, other model providers, auto-merge.

## Constraints
- Standard library only; model names stay aliases.
- Privacy: `conformance.md` and the PR body hold file names, AC ids, verdicts and token and cost metadata only, never finance data, prompts or outputs.
- `conformance.md` is generated by the script, never written by an agent, and `gate.py` refuses direct edits to it like `state.json`.
- No new network call beyond the existing `gh pr list` lookup, with the existing 4-second cap.
- Existing gates, githooks, the publish prompt and the never-merge rule stay as they are.

## Decisions
- How is conformance.md produced and what does the gate check? → Script generates it (`sdlc.py conformance`, from the plan's tables and the git diff); the review gate refuses Gaps. The `reviewer` and `conformance` routes and `sdlc-reviewer` are removed.
- What does "done after merge" mean? → A `merge` marker in `status`, with `phase` unchanged.
- How far does the coordinator go on push and PR? → A generated PR body (`sdlc.py pr-body`); the ship skill still runs the plain push and `gh pr create` behind the permission prompt, with no gate or hook changes.
- One spec or two? → Split: this is C1; the hardening items are C2.
- N-2, N10 and seat-Bash defaults? → Deferred to C2 (document N-2, `path:line`, a file-extension path or a backticked command for N10, the coordinator supplies diff and test output).

- What if a changed file isn't in the plan? → "Refuse, plus accept with your words", as amended into AC2 (2026-12-11).
- Spec change after plan council round 1 (AC2 `--accept` clause, AC4 compares council, conformance and deviation lines but not cost lines)? → "Approve both changes (Recommended)".

## Open questions
None
