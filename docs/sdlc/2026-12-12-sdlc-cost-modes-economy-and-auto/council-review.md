# Council: review

## Round 1

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:1179 | Economy round verdict comes from `revised` (seat verdict line only); a seat with an important row but `Seat verdict: APPROVE` records APPROVE. Set REVISE when `flagged`; add a test. |
| 2 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1697 | economy->auto after plan approval leaves plan approved with no plan council; components.md says "fresh council", true only for review. Reword the doc or reopen plan. |
| 3 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:171 | RISK regex misses oauth/reauth, matches author. |
| 4 | nit | plugins/jb-sdlc-plugin/tests/test_sdlc.py:1092 | No test for `mode economy` on a risky title/--why. |
Seat verdict: REVISE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:1177 | Same as A1: economy drops the "important blocks approval" rule. |
| 2 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:82 | IBAN/amount filter on --ack/--note passes prefix codes ("NOK 5000"), spelled-out units ("5000 kroner", "euros"), "5k", bare digit runs and dotted account numbers; ack lands in state.json and the PR body. Add prefix codes, a currency-word list, reject 4+ digit runs; tests cover only suffix forms (tests/test_sdlc.py:2102). |
| 3 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1521 | Filter not applied to --why/title, approve --note, council override --note. |
| 4 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:55 | Risk check runs once at new/mode, never at approve plan; regex misses oauth, credential, password, payment, bank, transaction. |
| 5 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1427 | state["ack"] is labelled "economy ack" in the PR body even in auto and never cleared. |
| 6 | nit | skills/sdlc/SKILL.md:1 | Auto's chained fix rounds without fix-list approval carve out an exception to the user's standing rule; state it clearly in the user guide. |
Seat verdict: REVISE

### Judge
Judge verdict: REVISE
Must-fix:
- A1/B1 plugins/jb-sdlc-plugin/scripts/sdlc.py:1179 economy verdict must be REVISE when `flagged` (an important row), not only on the seat's verdict line; add a test in tests/test_council.py next to test_economy_seat_verdict_is_the_round_verdict_without_judge.
- B2 plugins/jb-sdlc-plugin/scripts/sdlc.py:61 `_SENSITIVE` misses prefix codes ("NOK 5000"), currency words ("5000 kroner"), "5k" and bare digit runs; extend it and the tests at tests/test_sdlc.py:2191.
Dropped (uncited):
- none

## Round 2 (delta)

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:64 | `\d{4,}` also rejects years, dates and issue numbers in --ack/--note; fails safe, error says to reword. |
| 2 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1155 | `revised` is unused after the fix; dead variable only. |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:61 | Spelled-out numbers and 3-digit amounts without a unit still pass; a regex can't close these. |
| 2 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:64 | \d{4,} fails safe on years and ports. |
Seat verdict: APPROVE
