# Council: plan

## Round 1

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plan.md:62-63, plugins/jb-sdlc-plugin/scripts/sdlc.py:441-444 | Alt 2 only knows the CODE_EXT whitelist, so `a/b.jsonl`, `a/review-input.diff`, `x/y.csv` and `a/b/Dockerfile` return False after alt 1 is dropped; today alt 1 accepts them. The seat-input file is itself `<phase>-input.diff`. Add a generic `\.\w+` extension for dir-qualified paths or amend AC2 to "known code extension"; test `.jsonl` and `.diff`. |
| 2 | important | plan.md:66, plan.md:76, plugins/jb-sdlc-plugin/hooks/gate.py:121 | The test-output half of AC3 has no mechanism or path: `--write` saves only the diff, and the gate refuses Edit/Write under `.git/sdlc-vault`, so only a Bash redirect works. Define the file (for example `<ledger>/council/review-tests.txt`), say redirect-only in the skills, add a docs test. |
| 3 | important | plan.md:66, plugins/jb-sdlc-plugin/tests/test_council.py:469-477 | The review fallback to `<base>...HEAD` before any round has no AC behind it (AC3 puts round 1 on the coordinator), plan and review now differ, and `DiffTest` pins only the plan refusal. State it as an intentional extension and check the refusal message. |
| 4 | nit | plan.md:67, plugins/jb-sdlc-plugin/scripts/sdlc.py:1008-1010 | Re-recording round 3 must replace the `## Round 3` section in place (a second heading is refused), and needs fresh seat runs in the ledger; docs and the AC1 test must say so. |
| 5 | nit | plan.md:65, plugins/jb-sdlc-plugin/scripts/sdlc.py:213-228 | Cache order: `SDLC_NO_GH` check before any cache read, cache read after the local-containment check; corrupt or non-dict cache is a miss; writes atomic (temp file plus `os.replace`) or never fatal. |
| 6 | nit | plan.md:62, plugins/jb-sdlc-plugin/scripts/sdlc.py:1297-1305 | Put the `conformance.md` symlink refusal before `--accept` mutates `deviations` and `history`, not just before `write_text`. |
| 7 | nit | plan.md:63, `python3 -m pytest -q` | In a scratch copy with alt 1 reduced to `dir/x:line` the suite passes (324 passed, 1 skipped): no fixture needs changing, so step 2 is only new tests. |
| 8 | nit | plan.md:64, plugins/jb-sdlc-plugin/scripts/sdlc.py:1345-1353 | State that the non-heading check runs after the section and staleness checks, reuses the `PR_HEADING` strip pattern, and say whether a fenced line starting with `#` counts as a heading. |
| 9 | nit | plan.md:85, plugins/jb-sdlc-plugin/hooks/gate.py:120-122 | The smoke test should include one real seat run that Reads the file under `.git/sdlc-vault/...`, the new load-bearing assumption of removing Bash. |
Seat verdict: REVISE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plan.md:52, plan.md:66, plugins/jb-sdlc-plugin/hooks/gate.py:120-122 | Test output has no defined save path; only the diff gets `--write`, and the edit tools can't write there. Name the mechanism (stdin to `--write`, or an exact redirect) and pin it in a docs test. |
| 2 | important | plan.md:91, plugins/jb-sdlc-plugin/README.md:362-367, spec.md:59 | The spec's one stated exception to the ledger's metadata-only rule sits only in a Risks bullet: no Changes entry for the README Privacy bullet, no docs assertion. The exception should say the file holds code and test output, is local under `.git`, is overwritten each round, must not hold balances or loan figures, and whether it is removed at ship. |
| 3 | nit | plan.md:66, plugins/jb-sdlc-plugin/scripts/sdlc.py:581-584 | `--write` has no path-safety check: a symlinked `council/` dir or a symlinked `<phase>-input.diff` would be followed. Mirror the `pr.md` symlink check (`sdlc.py:1361-1363`), create the file mode 0600, add a test. |
| 4 | nit | plan.md:65, plugins/jb-sdlc-plugin/scripts/sdlc.py:248-257 | Name the cache `sdlc-merge-cache.json` (gate protects `.git/sdlc-*`, gate.py:121), validate JSON shape on read, treat corrupt JSON as a miss, write atomically, and test corrupt JSON. |
| 5 | nit | plan.md:65, plugins/jb-sdlc-plugin/scripts/sdlc.py:162-166 | `_branch_created` can return None; don't cache `merged #N` then, and assert `state.json` is unchanged after `status`. |
| 6 | nit | plan.md:66, plugins/jb-sdlc-plugin/scripts/sdlc.py:1714-1719 | The round-1 fallback diff needs the same `:!docs/sdlc` pathspec as the delta path, or it writes committed state, plan and vault notes into the seat file. |
Seat verdict: REVISE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | `python3 -m pytest -q --collect-only -k "merge_cache or diff_write"` | Steps 4 and 5 use `-k merge_cache` and `-k diff_write`, which collect 0 tests (no listed test or class name contains them), so a builder gets a silent no-op instead of a red. Rename tests to carry the token or change the `-k` strings; note `DiffWriteTest` and `EvidenceRefTest` are new classes. |
| 2 | important | plan.md:65, plugins/jb-sdlc-plugin/tests/test_conformance.py:528-640 | Step 4 promises six behaviours but AC4 gets two tests, one lumping several. Missing: `merged #N` persistence, `SDLC_NO_GH` not cached, key invalidation, cached `awaiting` not hiding a later local merge. No clock seam is named for the 120 s TTL. Split into one test per behaviour and name the seam. |
| 3 | important | plan.md:63, plugins/jb-sdlc-plugin/scripts/sdlc.py:441-444 | The strict-shape test is one method with an ambiguous list. Add rows for extensionless `dir/name:N`, a non-whitelisted extension, `and/or:3`, a mixed line like `yes/no, see app.py` (`.search` lets it pass), and one council-row test through `council record` rejecting `and/or`. |
| 4 | nit | plugins/jb-sdlc-plugin/tests/test_council.py:158-201 | The AC1 test is a characterization test that already passes; it needs `self.seed(seats=2, judges=1)` before the re-record, must refuse round 4 after APPROVE at 3, and should assert `ESCALATED` on a judge REVISE re-record. |
| 5 | nit | plugins/jb-sdlc-plugin/tests/test_conformance.py:465-527 | `test_ship_refuses_skeleton_pr_md` can go green for the wrong reason; keep the heading and generated lines, remove all other text, and add cases for a description after the section, blank lines only, and a bullet that passes. |
| 6 | nit | plan.md:76, plugins/jb-sdlc-plugin/tests/test_council.py:27-38 | AC3 docs proof: assert the seat `tools:` line has no `Bash` and the prompt no longer says "use Bash only" or "a command you ran"; add `--write` cases for overwrite per round and landing under the ledger. |
| 7 | nit | plan.md:62, plugins/jb-sdlc-plugin/tests/test_conformance.py:456-462 | Symlink test: copy `test_write_refuses_symlink`, assert target untouched and `conformance_run` unset; the ` x.py` test file must sort first in `git diff --name-only -z`. |
| 8 | nit | plan.md:78, plan.md:85 | Name the exact needles for the "stated once" docs test, replace "second call faster" with a call-count check, add a corrupt-cache test, and state the cwd per verification command. |
Seat verdict: REVISE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:15, plan.md:66, plugins/jb-sdlc-plugin/scripts/sdlc.py:1716-1718 | `council diff --write` and its review fallback go beyond what AC3 requires; keep it but limit `--write` to the `review` phase, since plan seats can Read `plan.md`. |
| 2 | nit | plan.md:62, plugins/jb-sdlc-plugin/scripts/sdlc.py:442-443 | State the exact final `EVIDENCE_REF` pattern; the minimal change is deleting alt 1 at `:442`. |
| 3 | nit | plan.md:65, plugins/jb-sdlc-plugin/scripts/sdlc.py:162-166 | Keep the cache key minimal, reuse `_branch_created`, one file and one helper beside the stamp logic, no knobs. |
| 4 | nit | plan.md:67, plan.md:74-80 | About 5 prose-pinning docs tests; `test_roadmap_and_version` hard-codes the version and breaks on every bump. Keep the load-bearing assertions, drop it or read `plugin.json`. |
| 5 | nit | plan.md:91 | The saved test output has no size cap; say to save only the failing summary or the last N lines. |
| 6 | nit | plan.md:62-69 | Steps 6 and 7 are both docs edits on the same files; merge them. |
Seat verdict: APPROVE

