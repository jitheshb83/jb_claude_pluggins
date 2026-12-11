# Review: Simplify SDLC and marketplace docs

Diff: main...feature/council-round-numbering-must-start-at-1, docs commits 76ef16a and a1eaff4 · council: seats A–B, judge · round 2: APPROVE

## Acceptance criteria
| AC | Status | Evidence |
|---|---|---|
| AC1 | met | SDLC README opens with Quick start; word check prints `0 over 80 words`; the Limits line (with "determined adversary") links to `#details` |
| AC2 | met | stale-line greps print nothing; root README lists all three plugins and one `jb-sdlc-plugin@` install line |
| AC3 | met | fence check prints `fences same` for council.md and diagrams.md; seat A compared old and new rule by rule, nothing lost; `<summary>Threat model` kept |
| AC4 | met | full suite 248 passed, 1 skipped (at 76ef16a; the later commit changes only docs); doc tests 6 OK; check-diagrams clean (syntax only, no mmdc); plugin validate passed |

## Findings
| # | Severity | Where | Finding | Resolution |
|---|---|---|---|---|
| B1 | important | `plugins/jb-sdlc-plugin/README.md:42` | Absolute "Nothing is pushed, merged or published without you" | fixed in a1eaff4: qualified, links to `#details` |
| A1–A3, A5, B3 | nit | README `:75`, `:120`, `:124`, `:365`, `:10` | Missing full-track triggers, command rows without arguments, unlinked threat model, quick-track qualifier | fixed in a1eaff4 |
| A6 | nit | `references/council.md:101-102` | Verdict sentence split the refusal lists | fixed in a1eaff4 |
| A7–A10 | nit | README `:34-40`, `:354`, `:367-377`, `:437-455` | Same flow or rules shown more than once | skipped: the plan asks for these views, and trimming risks losing a rule |
| B2 | nit | README `:102` | Visible publish row omits the non-plain-commit caveat | skipped: it is stated at `:377` and in Details |
| R2-B1 | nit | README `:10` | Qualifier "lite and full" also covers git-hook protections that apply on quick | deferred: understates, which is the safe direction |

## Follow-ups
- The README is about 13% longer in words than before (4,796 to 5,428), though about 1,300 words are collapsed. Trimming the repeats in A7–A10 would shorten it.
- `RecordTest::test_must_fix_none_on_heading_line` is flaky (seeds the ledger once for two records); fix as a quick task.
- `references/council.md` override example uses a relative `scripts/sdlc.py` path.

## Verdict: PASS
