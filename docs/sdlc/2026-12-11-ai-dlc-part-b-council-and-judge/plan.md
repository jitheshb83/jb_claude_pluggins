# Plan: AI-DLC part B: council and judge

## Evidence
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:33-34`: `_r()` builds route entries; it gains optional `lenses`.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:43-45`: the seat and judge routes still point at `sdlc-reviewer`.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1093-1124`: `cmd_approve` is where the plan and review council checks go; `:1104-1105` is the review regex.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:904-914`: `approval_valid`, which stays sha-based.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:396`: `EVIDENCE_REF`, used for finding citations.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:553`: `ledger_dir()` returns `<git-dir>/sdlc-vault/<feature>/`; snapshots go into a `council/` folder under it.
- `plugins/jb-sdlc-plugin/hooks/ledger.py:26,87-88`: records carry `agent` (the plugin-qualified type, e.g. `jb-sdlc-plugin:sdlc-seat`) and `ts`.
- `plugins/jb-sdlc-plugin/hooks/ledger.py:92-115`: `delta()` reads and rewrites `marks.json` with no lock.
- `plugins/jb-sdlc-plugin/tests/test_sdlc.py:37-40`: the `cli()` helper already injects defaults (`--why`).
- `grep -c '"approve", "plan"'` gives 31 + 1; `grep -c '"approve", "review"'` gives 5. These call sites are migrated by the helper fixture.
- `plugins/jb-sdlc-plugin/tests/test_vault.py:113-119`: the frontmatter test, extended to seat and judge.
- `plugins/jb-sdlc-plugin/tests/test_sdlc.py:2067-2068`: `gate.py` must stay under 260 lines. `gate.py` is unchanged here.
- `plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md:22-56`: steps 1–6. The reviewer spawn is replaced by the council.
- `plugins/jb-sdlc-plugin/skills/sdlc-plan/SKILL.md:66-76`: step 5, approval. The plan council goes in before it.
- `plugins/jb-sdlc-plugin/agents/sdlc-reviewer.md:52-69`: the output format the seat format reuses.

## Approach
`new` stamps `council: true` on the feature. Approve-time checks apply only to features carrying that flag, so older features keep their gates. The coordinator writes each round into `council-<plan|review>.md`. `sdlc.py council record <phase>` parses the last `## Round N`, runs the spec checks (citations, seat count, judge required, round cap), checks the ledger for `*:sdlc-seat` and `*:sdlc-judge` runs after the subject last changed, and **derives** the verdict: APPROVE, REVISE, or ESCALATED when the judge still says REVISE at round 3. It stores `council.<phase> = {round, verdict, sha256 | head}` in state and snapshots plan.md for `council diff`. A review verdict stays valid while nothing outside `docs/sdlc/` has changed since the recorded head. The ledger's `delta()` gains an `fcntl` lock and keeps only the 50 most recent `agent:` keys.

Rejected: the coordinator reporting the verdict as a CLI flag, because it proves nothing ran.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart TD
    subgraph agents["agents/ + references/"]
        SE["sdlc-seat.md"]:::new
        JU["sdlc-judge.md"]:::new
        RC["council.md lenses + formats"]:::new
    end
    subgraph cli["scripts/sdlc.py"]
        RT["ROUTES seat/judge + lenses"]:::changed
        CR["council record / diff"]:::new
        AP["cmd_approve plan/review"]:::risk
    end
    LG["hooks/ledger.py lock + prune"]:::changed
    LJ[("activity.jsonl")]:::external
    SK["skills: sdlc-plan, sdlc-review, sdlc"]:::changed
    T["tests/test_council.py + cli fixture"]:::test
    SK --> RT
    SK --> CR
    CR --> LJ
    LG --> LJ
    CR --> AP
    RC --> SE
    RC --> JU
    T -.-> CR
    T -.-> AP
    T -.-> LG
    classDef new fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef external fill:#F3F4F6,stroke:#6B7280,color:#111827,stroke-dasharray:4 3
    classDef risk fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef test fill:#F3E8FF,stroke:#9333EA,color:#581C87
