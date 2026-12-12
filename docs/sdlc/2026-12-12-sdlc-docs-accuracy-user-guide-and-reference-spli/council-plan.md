# Council: plan

## Round 1

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plan.md:77, plugins/jb-sdlc-plugin/tests/test_conformance.py:808,834,850 | Step 4's `-k "dedupe or Docs"` also selects `DocsTest` in `test_conformance.py`, which still reads old README headings and the version until Step 5 repoints it, so Step 4's verify cannot pass; repoint `test_conformance.py` in Step 3 or narrow the filter. |
| 2 | important | plan.md:84, plugins/jb-sdlc-plugin/README.md:486 | `test_docs_mapping` needs an explicit old-to-new heading table for all 14 old headings (Quick start and How a task flows are unmapped; Roadmap is renamed to Release history; Details is generic) with headings kept verbatim or an explicit rename table. |
| 3 | important | plan.md:90, plugins/jb-sdlc-plugin/tests/test_sdlc.py:1136 | The alias test reads only `README.md`, so the price table in `docs/cost-and-models.md` is unguarded; add a `(Opus\|Sonnet\|Haiku) \d` check over `docs/*.md` to `test_docs_prices`. |
| 4 | important | plan.md:19, plugins/jb-sdlc-plugin/tests/test_conformance.py:819-823,832-834 | "Same needles, new location" understates the repointing: the tests split on `## Files it writes`/`## Switches`, `- **Privacy.**`/`## Components` and `## Conformance and the PR body`/`## Cost and models`, which end up in different files, and the `approve review` refuses paragraph pin is at risk from the no-gaps dedupe; name the destination file per needle and use per-file section slices. |
| 5 | nit | `grep -o 'sub.add_parser("[a-z-]*"' plugins/jb-sdlc-plugin/scripts/sdlc.py \| wc -l` | The count is 14, not 13 (README lists 12, so two are missing); the coverage test needs a rule for the nested `vault` and `council` subcommands because plain-word substring matches such as `log` or `diff` are vacuous. |
| 6 | nit | plugins/jb-sdlc-plugin/githooks/githook.py:117, plugins/jb-sdlc-plugin/hooks/gate.py:185 | `githook.py:117` says "refusing to move", only `:137` has "refusing to commit code", and `gate.py:185` begins with a backticked `git push`, so pick fragments without inner backticks such as "refused — the SDLC never pushes". |
| 7 | nit | `ls plugins/jb-sdlc-plugin/hooks` | The coverage test must skip `hooks/__pycache__` and `*.pyc`, name `skills/<dir>/` not the repeated `SKILL.md`, and decide whether `githooks/` is required. |
| 8 | nit | plan.md:84, plan.md:15 | The README's extra "What it will never do" section, the diagram and the track table are not in AC1's order; `test_docs_structure` must say whether they are `##` headings and where. |
| 9 | nit | plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md:59 | The link test covers only README and `docs/*.md`; `sdlc-review/SKILL.md:59` points to the "README threat model", which moves to `docs/security.md`, so update it (not in the Changes table). |
| 10 | nit | plan.md:112, spec.md:44 | The round-3 location contradicts AC8 as written; the user must accept the deviation at approval. |
| 11 | nit | plan.md:15 | The 2,200-word cap is feasible: intro 114, quick start 177, diagram and table 245 leave about 1,660 words; the Mermaid text counts under `len(split())`. |
| 12 | nit | `claude plugin --help` | Update, uninstall, eval and the marketplace subcommands exist; the marketplace name matches `.claude-plugin/marketplace.json:2`. |
Seat verdict: REVISE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plan.md:15, plugins/jb-sdlc-plugin/README.md:42, plugins/jb-sdlc-plugin/README.md:618-632 | The planned "What it will never do" list has no pinned wording or test; the old README overstates ("the kit never merges") while the limits section lists unmatched publish forms. Every bullet must be scoped to what the gate and hooks do, carry the "mistakes, not a determined adversary" caveat and the `SDLC_ALLOW_PUSH=1` limit, link to the security limits, and a `test_docs` check must assert it. |
| 2 | important | plan.md:86, plugins/jb-sdlc-plugin/hooks/gate.py:179, plugins/jb-sdlc-plugin/README.md:461-462 | The refusals table's fix column is unconstrained: the source says only the user lifts these refusals, so no fix cell may suggest `SDLC_GATES=off` or an environment-set `SDLC_ALLOW_PUSH=1`; assert that the table contains neither string and keep the switches only in `docs/security.md`, labelled user-only. |
| 3 | nit | plugins/jb-sdlc-plugin/README.md:468, plugins/jb-sdlc-plugin/hooks/gate.py:248-253 | The old claim "If a hook hits an internal error, it allows the action" is wrong for the gate, which refuses git and gh commands on an internal error and allows everything else; correct it when moving it to `docs/security.md`. |
| 4 | nit | plugins/jb-sdlc-plugin/README.md:462, plugins/jb-sdlc-plugin/githooks/githook.py:70-73 | The old text says `SDLC_ALLOW_PUSH=1` lets through "the ones that are otherwise refused", but `pre-push` still refuses pushes to base branches with it set; carry the more precise wording from `README.md:607`. |
| 5 | nit | plan.md:15 | The update and uninstall commands are correct; add a sentence on what uninstall leaves behind (`docs/sdlc/` in repos, the vault and ledger under `<git-dir>/sdlc-vault`, `~/.claude/sdlc.json`). |
| 6 | nit | plan.md:88 | `test_docs_no_private_data` has no scope: the amount regex would false-positive on the price table, so scope an email regex to README and `docs/*.md` and the IBAN and amount regexes to the worked example only, with invented outputs. |
| 7 | nit | plan.md:92 | The "no code changed" check compares committed state only; also run `git status --porcelain` over `scripts`, `hooks` (including `hooks/hooks.json`) and `githooks`. |
Seat verdict: REVISE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plan.md:74-78, plugins/jb-sdlc-plugin/tests/test_council.py:405, plugins/jb-sdlc-plugin/tests/test_conformance.py:325 | The Step 1 and Step 4 `-k` filters (`test_docs`, `dedupe or Docs`) also select existing tests, including `DocsTest` before it is repointed, so the steps cannot show red then green; use explicit node ids or move the repoint earlier. |
| 2 | important | plan.md:90, plan.md:68-70, plugins/jb-sdlc-plugin/tests/test_sdlc.py:1136-1137 | The AC7 alias guard goes vacuous because the price table moves to `docs/cost-and-models.md` while the alias test reads only `README.md`, and `tests/test_sdlc.py` is missing from the Changes table. |
| 3 | important | plan.md:15, plan.md:84, spec.md:44 | The `test_docs_structure` heading order has no definition: AC1 lists 8 sections, the plan's README has about 10, so state exact list versus subsequence and list the exact heading strings. |
| 4 | important | plan.md:7, plan.md:86, plugins/jb-sdlc-plugin/hooks/gate.py:185, plugins/jb-sdlc-plugin/hooks/gate.py:194 | `test_docs_refusals` is not implementable for some fragments: sources with backticks or `{what}` placeholders cannot sit in a markdown backtick span or match literally; state a fragment-extraction rule (single-line literals, no backticks, no braces) and assert the section exists with at least N rows of 3 non-empty cells. |
| 5 | important | plan.md:87, spec.md:44 | The AC4 clause "links to it on first use" has no test and "entry" is undefined, because all 16 terms already appear in README prose; define entry detection (a `**term**` bullet or row under `## Glossary`) and test first-use links or mark that clause manual. |
| 6 | important | plan.md:91, skills/sdlc/SKILL.md:53-55 | `test_docs_dedupe` covers only the recipe, the round-3 phrase and the word count; add an assertion for the no-gaps dedupe and the shortened coordinator bullet, normalise whitespace for the round-3 phrase as `tests/test_council.py:66` does. |
| 7 | important | plan.md:69-70, plan.md:77-78, plugins/jb-sdlc-plugin/tests/test_conformance.py:831-846 | The repoint targets for the existing pinning tests are unspecified: the split-based assertions span headings that move to different files, so name the destination file per needle and use per-file section slices. |
| 8 | nit | plan.md:85 | `test_docs_coverage` needs concrete matching rules: exclude `__pycache__`, use skill directory names, require backticked or `sdlc.py <cmd>` tokens and full relative paths, and say whether `record`, `diff` and `override` are required. |
| 9 | nit | plan.md:85 | `test_docs_links` needs rules for fenced code blocks, duplicate-heading suffixes, punctuation stripping, cross-file anchors and `../references/` paths, and must assert a minimum link count so an empty `docs/` cannot pass vacuously. |
| 10 | nit | plan.md:88 | `test_docs_example` needs a file-name extraction rule and a check that the example section lists the `docs/sdlc/<feature>/` files; `council-plan.md` appears in the skills but only as `council-<phase>.md` in `sdlc.py`. |
| 11 | nit | plan.md:92, plan.md:89 | The no-private-data patterns are unnamed, `test_docs_manifest` must locate the repo-root `.claude-plugin/marketplace.json`, and the version assertion should live in one place. |
| 12 | nit | plan.md:101, plan.md:84 | The "nothing lost" guard is heading presence only; add a per-section minimum word count or anchor needles to `test_docs_mapping`. |
Seat verdict: REVISE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:84,91 | `test_docs_mapping` and `test_docs_dedupe` are migration checks that pin history (old headings, the 4,123 baseline, a literal recipe line); keep them as one-off builder verification and keep in `test_docs.py` only checks that stay true. |
| 2 | nit | plan.md:19,69-70, plugins/jb-sdlc-plugin/tests/test_conformance.py:826-850 | Repointing carries over prose pins that serve nothing (the privacy sentence, the roadmap line, the `plugin.json` version `0.6.1` that forces an edit each release); delete the wording and version pins and repoint only behavioural ones. |
| 3 | nit | plan.md:15, spec.md:40 | The README plan adds a "What it will never do" section and keeps the "How a task flows" diagram, which are outside AC1's list and strain the 2,200-word budget; fold the never-do content into the decisions table or a link to `docs/security.md`. |
| 4 | nit | plan.md:7,15 | The refusals table from about 14 fragments costs words and creates permanent drift tripwires; keep the seven a newcomer hits and put the rarer gate-off and delete-docs refusals in `docs/security.md`. |
| 5 | nit | plan.md:16,90 | The price table is a recurring staleness cost; mark it indicative with source and date and the Haiku caveat and drop `test_docs_prices`. |
| 6 | nit | plan.md:17 | The round-3 dedupe saves no agent tokens (the README copy is not loaded by agents); check that the coordinator has `sdlc-review` loaded when it needs the recipe, or keep a one-line pointer; the AC8 deviation needs the user's acceptance and an amended spec. |
| 7 | nit | plan.md:16, plugins/jb-sdlc-plugin/README.md:486-517 | "Release history" moves about 292 words of Roadmap that `git log` duplicates; cut it to a short version table if AC1's "nothing lost" can be relaxed. |
| 8 | nit | plan.md:88 | `test_docs_example` should check names under `docs/sdlc/<feature>/` against an allow-list read from the "Files it writes" table, which proves AC5 better than a substring match. |
| 9 | nit | plan.md:73-79 | The plan is sound for cost (one builder, no code touched); verify glossary links with one regex rather than a first-occurrence parser. |
Seat verdict: APPROVE

