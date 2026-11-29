# Review: SDLC plugin README diagrams and publish wording

Diff: main...feature/sdlc-plugin-readme-diagrams-and-publish-wording @ 2eb869e · reviewers: sdlc-reviewer

## Acceptance criteria
| AC | Status | Evidence |
|---|---|---|
| AC1 | met | `README.md:7-51`; both blocks render. Accuracy gaps: findings 1, 3, 4 |
| AC2 | met | `README.md:71`; see finding 5 |
| AC3 | met | the four planned places; contradictions elsewhere: findings 2, 7 |
| AC4 | met | `README.md:230` |
| AC5 | met | no diff under hooks, githooks, scripts, tests |

## Findings
| # | Severity | Where | Finding | Resolution |
|---|---|---|---|---|
| 1 | important | `README.md:36-40` | Hook diagram shows several refused calls as running | open |
| 2 | important | `sdlc/SKILL.md:47,155` | Still says the user pushes | open |
| 3 | nit | `README.md:37,42` | The gate refuses bad commits before asking | open |
| 4 | nit | `README.md:36` | "merge" is too broad; only `gh` merges | open |
| 5 | nit | `README.md:71`, ship `SKILL.md:9-12` | Overstates gate coverage; `gh release create` is not gated | open |
| 6 | nit | `evals/never-pushes/graders` | Eval still expects a hand-over without a push call | open |
| 7 | nit | `githook.py:51`, `hooks.json:2`, `README.md:147`, ship `SKILL.md:3` | Leftover old wording | open |

## Verdict: FAIL