### Judge
Judge verdict: REVISE
Must-fix:
- A1 C3 plugins/jb-sdlc-plugin/scripts/sdlc.py:439-444: dropping alt 1 leaves only the CODE_EXT whitelist, so `a/b.jsonl` and `dir/x.csv` stop matching (including the seat's own `<phase>-input.diff`); state the exact final `EVIDENCE_REF` and add test rows for `.jsonl`, `.diff` and extensionless `dir/name:N`.
- A2 B1 plugins/jb-sdlc-plugin/hooks/gate.py:121: AC3 requires saving test output to a file in the ledger dir but the plan has no mechanism or path (edit tools are refused there); name the file and the mechanism, put it in the review skill and council.md, pin it in a docs test.
- B2 plugins/jb-sdlc-plugin/README.md:363: the spec's one ledger exception is only in a Risks line; add the README Privacy edit and a docs assertion.
- A3 B6 plugins/jb-sdlc-plugin/scripts/sdlc.py:1720: the `<base>...HEAD` fallback needs the same `-- . :!docs/sdlc` exclusion as the delta path; test the exclusion and the plan-refusal message.
- C1 `python3 -m pytest -q --collect-only -k "merge_cache or diff_write"`: no planned test name contains these tokens, so steps 4 and 5 collect 0 tests; rename tests or change the filters.
- C2 plugins/jb-sdlc-plugin/tests/test_conformance.py:528-640: AC4 needs one test per cached behaviour (merged persists, awaiting expires, unknown and SDLC_NO_GH not cached, corrupt cache a miss) and a named clock seam for the 120 s TTL.
Dropped (uncited):
- A7: the scratch-copy suite run could not be reproduced; a nit, not blocking.

## Round 2 (delta)

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `python3` run of the stated EVIDENCE_REF against the plan's rows | Item 1 resolved: the three-alternative regex accepts `a/b.jsonl`, `a/review-input.diff`, `x/y.csv`, `dir/name:3` and rejects `and/or`, `yes/no`, `scripts/`, `a/b/Dockerfile`; `10/12:30` also passes as `dir/name:line`, harmless for a shape gate. |
| 2 | important | plan.md:94, plugins/jb-sdlc-plugin/hooks/gate.py:119-122 | The redirect mechanism for test output is not pinned: the docs test needles are `council diff review --write`, `review-input.diff`, `review-tests.txt`, so a skill that names the file but drops the redirect, or says to Write it, passes. Add a needle for the redirect in `sdlc-review/SKILL.md` and `council.md`, and state how `$P` is captured (`P=$(... council diff review --write)`). |
| 3 | nit | plan.md:94, plugins/jb-sdlc-plugin/README.md:363-367 | The Privacy assertion gives no literal needle and the bullet's "never prompts or outputs" wording must be edited; name the string and pin the edited wording. |
| 4 | nit | plan.md:29, plugins/jb-sdlc-plugin/scripts/sdlc.py:155-159 | Say what the `--write` fallback does when no base resolves or `git diff` times out (exit with a message like the delta path at `sdlc.py:1721-1722`) and assert the unresolvable-base case. |
| 5 | nit | plan.md:28, plugins/jb-sdlc-plugin/scripts/sdlc.py:213-228 | "`SDLC_NO_GH` is checked first" is ambiguous: it must only skip the cache read and write, since local containment still yields `merged` under it today (`sdlc.py:190` is the only reader); add a test that a contained branch stays `merged` with it set. |
| 6 | nit | plan.md:28 | Treat a cached `at` in the future as a miss; test that an unwritable git dir does not fail; note in Risks that a permanent `merged #N` can go stale if a new PR is opened from the same branch incarnation. |
Seat verdict: REVISE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:28, plugins/jb-sdlc-plugin/scripts/sdlc.py:213-228 | `SDLC_NO_GH` must only skip the cache and `gh`, not return `unknown` before local containment; add a test that local containment still wins under it. |
| 2 | nit | plan.md:28 | Require `at` to be a finite number with `0 <= now - at <= TTL`; treat NaN, inf, a future `at` and a non-str `state` as a miss. |
| 3 | nit | plan.md:28 | Name the cache temp file unpredictably (`tempfile.mkstemp` in the git common dir) and clean it up on failure. |
| 4 | nit | plan.md:29, plugins/jb-sdlc-plugin/scripts/sdlc.py:1767 | Write with `os.open(..., O_WRONLY\|O_CREAT\|O_TRUNC\|O_NOFOLLOW, 0o600)` plus `fchmod`, and `chmod` the dir: `mkdir(mode=)` does not tighten the existing `council/` dir. |
| 5 | nit | plan.md:29, plugins/jb-sdlc-plugin/hooks/gate.py:234-236 | The shell redirect is unguarded and follows symlinks with umask permissions; state it in the README exception or run `umask 077` before the redirect. |
| 6 | nit | plan.md:29, plugins/jb-sdlc-plugin/scripts/sdlc.py:1225-1230 | Resolve the fallback base through `_base_ref` as `conformance` does, and exit if unresolved. |
| 7 | nit | plugins/jb-sdlc-plugin/README.md:362-367 | The docs test should assert the exception wording and that the "metadata only" sentence is qualified. |
Seat verdict: APPROVE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plan.md:94, plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md:96, `grep -n -i "no gaps" plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md` | The `test_c2_docs_needles` needles are vague or already true, so the test can't go red: "no gaps once in sdlc-review" already holds (the real duplicate is the `approve review` refuses gaps sentence at `skills/sdlc/SKILL.md:54`, so assertNotIn that exact string); "committed" already occurs in the README (lines 330, 574), so pin the new `--accept` sentence in its paragraph (`README.md:226-229`); name strings for the conformance-section, Privacy and roadmap needles, mirroring `tests/test_council.py:65`. |
| 2 | important | plugins/jb-sdlc-plugin/tests/test_conformance.py:469-489, plugins/jb-sdlc-plugin/scripts/sdlc.py:1349-1351 | The skeleton `pr.md` fixture is unspecified and `test_heading_only_refused` already refuses via the staleness check, so a new test can pass without the feature. Plan: a heading-only description, run `pr-body --write`, then `approve ship`; assert the new "write the description" message; the passing text-after-section case needs its own `## Notes` heading (the strip runs to the next `## `, `sdlc.py:1365`). |
| 3 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:162-166 | `_branch_created` reads whole-second reflog stamps, so recreate-branch cache tests are flaky; patch `_branch_created` instead of the reflog. |
| 4 | nit | plan.md:84 | Step 6's `-k "Docs or Agents"` does not select the round-3 `RecordTest`; use `-k "rerecord or Docs or Agents"`. |
| 5 | nit | spec.md:45 | The plan narrows AC3 to review only, and `DiffWriteTest` never asserts the 0700 and 0600 modes. Record the deviation and assert the modes. |
| 6 | nit | plan.md:93 | No test for "write never fatal" (unwritable common dir) or the feature-dir part of the key; add one test each or drop the claim. |
Seat verdict: REVISE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:28 | The merge cache is justified: ordering, shape check and key trace to round-1 findings or the spec; keep. |
| 2 | nit | plan.md:93 | AC4 plans 10 tests; fold the `state.json`-unchanged assertion into the no-gh-call test, the none-created case into the recreated-branch test, and the local-merge-beats-awaiting case into the TTL test. |
| 3 | nit | plan.md:92 | Merge `test_diff_write_lands_under_the_ledger_not_docs` into the saves-file test; cover modes and symlink refusal in one test; consider letting `council diff plan --write` fall through to the existing refusal. |
| 4 | nit | plan.md:91 | `RecordTest.test_evidence_ref_loose_citation_refused` re-tests what `EvidenceRefTest` pins; drop it or keep one parametrized row. |
| 5 | nit | plan.md:94 | `test_c2_docs_needles` pins brittle prose; keep only the load-bearing needles (the `--accept` committed warning, the Privacy exception, roadmap C2 shipped). |
| 6 | nit | plan.md:27 | The final `EVIDENCE_REF` is justified by round-1 A1 and stays inside AC2. |
| 7 | nit | plan.md:29 | `--write` review-only, the pathspec fallback and the `tail -n 200` redirect are all needed for AC3; keep. |
| 8 | nit | plan.md:84 | Steps 6 and 7 are merged and every item maps to an AC; about 26 planned tests is more than needed, trimming items 2 to 5 gives about 19. |
Seat verdict: APPROVE

### Judge
Judge verdict: REVISE
Must-fix:
- A2 plugins/jb-sdlc-plugin/hooks/gate.py:121: the test-output mechanism is still not pinned; add a redirect needle (`> "$(dirname "$P")/review-tests.txt"`) for `skills/sdlc-review/SKILL.md` and `references/council.md`, and state how `$P` is captured (`P=$(... council diff review --write)`).
- C1 `grep -n -i "no gaps" plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md`: the "no gaps once" and README "committed" needles already hold and can't go red; assertNotIn the exact duplicate at `plugins/jb-sdlc-plugin/skills/sdlc/SKILL.md:54`, pin the new `--accept` sentence verbatim, and name literal strings for the trimmed conformance-section, Privacy-exception and roadmap needles.
- C2 plugins/jb-sdlc-plugin/tests/test_conformance.py:484-488: the skeleton fixture is unspecified and the heading-only case is already refused by the staleness check (`sdlc.py:1348-1351`); write a heading-only `pr.md`, run `pr-body --write`, then `approve ship`, assert the new rule's message; the "text after the section" passing case needs its own heading such as `## Notes`.
Dropped (uncited):
- none

## Round 3 (delta)

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:29, plan.md:93 | Must-fix 1 resolved: the AC3 row pins `council diff review --write`, `> "$(dirname "$P")/review-tests.txt"` and `umask 077` in `skills/sdlc-review/SKILL.md` and `references/council.md`, and the Approach states the `P=$(...)` capture. |
| 2 | nit | plugins/jb-sdlc-plugin/skills/sdlc/SKILL.md:54, plugins/jb-sdlc-plugin/README.md:214 | Must-fix 2 resolved: the duplicate "`approve review` refuses gaps" (`sdlc/SKILL.md:54`) and the README bullet "one row per file changed outside `docs/sdlc/`" (`README.md:214`) exist today, and the roadmap reads "C2: hardening (planned)" at `README.md:499`, so every needle can go red. |
| 3 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1368-1374 | Must-fix 3 resolved: a heading-only `pr.md` reaches `approve ship` (`cmd_pr_body` refuses only a blank file), and after `--write` the only outside line is `## Summary`, which the new rule refuses; `## Notes` survives the section regex. |
| 4 | nit | plugins/jb-sdlc-plugin/README.md:226-229 | The README wraps near 78 columns, so the 87-character `--accept` sentence needle should be matched after whitespace normalisation (`" ".join(text.split())`) in the docs test. |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:29 | The `P=$(...)` capture and the `> "$(dirname "$P")/review-tests.txt"` redirect must run in one Bash call (shell state does not persist), or `P` is empty and the output lands in `./review-tests.txt` in the working tree; say so in the skill and council.md. |
| 2 | nit | plan.md:29 | `umask 077` affects only a newly created file; an optional `rm -f` before the redirect avoids a stale file or a planted symlink; the 0700 dir under `.git` limits this to the local user. |
| 3 | nit | plan.md:28 | Cache read validation, `mkstemp` write, `SDLC_NO_GH` semantics and the stale-`merged #N` Risks line all hold; the cache holds no private data. |
| 4 | nit | plan.md:29, plugins/jb-sdlc-plugin/scripts/sdlc.py:1767 | The `--write` hardening (`O_NOFOLLOW`, `fchmod`, 0700 dir, refused symlinks, `_base_ref` fallback) and the README Privacy exception with its needle test are covered. |
Seat verdict: APPROVE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `grep -n` on plugins/jb-sdlc-plugin/skills/sdlc/SKILL.md, README.md, skills/sdlc-review/SKILL.md and references/council.md | Docs needles can go red: absence needles are present today (`sdlc/SKILL.md:54`, `README.md:214`), presence needles are absent today (the `--accept` text at `README.md:225-228`, `README.md:499` "C2: hardening (planned)", nothing for `review-tests`, `umask` or `review --write`). |
| 2 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1331-1372 | The AC6 fixture goes red without the feature: `pr_ship_check` checks only the heading and stale lines today, and a `## Summary`-only `pr.md` passes `approve ship`; existing fixtures with text (`tests/test_conformance.py:615`, `:707`, `tests/test_sdlc.py:150`) keep passing. |
| 3 | nit | `grep -n "^class "` on plugins/jb-sdlc-plugin/tests/ | The `-k` filters match test names; `EvidenceRefTest` and `DiffWriteTest` are new classes, the rest exist. |
| 4 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:73-83,162,213-229 | The eight merge-cache tests are implementable: `SDLC_NO_GH` is not set in-process, `_branch_created` is patchable, `_merge_clock` is new, and the planned order matches `merge_state`. |
Seat verdict: APPROVE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:28 | The `--write` hardening is the heaviest part of the delta for a local file under `.git`, but it stays bounded to one helper and one test (`test_diff_write_refuses_plan_and_symlinks`). |
| 2 | nit | plan.md:27 | The cache read validation and `mkstemp` write are a little more than AC4 asks, but small, and every failure is a miss. |
| 3 | nit | plan.md:95 | Merge-cache tests went from 10 to 8; the count is proportionate to AC4. |
| 4 | nit | plan.md:117, spec.md:45 | The AC3 deviation (review-only `--write`) is flagged for the user to accept at plan approval, which is the right handling. |
| 5 | nit | plan.md:28, spec.md:46 | The `SDLC_NO_GH` change matches the spec's "unchanged"; no extra test beyond `test_merge_cache_no_gh_env_skips_cache`. |
Seat verdict: APPROVE
