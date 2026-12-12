# Review: AI-DLC part C2: hardening

Diff: main...feature/ai-dlc-part-c2-hardening @ aa422c3 · council: seats A–D, judge (round 1), code-review, security-review · round 2: APPROVE

## Acceptance criteria
| AC | Status | Evidence |
|---|---|---|
| AC1 | Met | `references/council.md` and README state the round-3 re-record rule; `RecordTest.test_rerecord_round_three_after_approve_and_no_round_four`, `DocsTest.test_round_three_rerecord_documented` pass |
| AC2 | Met | `EVIDENCE_REF` at `scripts/sdlc.py:499-503`; `EvidenceRefTest` accepts and rejects, `RecordTest.test_evidence_ref_loose_citation_refused` passes; no existing fixture needed changes |
| AC3 | Met, one deviation | seat tools `Read, Grep, Glob` (`agents/sdlc-seat.md`), `council diff review --write` (`scripts/sdlc.py:1770-1797`), `DiffWriteTest`, `DocsTest.test_seat_input_files_documented`; used for real in this review. Deviation accepted at plan approval: plan seats Read `plan.md`, so only review gets `--write` |
| AC4 | Met | merge cache (`scripts/sdlc.py:218-285`), eight `MergeTest.test_merge_cache_*` tests with `_gh_pr_lookup`, `_merge_clock` and `_branch_created` patched |
| AC5 | Met | `GenerateTest.test_symlinked_conformance_refused`, `test_leading_space_file_listed`, `DocsTest.test_c2_docs_needles` (README `--accept` warning, trimmed conformance paragraph, recipe stated once) |
| AC6 | Met | `ShipGateTest.test_ship_refuses_skeleton_pr_md` plus the two pass cases |
| AC7 | Met | `python3 -m pytest -q`: 348 passed, 1 skipped; `claude plugin validate`: passed; `plugin.json` 0.6.1; roadmap shows C2 shipped |

## Findings
| # | Severity | Where | Finding | Resolution |
|---|---|---|---|---|
| 1 | important | `skills/sdlc-review/SKILL.md:29-31`, `references/council.md:43-45` | The seat-input recipe had no guard: a failed `--write` left `P` empty, `dirname ""` is `.`, and test output would land in the working tree (judge must-fix, from code-review and seats A, B, C) | Fixed in `b84f386`: one guarded command with `&& [ -n "$P" ] &&`; needle test extended; behaviour simulated and re-checked by seats A and B in round 2 |
| 2 | nit | `README.md:222-224` | The conformance trim left a dangling colon and a fragment | Fixed in `aa422c3` |
| 3 | nit | `scripts/sdlc.py:499-503` | Extensionless citations such as `Makefile:12` are rejected by the stricter `EVIDENCE_REF` | Deferred, see Follow-ups |
| 4 | nit | `scripts/sdlc.py:235` | A cached `merged #` value is not fullmatch-validated; display only | Deferred |
| 5 | nit | `scripts/sdlc.py:61-71`, `:1782` | `git(raw=True)` keeps strict UTF-8 decoding, so `--write` raises on a diff with non-UTF-8 bytes (the non-write path already did) | Deferred |
| 6 | nit | council docs | The recipe and the round-3 rule are stated in several files; agent-facing docs grew by about 350 words | Deferred |

## Follow-ups (deferred, none blocks shipping)
- Accept extensionless filenames with a line (`Makefile:12`) in `EVIDENCE_REF`, or document the limit.
- Validate cached merge strings with `re.fullmatch(r"merged #\d+", ...)` and prune old cache entries.
- Catch `UnicodeDecodeError` in `_write_review_input`, or decode with `errors="replace"`.
- `awaiting` can be stale for up to 120 s after a merge, and the cache read-modify-write is unlocked: display only, by design.
- `pr_ship_check` counts a placeholder such as `<!-- TODO -->` as description text.
- `test_c2_docs_needles` hard-codes `0.6.1`, so it needs an edit at the next release.
- Dedupe the recipe and round-3 text across `council.md`, the review skill and the README.
- Not verifiable in this session: a Bash-less seat (the installed plugin cache is 0.5.0, so every seat here still had Bash), and the live `gh` path behind the merge cache (mocked). The first review council after the plugin updates is the live check.

## Verdict: PASS
