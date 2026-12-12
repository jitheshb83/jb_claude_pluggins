# Council: review

## Round 1

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:61-71 | `git(raw=True)` keeps strict UTF-8 decoding, so `_write_review_input` (`sdlc.py:1782`) raises an uncaught `UnicodeDecodeError` on a diff with non-UTF-8 bytes; the non-write `council diff review` has the same exposure, so not a regression. |
| 2 | nit | plugins/jb-sdlc-plugin/references/council.md:43-44 | The recipe has no guard between its two commands (also `skills/sdlc-review/SKILL.md:29-30`): if `--write` exits non-zero, `P` is empty, `dirname ""` is `.`, and test output lands in the working tree, where `council record` then refuses on uncommitted changes. Join with `&&` or add `[ -n "$P" ] &&`. |
| 3 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:499-503 | A bare file with an extension outside `CODE_EXT` (`data.csv`, `Makefile:12`) is rejected; the plan documents this design, so it is a spec/plan mismatch to confirm, not a defect. |
| 4 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:500 | Prose such as `e.g./i.e. foo` and `10/12:30` still passes by shape, which the spec accepts. |
| 5 | nit | plugins/jb-sdlc-plugin/README.md:223-226 | After the de-duplication the Conformance section ends a sentence with a colon that introduces nothing, then a lowercase fragment; join them. |
| 6 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:225-232 | `_merge_cache_read` computes `age` before validating `at`, which the error handlers make safe; entries are never pruned, negligible. |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md:30 | The snippet doesn't stop when `council diff review --write` fails; `P` is empty, `dirname ""` prints `.`, and `rm -f ./review-tests.txt` plus the redirect target the cwd, so test output lands in the working tree where `git add -A` can commit it, breaking the "never committed" claim at `README.md:380`; same in `references/council.md:44`. Fix: `P=$(...) && [ -n "$P" ] && { ...; }`. |
| 2 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:235 | `_merge_cache_read` returns any string starting with `merged #`, so a hand-edited `.git/sdlc-merge-cache.json` can feed text into the `merge` field printed by `status`; display only. Fix: `re.fullmatch(r"merged #\d+", st)`. |
| 3 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1791 | The seat-input write is sound (symlinked `council/` refused, 0700 dir, `O_NOFOLLOW` 0600 plus `fchmod`, `docs/sdlc` excluded so `--accept` words never reach seats); only `council/` is lstat-checked, not `ledger_dir` itself; optional. |
| 4 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1367 | The conformance symlink refusal (`:1351-1353`) runs before any state change, but the later `write_text` follows a symlink swapped in after the check; `hooks/gate.py:9` blocks edit tools and Bash is out of the threat model. |
| 5 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:249 | The merge cache is acceptable: `mkstemp` 0600, atomic `os.replace`, temp unlinked on failure, no private data, `state.json` untouched, skipped under `SDLC_NO_GH`. |
| 6 | nit | plugins/jb-sdlc-plugin/agents/sdlc-seat.md:7 | Dropping Bash is a net privacy gain; the brief names the two input paths (`skills/sdlc-review/SKILL.md:21-36`); no change needed. |
| 7 | nit | plugins/jb-sdlc-plugin/README.md:380 | The privacy exception is accurate and narrow, but only a rule: `tail -n 200` of failing pytest output can echo fixture values and the seats send the file to the model API. |
| 8 | nit | plugins/jb-sdlc-plugin/tests/test_conformance.py:589 | No private data in the added docs or tests. |
Seat verdict: APPROVE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:499-503 | `Makefile:12` and `Dockerfile:5` are rejected; `test_evidence_ref_rejects` pins `a/b/Dockerfile` but nothing pins `Makefile:3` either way; decide the intent and add a test line. |
| 2 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:500 | `yes/no.Next` matches the any-extension alternative; no negative case in `test_evidence_ref_rejects`. |
| 3 | nit | plugins/jb-sdlc-plugin/references/council.md:41-42 | The `P=$(...)` recipe is only pinned by string needles and never run; if `--write` fails, `dirname ""` is `.` and the output lands in the working tree; join with `&&` or add a test that runs the snippet. |
| 4 | nit | plugins/jb-sdlc-plugin/tests/test_conformance.py:831-846 | `test_c2_docs_needles` hard-codes `0.6.1`, which breaks on the next release for an unrelated reason. |
| 5 | nit | plugins/jb-sdlc-plugin/tests/test_conformance.py:722-737 | The cache tests patch `_gh_pr_lookup`, so they count lookups, not subprocess `gh` calls; adequate, but no test proves the on-disk cache across two processes. |
| 6 | nit | plugins/jb-sdlc-plugin/tests/test_council.py:563-620 | Two `_write_review_input` error paths have no test: `ledger_dir` None, and a failing `git diff <head>..HEAD`. |
| 7 | nit | plugins/jb-sdlc-plugin/tests/test_council.py:563-620 | AC3 names the sdlc-plan skill but only sdlc-review and council.md are needle-checked; low risk. |
| 8 | nit | plugins/jb-sdlc-plugin/tests/test_conformance.py:465-527 | The split pass cases for the ship rule are sound; edges unpinned: a description line starting with `#`, a lone `---` or an HTML comment counts as text. |
| 9 | nit | plugins/jb-sdlc-plugin/tests/test_conformance.py:722-737 | The TTL tests use a patched clock, deterministic; the `age == MERGE_TTL` boundary is not asserted. |
Seat verdict: APPROVE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/references/council.md:42-45 | The same two-line bash recipe is pasted in `references/council.md` and `skills/sdlc-review/SKILL.md:28-31` (planned, since the AC3 needles need both); council.md could point to the skill. |
| 2 | nit | plugins/jb-sdlc-plugin/README.md:205-208 | The round-3 re-record rule is stated in full in the README, `references/council.md:142-144` and the review skill; one canonical statement would be shorter. |
| 3 | nit | `wc -w` on plugin docs, main versus HEAD | The agent-facing docs grew by about 350 words (council.md 964 to 1169, sdlc-review/SKILL.md 796 to 902); the AC5 trims are small and the ship step-4 re-wrap added words. |
| 4 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:225-257 | The merge cache is about 30 lines of defensive code for a display-only 120 s value; it matches the plan, so optional. |
| 5 | nit | plugins/jb-sdlc-plugin/tests/test_conformance.py:831-846 | `test_c2_docs_needles` asserts prose substrings through `split("\n\n")` slicing, brittle on re-wrap; keep the version and roadmap needles. |
| 6 | nit | plugins/jb-sdlc-plugin/tests/test_conformance.py:670-676 | The clock and created patches are repeated inline instead of a shared helper; two cache tests each bundle several scenarios. |
| 7 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1790-1796 | `_write_review_input` calls `os.chmod`, `O_NOFOLLOW` open and `fchmod`; the `fchmod` only tightens a file from an older run; planned. |
Seat verdict: APPROVE

