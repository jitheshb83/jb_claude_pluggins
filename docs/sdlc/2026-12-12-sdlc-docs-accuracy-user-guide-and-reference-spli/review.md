# Review: SDLC docs: accuracy, user guide and reference split

Diff: main...feature/sdlc-docs-accuracy-user-guide-and-reference-spli @ e5bd6b9 · council: seats A–D, judge (round 1), code-review (7 nits), security-review skipped (docs only, no auth, path, subprocess or network change) · round 2: APPROVE

## Acceptance criteria
| AC | Status | Evidence |
|---|---|---|
| AC1 | Met | `plugins/jb-sdlc-plugin/README.md` has the nine required `##` headings, 1,667 words (`wc -w`, limit 2,200); six files under `plugins/jb-sdlc-plugin/docs/`; `DocsTest.test_docs_structure`, `test_docs_mapping` pass |
| AC2 | Met | `test_docs_links`, `test_docs_coverage` pass (14 subcommands, skills, agents covered) |
| AC3 | Met | refusals table with a new `refused — only a plain` row for `gh` (`hooks/gate.py:194-197`); `test_docs_refusals`, `test_docs_never_do` pass |
| AC4 | Met | glossary of 16 terms; `test_docs_glossary` passes; first-use links read by hand in `README.md:3-87` |
| AC5 | Met | invented worked example; `test_docs_example`, `test_docs_private_data` pass |
| AC6 | Met | `plugin.json` and `.claude-plugin/marketplace.json` descriptions refreshed; `claude plugin validate plugins/jb-sdlc-plugin`: passed |
| AC7 | Met | price table in `docs/cost-and-models.md`, aliases only; `test_docs_prices`, `TestSeventhReview::test_readme_names_aliases_not_versions` (extended to `docs/*.md`) pass |
| AC8 | Met | recipe stated once in `skills/sdlc-review/SKILL.md`, round-3 rule once in `references/council.md`; `test_docs_dedupe` and repointed `tests/test_council.py::DocsTest` pass |
| AC9 | Met | full suite 360 passed, 1 skipped (builder run after the fixes); 147 passed in my re-run of `test_docs.py`, `test_council.py`, `test_conformance.py`; `git diff main...HEAD --stat -- plugins/jb-sdlc-plugin/scripts plugins/jb-sdlc-plugin/hooks plugins/jb-sdlc-plugin/githooks` prints nothing; `plugin.json` 0.6.2 |

## Findings
| # | Severity | Where | Finding | Resolution |
|---|---|---|---|---|
| 1 | important | `README.md:31,117` | Worked example and glossary said you approve the review and every gate; Claude records build and review | Fixed in `e5bd6b9` |
| 2 | important | `docs/components.md:7-8,15` | Said you run `approve`, `reopen` and `abandon`; the skills run every command and only some need your words as `--note` | Fixed in `e5bd6b9`; approve row now lists `--note` and `--evidence` per gate |
| 3 | important | `README.md:19` | Said the hook tells you the active feature; it tells Claude | Fixed in `e5bd6b9`; points to `sdlc.py status` |
| 4 | important | `README.md:106` | The gh refusal was filed under the git-push row | Fixed in `e5bd6b9`; own row |
| 5 | nit | `README.md:27,34`, root `README.md:22` | Example said one file means lite; status command unnamed; root plugin row stale | Fixed in `e5bd6b9` |
| 6 | nit | `README.md:106` | gh row says "other than a plain `gh pr create`"; the hook also allows `gh pr new` and `gh release create\|new` | Deferred |
| 7 | nit | `docs/components.md:15`, `README.md:31,118` | approve row cell and two sentences are dense | Deferred |
| 8 | nit | `tests/test_docs.py:177-179` | New assertions pin exact prose | Accepted as regression guards |

## Follow-ups (deferred, none blocks shipping)
- `plugins/jb-sdlc-plugin/hooks/gate.py:4` docstring still says "README threat model"; the threat model now lives in `docs/security.md`. Code change, blocked by AC9 in this feature.
- Reword the gh row cause to include `gh pr new` and `gh release create|new`; move the per-gate approve rules out of the table cell.
- "Release history" in `docs/components.md` stops at 0.6.1; add 0.6.2 at the next release.
- Not verified: `claude plugin eval`; the installed plugin cache is 0.5.0, so update it after merge (`claude plugin update jb-sdlc-plugin@jb-claude-plugins`).

## Verdict: PASS
