# Plan: AI-DLC part C1: conformance, generated PR body, merged marker

## Evidence
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1065-1081`: `council_gate` binds the review verdict to a head stored in tamper-checked `state.json` (`:1517`) and to `git diff --quiet <head> HEAD -- . ':!docs/sdlc'` plus `code_dirty`; conformance reuses this binding.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:393-411`, `:427-445`: `sections()` and `check_content` parse plan.md and spec.md sections; `check_content` only requires `## Acceptance criteria` to be non-empty. `EVIDENCE_REF` (`:420-424`) already recognises a path, `file.ext` or a backticked command.
- `docs/sdlc/2026-11-29-sdlc-plugin-readme-diagrams-and-publish-wording/plan.md:53` (`AC2–AC4`) and `docs/sdlc/2026-11-29-follow-ups-email-defaults-gate-gh-release-doc-an/plan.md:77` (`AC3, AC4`): real plans use ranges and lists in the AC cell; `plugins/jb-sdlc-plugin/tests/test_sdlc.py:28` has a 2-column Test plan.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1208`: `cmd_new` sets `"council": True`; `:1267`, `:1274` read it. A `"conformance": True` flag gives the same "older features unaffected" rule.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:60-68`: `git()` returns None on any failure; `:157-161`: `_base_ref` returns None with no base. Both must refuse, never read as "no changed files" (`council_gate` fails closed at `:1078`).
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1274-1291`: review gate and the `pr.md` ship check in `cmd_approve`; `:1302` prints `_status` after approve; `:1218-1245`: `_status` and `cmd_status` (the no-feature path lists the last five).
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:924-932`: `phase()` returns `done` for abandoned features too (`cmd_abandon` sets the flag, `:1419`); `:189-219`: `_merged_pr` returns None for "not merged", timeouts and bad JSON alike; `_had_own_commits` guards a branch with no commits of its own, as `check_branch` does at `:259`.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:647-673`: `_sum` and `ledger_totals` give per-phase tokens, with `cost_usd` None when unknown (the `null` AC3 asks for).
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1512-1517`: the plan verdict stores `sha256`, the review verdict `head`; no code formats text for a PR.
- `plugins/jb-sdlc-plugin/hooks/gate.py:131`: edit tools are refused on `state.json` and `vault/`; `conformance.md` is added.
- `plugins/jb-sdlc-plugin/skills/sdlc-ship/SKILL.md:27-34`: ship bumps the version (a code file) before `pr.md` is written, so `pr-body` must read the stored conformance result, not recompute.
- `plugins/jb-sdlc-plugin/skills/sdlc-plan/SKILL.md:113-127`: the Changes table template; it gains one line asking for repo-root-relative paths.
- `grep -c 'approve review\|"approve", "review"\|approve("review"'` gives 11 in `tests/test_council.py` and 6 in `tests/test_sdlc.py` (one is the `cli()` fixture's own condition at `:68`); ship call sites are `test_sdlc.py:140,142,758,1072`. `tests/test_sdlc.py:38-70` holds `council_fixture`; the file imports no `sdlc` module today.
- `plugins/jb-sdlc-plugin/tests/test_council.py:56` and `tests/test_vault.py:312` contain the literal `sdlc-reviewer`; `ls plugins/jb-sdlc-plugin/docs` fails, so no `docs/sdlc` filter applies inside the plugin.
- `plugins/jb-sdlc-plugin/tests/test_vault.py:106`, `:113`: pin the route set and agent-frontmatter parity. `plugins/jb-sdlc-plugin/githooks/githook.py:92`: hooks read `sdlc.phase(f) != "done"`, so `phase()` is unchanged.

## Approach
New code lives in `scripts/sdlc.py` (the hub every hook imports), gated by a `"conformance": True` flag set in `cmd_new`.

- **Analysis (`analyze_conformance`, raises `ConformanceError`):**
  - ACs come from `## Acceptance criteria` in spec.md (full) or plan.md (lite): bullets starting `AC<n>`. Zero ids is a gap.
  - Test plan rows come from plan.md's `## Test plan`: any column count; skip header and separator rows; strip backticks from the AC-id cell only; expand ranges (`AC2–AC4`, `AC2-AC4`) and lists (`AC2, AC5`); match ids on word boundaries so AC1 never matches AC10. An AC is mapped by the first row naming it whose second cell, matched raw (backticks kept), matches `EVIDENCE_REF` and isn't a placeholder (`TBD`, `TODO`, `n/a`, `none`, `-`).
  - Changed files come from `git diff --name-only --no-renames -z <base-ref>...HEAD -- . ':!docs/sdlc'`; a None base ref or failed diff raises `ConformanceError`, and the message says so.
  - Plan rows come from `## Changes` first cells: backticked tokens, else the cell text minus `(new)`-style suffixes; paths are repo-root-relative. A token matches by exact path or, with a trailing `/`, by directory prefix with at least two segments; no globs. A missing or empty Changes section makes every changed file unplanned.
  - Gaps are `AC<n>: no mapped test`, `no AC ids in <file>` and `unplanned: <path>`.
- **`sdlc.py conformance`:** calls `refresh_remote`, runs the analysis, writes `conformance.md` (title, short head, AC table, file table, accepted files as "accepted by user", `## Gaps`), and stores `conformance_run = {head, gaps}` in `state.json`. The head is `git rev-parse HEAD`, validated against `^[0-9a-f]{40}$`. It prints the gaps.
- **`conformance --accept "<words>"`:** refuses empty or whitespace words, refuses if nothing is unplanned, never covers an unmapped AC. It stores `{files, note, at}` in `state.json` `deviations` (the words live only there), adds a history event reading `accepted N files` (never the words), prints the waived files and regenerates the file in the same run. `conformance.md` and the PR body show file names and "accepted by user" only.
- **Review gate (`conformance_gate`):** for flagged features, `approve review` refuses unless `conformance_run` exists, `conformance.md` exists, the recorded head is valid and the code is unchanged since it (`code_dirty` or `git diff --quiet <head> HEAD -- . ':!docs/sdlc'`; only a validated hex head reaches git), the stored gaps minus accepted deviations are empty, and a fresh recomputation minus accepted deviations is empty. A failed analysis refuses. It runs after the council check, so the council's `--note` escalation message still comes first.
- **`pr-body`:** prints `## Council and cost`: one line per recorded council verdict (verdict, round, track, then `plan sha256 <8>` or `head <8>`), one conformance line read from the stored `conformance_run` (never recomputed; ship bumps the version first) with the accepted-deviation file names, or `conformance: not run` when there is no stored run (it does not refuse), then a per-phase table of tokens and cost from `ledger_totals`, `null` where the ledger has no figure. Phase keys only: no agent names, branch names or absolute paths. `--write` replaces that section in `pr.md`, appends it, or creates `pr.md`, and refuses a symlinked `pr.md`.
- **Ship gate:** for flagged features, `approve ship` also refuses unless `pr.md` has the heading and contains every council, conformance and accepted-deviation line `pr-body` prints now; the cost table is not compared.
- **Merge marker (`merge_state`):** returns None unless `approval_valid(s, "ship")` and the feature is not abandoned. Order: (1) the branch ref and base ref exist, `_had_own_commits` holds and the branch tip is an ancestor of the base ref: `merged` (local, no `gh`; merge-commit merges show no number); (2) a new `_gh_pr_lookup(root, branch)` (the `gh pr list` call split out of `_merged_pr`, which keeps its behaviour for `check_branch`) returns None when `gh` is unusable, a timeout, a failure or bad JSON: `unknown`; otherwise `pick_merged` gives `merged #N`, else `awaiting`. A deleted branch ref or a missing base ref skips step 1. `_status` takes `merge=False`; only `cmd_status` passes True. Hooks and `approve` never call it.
- **Retire:** delete `agents/sdlc-reviewer.md` and the two routes; the tests build the name from parts so the repo has no literal reference left.

One build lane (the sdlc.py hub touches every step), on the `route builder` default, never Opus. Rejected: a conformance seat lens (user decision); an exact `pr.md` comparison, which could never hold since the ledger changes after any agent turn; `fnmatch` globs (the judge and seat D: match-all rows).

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart TD
    subgraph SC["plugins/jb-sdlc-plugin/scripts"]
        SD["sdlc.py"]:::changed --> AN["analyze_conformance + cmd_conformance"]:::new
        SD --> CG["conformance_gate in cmd_approve"]:::risk
        SD --> PB["pr-body + ship check"]:::new
        SD --> MS["merge_state + _gh_pr_lookup"]:::new
        SD --> RT["ROUTES: two roles removed"]:::changed
    end
    GT["hooks/gate.py: conformance.md protected"]:::changed
    subgraph DOC["skills, agents, README"]
        SK["sdlc, sdlc-plan, sdlc-review, sdlc-ship SKILL.md"]:::changed
        AG["agents/sdlc-reviewer.md deleted"]:::risk
        RM["README.md"]:::changed
    end
    EXT[("git diff, gh pr list")]:::external
    AN --> EXT
    MS --> EXT
    T1["tests/test_conformance.py"]:::test -.-> AN
    T1 -.-> CG
    T1 -.-> PB
    T1 -.-> MS
    T2["tests: test_sdlc fixture, test_vault routes, test_council"]:::test -.-> SD
    classDef new fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef external fill:#F3F4F6,stroke:#6B7280,color:#111827,stroke-dasharray:4 3
    classDef risk fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef test fill:#F3E8FF,stroke:#9333EA,color:#581C87
```

## Changes
| File | Change |
|---|---|
| `plugins/jb-sdlc-plugin/scripts/sdlc.py` | Flag in `cmd_new`; `analyze_conformance`, `cmd_conformance` (+ `--accept`), `conformance_gate`; `pr-body`, ship check; `_gh_pr_lookup`, `merge_state`, `status` field; drop two routes; argparse entries |
| `plugins/jb-sdlc-plugin/hooks/gate.py` | Refuse edit tools on `conformance.md` |
| `plugins/jb-sdlc-plugin/agents/sdlc-reviewer.md` | Delete |
| `plugins/jb-sdlc-plugin/skills/sdlc/SKILL.md` | Remove `reviewer` and `conformance` from the route list |
| `plugins/jb-sdlc-plugin/skills/sdlc-plan/SKILL.md` | Changes template: one repo-root-relative path per row, one AC list format |
| `plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md` | New step: run `sdlc.py conformance` after the council; resolve gaps or `--accept` with the user's words |
| `plugins/jb-sdlc-plugin/skills/sdlc-ship/SKILL.md` | Step 4: run `pr-body --write`; step 6 unchanged |
| `plugins/jb-sdlc-plugin/README.md` | Document the commands, gates and `merge` field; remove the reviewer rows; update the Roadmap |
| `plugins/jb-sdlc-plugin/tests/test_conformance.py` | New: parse, generate, accept, gate, PR body, ship check, merge, retire, docs, flow |
| `plugins/jb-sdlc-plugin/tests/test_sdlc.py` | `sdlc` import and `cli()` conformance fixture; gate test for `conformance.md` edits |
| `plugins/jb-sdlc-plugin/tests/test_vault.py` | Route set and parity without the two roles; `:312` agent name |
| `plugins/jb-sdlc-plugin/tests/test_council.py` | `:56` builds the agent name from parts (required, not optional) |

## Steps
Lane 0 (single lane, sequential; every step leaves the suite green):
1. Write failing tests `test_conformance.py::GenerateTest::test_cmd_new_sets_flag` and a fixture self-test, then set the flag in `cmd_new` and add the `cli()` fixture in `test_sdlc.py`: add the `sdlc` import and `sys.path` line, tolerate a failed `new` (`check=False` callers), find the feature dir as `council_fixture` does, clear the flag with `sdlc.load` and `sdlc.save` unless `SDLC_TEST_KEEP_CONFORMANCE` is set in `os.environ`. (verify: `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q 2>&1 | tail -n 5`)
2. Write failing `ParseTest`, `GenerateTest`, `AcceptTest`, then add `analyze_conformance`, `cmd_conformance`, `--accept` and the argparse entry. (verify: `cd plugins/jb-sdlc-plugin/tests && python3 -m unittest test_conformance -q`)
3. Write failing `GateTest`, then add `conformance_gate`, its call in `cmd_approve` and the `gate.py` refusal (plus the `test_sdlc.py` gate test). (verify: `test_conformance`, `test_sdlc.TestDriftAndState`, `test_council.GateTest`)
4. Write failing `PrBodyTest`, `ShipGateTest`, then add `pr-body`, `--write` and the ship check. (verify: `test_conformance`)
5. Write failing `MergeTest`, then split out `_gh_pr_lookup`, add `merge_state` and the `status` field. (verify: `test_conformance`, `test_vault.StatusTest`, `test_sdlc.TestBranchGate`)
6. Write failing `RetireTest`, then delete the agent and the two routes and update `test_vault.py` and `test_council.py:56`. (verify: the full suite)
7. Update the four skills and the README, then `DocsTest`. (verify: `test_council.DocsTest`, `test_sdlc.TestDiagrams`)
8. Add `FlowTest` (flag kept: new, plan, build, council, conformance, review, `pr-body --write`, ship) and run the full Verification.

## Test plan
| AC | Test (file::name) | Kind |
|---|---|---|
| AC1 | `ParseTest`: `test_ac_ids_from_spec_and_lite_plan`, `test_ac1_does_not_match_ac10`, `test_ranges_and_lists_expand`, `test_two_and_three_column_test_plan`, `test_placeholder_cells_are_not_tests`, `test_backticked_class_only_test_cell_is_mapped`, `test_first_mapped_row_wins`, `test_changes_backticks_and_new_suffix`, `test_prefix_needs_two_segments_and_no_globs`, `test_missing_changes_makes_all_unplanned`, `test_zero_acs_is_a_gap`. `GenerateTest`: `test_writes_tables_and_stores_head_and_gaps`, `test_deleted_and_renamed_files_listed`, `test_no_base_ref_refuses`, `test_failed_diff_refuses`, `test_cmd_new_sets_flag` | unit |
| AC2 | `AcceptTest`: `test_empty_words_refused`, `test_covers_only_current_unplanned_and_prints_them`, `test_words_never_reach_markdown_pr_body_or_history` (sentinel), `test_unmapped_ac_cannot_be_accepted`, `test_regenerates_file`, `test_nothing_to_accept`. `GateTest`: `test_missing_file_refused`, `test_code_commit_after_generation_refused`, `test_docs_only_commit_keeps_binding`, `test_stored_gaps_refuse_even_after_plan_fix`, `test_malicious_head_in_state_refused`, `test_legacy_feature_unaffected`, `test_council_note_error_comes_first`. `test_sdlc.py::TestDriftAndState::test_conformance_md_is_not_editable` | unit |
| AC3 | `PrBodyTest`: `test_council_and_conformance_lines`, `test_cost_is_null_where_no_figure`, `test_conformance_not_run_line_without_stored_run`, `test_sentinel_text_absent`, `test_no_absolute_paths_or_agent_keys`, `test_plan_line_uses_short_sha256`, `test_write_replaces_appends_and_creates`, `test_write_refuses_symlink` | unit |
| AC4 | `ShipGateTest`: `test_heading_only_refused`, `test_stale_council_line_refused`, `test_missing_conformance_line_refused`, `test_missing_accepted_deviation_line_refused`, `test_cost_change_after_write_still_passes`, `test_legacy_unaffected`; `DocsTest::test_skills_and_readme_describe_commands` | unit |
| AC5 | `MergeTest` (in-process; `_gh_pr_lookup` mocked and `SDLC_NO_GH` patched in `os.environ`; the containment case commits on the feature branch, merges it into `main`, then `git push origin main`, because `_base_ref` prefers `origin/main`; the no-own-commits case is a branch from `sdlc.py new` whose reflog holds only `branch: Created`): `test_pr_number_via_lookup`, `test_contained_with_own_commits_is_merged`, `test_branch_without_own_commits_is_not_merged`, `test_awaiting`, `test_unknown_on_lookup_failure`, `test_unknown_without_gh`, `test_deleted_branch_ref_uses_lookup`, `test_abandoned_has_no_merge`, `test_approve_output_has_no_merge_and_no_gh_call` (runs `cmd_approve` in-process with `sdlc._gh_pr_lookup` patched to raise), `test_status_queries_only_done_features` | unit |
| AC6 | `RetireTest`: `test_roles_and_agent_removed`, `test_no_references_left` (name built from parts); `test_vault.py::RouteTest` (updated) | unit |
| AC7 | full suite; `RetireTest::test_stdlib_only` (AST scan of `scripts/` and `hooks/` against `sys.stdlib_module_names`); `FlowTest::test_full_happy_path_with_flag_kept` | unit + regression |

## Verification
Run from the repo root.
- Full suite: `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q 2>&1 | tail -n 5` (about 3 to 4 minutes).
- `python3 plugins/jb-sdlc-plugin/scripts/sdlc.py check-diagrams plugins/jb-sdlc-plugin/README.md`
- `grep -rn "sdlc-reviewer" plugins/jb-sdlc-plugin` prints nothing.
- Manual, not gating: `claude plugin validate plugins/jb-sdlc-plugin`.

## Risks & rollback
- **Strictness:** a loose Changes table blocks review. Mitigations: `--accept` for unplanned files, a message naming them, and the sdlc-plan template line. Features created before this version are exempt.
- **The gate isn't live for this feature:** its own review runs under the installed 0.5.0 script, so only the unit tests exercise it until the plugin is updated.
- **`status` latency:** up to five `gh` calls of 4 seconds for unmerged done features; local containment short-circuits merged ones. `SDLC_NO_GH=1` skips them. Merge-commit merges show `merged` without a PR number.
- **No fetch in `status`:** `merge_state` doesn't fetch, so a merge not yet fetched shows through `gh` or as `unknown`; `refresh_remote` is left out of `cmd_status` for latency.
- **Test fixture:** clearing the flag in `cli()` hides the gate from the 16 existing review call sites plus 4 ship call sites by design; `test_conformance.py` keeps the flag and exercises the real gates, including one end-to-end flow.
- **Rollback:** revert the commit; the new state keys (`conformance`, `conformance_run`, `deviations`) are ignored by older code.

## Decisions
- Who produces conformance.md? → Script generates it; the review gate refuses gaps; `reviewer`, `conformance` and `sdlc-reviewer` are removed.
- What does done after merge mean? → A `merge` marker in `status`; `phase` unchanged.
- How far on push and PR? → A generated PR body (`pr-body`, `--write`); the ship skill still runs the plain push and PR behind your prompt.
- One spec or two? → Split; this is C1.
- What if a changed file isn't in the plan? → "Refuse, plus accept with your words": AC2 was amended, with the words kept in `state.json` only.
- Spec change after council round 1? → "Approve both changes (Recommended)": AC2 `--accept` clause; AC4 compares the council, conformance and deviation lines, not cost lines. AC3 stays: `null` where the ledger has no figure.
- Lanes, model and version? → One lane on the `route builder` default (not Opus); the plugin goes to 0.6.0 in the ship phase.

## Open questions
None