### Judge
Judge verdict: REVISE
Must-fix:
- A1 C1 plan.md:74,77 and plugins/jb-sdlc-plugin/tests/test_conformance.py:811-849: pytest `-k` is case-insensitive, so `-k "dedupe or Docs"` also selects `test_conformance.py::DocsTest`, which still reads old README headings and the version `0.6.1` until Step 5, and `-k test_docs` selects two existing passing tests (`plugins/jb-sdlc-plugin/tests/test_conformance.py:325`, `plugins/jb-sdlc-plugin/tests/test_council.py:405`); repoint `test_conformance.py` in the README rewrite step, or use explicit node ids in every step's verify.
- A4 C7 plan.md:19,69-70 and plugins/jb-sdlc-plugin/tests/test_conformance.py:819,836-846: "same needles, new location" fails for slice-based assertions whose bounding headings land in different files (`## Files it writes` to `## Switches`, `- **Privacy.**` to `## Components`, `## Conformance and the PR body` to `## Cost and models`), the `approve review` refuses paragraph lookup and the Roadmap pins; name the destination file per needle and slice each section within one file.
- A3 C2 plan.md:90 and plugins/jb-sdlc-plugin/tests/test_sdlc.py:1135-1136: the alias test reads only `README.md`, so after the price table moves to `docs/cost-and-models.md` the AC7 guard checks nothing; extend the check to `docs/*.md` and add `tests/test_sdlc.py` to the Changes table.
- A2 A8 C3 plan.md:15-16,84 and plugins/jb-sdlc-plugin/README.md:18,44,486,519: `test_docs_structure` and `test_docs_mapping` are not implementable as written; give the exact README heading list (exact versus subsequence) and an explicit table mapping all 14 old headings to file and new heading text, covering Quick start, How a task flows, Roadmap renamed to Release history, and Details.
- A5 C8 `grep -o 'sub.add_parser("[a-z-]*"' plugins/jb-sdlc-plugin/scripts/sdlc.py | wc -l`: the count is 14 and the README has 14 `##` sections, not 13, in the plan and spec; correct the counts and state the `test_docs_coverage` matching rule (nested `vault` and `council` subcommands, backticked or `sdlc.py <cmd>` tokens, skill directory names, exclude `__pycache__`, whether `githooks/` is required).
- C4 A6 plugins/jb-sdlc-plugin/githooks/githook.py:117 and plugins/jb-sdlc-plugin/hooks/gate.py:185,194: the evidence misquotes `githook.py:117` ("refusing to move"; only `:137` says "refusing to commit code"), and the gate fragments begin with a backticked command or contain `{what}`; correct the evidence and state the fragment rule: a single-line literal from the source with no backticks and no `{...}` placeholders.
- B1 B2 plugins/jb-sdlc-plugin/README.md:42,461-462,618-632 and plugins/jb-sdlc-plugin/hooks/gate.py:179: the "What it will never do" list and the refusals fix column need wording constraints; each never-do bullet is scoped to what the gate and hooks enforce, carries the "mistakes, not a determined adversary" caveat and links to the limits in `docs/security.md`; no fix cell suggests `SDLC_GATES=off` or an environment-set `SDLC_ALLOW_PUSH=1`; a `test_docs_refusals` check asserts the fix column contains neither string.
- C5 plan.md:87 and spec.md:43: AC4 requires the guide to link a term on first use, but the planned test asserts only that entries exist; define entry detection (a `**term**` bullet or row under `## Glossary`) and test the first-use link or mark that clause manual.
Dropped (uncited):
- A11: a word-budget feasibility estimate, not a defect.
- A12: confirms `claude plugin` subcommands and asks for no change.

