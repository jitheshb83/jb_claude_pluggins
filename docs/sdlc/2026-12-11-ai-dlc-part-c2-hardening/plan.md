# Plan: AI-DLC part C2: hardening

## Evidence
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:441-444`: `EVIDENCE_REF`; alt 1 `(?:[\w.-]+/)+[\w.-]+` is the bare `word/word` path; alt 2 `\b[\w-]+\.(?:CODE_EXT)\b(?::\d+)?` only knows the `CODE_EXT` whitelist (so `a/b.jsonl` and `a/x.diff` match only through alt 1 today). Uses: `:459`, `:753`, `:1052`, `:1070`, `:1192`, `:1404`; all use `.search`, so one valid token anywhere in a line passes it.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:58-67`: `git()` returns `stdout.strip()`; `:1229-1230`: the only `-z` caller (conformance file list).
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1297-1305`: `--accept` mutates `deviations` and `history` before `conformance.md` is written with no symlink check; `:1361-1363`: the `pr.md` check to copy.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:213-228`: `merge_state` (local containment first, then `gh`); `:188-204`: `_gh_pr_lookup` (`SDLC_NO_GH` returns None at `:190`); `:162-166`: `_branch_created` (None without a reflog); `:248-257`: fetch stamp in the git common dir (uses `dt.datetime.now()`); `:1473`: the only `merge_state` caller (`_status`, `merge=True` from `cmd_status` `:1490`); no gate reads it.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1345-1353`: `pr_ship_check`; `:1365`: the section-replace regex in `cmd_pr_body`; `:1536-1540`: called only when `conformance` is set.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1708-1723`: `council diff` (review excludes `docs/sdlc` via `:!{SDLC_DIR}` at `:1720`); `:581-584`: `ledger_dir`; `:1836`: its argparse line. `plugins/jb-sdlc-plugin/hooks/gate.py:120-122`: `path_block` refuses Edit/Write on `.git/sdlc-*` and `.git/sdlc-vault`; reads and shell redirects are not blocked.
- `plugins/jb-sdlc-plugin/tests/test_council.py:35-37`: seat tools assertion; `:98-101`: `write_round` appends; `:158-201`: round and re-record tests (`seed(seats=2, judges=1)` at `:183-190`); `:469-477`: `DiffTest`. `tests/test_conformance.py:456-462`: `test_write_refuses_symlink`; `:465-527`: `ShipGateTest`; `:528-640`: `MergeTest` mocks `_gh_pr_lookup` per test in a fresh repo.
- `plugins/jb-sdlc-plugin/references/council.md:105-119`: round rules; `README.md:362-367`: ledger privacy bullet; `README.md:491-501`: roadmap, C2 "planned"; `README.md:226-229`: `--accept` wording; `.claude-plugin/plugin.json:4`: version 0.6.0.
- `skills/sdlc-review/SKILL.md:65-66` and `:96`, `skills/sdlc/SKILL.md:53-54`: the no-gaps rule and the conformance sentence that are duplicated.
- `python3 -m pytest -q` in `plugins/jb-sdlc-plugin`: 324 passed, 1 skipped (4m11s) before any change.

