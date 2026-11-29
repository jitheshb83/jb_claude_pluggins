## Summary
Adds architecture and report-run Mermaid diagrams to the `jb-finance-mcp-plugin` README, documents card statement import and loan prerequisites, and corrects the claim that the skill scripts are covered by `policy.yaml`. Version 0.3.0 → 0.3.1.

## Acceptance criteria
- AC1: "How it works" section with two rendering diagrams
- AC2: card statement PDF import mentioned
- AC3: README states the scripts bypass `policy.yaml`
- AC4: loan details prerequisite (`drive.readonly`)
- AC5: `notify_email.py` docstring requires the `gmail.send` scope

[Plan](plan.md) · [Review](review.md): PASS, one nit deferred

## Verification
mermaid-cli 11.4.2 renders both README blocks; `claude plugin validate` passes; `notify_email.py` compiles. The `jb-sdlc-plugin` test suite covers no changed file and has no result (stopped after about 12 minutes).

## Follow-ups
- `run_monthly.sh` has personal email addresses as defaults.
- Loan-sheet flags are cached only after a successful fetch; the README wording could say so.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
