# Review: AI-DLC part A: context vault, cost ledger and model routing

Diff: main...feature/ai-dlc-council-coordinator-and-context-vault @ 4473212 · reviewers: sdlc-reviewer, code-review (high), security-review · fix round 1: 7f90b7b, re-reviewed by sdlc-reviewer

## Acceptance criteria
| AC | Status | Evidence |
|---|---|---|
| AC1 | met | `VaultTest` (4 tests) |
| AC2 | met, with accuracy bugs F1, F2 and F4 | `LedgerTest` (8 tests) |
| AC3 | met | `RouteTest::test_opus_only_full_judge_medium`, `test_frontmatter_matches_routes` |
| AC4 | met | `WhyTest` (3 tests) |
| AC5 | met, with calibration issue F5 and crash F3 | `BudgetTest` (3 tests) |
| AC6 | met | `StatusTest::test_status_shows_spend_and_budget`, skills call `sdlc.py route` |
| AC7 | met | `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q`: 201 OK (1 skipped) |

## Findings
| # | Severity | Where | Finding | Resolution |
|---|---|---|---|---|
| F1 | important | `hooks/ledger.py:98-121` | Coordinator turns spent on another branch are charged again when the session returns to the feature | fixed in 7f90b7b: bug: filter lines on `gitBranch == feat["branch"]` |
| F2 | important | `hooks/ledger.py:95` | A resumed subagent re-reads its whole transcript, so earlier tokens are double-counted | fixed in 7f90b7b: bug: per-transcript offset and seen ids, as Stop does |
| F3 | important | `scripts/sdlc.py:680` | A float budget (`2e6`) crashes `status`/`approve` with a Decimal JSON TypeError | fixed in 7f90b7b: bug: coerce `budget_tokens` to int |
| F4 | important | `scripts/sdlc.py:605-616` | One `<synthetic>` or unknown-model message nulls the whole record's USD | fixed in 7f90b7b: bug: skip zero-usage messages; match price keys from config against the model id |
| F5 | important | `scripts/sdlc.py:636-642`, README | Budgeted tokens include cache reads (about 97–99% of the total), so the example budgets trip almost immediately | fixed in 7f90b7b: decision for the user (see fix plan) |
| N1 | nit | `hooks/ledger.py:103-121` | `marks.json` is written non-atomically, and a shrunk transcript resets and re-counts beyond 200 ids | fixed in 7f90b7b: bug: atomic write plus a high-water timestamp |
| N2 | nit | `hooks/gate.py:121` | The `.git/sdlc-vault` guard is case-sensitive on APFS | fixed in 7f90b7b: bug: casefold the parts |
| N3 | nit | `hooks/gate.py:9`, README | Docs say vault writes are "always refused", but Bash isn't gated | fixed in 7f90b7b: out of scope (deliberate evasion, per the README threat model); reword the docstring and README |
| N4 | nit | `hooks/ledger.py:83` | Coordinator usage is tagged with the phase at turn end | fixed in 7f90b7b: doc: state "phase at turn end" |
| N5 | nit | `scripts/sdlc.py:1070` | `status` on main flags legacy features and runs per-feature work before the `[-5:]` slice | fixed in 7f90b7b: bug: slice first; no rationale flag on done features |
| N6 | nit | README:188 | The "metadata only" claim isn't enforced for free-text `vault note` | fixed in 7f90b7b: doc: reword as a rule; the skill forbids figures and balances in notes |
| N7 | nit | `hooks/ledger.py:87-95` | A missing `agent_transcript_path` is recorded as `ok`; `~` isn't expanded | fixed in 7f90b7b: bug: `no_transcript` status, `expanduser` |
| N8 | nit | `skills/sdlc/SKILL.md:15-19,99`, build/review frontmatter text | Prose still names models, duplicating `ROUTES` | fixed in 7f90b7b: bug: say "per `sdlc.py route`" |
| N9 | nit | `tests/test_vault.py:185-197` | No tests for a half-written line, truncation or a branch switch | fixed in 7f90b7b: add them with F1 and N1 |
| N10 | nit | `spec.md:43`, plan diagram | The spec says `sdlc-vault/<slug>`; the code uses the feature folder name | false positive: an accepted deviation (unique key); not edited, because editing `spec.md` would re-open its gate |
| S | none | security-review | No high-confidence vulnerabilities: list-argv subprocess, argparse `choices` for vault kinds, `json.loads` only, allowlisted ledger keys | — |

## Follow-ups (part B)
- `marks.json` isn't locked: SubagentStops that finish at the same moment (parallel council seats) can drop a mark, so a resumed agent's tokens are counted twice.
- `marks.json` grows by one `agent:<path>` key per subagent transcript and is never pruned: slower hooks, counts unaffected.
- The live post-install check (a real scout, then `vault cost`) is still pending: this session runs the cached 0.2.0 plugin.

## Verdict: PASS
