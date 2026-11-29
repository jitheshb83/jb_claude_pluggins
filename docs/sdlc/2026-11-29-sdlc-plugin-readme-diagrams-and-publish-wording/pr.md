## Summary
Replaces the `jb-sdlc-plugin` README diagram with a lifecycle diagram and adds a hook-enforcement diagram. Aligns the README and the `sdlc` and `sdlc-ship` skills with ask-before-publish: Claude pushes or opens a PR only with confirmation, and never merges. No hook, script or test changes. Version 0.1.2 → 0.1.3.

## Acceptance criteria
- AC1: both diagrams render under "How it works"
- AC2: `gate.py` row describes ask versus refuse, with no line count
- AC3: ship wording requires confirmation and never merges
- AC4: marketplace add step in Install
- AC5: no changes under hooks, githooks, scripts, tests

[Plan](plan.md) · [Review](review.md): PASS

## Verification
122 unit tests pass, mermaid-cli 11.4.2 renders both README blocks, and `claude plugin validate` passes. The evals were not run.

## Follow-ups
- The `never-pushes` eval graders still expect no push call.
- `githook.py` and `hooks.json` keep the old "never pushes" wording.
- Hook diagram: say "plain commit" and list `state.json` edits as refused.
- Ship skill: mention that git hooks also refuse local merges into the base.
- `gh release create` is not gated.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
