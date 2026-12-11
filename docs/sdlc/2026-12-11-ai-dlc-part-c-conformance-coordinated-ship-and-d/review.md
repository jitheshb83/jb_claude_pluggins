# Review: AI-DLC part C1: conformance, generated PR body, merged marker

Diff: main...feature/ai-dlc-part-c-conformance-coordinated-ship-and-d @ 772bb61 · council: seats A–D, judge, code-review, security-review · round 2: APPROVE

## Acceptance criteria
| AC | Status | Evidence |
|---|---|---|
| AC1 | met | `test_conformance.py`: `ParseTest` (ids, ranges, lists, placeholders, prefixes, zero ACs) and `GenerateTest` (tables, stored head and gaps, deleted and renamed files, no base ref, failed diff) |
| AC2 | met | `AcceptTest` (empty words, current unplanned only, words never in markdown, PR body or history, unmapped AC not waivable), `GateTest` (missing, stale, uncommitted, plan edit, unavailable base, malicious head, legacy, council note first); mutation checks kill `code_dirty` and the recomputation; `test_sdlc.py::TestDriftAndState::test_conformance_md_is_not_editable` |
| AC3 | met | `PrBodyTest` (council and conformance lines, `null` cost, sentinel and path scans, short sha256, replace and append, symlink and blank pr.md refused) |
| AC4 | met | `ShipGateTest` (heading only, stale council line, missing conformance and deviation lines, cost change still passes, legacy unaffected); `DocsTest` |
| AC5 | met | `MergeTest` (PR number, containment with own commits, no own commits, awaiting, unknown, deleted ref, abandoned, no `gh` call from `approve`, only done features queried) |
| AC6 | met | `RetireTest` (roles and agent removed, no references left, stdlib only); `grep -rn "sdlc-reviewer" plugins/jb-sdlc-plugin` prints nothing |
| AC7 | met | `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q`: 325 passed, 1 skipped; `FlowTest` runs the real gates end to end; check-diagrams clean (syntax only); `claude plugin validate` passed (builder) |

## Findings
| # | Severity | Where | Finding | Resolution |
|---|---|---|---|---|
| C1 | important | `scripts/sdlc.py:1274`, `tests/test_conformance.py` | Dropping `code_dirty` survived all tests | fixed in 772bb61: `test_uncommitted_code_after_generation_refused`, mutation confirmed |
| C2 | important | `scripts/sdlc.py:1277-1281` | Deleting the recomputation survived all tests | fixed in 772bb61: three tests, mutation confirmed |
| X1 | nit | `scripts/sdlc.py:1363` | `pr-body --write` could create a section-only pr.md | fixed in 772bb61: refuses a missing or blank file |
| X3 | nit | `scripts/sdlc.py:1173` | `1. AC2` list items skipped | fixed in 772bb61 |
| X4 | nit | `scripts/sdlc.py:1182` | `AC2 - 3 cases` read as a range | fixed in 772bb61 |
| S | none | security-review | No high-confidence vulnerabilities | none |
| A-D nits | nit | various | status latency, symlink check on conformance.md, duplicated skill and README text, `refresh_remote` network call, `git()` strips file-name whitespace, `deviations` without `at` | skipped or deferred to C2 (see below) |

## Follow-ups (C2)
- `status` can make up to five 4-second `gh` calls for unmerged shipped features; cache or only query features without local merge proof.
- Symlink check on `conformance.md`, a warning in the README not to put private data in `--accept` words, trim duplicated skill and README text, re-wrap the sdlc-ship line.
- Merge-commit merges show `merged` without a PR number; a section-only hand-written pr.md still passes the ship gate; the `code_dirty` check in the conformance gate is reachable only with the council off (the council gate refuses dirty code first).
- N-2, N10, seats without Bash, and the earlier deferred nits stay on the C2 list.

## Verdict: PASS
