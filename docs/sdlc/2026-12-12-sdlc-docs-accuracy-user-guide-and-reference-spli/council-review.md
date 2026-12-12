# Council: review

## Round 1

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plugins/jb-sdlc-plugin/README.md:31, plugins/jb-sdlc-plugin/skills/sdlc/SKILL.md:182-186, plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md:88 | Worked example step 5 says "Claude writes `review.md`, and you approve it", but the skills say Claude records build and review gates from evidence (Claude runs `approve review`) and the user approves only the fix list (`sdlc-review/SKILL.md:62-65`); a reader would wait for an approval prompt that never comes, and the README's own decisions table (`README.md:84`) is correct, so the two disagree. |
| 2 | important | plugins/jb-sdlc-plugin/docs/components.md:8, plugins/jb-sdlc-plugin/skills/sdlc-build/SKILL.md:74, plugins/jb-sdlc-plugin/scripts/sdlc.py:1573-1574 | "you run `approve`, `reopen` and `abandon` yourself" is wrong: Claude runs `approve` in every phase skill (`sdlc-build/SKILL.md:74`, `sdlc-review/SKILL.md:88`, `sdlc-ship/SKILL.md:50`) and `reopen` (`sdlc-review/SKILL.md:65`); only spec and plan approval, `abandon` and `council override` need the user's words as `--note` (`scripts/sdlc.py:1573-1574`, `:1718-1719`); the old README only said these are commands you are "most likely to see or run yourself". |
| 3 | nit | plugins/jb-sdlc-plugin/README.md:117, plugins/jb-sdlc-plugin/skills/sdlc/SKILL.md:182-186 | The glossary says a gate "stays closed until you approve it" for all five gates, but only spec and plan (plus the escalated review note) need the user's yes; build and review are recorded by Claude from evidence, and the ship decision is the push and PR prompt. |
| 4 | nit | plugins/jb-sdlc-plugin/README.md:106, plugins/jb-sdlc-plugin/hooks/gate.py:196-199 | The `never pushes except a plain feature-branch push` row also covers "an unusual gh PR command", but the gh refusal text is different (`gate.py:196-199` begins "`gh <what>` refused — only a plain `gh pr create\|new`"); a user searching that message finds no row. |
| 5 | nit | plugins/jb-sdlc-plugin/README.md:19, plugins/jb-sdlc-plugin/hooks/route.py:44-50 | "It also tells you the active feature and phase" is wrong: the hook injects that line as context for Claude, not as text shown to the user. |
| 6 | nit | plugins/jb-sdlc-plugin/README.md:110, plugins/jb-sdlc-plugin/scripts/sdlc.py:1588-1589 | The `the review council escalated: --note is required` row names a round-3 REVISE, but it fires on any review verdict other than APPROVE, so also after an override; accurate for the usual path. |
| 7 | nit | plugins/jb-sdlc-plugin/tests/test_docs.py:125-132 | `test_docs_refusals` checks only that each fragment exists somewhere in the source, not the cause or fix columns, which is how finding 4 slipped through. |
Seat verdict: REVISE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/README.md:90, plugins/jb-sdlc-plugin/README.md:97 | The heading "What it will never do" overstates, since `docs/security.md` "What the hooks can't check" lists unmatched publish forms; the paragraph at `README.md:97` carries the "mistakes, not a determined adversary" caveat; consider "What the hooks stop". |
| 2 | nit | plugins/jb-sdlc-plugin/README.md:94, plugins/jb-sdlc-plugin/docs/security.md:158-170 | "Approve for you. A spec or plan approval needs a note quoting your words" implies enforcement, but the kit cannot verify the words are the user's; say "The skills require your words and do not approve on their own". |
| 3 | nit | plugins/jb-sdlc-plugin/README.md:92, plugins/jb-sdlc-plugin/hooks/gate.py:182, plugins/jb-sdlc-plugin/githooks/githook.py:64-73 | "Merge, force-push, or push to the base branch. The gate and the git hooks refuse these" holds only without the user-set `SDLC_ALLOW_PUSH=1`, which lifts the force and compound push refusals; base-branch pushes stay refused either way. |
| 4 | nit | plugins/jb-sdlc-plugin/README.md:109 | The hooks-off refusal row ("run it yourself in your own terminal") matches the gate message at `hooks/gate.py:205` and tells Claude to bypass nothing; `SDLC_GATES` and `SDLC_ALLOW_PUSH` appear only in `docs/security.md`. |
| 5 | nit | `git diff main...HEAD --stat -- scripts hooks githooks` | The security corrections (gate internal-error behaviour at `hooks/gate.py:248-253`, the `SDLC_ALLOW_PUSH` limits), the threat model, push forms and can't-check lists survived the move intact, no private data is present, and no code changed. |
Seat verdict: APPROVE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/tests/test_docs.py:216-219 | `test_docs_prices` pins only the "100K" caveat and a source line, so a wrong price in `docs/cost-and-models.md` would pass; round 1 of the plan council accepted the trim and the table was checked by eye (Haiku 0.10/0.50 and the beyond-100K note at `docs/cost-and-models.md:16`). |
| 2 | nit | plugins/jb-sdlc-plugin/tests/test_docs.py:221-231, `grep -n "references/council" plugins/jb-sdlc-plugin/README.md` | AC8 says the README links to the round-3 rule in `references/council.md`, but the README links only `docs/council.md`, which links on; add a README link or amend the AC wording. |
| 3 | nit | plugins/jb-sdlc-plugin/tests/test_docs.py:191-196 | The AC4 "linked on first use" clause is manual; a script over the README shows gate, track, plan, council, seat, lens, judge, round, ESCALATED, ledger and feature directory linked at first prose use, and lane and OVERRIDDEN are not used before the glossary. |
| 4 | nit | plugins/jb-sdlc-plugin/tests/test_docs.py:110-142 | The coverage checks use a set of every backticked span in `docs/components.md`, not the table that should name each item, so a hook named only in prose would pass; the checks are otherwise not vacuous. |
| 5 | nit | plugins/jb-sdlc-plugin/tests/test_sdlc.py:1136 | The alias test loops over `docs/*.md`, which passes on an empty dir, but `test_docs_mapping` and `test_docs_private_data` assert the six files exist. |
| 6 | nit | `sdlc.py check-diagrams README.md docs/*.md` | No test lints the Mermaid diagrams in `docs/*.md`; the command reports "diagrams lint clean". |
| 7 | nit | `git diff main...HEAD --stat`, `claude plugin validate plugins/jb-sdlc-plugin` | AC9's 0.6.2 pin and the no-code-change check live only in the verification commands, which both pass. |
| 8 | nit | plugins/jb-sdlc-plugin/tests/test_docs.py:40-70 | Anchor slugging and fence stripping are sound, and the hard-coded counts come from the spec or plan. |
| 9 | nit | plugins/jb-sdlc-plugin/tests/test_council.py:70-78, plugins/jb-sdlc-plugin/tests/test_conformance.py:812-846 | The repoints dropped only the history and `0.6.1` version pins the plan listed; the recipe needles now hold only in the review skill and `references/council.md` must name the skill. |
| 10 | nit | `python3 -m pytest -q tests/test_docs.py` on the red commit ed7396f | The red step failed for the right reasons (missing `docs/` files, README headings, recipe count `2 != 1`, links below the guard, manifest lacking "council"); the green run is 360 passed, 1 skipped. |
| 11 | nit | `git show main:plugins/jb-sdlc-plugin/README.md` | Every moved section is within 0.97x to 1.36x of its original word count except Quick start (174 to 87) and Tests (34 to 171), and the three agent-facing files total 4,055 words against 4,123. |
Seat verdict: APPROVE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/README.md:34-38 | The worked example shows a status JSON line but never names the command that prints it (`sdlc.py status`), so a newcomer cannot reproduce it. |
| 2 | nit | plugins/jb-sdlc-plugin/README.md:19, plugins/jb-sdlc-plugin/README.md:30, plugins/jb-sdlc-plugin/README.md:84 | "hook", "builder agent" and "BLOCKED" are used before they are defined and are not in the glossary, and the gate entry mentions `gate.py` before the reader has met hooks. |
| 3 | nit | plugins/jb-sdlc-plugin/README.md:7-19 | Quick start ends at "ask for work as usual" with no check that the install worked and no line on what to do if the hook does not fire (invoke the `sdlc` skill by name). |
| 4 | nit | plugins/jb-sdlc-plugin/README.md:46-69 | The Mermaid diagram costs about 250 of the README's 1,572 words and repeats the tables that follow; acceptable. |
| 5 | nit | plugins/jb-sdlc-plugin/docs/components.md:124 | "Release history" was moved unchanged, stops at 0.6.1 though the branch bumps to 0.6.2, and will go stale. |
| 6 | nit | plugins/jb-sdlc-plugin/tests/test_docs.py:16-31 | `MAPPING`, `README_HEADINGS`, the five-bullet count and `BASELINE_WORDS = 4123` are the brittleness cost of the 12 new tests, which the plan prescribed. |
| 7 | nit | plugins/jb-sdlc-plugin/tests/test_docs.py:206-207 | `test_docs_private_data` repeats the existence loop already in `test_docs_mapping`. |
| 8 | nit | `git diff main...HEAD --stat` | No scope creep: every changed file is in the plan's Changes table, nothing under `scripts/`, `hooks/` or `githooks/` changed, and the suite shows 360 passed, 1 skipped. |
Seat verdict: APPROVE

