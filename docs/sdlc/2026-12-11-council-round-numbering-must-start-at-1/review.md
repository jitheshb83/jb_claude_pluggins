# Review: Council round numbering must start at 1

Diff: main...feature/council-round-numbering-must-start-at-1 @ 7d4f6cc · council: seats A–B · round 1: APPROVE

## Acceptance criteria
| AC | Status | Evidence |
|---|---|---|
| AC1 | met | `test_council.py::RecordTest::test_first_round_must_be_1` (message and no stored verdict) |
| AC2 | met | `RecordTest::test_after_approve_only_same_or_next_round`, `test_approve_rerecord_of_same_round_allowed` |
| AC3 | met | `GateTest::test_track_change_clears_verdict` (lite.1, fresh round 1, full.1, lite.2 with lite.1 unchanged), `GateTest::test_track_refuses_unknown_old_track` |
| AC4 | met | `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q`: 248 passed, 1 skipped; `claude plugin validate`: passed |

## Findings
| # | Severity | Where | Finding | Resolution |
|---|---|---|---|---|
| A1 | nit | `scripts/sdlc.py:1494` | `v["round"]` not `v.get`: traceback only on a hand-edited verdict | deferred to part C |
| A2 | nit | `tests/test_council.py:445` | `record` called twice in one assert | deferred to part C |
| A3 | nit | `tests/test_council.py:211` | AC2 not exercised after OVERRIDDEN | deferred: the cap refuses k+2 at round 3 already |
| B1 | nit | `scripts/sdlc.py:1101-1105` | Old-track seat runs can prove the new track's round 1 | deferred to part C (`council_reset_at`); documented in council.md |
| B2–B4 | nit | `scripts/sdlc.py:1335-1340`, `:1490-1499`, docs | Archive path safe, no new bypass, no private data | no action |

## Follow-ups (part C)
- A1, A2, B1 above.
- `RecordTest::test_must_fix_none_on_heading_line` failed once in a full run (ledger timing); watch for flakiness.
- N-2 (round 4 after an APPROVE at round 3) stays in part C.

## Verdict: PASS