## Approach
One sequential lane, test-first, every step keeps the suite green.
- `git(raw=True)` keeps whitespace for the `-z` caller.
- `conformance` refuses a symlinked `conformance.md` before `--accept` changes any state.
- `EVIDENCE_REF` final form (alt 1 deleted, two added):
  ```
  r"(?:[\w.-]+/)+[\w.-]*\w\.[A-Za-z]\w*(?::\d+)?"    # dir/file.ext[:line], any extension
  r"|(?:[\w.-]+/)+[\w.-]+:\d+"                        # dir/name:line, no extension
  r"|\b[\w-]+\.(?:" + CODE_EXT + r")\b(?::\d+)?"     # file.ext[:line], known extension
  r"|`[^`]+`|nothing existing"
  ```
  Rejected: `and/or`, `yes/no`, `scripts/`, `a/b/Dockerfile` (no line). Accepted by shape: `and/or:3`. `.search` is unchanged, so a line with one valid token passes.
- `pr_ship_check`, after its existing heading and staleness checks, strips the section with the `PR_HEADING` pattern (to the next `## ` or end) and requires one line that is not blank and does not start with `#`.
- Merge cache, in `merge_state`. Order: local containment, then (skipped entirely when `SDLC_NO_GH` is set, which only disables the cache and `gh`, so a contained branch is still `merged`) the cache, then `gh`. File `<git-common-dir>/sdlc-merge-cache.json` (the `sdlc-` prefix keeps it gated), key `<feature dir>|<branch>|<_branch_created>`, value `{state, at}`. `merged #N` kept for good, `awaiting` for `MERGE_TTL = 120` s, `unknown` never; nothing cached when `_branch_created` is None. A read is a hit only if the JSON is a dict, `state` is a str and `at` is a finite number with `0 <= now - at <= TTL` (`merged #N` ignores the TTL but needs a finite `at`); anything else is a miss. A write goes to a `tempfile.mkstemp` file in the git common dir, then `os.replace`, cleans up and never raises. The clock seam is `sdlc._merge_clock()` (returns `time.time()`), patched in tests; `_branch_created` is patched too, because it has whole-second resolution.
- `council diff review --write` (review only; plan seats Read `plan.md`, and plan delta rounds pass `council diff plan` inline): writes the diff to `<ledger>/council/review-input.diff` and prints the path. The `council/` dir is created or chmod-ed 0700; the file is opened with `O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW` mode 0600 then `fchmod`; a symlinked dir or file is refused. After a recorded round it diffs `<head>..HEAD`; before one it resolves the base with `_base_ref` (exit with a message if none resolves) and diffs `<base>...HEAD`, both with `-- . :!docs/sdlc`; a git timeout exits with a message like the existing delta path. `council diff plan --write` is refused with a message. The coordinator captures the path and saves test output next to it with a shell redirect (the edit tools are blocked there): `P=$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" council diff review --write)`, then `umask 077; <test cmd> 2>&1 | tail -n 200 > "$(dirname "$P")/review-tests.txt"`. Seats `Read` both files; if a file is missing they report that, not invent findings.
- Docs and agent: seat tools `Read, Grep, Glob`, citations only `path:line` or a command shown in the brief; round-3 re-record (replace the `## Round 3` section in place, fresh seat runs needed, a judge REVISE escalates); README Privacy bullet gets the one stated exception (the seat-input and test-output files: code and test output, local under `.git`, overwritten each round, never committed, no finance figures in test output); dedupe and re-wrap; roadmap C2 shipped; version 0.6.1.

Rejected alternatives: parallel `gh` lookups (no cache, about 4 s per call) and doc-only seat input paths (untested recipe).

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart TD
    subgraph SC["plugins/jb-sdlc-plugin/scripts"]
        SD["sdlc.py"]:::changed --> EV["EVIDENCE_REF stricter"]:::risk
        SD --> MC["merge_state cache"]:::new
        SD --> CW["council diff review --write"]:::new
        SD --> PS["pr_ship_check text rule"]:::changed
        SD --> GI["git raw flag + conformance symlink check"]:::changed
    end
    subgraph DOC["agents, references, skills, README"]
        SE["agents/sdlc-seat.md: no Bash"]:::risk
        CM["references/council.md, 4 SKILL.md, README.md"]:::changed
    end
    EXT[("gh pr list, git diff, .git ledger dir")]:::external
    MC --> EXT
    CW --> EXT
    T1["tests: test_council, test_conformance, test_sdlc"]:::test -.-> SD
    T1 -.-> SE
    T1 -.-> CM
    classDef new fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef external fill:#F3F4F6,stroke:#6B7280,color:#111827,stroke-dasharray:4 3
    classDef risk fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef test fill:#F3E8FF,stroke:#9333EA,color:#581C87
```

## Changes
| File | Change |
|---|---|
| `plugins/jb-sdlc-plugin/scripts/sdlc.py` | `git(raw=)`, conformance symlink check, `EVIDENCE_REF`, merge cache, `pr_ship_check`, `council diff --write` |
| `plugins/jb-sdlc-plugin/agents/sdlc-seat.md` | tools `Read, Grep, Glob`; read the saved input files; cite only `path:line` or a command shown in the brief |
| `plugins/jb-sdlc-plugin/references/council.md` | round-3 re-record rule; seat input files; strict citations |
| `plugins/jb-sdlc-plugin/skills/sdlc/SKILL.md` | trim the coordinator bullet |
| `plugins/jb-sdlc-plugin/skills/sdlc-plan/SKILL.md` | plan seats Read `plan.md`; delta rounds pass the diff inline |
| `plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md` | `--write`, the test-output redirect, brief seats with both paths; no-gaps rule once |
| `plugins/jb-sdlc-plugin/skills/sdlc-ship/SKILL.md` | re-wrap step 4 |
| `plugins/jb-sdlc-plugin/README.md` | council section, Privacy bullet exception, `--accept` warning, trimmed conformance section, commands table, roadmap |
| `plugins/jb-sdlc-plugin/.claude-plugin/plugin.json` | version 0.6.1 |
| `plugins/jb-sdlc-plugin/tests/test_council.py` | seat tools, round-3 re-record, `--write`, council-row citation, docs checks |
| `plugins/jb-sdlc-plugin/tests/test_conformance.py` | symlink, leading-space file, merge cache, skeleton `pr.md`, docs checks |
| `plugins/jb-sdlc-plugin/tests/test_sdlc.py` | `EvidenceRefTest`; any fixture the suite shows relied on the loose form |

## Steps
Lane 0 (sequential, one builder; files: the Changes table). Names below carry the `-k` token.
1. Red then green: `git(raw=True)` keeps a leading space in a `-z` name, and `conformance` refuses a symlinked `conformance.md` with state unchanged (verify: `-k "leading_space or symlink"`).
2. Red then green: `EVIDENCE_REF` per the Approach, then run the suite and fix any fixture that relied on the loose form (verify: `-k evidence_ref`, then the full suite).
3. Red then green: `pr_ship_check` text rule (verify: `-k skeleton`).
4. Red then green: merge cache, the eight tests in the Test plan (verify: `-k merge_cache`).
5. Red then green: `council diff review --write` (verify: `-k diff_write`).
6. Characterization test for round-3 re-record; then docs and agent: seat tools, `council.md`, the four skills, README (council, Privacy, `--accept`, commands, trimmed conformance, roadmap), 0.6.1; the docs tests assert the needles in the Test plan (verify: `-k "rerecord or Docs or Agents"`).
7. Full suite and `claude plugin validate`.

## Test plan
| AC | Test (file::name) | Kind |
|---|---|---|
| AC1 | `tests/test_council.py::RecordTest.test_rerecord_round_three_after_approve_and_no_round_four` (characterization: re-seed with `seed(seats=2, judges=1)`, rewrite `## Round 3` in place, assert APPROVE accepted, round 4 refused, a judge REVISE re-record gives `ESCALATED`); `tests/test_council.py::DocsTest.test_round_three_rerecord_documented` (council.md and README contain "re-record round 3" and "no round 4") | unit, docs |
| AC2 | `tests/test_sdlc.py::EvidenceRefTest.test_evidence_ref_accepts` (`app.py:1`, `a/b.py`, `a/b.jsonl`, `a/review-input.diff`, `x/y.csv`, `dir/name:3`, `and/or:3`, `` `cmd` ``, `nothing existing`, `yes/no, see app.py`) and `test_evidence_ref_rejects` (`and/or`, `yes/no`, `scripts/`, `a/b/Dockerfile`, plain words); `tests/test_council.py::RecordTest.test_evidence_ref_loose_citation_refused` (an important row citing `and/or` is refused by `council record`) | unit |
| AC3 | `tests/test_council.py::AgentsTest.test_seat_judge_routes_and_lenses` (tools `Read, Grep, Glob`); `tests/test_council.py::DocsTest.test_seat_input_files_documented`: the seat prompt has no "Bash" and no "a `command` you ran"; `skills/sdlc-review/SKILL.md` and `references/council.md` each contain the literal strings `council diff review --write`, `> "$(dirname "$P")/review-tests.txt"` and `umask 077`; `tests/test_council.py::DiffWriteTest.test_diff_write_saves_file_and_prints_path` (path under `.git/sdlc-vault/.../council/`, not `docs/`, file 0600, dir 0700), `test_diff_write_round_one_uses_base_without_docs_sdlc` (also: unresolvable base exits with a message), `test_diff_write_overwrites_each_round`, `test_diff_write_refuses_plan_and_symlinks` | unit, docs |
| AC4 | `tests/test_conformance.py::MergeTest`: `test_merge_cache_second_status_makes_no_gh_call` (also `state.json` unchanged), `test_merge_cache_merged_persists`, `test_merge_cache_awaiting_expires_after_ttl` (patches `sdlc._merge_clock`; also a future `at` is a miss, and a local merge beats a cached `awaiting`), `test_merge_cache_unknown_not_cached`, `test_merge_cache_no_gh_env_skips_cache` (a contained branch stays `merged`, a cached `merged #N` is not served), `test_merge_cache_key_misses` (patches `_branch_created`: recreated branch misses, `None` is not cached, another feature dir with the same branch misses), `test_merge_cache_corrupt_file_is_a_miss`, `test_merge_cache_write_failure_is_not_fatal` | unit |
| AC5 | `tests/test_conformance.py::GenerateTest.test_symlinked_conformance_refused` (target untouched, `conformance_run` unset, `--accept` not recorded); `GenerateTest.test_leading_space_file_listed` (a file named ` x.py` is listed exactly); `tests/test_conformance.py::DocsTest.test_c2_docs_needles`: `skills/sdlc/SKILL.md` does not contain "`approve review` refuses gaps"; README contains the sentence "Your words are stored in the committed `state.json`, so never put private data in them." inside the `--accept` paragraph; the README conformance section no longer contains "one row per file changed outside `docs/sdlc/`" (its three-bullet list is replaced by one sentence pointing at the file's own headings) | unit, docs |
| AC6 | `tests/test_conformance.py::ShipGateTest.test_ship_refuses_skeleton_pr_md`: write `pr.md` as `## Summary` only, run `pr-body --write`, then `approve ship`; assert refusal with "pr.md has no description text outside '## Council and cost'"; a body `## Summary` plus `- did it` passes, and a heading-only description followed by `## Notes` and a text line passes | unit |
| AC7 | `tests/test_conformance.py::DocsTest.test_c2_docs_needles`: README Privacy bullet contains "The one exception is the seat input files" and README contains "**C2: hardening** (0.6.1, shipped)"; full suite; `grep '"version"' plugins/jb-sdlc-plugin/.claude-plugin/plugin.json` shows 0.6.1 | unit, suite |

## Verification
- From `plugins/jb-sdlc-plugin`: `python3 -m pytest -q`
- From the repo root: `claude plugin validate plugins/jb-sdlc-plugin`
- From the repo root: `python3 plugins/jb-sdlc-plugin/scripts/sdlc.py council diff review --write` prints a path under `.git/sdlc-vault/`, and the Read tool opens it (the gate blocks writes, not reads).
- `status` call count is asserted by the merge cache tests (call count of the patched `_gh_pr_lookup`), not by timing.
- The installed plugin cache is 0.5.0, so a Bash-less seat can't be exercised in this session; the first review council after the plugin updates is the live check.

## Risks & rollback
- Stricter `EVIDENCE_REF` can refuse evidence that passes today: only new approvals are checked, so approved artifacts are unaffected. Rollback is one regex.
- A stale `awaiting` for up to 120 s after a merge: acceptable; local-containment `merged` is checked before the cache. A permanent `merged #N` can go stale if a new PR is later opened from the same branch incarnation: acceptable, display only, no gate reads it.
- The seat input files hold code and test output under `.git`, never committed, overwritten each round; the README Privacy bullet states this as the one exception.
- Seats rely on the coordinator's files; a missing file makes a seat report it.

## Decisions
- N-2: document or add a round 4? → Document the default (re-record round 3).
- How far does the stricter `EVIDENCE_REF` reach? → "Everywhere (Recommended)".
- How do seats get the diff and test output? → "File in the ledger dir (Recommended)", with the helper: "Add `council diff --write` (Recommended)". Council round 1 narrowed it to review only, with a redirect for test output.
- How is `status` latency fixed? → "Cache file with TTL (Recommended)", `awaiting` TTL 120 s.
- Should `pr_ship_check` require description text? → "Yes, include it (Recommended)".
- AC3 says the sdlc-plan skill also tells the coordinator to save the diff. → Deviation, for the user to accept at plan approval: plan seats Read `plan.md` directly and plan delta rounds pass `council diff plan` inline, so only the review phase gets `--write`.
- Lanes → one sequential lane: every item shares `sdlc.py`, the README or the same tests.

## Open questions
None