### Judge
Judge verdict: REVISE
Must-fix:
- A2 B1 C3 X1 plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md:29-30 and plugins/jb-sdlc-plugin/references/council.md:43-44: the seat-input recipe runs `P=$(... council diff review --write)` and the test redirect as separate lines with no guard; `_write_review_input` exits non-zero on four paths (`plugins/jb-sdlc-plugin/scripts/sdlc.py:1773`, `:1780`, `:1784`, `:1796`), each leaving `P` empty, and `dirname ""` is `.`, so `rm -f` and the test output land in the repo working tree, breaking the "never committed" claim and giving seats a bogus path. Fix both copies with `P=$(...) && [ -n "$P" ] && { umask 077; rm -f ...; <test command> ... > "$(dirname "$P")/review-tests.txt"; }` and update any needle that matches the old text.
Dropped (uncited):
- B1 (partial): its README:380 reference is wrong; the "never committed" text is at README.md:199-200; the finding itself is kept above.
- X2: not confirmed as a defect; the recipe already runs `rm -f` on `review-tests.txt` in the same call.
- X6: not blocking; the merge cache is display-only with a documented 120 s TTL.
- D3: a cost observation, not a defect.

## Round 2 (delta)

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md:29-31, plugins/jb-sdlc-plugin/references/council.md:43-45 | The must-fix is resolved: both recipes are one guarded command `P=$(... --write) && [ -n "$P" ] && { ...; }`; with a failing `P=$(false)` and an empty `P=$(true)` in a clean scratch directory the block did not run, nothing was written and rc was 1; the needle `&& [ -n "$P" ] &&` is in both files and the suite shows 348 passed, 1 skipped. |
| 2 | nit | plugins/jb-sdlc-plugin/README.md:222-224 | The conformance paragraph is now one sentence and matches the text pinned at `plugins/jb-sdlc-plugin/tests/test_conformance.py:842-844`; no new defects in the delta. |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md:29-32, plugins/jb-sdlc-plugin/references/council.md:43-46 | The must-fix is resolved: with `P=$(false)` and with an empty `P` the group was skipped, rc 1, and the directory stayed empty; nothing was written to the cwd through `dirname ""`. |
| 2 | nit | plugins/jb-sdlc-plugin/references/council.md:43-46 | No injection or unintended-write defect: both `$(dirname "$P")` expansions are double-quoted, the brace group is valid, `umask 077` still applies before the redirect, and `--write` exits via `sys.exit` on failure (`plugins/jb-sdlc-plugin/scripts/sdlc.py:1814-1816`). |
| 3 | nit | plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md:29-32 | The pipeline status is `tail`'s, so a failing test command does not stop the group; intended, since the output is wanted either way. |
| 4 | nit | plugins/jb-sdlc-plugin/tests/test_council.py:79-80 | The new test asserts only that the guard text is present in both docs and does not run it; coverage depth only. |
Seat verdict: APPROVE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/tests/test_council.py:79 | The new needle `&& [ -n "$P" ] &&` goes red if the guard is removed, but does not prove `rm -f` and the redirect sit inside the braces; acceptable for a docs-needle test. |
| 2 | nit | plugins/jb-sdlc-plugin/tests/test_conformance.py:842 | Both new assertions go red against the pre-fix README and are not brittle on wrapping (`read()` normalises whitespace at `:833`); the full-sentence pin breaks on later rewording like its neighbours. |
| 3 | nit | `tail -5 .git/sdlc-vault/2026-12-11-ai-dlc-part-c2-hardening/council/review-tests.txt` | The suite is green: 348 passed, 1 skipped; the recipe pipes through `tail`, so a failing suite exits 0, which is fine since only the captured text matters. |
Seat verdict: APPROVE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/tests/test_conformance.py:842 | The new `assertNotIn("cost figures only: the AC-to-test", conf)` is redundant because the `assertIn` on the next line pins the replacement sentence; harmless, one line. |
Seat verdict: APPROVE
