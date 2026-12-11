# docs(sdlc): simplify the SDLC plugin and marketplace READMEs

Rewrites the SDLC plugin README to lead with usage: what the kit does, a quick start, and what you approve at each step. The long gate and threat-model detail moves into collapsible blocks under a final `## Details`. The marketplace README now describes all three plugins and says which need `jb_gateway_mcp`. `references/council.md` and `diagrams.md` get plainer prose with every rule and code block unchanged. No rule was dropped. Stale text about the old reviewer and the two-plugin wording is fixed.

## Acceptance criteria
- AC1: the README opens with a quick start, no passage outside the collapsed blocks is over 80 words, and a visible Limits line says the gates stop mistakes, not a determined adversary.
- AC2: no stale reviewer lines; the root README covers three plugins and lists the SDLC install.
- AC3: every rule is still stated; fenced blocks in `council.md` and `diagrams.md` are byte-identical to `main`; the `Threat model` label is kept.
- AC4: the suite passes and the diagram lint is clean.

## Links
- Plan: `docs/sdlc/2026-12-11-simplify-sdlc-and-marketplace-docs/plan.md` (plan council: APPROVE at round 2)
- Review: `docs/sdlc/2026-12-11-simplify-sdlc-and-marketplace-docs/review.md` (code council: APPROVE at round 2)

## Evidence
Full suite: 248 passed, 1 skipped. Word check, fence check, stale-line searches, `check-diagrams` and `claude plugin validate`: pass. No full mermaid render (mmdc isn't installed).

## Notes
- The README is about 13% longer in total words, with about 1,300 words collapsed. Trimming repeated passages is a follow-up.
- No version bump: the docs ship with 0.5.1 from the round-numbering fix in the same PR.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
