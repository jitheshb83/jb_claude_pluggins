# Council: plan

## Round 1

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plan.md:23, spec.md:47 (AC3), `plugins/jb-sdlc-plugin/scripts/sdlc.py:665-673` | AC3 says `null` where the ledger has no figure; the plan prints `n/a` and `test_null_cost_is_na`. `ledger_totals` already returns None. Print `null` or change AC3 with the user. |
| 2 | important | plan.md:21, `plugins/jb-sdlc-plugin/scripts/sdlc.py:393-411` | The plan doesn't say how the Test plan and Changes tables are parsed. Real plans use ranges and lists (`AC2–AC4`, `AC2, AC5`), backticks, `(new)` suffixes, several paths per cell, and header-relative paths. A literal row-naming match maps AC3 wrongly and flags most files unplanned. Specify the parse (strip backticks and suffixes, expand ranges, split cells, word-boundary match for AC1 vs AC10) and add `skills/sdlc-plan/SKILL.md:113-127` to Changes so new plans use one repo-root path per row. |
| 3 | important | plan.md:24, `plugins/jb-sdlc-plugin/scripts/sdlc.py:924-928`, `:1419` | `phase()` returns `done` for abandoned features, so `merge_state` would report awaiting or merged for them. Require `approvals.ship` and not `abandoned`. |
| 4 | important | plan.md:23, `plugins/jb-sdlc-plugin/skills/sdlc-ship/SKILL.md:30-34` | Ship bumps the version in plugin.json (a code file) before `pr-body` runs; if `pr-body` recomputes conformance it reports plugin.json as an unplanned gap that can no longer be accepted. State that `pr-body` reads the stored conformance result, whose head may differ at ship. |
| 5 | important | plan.md:22, spec.md:46 (AC2), `plugins/jb-sdlc-plugin/scripts/sdlc.py:1274-1280` | The gate recomputes gaps and never reads the file's `## Gaps`; AC2 says it refuses when the file has Gaps other than None. A stale file listing gaps passes once the plan was edited. `conformance --accept` must rewrite conformance.md in the same run. |
| 6 | nit | plan.md:21, `plugins/jb-sdlc-plugin/scripts/sdlc.py:157-161` | No handling of a missing base ref or stale `origin/<base>`; refuse with a clear message; consider `refresh_remote` (`sdlc.py:250`). |
| 7 | nit | plan.md:21, `plugins/jb-sdlc-plugin/scripts/sdlc.py:73-74` | Use `git diff --name-only --no-renames -z` so deleted and renamed files match their plan rows and non-ASCII paths aren't quoted. |
| 8 | nit | plan.md:21, `plugins/jb-sdlc-plugin/scripts/sdlc.py:427-445` | `check_content` only requires the AC section be non-empty; zero parsed AC ids must be a gap, not a vacuous pass. |
| 9 | nit | plan.md:24, `plugins/jb-sdlc-plugin/scripts/sdlc.py:190-219` | Four merge_state cases unspecified: deleted branch ref, missing base ref, `_merged_pr` None for timeouts (report `unknown`, not `awaiting`), and a branch with no own commits (guard with `_had_own_commits`). |
| 10 | nit | plan.md:73, `plugins/jb-sdlc-plugin/tests/test_council.py:56` | The `sdlc-reviewer` greps won't come back empty: `test_council.py:56` names the string; make `RetireTest` build the name without a literal. |
| 11 | nit | plan.md:77, `plugins/jb-sdlc-plugin/tests/test_sdlc.py:1-12` | The `cli()` fixture needs the `sdlc` import and `sys.path` setup, and must save through `sdlc.save`. |
| 12 | nit | plan.md:23, `plugins/jb-sdlc-plugin/scripts/sdlc.py:1514-1517` | The plan verdict stores `sha256` not `head`: define the "short head" source for the plan line; define `pr-body --write` when pr.md doesn't exist. |
| 13 | nit | plan.md:118, spec.md:48 (AC4) | Narrowing AC4 to council lines should be a stated spec delta for the user's approval. |
Seat verdict: REVISE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plan.md:21, `plan.md:117`, spec.md:61 | Accepted-deviation words (free text) go into state.json, conformance.md and the published PR body; a user quote could carry finance or employer detail, contradicting spec.md:61 (metadata only). Keep the quote in state.json only; conformance.md and the PR body list file names plus "accepted by user"; add a test. |
| 2 | important | plan.md:21, plan.md:90 | `--accept` takes no file list and waives every currently unplanned file, so an agent can run it right after scope creep; the words are only checked non-empty (`sdlc.py:1262`). Refuse empty words, print or require the waived file list, record `at` and files in history, add tests. |
| 3 | important | plan.md:22, `plugins/jb-sdlc-plugin/scripts/sdlc.py:1078-1079` | The head is read from the `Code head:` line in conformance.md and passed to `git diff --quiet <head> HEAD`; Bash can still write the file, and a value like `--output=<path>` is read as a git option. Store the head (and ideally the file's sha256) in state.json at generation, validate `^[0-9a-f]{40}$`, pass after `--end-of-options`; never parse it back from markdown; test a malicious head. |
| 4 | important | plan.md:21, plan.md:90 | Nothing guards match-all Changes rows: `fnmatch` `*` crosses `/`, so `*`, `*.py` or a bare `plugins/` maps every file. Reject wildcard-only or one-segment patterns, require two concrete segments, use `fnmatchcase`, add negative tests. |
| 5 | important | plan.md:21, `plugins/jb-sdlc-plugin/scripts/sdlc.py:60-69`, `:157-161` | `git()` returns None on failure and `_base_ref` None with no base; unspecified, a None diff could read as "no changed files" and pass (fail-open), unlike `council_gate` (`sdlc.py:1078`). Refuse or add a Gap; use `-z` and `--no-renames`. |
| 6 | nit | plan.md:21, plan.md:90 | Row matching by substring maps AC1 to AC10; any non-empty cell such as `TBD` counts as a test. Word-boundary match; require the cell to look like `file::name` or a path. |
| 7 | nit | plan.md:23 | The ship check doesn't require the conformance result or deviation lines in pr.md; require them (stable between turns). |
| 8 | nit | plan.md:24, `plugins/jb-sdlc-plugin/scripts/sdlc.py:189-206` | State that `merge_state` is never called from hooks, and test that `approve` makes no `gh` call. |
| 9 | nit | plan.md:23, `plugins/jb-sdlc-plugin/scripts/sdlc.py:665-673` | Forbid agent names, branch names and absolute paths in the pr-body section; test it; say whether `--write` refuses a symlinked pr.md. |
| 10 | nit | plan.md:25, `plugins/jb-sdlc-plugin/tests/test_council.py:56` | No dangling reviewer reference, but `test_council.py:56` becomes vacuous; list it in Changes. |
| 11 | nit | plan.md:64, `plugins/jb-sdlc-plugin/hooks/gate.py:131`, `plugins/jb-sdlc-plugin/githooks/githook.py:107` | conformance.md has no tamper protection beyond edit tools and the recompute; state that, or record its hash. |
Seat verdict: REVISE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plan.md:23, plan.md:91, spec.md:47 | `test_null_cost_is_na` pins `n/a`, contradicting AC3's `null`. Print `null` or change AC3 and re-approve. |
| 2 | important | plan.md:73, `plugins/jb-sdlc-plugin/tests/test_council.py:56` | The AC6 retire check will fail or pass vacuously: `grep -rn "sdlc-reviewer" plugins/jb-sdlc-plugin` also hits `test_council.py:56`, the new RetireTest and `test_vault.py:312`; the `/docs/sdlc/` filter is dead because `plugins/jb-sdlc-plugin/docs` doesn't exist. List `test_council.py:56` as required; build the needle from parts; drop the filter. |
| 3 | important | `plugins/jb-sdlc-plugin/scripts/sdlc.py:208-218`, `:258`, plan.md:24 | The `merged` containment branch is a false positive for a branch with no own commits; `check_branch` guards it with `_had_own_commits`. Tests need a real commit and a pushed merge (`_base_ref` prefers `origin/main`, `sdlc.py:157-161`); precedence when SDLC_NO_GH is set and the branch is contained is undefined. |
| 4 | important | `plugins/jb-sdlc-plugin/scripts/sdlc.py:189-199`, `plugins/jb-sdlc-plugin/tests/test_sdlc.py:17,21`, plan.md:93 | `gh` handling in tests is unspecified; in-process calls can reach a real `gh`. Mock `_merged_pr` or stub `gh`; patch `SDLC_NO_GH` in `os.environ`. |
| 5 | important | plan.md:89, `plugins/jb-sdlc-plugin/tests/test_sdlc.py:28`, `plugins/jb-sdlc-plugin/scripts/sdlc.py:964` | AC1 tests are too coarse: needs AC1 vs AC10, 2- vs 3-column Test plan, empty first cell fall-through, missing or empty Changes section, deleted and renamed files, no base ref, backticked paths. |
| 6 | important | plan.md:90, `plugins/jb-sdlc-plugin/scripts/sdlc.py:1067-1081`, `plugins/jb-sdlc-plugin/tests/test_council.py:362-368` | The AC2 gate test bundles three refusals; split them and add controls: a docs-only commit (including conformance.md) keeps the head binding, a code commit after generation refuses, a hand-edited `Gaps: None` over a real gap refuses, and the order against the council `--note` path. |
| 7 | nit | plan.md:13, `grep -n 'approve review\|"approve", "review"' plugins/jb-sdlc-plugin/tests/*.py` | "18 call sites" doesn't reproduce: 6 lines in test_sdlc.py, about 11 `self.approve("review")` calls in test_council.py, plus ship sites at test_sdlc.py:140,142,758,1072. State the real count. |
| 8 | nit | plan.md:77, `plugins/jb-sdlc-plugin/tests/test_sdlc.py:64-70` | The `cli()` fixture must tolerate a failed `new` (`check=False`), find the feature dir, save via `sdlc.save`, add the import; test_conformance must use `mock.patch.dict` for the env switch. |
| 9 | nit | plan.md:77, `plugins/jb-sdlc-plugin/scripts/sdlc.py:1208` | Add an explicit test that `cmd_new` sets `"conformance": True` and one full happy path with the flag kept. |
| 10 | nit | plan.md:91 | PR-body tests need sentinel strings in non-metadata fields; ship tests: heading only, stale council line, ledger change between `--write` and approve. |
| 11 | nit | plan.md:93, `plugins/jb-sdlc-plugin/scripts/sdlc.py:924-932` | Decide the marker for abandoned features; test that approve's status has no `merge` key and that `cmd_status` queries merge only for done features. |
| 12 | nit | plan.md:95 | Specify the stdlib-only check as an AST scan against `sys.stdlib_module_names`; mark `claude plugin validate` manual; drop the redundant smoke step. |
| 13 | nit | plan.md:76-84 | Step 1 needs a failing test; run the full suite at step 6, not only at step 8. |
Seat verdict: REVISE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:21, spec.md:46 | `conformance --accept` is the largest piece beyond the 7 ACs (state key, section, PR line, gate input, 3+ tests); re-planning already waives a file. If kept, amend AC2 in spec.md. |
| 2 | nit | plan.md:21, plan.md:89 | Three matching forms (exact, prefix, `fnmatch`); drop `fnmatch`, keep exact plus directory prefix. |
| 3 | nit | plan.md:23, plan.md:68 | `pr-body --write` is not required by AC3 or AC4; keep only because a re-run must replace the section rather than duplicate it. |
| 4 | nit | plan.md:24, `plugins/jb-sdlc-plugin/scripts/sdlc.py:1243` | `status` can make up to five sequential 4-second `gh` calls; test local containment first and skip `gh` when merged; keep `merge=False` elsewhere. |
| 5 | nit | plan.md:24, spec.md:49 | Keep the `merged` containment fallback (AC5 asks for it). |
| 6 | nit | plan.md:13, plan.md:77 | The plan contradicts itself on the fixture (Evidence says add a fixture, Step 1 clears the flag); say so in Evidence. |
| 7 | nit | plan.md:92, plan.md:95 | Low-value tests (docs greps, stdlib check) duplicate Verification commands; keep at most one docs test. |
| 8 | nit | plan.md:63 | Placement in `sdlc.py` follows the hub convention; keep it. |
| 9 | nit | plan.md:22, `plugins/jb-sdlc-plugin/scripts/sdlc.py:1067` | The gate recomputation is cheap and simpler than trusting the file; don't also parse the file's `## Gaps`. |
| 10 | nit | plan.md:75-84 | A single lane is right; say the builder takes the `route` default, not Opus. |
Seat verdict: APPROVE

### Judge
Judge verdict: REVISE
Must-fix:
- A1, C1 docs/sdlc/2026-12-11-ai-dlc-part-c-conformance-coordinated-ship-and-d/spec.md:47 AC3 says `null`; plan.md:23 and :91 print `n/a`. Print `null` and rename the test (ledger_totals already returns None, plugins/jb-sdlc-plugin/scripts/sdlc.py:661).
- D1 docs/sdlc/2026-12-11-ai-dlc-part-c-conformance-coordinated-ship-and-d/spec.md:46 AC2 does not mention `conformance --accept`; the user kept it, so amend AC2 (needs the user's approval of a spec change).
- A13, B7 docs/sdlc/2026-12-11-ai-dlc-part-c-conformance-coordinated-ship-and-d/plan.md:23 the ship check compares only council lines; AC4 (spec.md:48) says the whole section. Amend AC4 to "council, conformance and deviation lines, not cost lines" (needs the user's approval of a spec change) and compare the conformance and deviation lines.
- A5 plugins/jb-sdlc-plugin/scripts/sdlc.py:1274-1280 the gate only recomputes, so a conformance.md listing gaps passes after plan.md is edited; store the gap list in state.json at generation, refuse when it is non-empty after accepted deviations or differs from the recomputation, and have `--accept` rewrite conformance.md in the same run.
- B3, B11 plugins/jb-sdlc-plugin/hooks/gate.py:131 the head must not be parsed from conformance.md; store head and gaps in state.json, validate `^[0-9a-f]{40}$`, pass after `--end-of-options`, test a malicious head.
- B5, A6, A7, A8 plugins/jb-sdlc-plugin/scripts/sdlc.py:60-68 and :157-161 a None diff or base ref must refuse, zero parsed AC ids is a gap, a missing or empty Changes section makes every file unplanned, and the diff uses `--name-only --no-renames -z`.
- A2, B6, C5 plugins/jb-sdlc-plugin/tests/test_sdlc.py:28 specify the table parse (strip backticks and `(new)`, split lists, expand ranges, word-boundary AC ids, 2- and 3-column Test plan, placeholder cells like TBD are not tests) with a test per case.
- B4, D2 plugins/jb-sdlc-plugin/scripts/sdlc.py:395-411 drop `fnmatch`: exact paths and trailing-slash directory prefixes only, refuse a root or one-segment prefix, rename the test and add negative tests.
- B1 docs/sdlc/2026-12-11-ai-dlc-part-c-conformance-coordinated-ship-and-d/spec.md:61 keep the `--accept` quote in state.json only; conformance.md and the PR body list file names plus "accepted by user"; test with a sentinel string.
- B2 plugins/jb-sdlc-plugin/scripts/sdlc.py:1262 `--accept` refuses empty or whitespace words, records `at`, the waived files and a history event, and prints the waived files; tests for each.
- A3, C11 plugins/jb-sdlc-plugin/scripts/sdlc.py:927-928 show `merge` only when `approval_valid(s, "ship")` and not abandoned; absent in `approve` output.
- A9, C3, D4, B8 plugins/jb-sdlc-plugin/scripts/sdlc.py:190-219 define `merge_state`: check local containment first (guarded by `_had_own_commits`) and skip `gh` once merged, `merged` when SDLC_NO_GH is set and contained, defined results for a deleted branch ref, a missing base ref and a failed `gh` lookup (`unknown`), and never call it from hooks or `approve`.
- C4 plugins/jb-sdlc-plugin/tests/test_sdlc.py:17-21 in-process merge tests mock `_merged_pr` and patch SDLC_NO_GH in os.environ; the containment test needs a real commit on the branch and on `origin/<base>`.
- A4, A12 plugins/jb-sdlc-plugin/skills/sdlc-ship/SKILL.md:27-34 `pr-body` reads the stored conformance result (ship bumps the version first), defines the plan line's short head (record `head` or show a short sha256), and `--write` creates a missing pr.md.
- A10, B10, C2 plugins/jb-sdlc-plugin/tests/test_council.py:56 list it as a required change; tests build the name `sdlc-reviewer` from parts; drop the dead `/docs/sdlc/` grep filter.
- C6, C9, C10, C12 plugins/jb-sdlc-plugin/tests/test_council.py:362-368 (same pass) split the AC2 gate test into three, add a docs-only-commit control and a code-commit-after-generation refusal, a test that `cmd_new` sets the flag plus a happy path with the flag kept, sentinel strings for the PR-body test, an AST scan for stdlib-only imports, and mark `claude plugin validate` manual.
- A11, C8, C7, D6 plugins/jb-sdlc-plugin/tests/test_sdlc.py:1-12 (same pass) the `cli()` fixture adds the `sdlc` import and `sys.path` setup or edits state.json via json as `council_fixture` does (`:43`), tolerates a failed `new`; correct the "18 call sites" claim to the real count and make Evidence match Step 1.
Dropped (uncited):
- none

## Round 2 (delta)

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:25, `plugins/jb-sdlc-plugin/scripts/sdlc.py:420-424` | "Strip backticks" must apply to the AC id cell only; the Test cell is matched raw against `EVIDENCE_REF`, or this plan's own backticked class-only cells would read as unmapped. Add a ParseTest case for a backticked class-only cell. |
| 2 | nit | plan.md:32 | Define what `pr-body` prints (or refuses) when a flagged feature has no stored `conformance_run`, and test it. |
| 3 | nit | plan.md:34, `plugins/jb-sdlc-plugin/scripts/sdlc.py:157-161` | `merge_state` doesn't call `refresh_remote`, so an unfetched merge falls to `gh` or `unknown`; state that, or call it in `cmd_status`. |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md `--accept` bullet, `plugins/jb-sdlc-plugin/scripts/sdlc.py:1312` | Resolved except that the accept history event must say "accepted N files" without the words; extend the sentinel test to cover `history`. |
| 2 | nit | plan.md Analysis bullet | Matching and the two-segment prefix rule resolved; negative tests named. |
| 3 | nit | plan.md Review gate bullet, `plugins/jb-sdlc-plugin/scripts/sdlc.py:1078-1079` | Head and gaps stored in state.json and validated; malicious-head and stale-gaps tests named. |
| 4 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:60-68` | A None base ref or failed diff refuses; resolved. |
| 5 | nit | plan.md pr-body bullet | Phase keys only, symlink refused; resolved. |
| 6 | nit | spec.md:46 | No new gate bypass; the words' provenance is as unverifiable as `--note`. |
| 7 | nit | `grep -rn "cmd_status\|_status\|merge_state" plugins/jb-sdlc-plugin/hooks plugins/jb-sdlc-plugin/githooks` | `merge_state` is called only from `cmd_status`; network use bounded. |
Seat verdict: APPROVE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plan.md AC5 row, `plugins/jb-sdlc-plugin/scripts/sdlc.py:157-161`, `plugins/jb-sdlc-plugin/tests/test_sdlc.py:90-91` | The merge test setup is wrong: `_base_ref` prefers `origin/<base>` and the `Repo` fixture pushes main to origin, so a commit merged only into local main leaves the tip outside the compared base ref. Make the commit on the feature branch, merge it into main, then `git push origin main`, or delete `origin/main` and say so. Name the setup for the no-own-commits case (a branch with no `commit` reflog entry). |
| 2 | nit | plan.md Risks vs Evidence | "17 call sites" includes the fixture's own condition at `test_sdlc.py:68`; there are 16 review call sites plus 4 ship sites. Make the wording agree. |
| 3 | nit | plan.md AC5 row `test_approve_output_has_no_merge_and_no_gh_call`, `plugins/jb-sdlc-plugin/tests/test_sdlc.py:17-21` | Specify how "no gh call" is proved: an in-process `cmd_approve` with `_gh_pr_lookup` patched to raise, or a stub `gh` that records calls. |
| 4 | nit | plan.md Step 1, `plugins/jb-sdlc-plugin/tests/test_council.py:373` | The fixture's `sdlc.save` needs `_dir` set (reuse the `test_council.py:373` pattern); name the helper that fakes the council for flag-kept features. |
Seat verdict: REVISE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md conformance bullet, `plugins/jb-sdlc-plugin/hooks/gate.py:131` | The `sha256` of conformance.md in `conformance_run` is redundant: the gate never reads the file. Dropping it, its check and `test_hand_edited_file_refused` fails no AC; `at` is unused too. |
| 2 | nit | plan.md Test plan, `grep -c 'def test_' plugins/jb-sdlc-plugin/tests/*.py` | About 54 new tests (roughly +20%); optional merges of pairs. |
| 3 | nit | plan.md merge_state bullet, `plugins/jb-sdlc-plugin/scripts/sdlc.py:171,190-206` | `_gh_pr_lookup` is a justified split; `pick_merged` is reused. |
| 4 | nit | plan.md Risks, `plugins/jb-sdlc-plugin/scripts/sdlc.py:1236-1245` | Runtime bounded; no change needed. |
| 5 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:222-236` | Keep the fetch out of `conformance_gate`. |
| 6 | nit | plan.md Approach | Routing and lane choice acceptable; no rule can be dropped without failing a must-fix item. |
Seat verdict: APPROVE

### Judge
Judge verdict: REVISE
Must-fix:
- C1 plugins/jb-sdlc-plugin/scripts/sdlc.py:157-161 the merge test setup is wrong: `_base_ref` prefers `origin/<base>` and the Repo fixture pushes main (plugins/jb-sdlc-plugin/tests/test_sdlc.py:90-91). Make the commit on the feature branch, merge it into main, then `git push origin main`; name the no-own-commits setup (a branch from `sdlc.py new` with only the `branch: Created` reflog entry, sdlc.py:209-219).
- A1 plugins/jb-sdlc-plugin/scripts/sdlc.py:420-423 strip backticks only for AC-id parsing; match the Test cell raw against `EVIDENCE_REF`; add a ParseTest case for a backticked class-only cell.
- A2 docs/sdlc/2026-12-11-ai-dlc-part-c-conformance-coordinated-ship-and-d/spec.md:48 `pr-body` prints `conformance: not run` without a stored run and does not refuse; list the accepted-deviation lines in what `pr-body` prints and the ship check compares; add a PrBodyTest.
- D1 plugins/jb-sdlc-plugin/hooks/gate.py:131 drop `sha256` and `at` from `conformance_run`, the sha256 check and `test_hand_edited_file_refused`; keep the gate.py edit refusal.
- B1 plugins/jb-sdlc-plugin/scripts/sdlc.py:1312 the `--accept` history event reads `accepted N files` without the words; the sentinel test scans `history` too.
- C2 plan.md Risks: say "16 review call sites plus 4 ship call sites".
- C3 plan.md AC5 row: prove no `gh` call by running `cmd_approve` in-process with `sdlc._gh_pr_lookup` patched to raise.
- A3 plan.md Risks: `merge_state` doesn't fetch, so an unfetched merge shows through `gh` or as `unknown`; no `refresh_remote` in `cmd_status`.
Dropped (uncited):
- none

## Round 3 (delta)

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md AC5 row, `plugins/jb-sdlc-plugin/scripts/sdlc.py:157-161`, `plugins/jb-sdlc-plugin/tests/test_sdlc.py:90-91` | Merge containment setup resolved (commit, merge into main, push origin main). |
| 2 | nit | plan.md:25, `plugins/jb-sdlc-plugin/scripts/sdlc.py:420-423` | Raw Test-cell matching resolved; the backticked class-only test is in the AC1 row. |
| 3 | nit | plan.md:32 | `pr-body` prints `conformance: not run` without a stored run; accepted-deviation names are in the compared lines; resolved. |
| 4 | nit | plan.md:29, `plugins/jb-sdlc-plugin/hooks/gate.py:131` | `conformance_run` is `{head, gaps}`; the edit refusal stays; resolved. |
| 5 | nit | plan.md:30 | History event reads `accepted N files`; sentinel test renamed; resolved. |
| 6 | nit | plan.md Risks | Call-site wording and the no-gh in-process proof resolved. |
| 7 | nit | plan.md Risks | The no-fetch note resolved. |
| 8 | nit | `python3 sdlc.py council diff plan` | No new problem; consistent with spec AC2 and AC4. |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:31, `plugins/jb-sdlc-plugin/hooks/gate.py:131` | The gate decides from the stored head and gaps plus a recomputation; a hand-edited file cannot change the outcome. |
| 2 | nit | plan.md:30, `plugins/jb-sdlc-plugin/scripts/sdlc.py:1296` | The history event carries a count only; the words stay in `deviations.note`. |
| 3 | nit | plan.md:31 | `conformance: not run` carries no data and does not refuse; legacy features are exempt. |
| 4 | nit | plan.md:32 | The PR body shows repo-relative accepted file names, never the words; the absolute-path and sentinel tests should also scan the deviation lines. |
Seat verdict: APPROVE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:104, `plugins/jb-sdlc-plugin/tests/test_sdlc.py:85-95` | Containment setup resolved against `_base_ref`. |
| 2 | nit | plan.md:104, `plugins/jb-sdlc-plugin/scripts/sdlc.py:209-219` | The real reflog entry is `branch: Created from HEAD`, not `branch: Created`; wording only. |
| 3 | nit | plan.md:25 | Backticked class-only cell test present. |
| 4 | nit | plan.md:104 | No-gh proof is in-process with `_gh_pr_lookup` patched to raise. |
| 5 | nit | plan.md:100 | Make the sentinel test assert the exact string `accepted N files` so a dropped event is caught. |
| 6 | nit | plan.md:100 | Dropping `test_hand_edited_file_refused` leaves nothing untested. |
| 7 | nit | plan.md:102-103 | `test_conformance_not_run_line_without_stored_run` and `test_missing_accepted_deviation_line_refused` map to AC3 and AC4. |
| 8 | nit | plan.md:99-105 | AC1 to AC7 each still map to named tests. |
| 9 | nit | plan.md:119-120 | Risks wording matches the call-site counts and states `merge_state` does not fetch. |
Seat verdict: APPROVE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:30 | Deviations still store an unused `at`; can be dropped at no cost. |
| 2 | nit | plan.md:100-104 | The three added tests each map to a must-fix item; net neutral after removing one. |
| 3 | nit | plan.md:28, 31 | `conformance_run` is `{head, gaps}`; the gate is simpler. |
| 4 | nit | plan.md:32, 34 | The new behaviours are required by the judge's A2; design didn't grow. |
| 5 | nit | plan.md:119 | The no-fetch risk is a one-line note, not code. |
Seat verdict: APPROVE
