# Plan (lite): SDLC cost modes: economy and auto

## Goal
Each feature picks a mode when it starts, `economy` (cheap, fast) or `auto` (today's full councils, chained without pauses). The mode is stored with the feature and survives `/clear`. The skills also load fewer tokens.

## Evidence
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1515`: `new` writes `"council": True, "conformance": True` into state; no CLI sets them.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1577-1603`: `approve` skips the council and conformance gates when those flags are false.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:42-54`: `LENSES` and `ROUTES` are keyed by track only; 2 seats + judge on lite, 4 seats + Opus judge on full.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1202`: `council_proof` demands `len(LENSES[track])` seat runs in the ledger.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1761-1767`: `route` reads the track from the active feature.
- `plugins/jb-sdlc-plugin/hooks/route.py:46-51`: the router announces track and phase on every prompt of an active feature.
- `wc -c plugins/jb-sdlc-plugin/skills/*/SKILL.md`: sdlc 12,597 B, plan 8,285 B, review 5,998 B.
- Not measured: actual token spend; no ledger file was found under `.git`.

## Acceptance criteria
- AC1: `sdlc.py new` needs `--mode economy|auto`, stores it in `state.json` and history; `status` and the router line show it. A state without `mode` behaves as `auto`.
- AC2: In `economy`, `approve plan` needs no council verdict. `approve review` needs a recorded one-seat round (correctness lens): no judge section is required or run, the seat's verdict is the round's verdict, and a REVISE at round 3 escalates as today. No conformance run. `--note` and `Verdict: PASS` are still required.
- AC3: In `auto`, gates behave exactly as today.
- AC4: Economy needs `--ack "<user's words>"` (non-empty, recorded in history, no amounts or IBANs) when the track is full or when the title or `--why` matches a risk trigger (money, loan, amortization, auth, token, secret, migration, schema, codesign, notarize, IBAN). The same rule applies in `track` (switching an economy feature to full) and in `mode`.
- AC5: `sdlc.py mode <economy|auto> --note "<words>"` records the switch. economy to auto is always allowed. auto to economy is refused once the plan is approved. Each recorded council verdict stores its `mode`, and `council_gate` rejects a verdict from another mode, so a switch never reuses an old verdict.
- AC6: `sdlc.py route <role>` returns, for an economy feature, seat sonnet/low with the single lens `correctness`, builder sonnet/low, and the unchanged lite scout and judge entries; `ROUTES` keeps its current shape.
- AC6b: `approve ship` runs `pr_ship_check` in every mode, and `pr-body --write` includes the mode and any ack line.
- AC7: The sdlc skill asks mode and track in one `AskUserQuestion`, and describes both flows; `auto` chains build, review, up to 2 fix rounds and ship-prep without pausing, but never skips the plan approval or the push/PR confirmation.
- AC8: `skills/sdlc/SKILL.md` is at most 9,500 bytes, with the parallelism section moved to an on-demand reference; the plan, review and ship skills carry short economy branches.
- AC9: Docs, README and versions (0.7.0) are updated, and the full test suite passes.

## Approach
Add a `mode` field beside `track`; mode wins over the flags. The `council` and `conformance` flags are not changed. Two helpers, `council_on(state, phase)` and `conformance_on(state)`, derive from flag and mode: economy skips the plan council and the conformance gate, while the review council stays on with one seat. `parse_round` and `council_proof` take the mode and read the seat count from a `seats_needed(track, mode)` helper; economy needs one seat and no judge. Routes use a separate `ECONOMY` table beside `ROUTES`, so the existing route-shape tests stay valid. Existing features without `mode` read as `auto`, so nothing already in flight changes. Rejected: a global `economy` setting in `sdlc.json`, since you want the choice per task.

## Changes
| File | Change |
|---|---|
| `plugins/jb-sdlc-plugin/scripts/sdlc.py` | `mode` in `new`, `status`, `route`, `track`, `parse_round`, `council_proof`, `council_gate`, `council record`, `approve`, `pr-body`; new `mode` command; `ECONOMY` table; `council_on`, `conformance_on`, `seats_needed`, risk-ack check |
| `plugins/jb-sdlc-plugin/hooks/route.py` | add mode to the active-feature line; the dev-task hint mentions the mode question |
| `plugins/jb-sdlc-plugin/skills/sdlc/SKILL.md` | mode question, economy/auto flows, trimmed |
| `plugins/jb-sdlc-plugin/references/parallel.md` | new: parallelism and multi-task section moved out of the main skill |
| `plugins/jb-sdlc-plugin/skills/sdlc-plan/SKILL.md` | economy branch: no plan council |
| `plugins/jb-sdlc-plugin/skills/sdlc-build/SKILL.md` | economy builder effort; auto chaining |
| `plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md` | economy: one seat, no judge, no conformance; auto fix loop |
| `plugins/jb-sdlc-plugin/skills/sdlc-ship/SKILL.md` | economy: short PR body |
| `plugins/jb-sdlc-plugin/tests/test_sdlc.py` | new mode tests; `new` helper passes `--mode auto` |
| `plugins/jb-sdlc-plugin/tests/test_council.py` | economy one-seat round test |
| `plugins/jb-sdlc-plugin/docs/cost-and-models.md` | mode table and routes |
| `plugins/jb-sdlc-plugin/docs/components.md` | `mode` row in Everyday commands |
| `plugins/jb-sdlc-plugin/README.md` | one paragraph on modes inside an existing section, within the 2,200-word cap |
| `plugins/jb-sdlc-plugin/.claude-plugin/plugin.json` | version 0.7.0 |
| `.claude-plugin/marketplace.json` | version 0.7.0 |

## Steps
1. Red: write tests for AC1-AC6 (verify: `python3 -m pytest plugins/jb-sdlc-plugin/tests -q` fails on them only).
2. `sdlc.py`: mode field, `council_on`, economy lenses and routes, `mode` command, `--ack` rule (verify: the new tests pass).
3. `hooks/route.py`: mode in the announcement (verify: router tests).
4. Skills and `references/parallel.md`: mode question, flows, trim (verify: `wc -c` on `skills/sdlc/SKILL.md` ≤ 9,500; `test_docs.py`).
5. Docs, README, version bump (verify: full suite). Trim the agent-facing text so the word total stays strictly under `BASELINE_WORDS` (`tests/test_docs.py:233-234`).

## Test plan
| AC | Test (file::name) | Kind |
|---|---|---|
| AC1 | `test_sdlc.py::test_mode_is_required_stored_and_announced` | unit |
| AC2 | `test_sdlc.py::test_economy_skips_plan_council_and_conformance` | unit |
| AC2 | `test_council.py::test_economy_review_needs_one_seat` | unit |
| AC2 | `test_sdlc.py::test_economy_still_needs_note_and_pass` | unit |
| AC3 | the existing suite, unchanged apart from `--mode auto`; `test_vault.py` untouched | regression |
| AC4 | `test_sdlc.py::test_economy_needs_ack_on_full_or_risky_and_in_track_switch` | unit |
| AC5 | `test_sdlc.py::test_mode_switch_rules_and_verdict_is_mode_bound` | unit |
| AC6b | `test_conformance.py::test_ship_check_and_pr_body_in_economy` | unit |
| AC6 | `test_sdlc.py::test_route_follows_mode` | unit |
| AC7-AC8 | `test_docs.py` plus a size assertion in `test_docs.py::test_main_skill_size` | unit |
| AC9 | `test_docs.py` | unit |

## Verification
- `python3 -m pytest plugins/jb-sdlc-plugin/tests -q`
- `wc -c plugins/jb-sdlc-plugin/skills/sdlc/SKILL.md`
- Smoke: `sdlc.py new` in a scratch repo with each mode, then `status`.

## Decisions
- What should "fully automated" mean given your approval rules? → Keep both approvals (plan approval and push/PR confirmation); auto chains everything between them.
- How much independent review stays in economy? → One seat, no judge.
- Economy on risky work (money, auth, migration)? → Warn and require your explicit OK, recorded in history.
- When to ask the mode question? → Every new task, together with the track question.
- Track for this feature? → lite, my proposal: no schema, auth or money change; the ~14 files are mostly skill text and docs. Say so if you'd rather run full.

- Which wins when mode and the old flags disagree? → mode; the flags are left alone.
- Switching auto to economy late? → refused after plan approval; economy to auto is free.

## Open questions
None