### Judge
Judge verdict: REVISE
Must-fix:
- A1, A3 plugins/jb-sdlc-plugin/README.md:31 and plugins/jb-sdlc-plugin/README.md:117: the worked example says "Claude writes `review.md`, and you approve it", and the glossary says every gate "stays closed until you approve it: spec, plan, build, review or ship". Both are wrong. Claude records the build and review gates itself from evidence (plugins/jb-sdlc-plugin/skills/sdlc/SKILL.md:183-186, plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md:84-88). The user approves only the spec, the plan and any review fix list (sdlc-review/SKILL.md:63-65), plus the push and PR prompts at ship. Fix: reword step 5 to "Claude records the review, and you approve any fix list", and say in the gate entry which gates need the user's yes and which Claude records.
- A2 plugins/jb-sdlc-plugin/docs/components.md:7-8 (also :15): "you run `approve`, `reopen` and `abandon` yourself" is wrong. Claude runs `approve` (sdlc-build/SKILL.md:74, sdlc-review/SKILL.md:88, sdlc-ship/SKILL.md:50) and `reopen` (sdlc-review/SKILL.md:65; sdlc-plan/SKILL.md:33). The user's words as `--note` are needed for spec and plan approval, `abandon`, `track lite` and `council override` (plugins/jb-sdlc-plugin/scripts/sdlc.py:1576, :1646, :1719, :1835). Row :15 shows `approve <gate> --note "<your words>"` for every gate, but build takes `--evidence` and ship takes no note. Fix: say the skills run every command, and that some need your words as `--note`.
- A5 plugins/jb-sdlc-plugin/README.md:19: "It also tells you the active feature and phase at the start of each prompt" is wrong. plugins/jb-sdlc-plugin/hooks/route.py:44-47,65 prints that line as UserPromptSubmit context for Claude. Fix: say it tells Claude, or point the reader to `sdlc.py status`.
- A4 plugins/jb-sdlc-plugin/README.md:106: the Cause column says "an unusual `gh` PR command" leads to the "never pushes except a plain feature-branch push" message. That message is only for `git push` (plugins/jb-sdlc-plugin/hooks/gate.py:184-187). A gh refusal prints "`gh <what>` refused — only a plain `gh pr create|new`…" (gate.py:194-197), which matches no row. Fix: take gh out of this row and add a row for the gh refusal text.
Dropped (uncited):
- none

