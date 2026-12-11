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