## Round 2 (delta)

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plan.md:130, plan.md:144, plugins/jb-sdlc-plugin/tests/test_sdlc.py:1066,1135 | The node id `tests/test_sdlc.py::test_readme_names_aliases_not_versions` does not exist: the test is a method of `TestSeventhReview`, and `python3 -m pytest --collect-only -q tests/test_sdlc.py::test_readme_names_aliases_not_versions` finds nothing; use `tests/test_sdlc.py::TestSeventhReview::test_readme_names_aliases_not_versions` in Step 3 and the AC7 row. |
| 2 | important | plan.md:45, plan.md:131, plan.md:158, plugins/jb-sdlc-plugin/tests/test_council.py:77-83 | The dedupe breaks `test_seat_input_files_documented`, which requires four needles in both `skills/sdlc-review/SKILL.md` and `references/council.md`; Step 4 verifies all of `tests/test_council.py`, and Risks wrongly says the recipe is still pinned; add a repoint row limiting the four needles to the review skill, with `references/council.md` carrying a link to it, and correct the Risks line. |
| 3 | nit | plan.md:52, plugins/jb-sdlc-plugin/tests/test_council.py:68-71 | `test_round_three_rerecord_documented` also asserts `no round 4`; add it to the repoint row with `references/council.md` as the only home. |
| 4 | nit | plan.md:41, plugins/jb-sdlc-plugin/README.md:513 | `docs/security.md` and the Release history keep text such as "re-records round 3 (no round 4)" that restates the round-3 rule; the dedupe test misses "re-records"; replace it with a link when moving. |
| 5 | nit | plan.md:20, plugins/jb-sdlc-plugin/scripts/sdlc.py:1575 | The never-do bullet "approvals are recorded only with your words" overstates what is enforced, since `approve` checks only that `--note` is non-empty; reword to "approving needs a note quoting your words". |
| 6 | nit | plan.md:70, plan.md:128 | `test_docs_no_private_data` passes vacuously in Step 1 because `docs/*.md` is empty; assert the six `docs/` files exist or exclude it from the "each fails" claim. |
| 7 | nit | plan.md:64, spec.md:41 | AC2 says every file under `hooks/` is named in `docs/components.md` but the test reads only `hooks/*.py`; add `hooks.json` or say `.py` files. |
| 8 | nit | plan.md:138-146 | The Test plan writes ids as `DocsTest.test_docs_x`, which pytest cannot run; use `::`. |
Seat verdict: REVISE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:20, plugins/jb-sdlc-plugin/hooks/gate.py:185-187 | The refusals fix check covers only the Refusals section; the source message at `gate.py:185-187` itself suggests `! SDLC_ALLOW_PUSH=1 git push`, so run the `SDLC_GATES` and `SDLC_ALLOW_PUSH` assertion over the whole README. |
| 2 | nit | plan.md:20, plugins/jb-sdlc-plugin/githooks/githook.py:58 | The never-do list is accurate (`hooks/gate.py:195`, `githooks/githook.py:70-73`, `:87`, `:127-135`) but the hooks enforce only when `CLAUDECODE=1`; add "enforced inside Claude Code sessions" to the caveat and pin it. |
| 3 | nit | plan.md:6, plugins/jb-sdlc-plugin/hooks/gate.py:248-253 | The corrections to the old README are verified, but no test pins the internal-error or `SDLC_ALLOW_PUSH` wording in `docs/security.md`; pin one phrase for each. |
| 4 | nit | plan.md:20, plugins/jb-sdlc-plugin/hooks/session.py:6 | The update and uninstall wording is sound; add that the vault is local and safe to delete. |
| 5 | nit | plan.md:69-70 | The private-data tests are sound: email and `sk-ant-` over README and `docs/`, IBAN and currency over the worked example only, no personal strings pinned. |
Seat verdict: APPROVE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plan.md:130,144, plugins/jb-sdlc-plugin/tests/test_sdlc.py:1135-1136 | The node id for the alias test is wrong: pytest lists it as `tests/test_sdlc.py::TestSeventhReview::test_readme_names_aliases_not_versions`, so the Step 3 verify and the AC7 row cannot run. |
| 2 | important | plan.md:45,72,158, plugins/jb-sdlc-plugin/tests/test_council.py:73-80 | `test_seat_input_files_documented` requires the recipe needles in both the review skill and `references/council.md` (`references/council.md:44-45`, `skills/sdlc-review/SKILL.md:30-31`); the dedupe replaces the council copy with a link and `test_docs_dedupe` requires the line once, so the test fails in Step 4 with no repoint row; limit it to the review skill, assert the link in `references/council.md`, and fix the Risks line. |
| 3 | important | plan.md:45,72,131, `grep -n "gaps\|refuses\|approve review\|coordinator" plugins/jb-sdlc-plugin/skills/sdlc/SKILL.md` | The "`approve review` refuses gaps" sentence the plan says to remove from `skills/sdlc/SKILL.md` does not exist (the grep finds nothing and `plugins/jb-sdlc-plugin/tests/test_conformance.py:834` already asserts its absence), so the dedupe assertion can never go red; name the real sentence to remove with a `path:line`, or drop the claim and the assertion. |
| 4 | nit | plan.md:131, plugins/jb-sdlc-plugin/tests/test_conformance.py:812-829 | Step 4 edits both skills but verifies only `tests/test_council.py`; add `tests/test_conformance.py::DocsTest`, which pins needles in those skills. |
| 5 | nit | plan.md:130, plugins/jb-sdlc-plugin/tests/test_sdlc.py:296-297 | `test_check_diagrams_cli_and_shipped_templates` runs `check-diagrams` on `README.md`; the new README keeps Mermaid text, so add `tests/test_sdlc.py::TestDiagrams::test_check_diagrams_cli_and_shipped_templates` to Step 3. |
| 6 | nit | plan.md:52, plugins/jb-sdlc-plugin/tests/test_council.py:68-71 | The repoint row names `re-record round 3` but not the `no round 4` needle in the same test; state it. |
Seat verdict: REVISE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:71, plan.md:59, plan.md:144 | The alias regex is asserted in both `test_docs_prices` and the extended `test_sdlc.py` test; keep the latter and cut the regex from `test_docs_prices`. |
| 2 | nit | plan.md:69-70 | `test_docs_no_private_data` and `test_docs_example` both check emails; folding them into one method saves a setup and a node id. |
| 3 | nit | plan.md:6, plan.md:48-59 | The Evidence bullet at line 6 restates every pinned needle that the repoint table already holds; trim line 6 to file:line pointers. |
| 4 | nit | plan.md:62, plan.md:72, plan.md:155 | `test_docs_mapping` and `test_docs_dedupe` are migration checks but are required by AC1 and AC8, so they stay assertion-light with no further pins. |
| 5 | nit | plan.md:64 | The `githooks/` plus four-hook clause in `test_docs_coverage` is beyond AC2; drop it if the builder finds it brittle. |
| 6 | nit | plan.md:18, plan.md:4 | The README budget holds: fixed sections total 536 words, leaving about 1,660 for the other six, estimated at about 1,400. |
| 7 | nit | plan.md:133, plan.md:155 | The Step 6 per-section word-count report overlaps the 40-word floor; it is a one-off report and must not become a test. |
| 8 | nit | plan.md:26-41, plan.md:48-59 | The 14-row mapping table and the 10-row repoint table directly resolve round-1 must-fix items and add no README words; keep. |
| 9 | nit | plan.md:61-73 | The 12 test methods each map to an AC and none is orphaned; merging item 2 and dropping the regex in item 1 leaves 11. |
Seat verdict: APPROVE

