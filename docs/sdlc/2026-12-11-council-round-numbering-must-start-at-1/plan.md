# Plan: Council round numbering must start at 1

## Goal
`council record` must not accept a first round numbered 2 or 3, which makes ESCALATED, and so `council override`, reachable after one real round (part B follow-up N-1).

## Acceptance criteria
- AC1: Given no stored verdict for the phase, when the council file's latest round is not round 1, then `council record` refuses with "the first round must be round 1" and stores nothing.
- AC2: Given a stored APPROVE or OVERRIDDEN verdict at round k, when the new round is neither k nor k+1, then `council record` refuses, naming the allowed rounds. Re-recording round k still works.
- AC3: Given council files from an earlier round, when `sdlc.py track` switches the track (and so clears the verdicts), then each `council-<phase>.md` is renamed to `council-<phase>.<old track>.<n>.md`, where n is the first unused number from 1, so no earlier archive is overwritten, and the next `council record` accepts a fresh round 1.
- AC4: The existing REVISE (+1), ESCALATED (override) and cap rules are unchanged, and the full suite passes.

## Evidence
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1481-1482`: the only check before any verdict is "below the stored round", which is skipped when nothing is stored.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1483-1487`: the REVISE must-be-+1 check and the ESCALATED pointer to override.
- `plugins/jb-sdlc-plugin/references/council.md:98-100`: documents the round rules (below the recorded round, next after REVISE) and must gain the two new ones.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1331`: `cmd_track` pops `verdicts` but keeps `council-<phase>.md`; with AC1, a file already past round 1 could never be recorded again, because `parse_round` reads the highest round and refuses a repeated one (`:1003-1007`). Council round 1 found this.
- `grep -rn "council-" plugins/jb-sdlc-plugin/scripts plugins/jb-sdlc-plugin/hooks`: only `cmd_council` (`sdlc.py:1446`) reads the council file, so renaming it on a track switch breaks nothing else.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1008-1009`: rounds above 3 are refused. `:1057`: a judge REVISE at round 3 or later becomes ESCALATED.
- `plugins/jb-sdlc-plugin/tests/test_council.py` (`grep -n "n=[2-4]\|Round [2-4]"`): these record a round above 1 with nothing stored and depend on the bug: `:126` (round 1 is refused, then round 2), `:165`, `:178`, `:195`, `:210` (file holds rounds 1 and 2, only 2 is recorded) and the `escalate()` helper at `:364-371`, used by 3 tests (`:359`, `:381`, `:398`).
- `test_council.py:144`, `:158`: expected refusals with nothing stored; they still pass, because the new error is appended next to the asserted one. `:270`, `:323`, `:335`: round 2 follows a stored APPROVE at round 1, which AC2 allows.
- `plugins/jb-sdlc-plugin/tests/test_sdlc.py:54`: the `cli()` council fixture always writes `## Round 1`, so it is unaffected.

## Approach
Add two checks in the `council record` branch of `cmd_council`, next to the existing round checks, both reading `v.get("round", 0)`: no stored verdict requires round 1; a stored APPROVE or OVERRIDDEN at k allows only k or k+1. In `cmd_track`, read the old track first as `s.get("track", "full")` (the default `cmd_council` uses, `sdlc.py:1467`), refuse a value outside `TRACKS` (`sdlc.py:30`), and next to `s.pop("verdicts")` rename each existing `council-<phase>.md` to `council-<phase>.<old track>.<n>.md` with the first unused n, so the new track's council starts at round 1 and the old rounds stay in the PR. A refused round keeps its number and is fixed in place, never appended as the next number; council.md says so. council.md also says that a track switch restarts an escalated council, which is acceptable because `full` re-opens every approval and `lite` needs the user's `--note` (`sdlc.py:1323-1337`), and that seat runs since plan.md's last change can prove the new track's round 1 (`sdlc.py:1101-1105`, unchanged). Update the affected tests and the `escalate()` helper to begin at round 1: record a clean or REVISE round 1 first, or renumber, and add one test per AC.

Rejected: putting the check in `parse_round`, because it has no access to the stored verdict. Rejected for the track switch: deleting the council files, which would lose the round history the PR carries.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart TD
    subgraph SC["scripts"]
        REC["sdlc.py cmd_council record"]:::changed --> PR["parse_round()"]:::external
        TRK["sdlc.py cmd_track"]:::changed -.->|archives council files| REC
    end
    subgraph DOC["references"]
        CM["council.md round rules"]:::changed
    end
    T1["tests/test_council.py RecordTest + Flow"]:::test -.-> REC
    T1 -.-> TRK
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef external fill:#F3F4F6,stroke:#6B7280,color:#111827,stroke-dasharray:4 3
    classDef test fill:#F3E8FF,stroke:#9333EA,color:#581C87
```

## Changes
| File | Change |
|---|---|
| `plugins/jb-sdlc-plugin/scripts/sdlc.py` | Two round checks in `cmd_council` record; archive council files in `cmd_track` |
| `plugins/jb-sdlc-plugin/references/council.md` | Add the two round rules, fix-in-place for a refused round, a re-record replacing the stored verdict (it can escalate at round 3), the numbered archive on `track`, and that a switch restarts an escalated council |
| `plugins/jb-sdlc-plugin/tests/test_council.py` | Fix 5 tests and the `escalate()` helper that start above round 1; add tests for AC1 and AC2 |

## Steps
1. Write `test_first_round_must_be_1` (also asserts no `plan` verdict is stored), `test_after_approve_only_same_or_next_round`, and extend `test_track_change_clears_verdict` (record round 2, `track full`, assert `council-plan.lite.1.md` exists and a fresh round 1 records; switch back and forth again and assert `council-plan.lite.2.md` exists and `.1` is unchanged), and run them to confirm they fail. (verify: `cd plugins/jb-sdlc-plugin/tests && python3 -m unittest test_council -q`)
2. Add the two checks in `cmd_council`. Change the 5 tests to start at round 1; in `test_uncited_important_refused` fix the refused round 1 in place and renumber the must-fix round (`:130`) to the next allowed one. Change `escalate()` to REVISE at 1 → 2, then ESCALATED at 3, with a `seed(seats=2, judges=1)` before each record. Then add the archive in `cmd_track`.
3. Update `references/council.md:98-100` and `:113-114`.
4. Run the full suite. (verify: `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q`)

## Test plan
| AC | Test (file::name) | Kind |
|---|---|---|
| AC1 | `test_council.py::RecordTest::test_first_round_must_be_1` | unit |
| AC2 | `test_council.py::RecordTest::test_after_approve_only_same_or_next_round`, `test_approve_rerecord_of_same_round_allowed` (updated) | unit |
| AC3 | `test_council.py::GateTest::test_track_change_clears_verdict` (extended) | unit |
| AC4 | `test_round_must_follow_stored_round`, `test_round3_revise_escalates`, `test_override_after_escalation_*` (updated), full suite | regression |

## Verification
- `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q`
- `claude plugin validate plugins/jb-sdlc-plugin`

## Risks & rollback
A real flow whose first round was recorded under another number would now be refused. Such features don't exist: council features were introduced in 0.5.0, today. Revert the commit to roll back.

## Decisions
- Scope: should this task also fix N-2 (round 4 after an APPROVE at round 3)? → N-1 only. N-2 stays a follow-up for part C.
- An OVERRIDDEN verdict is treated like APPROVE for the next round number, since both end a council cycle.

- Plan council round-2 nits (archive overwrite, missing or invalid old track, docs on restarting an escalated council)? → "Fold nits in, then approve".

## Open questions
None
