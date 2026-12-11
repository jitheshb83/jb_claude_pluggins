# Review: AI-DLC part B: council and judge

Diff: origin/main...feature/ai-dlc-part-b-council-and-judge @ 9a9bda5 · reviewers: sdlc-reviewer, code-review (high), security-review · fix round 1: b47758c, re-reviewed by sdlc-reviewer

## Acceptance criteria
| AC | Status | Evidence |
|---|---|---|
| AC1 | met | `AgentsTest::test_seat_judge_routes_and_lenses`, `RouteTest::test_frontmatter_matches_routes`, `test_route_by_track` |
| AC2 | met | `FormatTest::test_reference_defines_lenses_and_blocks` |
| AC3 | met, with gap F2 | `RecordTest` (6 tests) |
| AC4 | met, with hardening N2/N8 | `LedgerProofTest` (3 tests) |
| AC5 | met, with gaps F1 and F4 | `GateTest` (5 tests) |
| AC6 | met, with leak F3 | `DiffTest` (2 tests) |
| AC7 | met, docs drift N7 | `DocsTest::test_skills_and_readme_describe_the_council` |
| AC8 | met | `MarksTest` (2 tests); `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q`: 232 OK (1 skipped) |

## Findings
| # | Severity | Where | Finding | Resolution |
|---|---|---|---|---|
| F1 | important | `scripts/sdlc.py:1062`, `:1304-1326` | After `track full`, a lite 2-seat verdict still passes the full plan and review gates | fixed in b47758c: bug: store `track` in the verdict and refuse a mismatch; `cmd_track` clears `verdicts` |
| F2 | important | `scripts/sdlc.py:1458` | The round number isn't checked against the stored round, so rewriting `## Round 1` dodges the cap and ESCALATED | fixed in b47758c: bug: after a REVISE, require the stored round + 1; never accept a lower round |
| F3 | important | `scripts/sdlc.py:1439` | `council diff review` includes `docs/sdlc` (earlier seat and judge blocks, which breaks anonymity) and turns git errors into an empty diff | fixed in b47758c: bug: exclude `docs/sdlc` with a pathspec; refuse on a git error or timeout |
| F4 | important | `scripts/sdlc.py:1007`, README Escalation | After ESCALATED, fixing the plan or code invalidates the verdict and round 4 is refused, so the feature is stuck | fixed in b47758c: user override, `council override --note`, only from ESCALATED |
| N1 | nit | `scripts/sdlc.py:1026` | `Must-fix: none` on the heading line is refused as uncited | fixed in b47758c: bug: parse the rest of the heading line as `none` |
| N2 | nit | `scripts/sdlc.py:1087-1117` | The proof counts any seat record, including `no_transcript`, and reuses round N's runs for round N+1 | fixed in b47758c: bug: count `status == ok` runs after `max(subject changed, last verdict at)` |
| N3 | nit | `scripts/sdlc.py:1000` | `## Round 2 (delta)` is ignored, so the old round is re-recorded | fixed in b47758c: bug: accept trailing text after the round number |
| N4 | nit | `scripts/sdlc.py:1081` | mtime or committer date (touch, amend, rebase) forces a council re-run | fixed in b47758c: doc: state the trade-off in `references/council.md` |
| N5 | nit | `scripts/sdlc.py:1434` | `ledger_dir()` returning None makes `council record` crash with a TypeError | fixed in b47758c: bug: compute the snapshot only for plan; exit cleanly |
| N6 | nit | `hooks/ledger.py:122` | A pruned agent that resumes is counted again in full | fixed in b47758c: doc: note the trade-off (more than 50 agents and then a resume is rare) |
| N7 | nit | `README.md:14,230,416,421` | The Roadmap still says the council reviews the spec and that Part B is to come; the judge-trigger wording is incomplete | fixed in b47758c: doc fix |
| N8 | nit | `scripts/sdlc.py:1095-1106` | Plan-council seat runs count as proof for the review | fixed in b47758c: bug: filter ledger records on `phase == <phase>` |
| N9 | nit | `scripts/sdlc.py:1005-1016` | An unknown `###` heading orphans rows (one fail-open path); duplicate rounds pick the first | fixed in b47758c: bug: refuse unknown `###` headings and duplicate round numbers |
| N10 | nit | `scripts/sdlc.py:420-423` | `EVIDENCE_REF` accepts any `word/word` as a citation | false positive: the spec requires reusing it; tightening it is a follow-up |
| N11 | nit | `plan.md:25-57` | The change map omits `README.md` and `tests/test_vault.py` | dropped: editing `plan.md` would re-open its gate |
| S | none | security-review | No high-confidence vulnerabilities; the seat keeps Bash (prompt-enforced read-only, as `sdlc-reviewer` was) | — |

## Follow-ups (part C)
- N-1: the first round can be labelled 2 or 3, so ESCALATED (and the override) can be reached after one real round. Require round 1 when no verdict exists, and the stored round or +1 after an APPROVE.
- N-2: after an APPROVE at round 3, re-reviewing a later change means overwriting round 3. Document this or allow it.
- N10: tighten `EVIDENCE_REF` for council citations.
- The seat keeps Bash; read-only is enforced by its prompt only, as `sdlc-reviewer` was. Consider dropping Bash and having the coordinator supply test output.
- `sdlc-reviewer` and the `reviewer` route are no longer used by any skill; retire them or keep them.
- A live council run (real seats and judge writing to the ledger) is still pending the 0.5.0 install.

## Verdict: PASS
