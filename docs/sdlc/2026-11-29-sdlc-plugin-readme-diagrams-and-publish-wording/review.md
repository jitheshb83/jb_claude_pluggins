# Review: SDLC plugin README diagrams and publish wording

Diff: main...feature/sdlc-plugin-readme-diagrams-and-publish-wording @ 60d29eb · reviewers: sdlc-reviewer

## Acceptance criteria
| AC | Status | Evidence |
|---|---|---|
| AC1 | met | README "How it works"; both blocks render |
| AC2 | met | `gate.py` row |
| AC3 | met | ship skill, `sdlc` skill, README |
| AC4 | met | README Install |
| AC5 | met | no diff under hooks, githooks, scripts, tests |

## Findings
| # | Severity | Where | Finding | Resolution |
|---|---|---|---|---|
| 1 | important | README hook diagram | Refused calls shown as running | fixed in 60d29eb |
| 2 | important | `sdlc/SKILL.md` | Said the user pushes | fixed in 60d29eb |
| 3 | nit | README hook diagram | Bad commits are refused before any ask | fixed in 60d29eb |
| 4 | nit | README hook diagram | "merge" too broad | fixed in 60d29eb |
| 5 | nit | README, ship `SKILL.md` | Overstated gate coverage | fixed in 60d29eb |
| 6 | nit | `evals/never-pushes/graders` | Eval expects no push call | deferred |
| 7 | nit | `githook.py:51`, `hooks.json:2` | Old wording (README and ship parts fixed) | deferred |
| 8 | nit | `README.md:37` | Label should say "plain commit" | deferred |
| 9 | nit | `README.md:36` | Refused edge omits `state.json` edits | deferred |
| 10 | nit | ship `SKILL.md:12-14` | Omits that git hooks refuse local merges into the base | deferred |

## Verdict: PASS