### Judge
Judge verdict: REVISE
Must-fix:
- A1 C1 plan.md:130,144 and plugins/jb-sdlc-plugin/tests/test_sdlc.py:1066,1135: `test_readme_names_aliases_not_versions` is a method of `TestSeventhReview`, so the node id `tests/test_sdlc.py::test_readme_names_aliases_not_versions` in the Step 3 verify and the AC7 row selects nothing; use `tests/test_sdlc.py::TestSeventhReview::test_readme_names_aliases_not_versions` in both places.
- A2 C2 plan.md:45,72,131,158 and plugins/jb-sdlc-plugin/tests/test_council.py:77-81: `test_seat_input_files_documented` needs the four recipe needles in both `skills/sdlc-review/SKILL.md` and `references/council.md`, but the dedupe replaces the council copy (`plugins/jb-sdlc-plugin/references/council.md:42-47`) with a link and `test_docs_dedupe` allows the line once, so Step 4's `tests/test_council.py` verify fails; add a repoint row limiting the needles to the review skill and asserting the link in `references/council.md`, and correct the Risks line that says the recipe is still pinned.
- C3 plan.md:45,72,117 and `grep -n "gaps\|refuses\|approve review" plugins/jb-sdlc-plugin/skills/sdlc/SKILL.md`: the grep matches only lines 42, 56 and 89 and none is the "`approve review` refuses gaps" sentence; `plugins/jb-sdlc-plugin/tests/test_conformance.py:835` already asserts it is absent and `plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md:111` already holds the single "no gaps", so the planned removal has no target and the dedupe assertion can never go red; name the real sentence with a `path:line`, or drop the claim, the assertion and the `skills/sdlc/SKILL.md` Changes row.
Dropped (uncited):
- none

