# Council: review

## Round 1

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1305` | `cmd_conformance` calls `refresh_remote` (`git fetch --prune origin`, 4 s, once a minute); the spec Constraints say no new network call beyond `gh pr list`. The plan lists it. |
| 2 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:58-67` | `git()` strips the whole `-z` output, so a first or last file name with a leading or trailing space can be mangled; the gate recomputes the same names. |
| 3 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1244-1247` | The gate binds to the code tree, not the HEAD sha, so a docs-only commit keeps conformance.md valid; matches the plan and the council rule. |
| 4 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1228-1230` | conformance.md shows the 8-character head; the full sha is in state.json. |
| 5 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1310` | `deviations` stores `{files, note}` without `at`, unlike the plan text. |
| 6 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:213-221` | Containment prints `merged` without a PR number; documented. |
| 7 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1327-1331` | The plan council line prints `plan sha256 <8>`; consistent with the plan. |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1325` | `cmd_conformance` writes conformance.md with no symlink check, unlike `pr-body --write` (`:1361`); low risk. |
| 2 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1361` | The symlink guard covers only the `pr.md` leaf; documenting is enough. |
| 3 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1304` | The gate never reads conformance.md content, so a Bash hand-edit cannot open the gate but can leave a falsified file in committed docs. |
| 4 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1316` | `--accept` waives all currently unplanned files; the file list is printed only after storing. Same honor-system model as `approve --note`. |
| 5 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1477` | `status` makes up to five 4-second `gh` calls; `SDLC_NO_GH` honoured. |
| 6 | nit | `plugins/jb-sdlc-plugin/README.md:225` | Add a warning not to put private data in the `--accept` words, which live in committed state.json. |
Seat verdict: APPROVE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1274`, `plugins/jb-sdlc-plugin/tests/test_conformance.py:232-325` | Mutation survives: dropping `code_dirty(root) or` from the gate condition leaves all 10 GateTest tests passing; no test edits code without committing after `conformance` and then runs `approve review`. Add one expecting a refusal naming "regenerate". |
| 2 | important | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1277-1281`, `plugins/jb-sdlc-plugin/tests/test_conformance.py:285` | Mutation survives: deleting the gate's fresh-recomputation block leaves all GateTest tests passing. Add a test that generates a clean run, then edits plan.md (drop the app.py Changes row or an AC's test row) with no code commit and expects a refusal; the `ConformanceError` fail-closed branch at `:1281` is untested too. |
| 3 | nit | `plugins/jb-sdlc-plugin/tests/test_conformance.py:194` | The test pins `deviations` to `[{"files","note"}]`, cementing the deviation from the plan's `{files, note, at}`; align the plan or loosen the assert. |
| 4 | nit | `plugins/jb-sdlc-plugin/tests/test_conformance.py:199` | The plan's `test_words_never_reach_markdown_pr_body_or_history` is built as `test_words_never_reach_markdown_or_history`; coverage is there. |
| 5 | nit | `plugins/jb-sdlc-plugin/tests/test_conformance.py:514` | Asserts git's reflog wording `branch: Created from HEAD`, which is git-version dependent. |
| 6 | nit | `plugins/jb-sdlc-plugin/tests/test_conformance.py:336-357` | Nothing pins a zero-token phase with records, which prints `0` where AC3 says `null`. |
| 7 | nit | `plugins/jb-sdlc-plugin/tests/test_sdlc.py:72-78` | The flag-clearing fixture hides the gates from other call sites, as planned; kept-flag tests do reach the real gates; `FixtureTest.test_failed_new_is_tolerated` is weak. |
| 8 | nit | `plugins/jb-sdlc-plugin/tests/test_conformance.py:1-70` | Hygiene fine; the `_gh_pr_lookup` mocks accept any arguments, so a signature drift would go unnoticed. |
Seat verdict: REVISE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1164-1167` | `_table_cells` re-implements the cell split that `_table_rows` does at `:1011-1016`. |
| 2 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:188,209,223` | `_gh_pr_lookup` takes a `timeout` parameter but both callers pass 4. |
| 3 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1301` | `deviations` has no `at`, unlike the plan; harmless. |
| 4 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1327-1328` | `(g and g['cost_usd']) or 'null'` prints `null` for a real cost of 0; use `is None`. |
| 5 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1207-1219` | `conformance_gate` re-filters stored gaps already filtered at write; redundant but intentional. |
| 6 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:213-227` | `status` runs `merge_state` for every shipped feature; accepted in the plan's Risks; add a one-line README note. |
| 7 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1153-1370` | About 220 new lines in a 1,847-line hub; cohesive, no blocker. |
| 8 | nit | `plugins/jb-sdlc-plugin/skills/sdlc/SKILL.md:48` | The new coordinator bullet duplicates the review and ship skills; the sdlc skill loads on every development prompt, so trim it to one line. |
| 9 | nit | `plugins/jb-sdlc-plugin/skills/sdlc-ship/SKILL.md:34-37` | The push sentence sits inside the pr.md step; the plan said step 6 stays unchanged. |
| 10 | nit | `plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md:66` | The no-gaps rule is stated three times in one skill. |
| 11 | nit | `plugins/jb-sdlc-plugin/README.md:206-243` | The new README section repeats other tables and could be about half as long. |
| 12 | nit | `plugins/jb-sdlc-plugin/README.md:491-500` | The Roadmap gains a planned C2 bullet beyond the plan's Changes row. |
| 13 | nit | `plugins/jb-sdlc-plugin/skills/sdlc-plan/SKILL.md:114,127` | The two new template lines are long placeholders that cost tokens in every generated plan. |
| 14 | nit | `grep -rn "ConformanceError\|CONFORMANCE_FILE\|PR_HEADING" plugins/jb-sdlc-plugin/scripts` | No dead code; every new helper and state key has a reader; scope matches the ACs. |
Seat verdict: APPROVE

### Judge
Judge verdict: REVISE
Must-fix:
- C1 plugins/jb-sdlc-plugin/scripts/sdlc.py:1274 and plugins/jb-sdlc-plugin/tests/test_conformance.py:232-318 no GateTest leaves code uncommitted, so dropping `code_dirty(root) or` survives; add a test that runs `conformance`, writes app.py without committing, runs `approve review` and expects a refusal containing "regenerate".
- C2 plugins/jb-sdlc-plugin/scripts/sdlc.py:1276-1281 and plugins/jb-sdlc-plugin/tests/test_conformance.py:285 no test reaches the fresh recomputation or the `ConformanceError` branch; add a test that runs a clean `conformance`, edits plan.md to drop the app.py Changes row (or an AC's Test plan row) with no code commit and expects a refusal listing the gap, plus one that makes the base unavailable after a clean run and expects "conformance can't be checked".
- X1 plugins/jb-sdlc-plugin/scripts/sdlc.py:1363-1367 `pr-body --write` creates pr.md holding only the generated section when it is missing, which passes the ship gate (:1533); refuse `--write` when pr.md is missing or blank, update the `--help` text at :1825, add a test.
- X3 plugins/jb-sdlc-plugin/scripts/sdlc.py:1173 `parse_acs` skips `1. AC2 ...`; accept an optional `\d+[.)]\s*` list marker and add a case at plugins/jb-sdlc-plugin/tests/test_conformance.py:76.
- X4 plugins/jb-sdlc-plugin/scripts/sdlc.py:1182 `AC2 - 3 cases` is read as a range AC2-AC3; require the second bound to be `AC<m>` (the existing range test at plugins/jb-sdlc-plugin/tests/test_conformance.py:84-87 still passes) and add a negative case.
Dropped (uncited):
- none

## Round 2 (delta)

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1173,1182` | Fixes X3 and X4 are minimal one-regex changes; `python3 -m unittest test_conformance` passes (76 tests). |
| 2 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1274-1281` | The C1 and C2 tests are not vacuous: each mutation (dropping `code_dirty`, deleting the recomputation, returning None for `ConformanceError`) fails a named test; popping the council key in the test is needed. |
| 3 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1364-1366` | X1 is fixed: `pr-body --write` exits on a missing or blank pr.md, the symlink check runs first; disabling the guard fails the test. |
| 4 | nit | `plugins/jb-sdlc-plugin/README.md:132,235` | Every assumption that `--write` creates the file is updated; the README wrapping at :235 is cosmetic. |
| 5 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1173` | `1. AC2`, `3) AC4`, `12. **AC7**` match; `1.5 AC3`, `1 AC2` and `plain 5. AC9` do not. |
| 6 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1182` | `AC2 - 3 cases` gives AC2 only; `AC2-AC4` and the en-dash form still expand; bare `AC2-4` now reads as AC2 alone (intended). |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1363-1370` | The refusal closes the section-only pr.md created by `--write`; a hand-written section-only file still passes the ship gate, as before the delta. |
| 2 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1361-1365` | No gap in the refusal: a dangling symlink, a missing, empty or whitespace-only file all exit before any write. |
| 3 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1173` | The `parse_acs` change can only add required AC ids, so it fails closed. |
| 4 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1182` | Requiring `AC` on the second bound only shrinks the covered set, so it fails closed. |
| 5 | nit | `git diff HEAD -- docs` | No new leak or gate bypass; state.json holds only a build approval with a test command and counts. |
Seat verdict: APPROVE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `plugins/jb-sdlc-plugin/tests/test_conformance.py:276-278` | C1 closed: the mutant dropping `code_dirty` fails `test_uncommitted_code_after_generation_refused`; the `s.pop("council")` preamble deserves a comment. |
| 2 | nit | `plugins/jb-sdlc-plugin/tests/test_conformance.py:285-307` | C2 closed: deleting the recomputation block fails three tests, each asserting a specific stderr string. |
| 3 | nit | `plugins/jb-sdlc-plugin/tests/test_conformance.py:78-79` | X3 closed; one equivalent mutant survives (`\d+[.)]` to `\d+`), harmless. |
| 4 | nit | `plugins/jb-sdlc-plugin/tests/test_conformance.py:91-93` | X4 closed; reverting the regex fails the negative test. |
| 5 | nit | `plugins/jb-sdlc-plugin/tests/test_conformance.py:429-441` | X1 closed; `if False:` on the guard fails all three subtests. |
| 6 | nit | `plugins/jb-sdlc-plugin/tests/test_conformance.py:473-475,615-616,706-709` | The three tests that now seed pr.md still exercise the replace and append path and the ship-gate comparison. |
| 7 | nit | `cd plugins/jb-sdlc-plugin/tests && python3 -m unittest test_conformance -q` | Unmodified repo: 76 tests OK; mutations ran in a scratch copy only. |
Seat verdict: APPROVE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1173,1182` | X3 and X4 are one regex tweak each, no new helper. |
| 2 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1363-1369` | No dead code left by removing the create path. |
| 3 | nit | `plugins/jb-sdlc-plugin/skills/sdlc-ship/SKILL.md:36` | The skill line grew by one useful clause and could be re-wrapped. |
| 4 | nit | `plugins/jb-sdlc-plugin/README.md:235-236` | The README parenthetical repeats the table row at :132; minor. |
| 5 | nit | `plugins/jb-sdlc-plugin/tests/test_conformance.py:275-306` | The new tests add about 6.5 s of the 61 s module run. |
| 6 | nit | `plugins/jb-sdlc-plugin/tests/test_conformance.py:429-452` | The edits stayed in scope: only sdlc.py, README, sdlc-ship SKILL.md and test_conformance.py changed. |
Seat verdict: APPROVE
