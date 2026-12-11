## Summary
This is part A of moving jb-sdlc-plugin to AI-DLC. Every feature gets a context vault, and a cost ledger records metadata only, never prompts or outputs. It logs every subagent run and coordinator turn, with token usage deduplicated by `message.id`. One routing table now sets the model and effort for each role: Opus is used only by the full-track judge, at medium effort. `new` now requires an evidence-cited reason for the track, and when the token budget runs out the next subagent spawn asks first. Parts B (council and judge) and C (conformance and auto-PR) follow.

## Acceptance criteria
- AC1: the vault is scaffolded on `new`, written only through `sdlc.py vault note|log|show`, and the gate refuses edit-tool writes to it.
- AC2: SubagentStop and Stop write allowlisted ledger records, deduplicated and filtered by branch. Usage missing from the transcript is stored as null, and cost appears only when the user has supplied prices.
- AC3: `sdlc.py route <role>` gives the model alias and effort. Tests enforce the Opus rule and that agent frontmatter matches the table.
- AC4: `new --why` requires a rationale that cites evidence.
- AC5: a budget can be set in `~/.claude/sdlc.json`. Once it's used up, the gate asks before each Agent spawn. Cache reads are excluded from the budget.
- AC6: `status` shows the rationale, progress, spend and budget left, and the skills act as coordinator through `route`.
- AC7: no regressions, and the new code uses the standard library only.

## Docs
[spec](spec.md) · [plan](plan.md) · [review](review.md)

## Evidence
`python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q`: 211 OK (1 skipped). `claude plugin validate`: passed. Review: 14 findings fixed in one round, re-review PASS. Security review: no high-confidence vulnerabilities. The live check after installing the plugin is still pending.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
