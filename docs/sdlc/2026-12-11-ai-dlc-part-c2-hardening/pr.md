# feat(sdlc): AI-DLC part C2: hardening (0.6.1)

Hardens the council and ship gates after C1: stricter council citations, seats without Bash, a cached merge lookup in `status`, and the C1 leftovers.

- **Council citations:** `EVIDENCE_REF` now accepts only `path:line`, a path with a file extension, or a backticked command. Bare `word/word` such as `and/or` no longer passes anywhere it is used.
- **Seats without Bash:** `sdlc-seat` has `Read, Grep, Glob`. `sdlc.py council diff review --write` saves the diff under the local ledger dir (0600 file, 0700 dir, symlinks refused); the coordinator saves test output next to it in one guarded command, and seats Read both files.
- **Round 3:** a re-review after an APPROVE at round 3 re-records round 3; there is no round 4. Documented in `council.md` and the README.
- **`status` latency:** `merge_state` caches `merged #N` for good and `awaiting` for 120 s in `.git/sdlc-merge-cache.json`; `unknown` and `SDLC_NO_GH` are never cached.
- **C1 leftovers:** symlink refusal for `conformance.md`, `git()` no longer strips leading spaces from `-z` file names, `approve ship` refuses a `pr.md` with no description text, a README warning that `--accept` words are committed in `state.json`, and trimmed duplicate skill and README text.

## Acceptance criteria
- AC1: re-reviewing after an APPROVE at round 3 is documented as re-recording round 3, with a test pinning it.
- AC2: `EVIDENCE_REF` accepts only the three citation shapes, everywhere it is used.
- AC3: seats have no Bash; the coordinator saves the diff and test output under the local ledger dir and names both files in each seat brief.
- AC4: a second `status` makes no `gh` call within the cache window; `unknown` is never cached.
- AC5: symlink refusal, `-z` names kept intact, the `--accept` warning, and the trimmed docs.
- AC6: `approve ship` refuses a skeleton `pr.md`.
- AC7: the suite passes, standard library only, version 0.6.1, roadmap updated.

## Links
- Spec: `docs/sdlc/2026-12-11-ai-dlc-part-c2-hardening/spec.md`
- Plan: `docs/sdlc/2026-12-11-ai-dlc-part-c2-hardening/plan.md` (plan council: APPROVE at round 3)
- Review: `docs/sdlc/2026-12-11-ai-dlc-part-c2-hardening/review.md` (code council: APPROVE at round 2; `code-review` and `security-review` run, one important finding fixed)

## Evidence
- `python3 -m pytest -q` in `plugins/jb-sdlc-plugin`: 348 passed, 1 skipped; `claude plugin validate plugins/jb-sdlc-plugin`: passed.

## Notes
- Plan deviation accepted by the author: only the review phase gets `--write`; plan seats Read `plan.md`.
- Not verifiable here: a Bash-less seat (the installed plugin cache is 0.5.0, so this review's seats still had Bash) and the live `gh` path behind the merge cache (mocked). The first review council after the plugin updates is the live check.
- Deferred nits are listed under Follow-ups in `review.md`.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

## Council and cost

- plan council: APPROVE, round 3, full track, plan sha256 a2fdcd9c
- review council: APPROVE, round 2, full track, head aa422c32
- conformance: no gaps at head aa422c32

| Phase | Tokens | Cost USD |
|---|---|---|
| spec | 566935 | null |
| plan | 7633909 | null |
| build | 6791552 | null |
| review | 6547753 | null |
| ship | null | null |
| total | 21540149 | null |