```

## Changes
| File | Change |
|---|---|
| `agents/sdlc-seat.md` (new) | Read-only seat. Frontmatter is sonnet / medium / 40 (lite route), with tools Read, Grep, Glob and Bash. It reviews one subject through the lens given in its brief and returns the fixed seat block. |
| `agents/sdlc-judge.md` (new) | Judge. Frontmatter is sonnet / high / 20 (lite route), with tools Read, Grep and Glob. It sees anonymised seat blocks, plus `code-review` and `security-review` findings on full. It returns the judge block and drops uncited findings. |
| `references/council.md` (new) | The four lenses, the seat block, the judge block and the round-file template. |
| `scripts/sdlc.py` | The seat and judge routes point at the new agents, and `route seat` returns `lenses` (2 on lite, 4 on full). `new` stamps `council: true`. `council record` and `council diff` handle parsing, validation, ledger proof, the derived verdict, the state entry and the snapshot. `cmd_approve` requires the verdict for plan and review on flagged features. |
| `hooks/ledger.py` | `delta()` runs under an `fcntl.flock` on `marks.lock`, and `agent:` keys are pruned to the 50 most recent. |
| `tests/test_sdlc.py` | `cli()` gets a fixture: before `approve plan` or `approve review` on a flagged feature with no valid verdict, it writes a synthetic round and seat ledger records, then runs `council record`. `SDLC_TEST_NO_COUNCIL_FIXTURE=1` turns this off. |
| `tests/test_vault.py` | The frontmatter test now covers seat and judge. |
| `tests/test_council.py` (new) | Tests for AC1–AC6 and AC8. |
| `skills/sdlc-plan/SKILL.md` | A new step before approval: run the plan council (route, lenses, parallel seats, judge unless every seat is clean, then `council record`; rounds 2–3 from `council diff`; on ESCALATED, ask the user). |
| `skills/sdlc-review/SKILL.md` | Step 1 becomes the code council, replacing `sdlc-reviewer`. On full, the `code-review` and `security-review` findings go to the judge. `council record review` runs before `approve review`. |
| `skills/sdlc/SKILL.md` | The phase table and coordinator section mention the council. |
| `README.md` | A "Council and judge" section (usage, options, diagram, escalation). The Components table gains the two agents. |

## Steps
Single lane, one builder, test-first. The suite stays green after each step: `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q`.
1. Add the agents, `references/council.md`, ROUTES with lenses, and the extended frontmatter test. (AC1, AC2)
2. Add `new` stamping `council: true`, plus `council record` parsing and validation: citations, seat count, judge required, round cap, derived verdict, state entry. (AC3)
3. Add the ledger proof: `*:sdlc-seat` and `*:sdlc-judge` records with a `ts` after the plan.md mtime or the HEAD commit time. An empty ledger is refused with a "ledger hooks not active" message. (AC4)
4. Make `cmd_approve` require the verdict, binding plan to its sha and review to a code-only diff from the recorded head. Add the `cli()` fixture, and confirm the existing 37 approve paths still pass. (AC5)
5. Add `council diff plan` (snapshot diff) and `council diff review` (`git diff <head>..HEAD`). (AC6)
6. Add the lock and pruning in `ledger.py`. (AC8)
7. Update the skills and README. Then run the full suite, `claude plugin validate`, and the smoke test. (AC7, AC8)

## Test plan
| AC | Test (file::name) | Kind |
|---|---|---|
| AC1 | `test_vault.py::RouteTest::test_frontmatter_matches_routes` (adds seat and judge), `test_council.py::AgentsTest::test_seat_judge_routes_and_lenses`, `RouteTest::test_opus_only_full_judge_medium` (existing) | unit |
| AC2 | `test_council.py::FormatTest::test_reference_defines_lenses_and_blocks` | unit |
| AC3 | `test_council.py::RecordTest::test_uncited_important_refused`, `test_too_few_seats_refused`, `test_judge_required_when_not_unanimous_clean`, `test_judge_skipped_when_unanimous_clean`, `test_round_above_3_refused`, `test_round3_revise_escalates` | unit |
| AC4 | `test_council.py::LedgerProofTest::test_refused_without_seat_runs_after_change`, `test_refused_when_ledger_empty`, `test_judge_run_required` | unit |
| AC5 | `test_council.py::GateTest::test_approve_plan_needs_verdict_for_current_sha`, `test_approve_review_needs_verdict_code_only_binding`, `test_docs_commit_keeps_review_verdict`, `test_legacy_feature_unaffected`, `test_escalated_needs_note` | unit |
| AC6 | `test_council.py::DiffTest::test_plan_diff_against_snapshot`, `test_review_diff_since_round_head` | unit |
| AC7 | grep smoke: `sdlc-plan` and `sdlc-review` mention `council record`; the README has a "Council and judge" section | smoke |
| AC8 | `test_council.py::MarksTest::test_lock_serialises_concurrent_deltas`, `test_agent_keys_pruned_to_50`; full suite | unit/regression |

## Verification
- `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q`
- `claude plugin validate plugins/jb-sdlc-plugin`
- `sdlc.py check-diagrams plugins/jb-sdlc-plugin/README.md`
- Smoke on a temp repo: create a lite feature and a plan; write a round with 2 cited seats; seed 2 seat ledger records; then `council record plan` gives APPROVE, `approve plan` succeeds, and editing plan.md makes `approve plan` refuse.
- After install (0.5.0): run a real plan council on a small task and confirm the ledger shows the seat runs.

## Risks & rollback
- **Test helper masking real failures:** the fixture runs only when no valid verdict exists, and `test_council.py` disables it to test the real rules.
- **mtime-based "after change"** can be fooled by `touch`. Deliberate evasion is out of the threat model; the sha binding still catches content changes.
- **Parsing a free-form markdown file:** the round template is fixed in `references/council.md`, and the parser refuses anything it can't read, with a pointer to that template.
- **Bootstrap:** until 0.5.0 is installed, the ledger is empty and `council record` refuses. The message says to update the plugin.
- **Rollback:** revert the branch. Features without the flag never see the council.

## Decisions
- Test migration → a helper fixture in `cli()`, switched off for `test_council.py`.
- Code verdict binding → only code changes outside `docs/sdlc/` since the recorded head invalidate it.
- Lanes → a single Sonnet builder (the changes are coupled through `sdlc.py`).
- From the spec: the council covers plan and code; ledger proof; it replaces `sdlc-reviewer`; one `sdlc-seat` agent plus lenses.

## Open questions
None
