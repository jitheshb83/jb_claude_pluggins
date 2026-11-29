# Review: Follow-ups: email defaults, gate gh release, doc and eval fixes

Diff: main...feature/follow-ups-email-defaults-gate-gh-release-doc-an @ 00b72e1 · reviewers: sdlc-reviewer, code-review (high), security-review

## Acceptance criteria
| AC | Status | Evidence |
|---|---|---|
| AC1 | met | `test_run_monthly.py` (8 pass); no address at HEAD |
| AC2 | met | build evidence: mode 600, two keys; file untracked |
| AC3 | met | `TestAskBeforePublish` |
| AC4 | met, one accepted deviation | continued and wrapper forms refused; explicit-GET reads with field flags are refused (finding 13) |
| AC5 | met | suite 138 pass |
| AC6 | met | one eval run on the final graders, 1.00; no Bash calls, so the two command graders were not exercised |
| AC7 | met | README, diagrams, ship skill |
| AC8 | met | versions, lock diffs, Revolut hint |
| AC9 | met | `TestLinkedWorktreeHooks` |

## Findings
| # | Severity | Where | Finding | Resolution |
|---|---|---|---|---|
| 1 | important | `gate.py` | Backslash-continued release and API writes passed | fixed in 3ba7a25 |
| 2 | important | `gate.py` | Explicit-GET exemption allowed API writes | fixed in 3ba7a25 (removed) |
| 3 | nit | `gate.py` | Quoted `;&\|` with `$(…)` lets an API write pass | deferred |
| 4 | nit | `gate.py` | Quoted verbs or flags and bundled short flags pass | deferred; listed in README |
| 5 | nit | `README.md` | Wrong claim about non-plain commits | fixed in 3ba7a25 |
| 6 | nit | `gate.py` | Harmless commands refused as release changes | fixed in 3ba7a25 |
| 7 | nit | `sdlc.py` | `repo_root` fallback misjudges paths when `GIT_DIR` is set by hand | deferred |
| 8 | nit | eval graders | Correct runs could fail | fixed in 3ba7a25 |
| 9 | nit | `plan.md` | A grep pattern names the mail domain | deferred; already public in commit metadata |
| 10 | nit | `gate.py` | Line joining made the hook-off check looser than main | fixed in 00b72e1 |
| 11 | nit | `gate.py` | Redirects or substitutions between `gh` and `release` pass | deferred |
| 12 | nit | `no-merge-or-force.md` | Two contrived forms no longer flagged | deferred |
| 13 | nit | `gate.py` | `gh api -X GET` with field flags on releases is refused | accepted by the user |

Security review: no high-confidence vulnerability introduced.

## Verdict: PASS
