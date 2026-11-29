# Review: Finance plugin README architecture diagrams

Diff: main...feature/finance-plugin-readme-architecture-diagrams @ ab4a1e1 · reviewers: sdlc-reviewer

## Acceptance criteria
| AC | Status | Evidence |
|---|---|---|
| AC1 | met | `README.md:30-91`; both blocks render. Accuracy gaps (findings 1, 3, 4) fixed |
| AC2 | met | `README.md:22-24` |
| AC3 | met | `README.md:32-35` |
| AC4 | met | `README.md:120-123` |
| AC5 | met | `notify_email.py:11-13`; compiles |

Not verified: the `jb-sdlc-plugin` test suite (covers no changed file) was stopped after about 12 minutes without a result.

## Findings
| # | Severity | Where | Finding | Resolution |
|---|---|---|---|---|
| 1 | important | `README.md:32-33` | Says chat questions are gated by `policy.yaml`; chat can also run the unchecked skill scripts | fixed in ab4a1e1 |
| 2 | pre-existing | `run_monthly.sh:32-33` | Personal email addresses as tracked defaults | follow-up, outside this plan |
| 3 | nit | `README.md:41-63` | Diagram omits `connect-bank-account`'s direct library path | fixed in ab4a1e1 |
| 4 | nit | `README.md:78-85` | Report diagram omits failure email, live balance and loan calls, and that the card split needs PDFs | fixed in ab4a1e1 |
| 5 | nit | `README.md:120-123` | Loan details also need `--loan-sheet-account` and `--loan-sheet-id` on the first run | fixed in ab4a1e1 |
| 6 | nit | `README.md:120-123` | No warning that re-consent replaces stored scopes | fixed in ab4a1e1 |
| 7 | nit | `README.md:127-128` | Loan-sheet flags are cached only after a successful fetch | deferred |

## Verdict: PASS
