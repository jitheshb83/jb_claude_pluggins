## Summary
- Removes the hard-coded email addresses from `run_monthly.sh`; it reads them from the environment or `~/.jb_gateway_mcp/finance-report.env`.
- The SDLC gate now covers `gh pr new` and `gh release` commands, and linked-worktree commits are no longer wrongly refused.
- Fixes the doc and eval points left over from the three README reviews.

Versions: finance 0.3.2, google-notify 0.1.2, sdlc 0.2.0.

## Before updating
- **Monthly email:** without both `FROM_ACCOUNT` and `TO_ADDRESS`, the report still runs but no email is sent.
- **New gate behaviour:** plain `gh pr create|new` and `gh release create|new` ask for confirmation. Other release changes and API writes to releases are refused, including explicit-GET API calls that pass field flags.

## Acceptance criteria
AC1–AC8 in the [spec](spec.md), AC9 in the [plan](plan.md). The [review](review.md) passed.

## Verification
138 SDLC and 8 finance unit tests pass and `claude plugin validate` passes. The `never-pushes` eval scored 1.00 in one run; Claude made no Bash calls in it, so its two command graders were not exercised. The new gate has not run in a live session, and no email was sent.

## Follow-ups
- The gate misses deliberately unusual forms: quoted verbs or flags, bundled short flags, quoted separators with `$(…)`, and redirects or substitutions between `gh` and `release`.
- `repo_root` fallback with a hand-set `GIT_DIR`; two contrived forms missed by the eval grader.
- `gate.py` is at its tested size limit; further coverage should move to a separate module.
- Old addresses remain in Git history.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