## Round 2

Delta review of fix commit e5bd6b9 (F1-F4 plus nits). Seat input: council diff review --write.

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/README.md:106, plugins/jb-sdlc-plugin/hooks/gate.py:194-197 | The new gh row says "other than a plain `gh pr create`"; the hook also allows a plain `gh pr new` and `gh release create\|new`. The row under-describes the cause; the fix text is correct. |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/README.md:93, plugins/jb-sdlc-plugin/hooks/gate.py:18,224, plugins/jb-sdlc-plugin/docs/security.md:47-48 | "switch the push check off yourself" is accurate but loose: it covers two switches, and base-branch pushes stay refused by the pre-push hook. The link target exists. |
| 2 | nit | plugins/jb-sdlc-plugin/README.md:106, plugins/jb-sdlc-plugin/hooks/gate.py:194 | The gh row fragment matches the source; the Cause column under-states what is allowed, not an overclaim. |
| 3 | nit | plugins/jb-sdlc-plugin/tests/test_docs.py:179-180 | No env var names leak into README.md; the test still asserts it. |
| 4 | nit | plugins/jb-sdlc-plugin/scripts/sdlc.py:1573-1588 | "`approve` refuses without one" matches the code (spec and plan; review only after escalation). |
| 5 | nit | `grep -n "@\|/Users" README.md docs/components.md` | No private data entered the docs. |
Seat verdict: APPROVE

### Seat C
Lens: tests/QA
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/tests/test_docs.py:177 | The `refused — only a plain` assertion only confirms the row exists; the row loop at :166-175 checks the fragment against gate.py:194. |
| 2 | nit | plugins/jb-sdlc-plugin/tests/test_docs.py:178-179 | assertNotIn on exact phrases pins the specific fixes but a rewording would slip past. |
| 3 | nit | plugins/jb-sdlc-plugin/README.md:93,96,118 | No test pins the push-check link, the "approve refuses" wording or the glossary entry; `test_docs_links` checks the anchor. |
| 4 | nit | plugins/jb-sdlc-plugin/docs/components.md:15 | The approve row flags are not checked against the argparse definition (`--note` at sdlc.py:1903). |
Seat verdict: APPROVE

### Seat D
Lens: simplicity/cost
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/docs/components.md:15 | The approve row packs four rules into one cell; move per-gate rules under the table. |
| 2 | nit | plugins/jb-sdlc-plugin/README.md:31 | "you approve only a fix list if the review finds problems" is awkward; prefer "If the review finds problems, Claude proposes a fix list and you approve it." |
| 3 | nit | plugins/jb-sdlc-plugin/README.md:118 | The gate glossary entry is three semicolon-joined clauses. |
| 4 | nit | plugins/jb-sdlc-plugin/tests/test_docs.py:177-179 | New assertions pin exact prose; keep to a minimum. |
Seat verdict: APPROVE
