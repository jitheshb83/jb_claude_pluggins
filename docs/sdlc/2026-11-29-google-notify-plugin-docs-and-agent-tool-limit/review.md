# Review: Google notify plugin docs and agent tool limit

Diff: main...feature/google-notify-plugin-docs-and-agent-tool-limit @ 68f6abc · reviewers: sdlc-reviewer

## Acceptance criteria
| AC | Status | Evidence |
|---|---|---|
| AC1 | met | README "How it works"; both blocks render |
| AC2 | met | `SKILL.md` Step 5; `server.py:31` |
| AC3 | met | README, `SKILL.md`, status-script footer |
| AC4 | met | `tools:` line; headless tool list under three registrations. No email sent |
| AC5 | met | `policy.py` `check` |
| AC6 | met | `loans.py:155` |
| AC7 | met | docstring, help and error text |

## Findings
| # | Severity | Where | Finding | Resolution |
|---|---|---|---|---|
| 1 | pre-existing | finance `run_monthly.sh:32-33` | Personal email addresses as tracked defaults | follow-up, outside this plan |
| 2 | nit | status script, SKILL, README | `--scopes` needs full URLs | fixed in 68f6abc |
| 3 | nit | `report-notifier.md` | Agent inputs must come from the caller | fixed in 68f6abc |
| 4 | nit | README diagram 1 | No onboarding link to Google | fixed in 68f6abc |
| 5 | nit | README diagram 2 | Missing error paths | partly fixed; see 5a |
| 5a | nit | README diagram 2 | Never-connected and invalid-input errors are drawn after the Gmail call | deferred |
| 6 | nit | README | Loan-sheet credential and bypass wording | fixed in 68f6abc |
| 7 | nit | status script | Leftover default-account text | fixed in 68f6abc |
| 8 | nit | README | Misplaced paragraphs | fixed in 68f6abc |

## Verdict: PASS
