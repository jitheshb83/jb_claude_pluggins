# feat(sdlc): AI-DLC part C1: conformance, generated PR body, merge marker (0.6.0)

Adds the conformance step to the review gate, a generated PR section, and a merge marker in `status`, and retires the unused reviewer agent.

- **`sdlc.py conformance`** writes `conformance.md`: each acceptance criterion mapped to its test, each changed file mapped to a plan row, gaps listed. `approve review` refuses a missing, out-of-date or gap-bearing run, for features created from this version only. `--accept "<user's words>"` waives unplanned files; the words stay in `state.json` and never reach `conformance.md`, the PR body or history.
- **`sdlc.py pr-body [--write]`** prints a `## Council and cost` section: council verdicts, the conformance result, accepted files, and tokens and cost per phase (`null` where the ledger has no figure). `--write` replaces or appends it in an existing `pr.md`. `approve ship` refuses a `pr.md` without the current council, conformance and accepted-file lines; cost lines are not compared.
- **`status`** gains a `merge` field for shipped features: `merged #N`, `merged`, `awaiting` or `unknown`. `phase` and the hooks are unchanged.
- **Retired:** the `sdlc-reviewer` agent and the `reviewer` and `conformance` routes.

## Acceptance criteria
- AC1: `conformance` writes the AC and file tables and lists gaps, failing closed on a missing base or failed diff.
- AC2: `approve review` refuses missing, stale or gapped conformance; `--accept` covers only unplanned files, with the words kept in `state.json`.
- AC3: `pr-body` prints council, conformance and cost lines, metadata only, `null` where unknown.
- AC4: `approve ship` requires the current council, conformance and accepted-file lines in `pr.md`.
- AC5: `status` shows `merge` for shipped features without changing `phase`.
- AC6: the reviewer agent and the two routes are removed.
- AC7: the suite passes, stdlib only, documented in the README.

## Links
- Spec: `docs/sdlc/2026-12-11-ai-dlc-part-c-conformance-coordinated-ship-and-d/spec.md`
- Plan: `docs/sdlc/2026-12-11-ai-dlc-part-c-conformance-coordinated-ship-and-d/plan.md` (plan council: APPROVE at round 3)
- Review: `docs/sdlc/2026-12-11-ai-dlc-part-c-conformance-coordinated-ship-and-d/review.md` (code council: APPROVE at round 2; `code-review` and `security-review` found no important issues)

## Notes
- The new gates are exercised by unit and end-to-end tests only: this feature's own review ran under the installed 0.5.x script.
- Deferred to C2: N-2, a stricter evidence check, seats without Bash, `status` latency for unmerged features, and smaller nits listed in `review.md`.

## Council and cost

- plan council: APPROVE, round 3, full track, plan sha256 948c5096
- review council: APPROVE, round 2, full track, head 772bb617
- conformance: not run

| Phase | Tokens | Cost USD |
|---|---|---|
| spec | 1969087 | null |
| plan | 21316127 | null |
| build | 16486135 | null |
| review | 11125807 | null |
| ship | null | null |
| total | 50897156 | null |
