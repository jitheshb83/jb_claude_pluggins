# Council: plan

## Round 1

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:1135 | `parse_round` requires a Judge section whenever a seat says REVISE or raises an important finding, and the verdict comes only from the judge (`jv`, :1137), so a one-seat economy round with a finding can't be recorded. |
| 2 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:1132 | `parse_round(text, track)` and `council_proof` (:1202) take the seat count from `len(LENSES[track])`; the plan doesn't say how `mode` reaches them (no state argument, signature and call site must change). |
| 3 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:1151 | `council_gate` compares only `verdict.track`; the entry (:1862) stores no mode, so a one-seat economy verdict would pass after `mode auto` or on full. The verdict must record mode and the gate compare it. |
| 4 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:1635 | The AC4 ack rule covers `new` and `mode` only; `cmd_track` can move an economy lite feature to full without an ack. |
| 5 | important | plugins/jb-sdlc-plugin/tests/test_vault.py:99 | `test_opus_only_full_judge_medium`, `test_aliases_only` require each `ROUTES[role]` to have exactly `set(TRACKS)` keys and `test_frontmatter_matches_routes` reads `ROUTES[role]["lite"]`; economy entries inside `ROUTES` break them. Keep a separate economy table or update the tests; test_vault.py is missing from Changes. |
| 6 | important | plugins/jb-sdlc-plugin/tests/test_docs.py:117 | test_docs constrains: new `mode` command must be in components.md "Everyday commands", `references/parallel.md` must be named there, the agent-facing word budget (`BASELINE_WORDS` 4123 over council.md, sdlc-review and sdlc skills) must hold, README has a fixed headings list and a 2200-word cap. |
| 7 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:1584 | `council` stays a boolean that must remain True for the one-seat review gate; `council_on` should derive from mode, and the plan must say whether economy also skips `pr_ship_check` (:1603). |
| 8 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1761 | Economy `route judge`/`scout` and per-track economy entries (full has 4 lenses, :42) are unspecified. |
| 9 | nit | plugins/jb-sdlc-plugin/hooks/route.py:46 | Router tests not named in Changes. |
Seat verdict: REVISE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:1584 | AC5 allows `mode economy` at any phase; at review that drops the council and conformance gates (approve tests only the flags), so a failed review can be switched away. Refuse auto-to-economy after plan approval, or keep recorded verdicts binding. |
| 2 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:1466 | The risk guard covers only `--track full`; a lite feature touching money or auth can run economy with no ack. |
| 3 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:1575 | `--ack` is free text; nothing checks it quotes the user, and the combined mode+track question could be treated as the ack. Add a minimum-substance check and require a separate explicit user reply. |
| 4 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:1603 | Economy sets `conformance` false, which also skips `pr_ship_check`, so pr.md can omit the mode and ack trail. Keep `pr_ship_check` in every mode, or put mode and ack in the PR body. |
| 5 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1575 | Add tests that economy `approve plan` still needs `--note` and `approve review` still needs `Verdict: PASS`. |
| 6 | nit | plugins/jb-sdlc-plugin/hooks/gate.py:1 | The push/PR confirmation is enforced by `hooks/gate.py` independent of mode; add a test or one line saying so. |
| 7 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1515 | Define whether mode or the flags win when `mode` is absent but flags were hand-edited. |
| 8 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1520 | `--ack` text lands in state/history/PR body: forbid amounts and IBANs. |
Seat verdict: REVISE

### Judge
Judge verdict: REVISE
Must-fix:
- A1/A2/A7 plugins/jb-sdlc-plugin/scripts/sdlc.py:1135 one-seat economy round can't record without a judge; mode must reach parse_round (:1132) and council_proof (:1202); state whether council_on derives from mode.
- A3/B1 plugins/jb-sdlc-plugin/scripts/sdlc.py:1151 verdict carries no mode; record it and compare in council_gate; refuse auto-to-economy after plan approval or keep verdicts binding.
- A4 plugins/jb-sdlc-plugin/scripts/sdlc.py:1635 cmd_track bypasses the economy ack.
- B2 plugins/jb-sdlc-plugin/scripts/sdlc.py:1466 risk ack covers only full track; define the trigger or require an ack for every economy start.
- B4/A7 plugins/jb-sdlc-plugin/scripts/sdlc.py:1603 pr_ship_check is skipped with conformance false; run it in every mode.
- A5 plugins/jb-sdlc-plugin/tests/test_vault.py:99 ROUTES key-shape tests; keep a separate economy table, add test_vault.py to Changes, define economy route judge/scout.
- A6 plugins/jb-sdlc-plugin/tests/test_docs.py:114 mode in components.md, word budget under BASELINE_WORDS, README 2200-word cap.
Dropped (uncited):
- A6 parallel.md sub-claim, A9, B3, B5, B6, B7, B8 (non-blocking or covered).

## Round 2 (delta)

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1151 | A stored verdict without `mode` must read as `auto`; add to the verdict-binding test. |
| 2 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1202 | Name where the economy no-judge rule lives (`parse_round`, `council_proof` with judged=False); test asserts no sdlc-judge run needed. |
| 3 | nit | plugins/jb-sdlc-plugin/tests/test_docs.py:228 | `test_docs_dedupe`: new economy branches must not repeat the recipe text, "re-record round 3" or "no gaps". |
| 4 | nit | plugins/jb-sdlc-plugin/tests/test_docs.py:99 | Check README headroom under 2,200 words; no new `##` heading. |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1635 | In `cmd_track`, run the ack check before the verdict and approval pops. |
| 2 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1466 | Reject IBAN-like strings and digit-with-currency patterns in `--ack`/`--note`, with a test. |
| 3 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1466 | Economy to auto at review needs a fresh council; assert it in a test. |
Seat verdict: APPROVE
