# Review: SDLC cost modes: economy and auto

Diff: main...feature/sdlc-cost-modes-economy-and-auto @ 574d604 · council: seats A–B, judge (round 1) · round 2: APPROVE

## Acceptance criteria
| AC | Status | Evidence |
|---|---|---|
| AC1 | met | `test_sdlc.py::TestModes::test_mode_is_required_stored_and_announced` |
| AC2 | met | `test_economy_skips_plan_council_and_conformance`, `test_economy_still_needs_note_and_pass`, `test_council.py::EconomyTest` |
| AC3 | met | existing suite; 375 passed, 1 skipped at 574d604 |
| AC4 | met | `test_economy_needs_ack_on_full_or_risky_and_in_track_switch`, `test_ack_rejects_amounts_and_ibans` |
| AC5 | met | `test_mode_switch_rules_and_verdict_is_mode_bound`, `test_council_gate_rejects_other_mode_and_reads_missing_mode_as_auto` |
| AC6, AC6b | met | `test_route_follows_mode`, `test_conformance.py::EconomyShipTest` |
| AC7, AC8, AC9 | met | `test_docs.py` incl. `test_main_skill_size` (SKILL.md 9,481 B) |

## Findings
| # | Severity | Where | Finding | Resolution |
|---|---|---|---|---|
| 1 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:1182 | Economy approved despite an important row when the seat wrote APPROVE | fixed in 574d604, test added |
| 2 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:61 | Amount filter missed prefix codes, currency words, 5k, digit runs | fixed in 574d604, tests added |
| 3 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:171 | Risk regex misses oauth/credential/password/bank; check runs once | deferred |
| 4 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1697 | economy to auto after plan approval runs no plan council; doc wording | deferred |
| 5 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1427 | ack labelled "economy ack" in auto PR bodies | deferred |
| 6 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1155 | `revised` unused after fix 1 | deferred |

## Verdict: PASS