## Round 3 (delta)

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plan.md:49-54, plan.md:140-141, `grep -n sdlc-review plugins/jb-sdlc-plugin/references/council.md` | Step 3 repoints `test_seat_input_files_documented`, which will then require a link to `skills/sdlc-review/SKILL.md` in `references/council.md`, but that file has no such link today and is edited only in Step 4, while Step 3's verify runs `tests/test_council.py::DocsTest`, so Step 3 leaves an existing test failing; move that one repoint to Step 4 (whose verify runs all of `tests/test_council.py`) or add the link in Step 3, and add the exception to the "same step" sentence. |
| 2 | nit | plan.md Test plan AC8 | The node ids are fixed and `python3 -m pytest --collect-only -q` lists every named id (`tests/test_council.py::DocsTest::test_seat_input_files_documented`, `tests/test_sdlc.py::TestSeventhReview::test_readme_names_aliases_not_versions`, `tests/test_sdlc.py::TestDiagrams::test_check_diagrams_cli_and_shipped_templates` and the others); the whole-class selector and the seat-input row agree once finding 1 is fixed. |
Seat verdict: REVISE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md:22, plugins/jb-sdlc-plugin/README.md:461-462, plugins/jb-sdlc-plugin/README.md:609 | The whole-README ban on `SDLC_GATES` and `SDLC_ALLOW_PUSH` is enforced by `test_docs_refusals`; the old README names both at those lines, so Step 3 must remove them and the test catches any left over. |
| 2 | nit | plan.md:22, plan.md:44, plan.md:69 | The never-do wording ("approving needs a note quoting your words"), the "inside Claude Code sessions" caveat and the two pinned `docs/security.md` phrases meet the round-2 points. |
| 3 | nit | plan.md:25, plugins/jb-sdlc-plugin/scripts/sdlc.py:1805-1810 | The vault clause "local and safe to delete" is true for the gates, but deleting the vault mid-council removes the `council/plan.md` snapshot; say "safe to delete between features". |
| 4 | nit | plan.md:70-71 | `test_docs_private_data` scopes email and `sk-ant-` to README and `docs/*.md` and IBAN and currency to the worked example, which correctly skips the price tables. |
Seat verdict: APPROVE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plan.md:48-58, `grep -n "sdlc-review" plugins/jb-sdlc-plugin/references/council.md` | Step 3's verify runs `tests/test_council.py::DocsTest` after repointing the seat-input test, which needs `references/council.md` to link to `skills/sdlc-review/SKILL.md`; that file has no `sdlc-review` reference today and the recipe is replaced by a link only in Step 4, so Step 3's verify cannot pass for a step-ordering reason; repoint this one test in Step 4 or add the link in Step 3. |
| 2 | nit | plan.md Step 3 verify | The alias test is extended in Step 3, after the docs exist, so it is never seen red; accept this or run it once after Step 2 with the extension applied. |
| 3 | nit | plan.md `test_docs_dedupe` bullet | The recipe-line check is a substring count (the text sits mid-line after `tail -n 200`); it is 2 now (`plugins/jb-sdlc-plugin/references/council.md:45`, `plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md:31`); say "substring" so the builder does not write a whole-line match. |
| 4 | nit | plan.md `test_docs_dedupe` bullet | Name both required links in the bullet: `docs/council.md` to `references/council.md`, and `references/council.md` to `skills/sdlc-review/SKILL.md`. |
Seat verdict: REVISE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plan.md `test_docs_private_data` and `test_docs_mapping` | Both assert that the six `docs/` files exist; drop it from `test_docs_private_data` and let the red step fail on the mapping test. |
| 2 | nit | plan.md `test_docs_prices` | The test now checks only the Haiku "100K" phrase and a source line; it could join `test_docs_mapping` or `test_docs_private_data`. |
| 3 | nit | plan.md `test_docs_never_do` | The test also pins two `docs/security.md` phrases, a second concern in a test named for the README section; moving them into `test_docs_mapping` would fit better. |
| 4 | nit | `python3 plugins/jb-sdlc-plugin/scripts/sdlc.py council diff plan` | The round-2 delta stays proportionate to the 9 ACs; nothing was added without a justification. |
Seat verdict: APPROVE

### Judge
Judge verdict: REVISE
Must-fix:
- A1 C1 plan.md:48,54,131-132 and plugins/jb-sdlc-plugin/tests/test_council.py:77-81, `grep -n "sdlc-review" plugins/jb-sdlc-plugin/references/council.md`: the Repointing table says it is done in the same step that moves the text (Step 3), but that step repoints `test_seat_input_files_documented` so that `references/council.md` must link to `skills/sdlc-review/SKILL.md`; the link does not exist today and is only added by the dedupe in Step 4, while Step 3's verify runs `tests/test_council.py::DocsTest`, which includes this test, so Step 3's verify cannot pass; it is a real plan defect, not a builder-brief detail, and a one-line plan edit fixes it: move this one repoint row to Step 4 (whose verify runs all of `tests/test_council.py`) and note the exception at plan.md:48, or add the link to `references/council.md` in Step 3.
Dropped (uncited):
- A2: no line cited, and a confirmation that rests on A1 being fixed.
- C2: no line cited; the alias-test extension never being seen red is an accepted trade-off.
- C4: no line cited; naming both links is wording only.
- D1: no line cited; a simplicity preference about a duplicated existence check.
- D2: no line cited; suggests merging tests.
- D3: no line cited; suggests moving two phrase pins.
