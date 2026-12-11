# Council: plan

## Round 1

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plugins/jb-sdlc-plugin/scripts/sdlc.py:1002 | `parse_round` and refusals (:1002, :1486) point at the round template in references/council.md:67-90; only needles guard it (test_council.py:43-46). Add a byte-identical fence check against `git show main:<file>`. |
| 2 | nit | plugins/jb-sdlc-plugin/README.md:131 | Third stale reviewer line, missed by the AC2 grep. |
| 3 | nit | plugins/jb-sdlc-plugin/README.md:84 | AC2 grep can't be empty: :84 rightly names the `sdlc-reviewer` agent. |
| 4 | nit | README.md:3-4 | More stale two-plugin wording (:3-4, :35-37, :41, :50, :57-58). |
| 5 | nit | plugins/jb-sdlc-plugin/README.md:294 | `awk 'NR==294{print NF}'` gives 450 words, not ~1,500. |
| 6 | nit | plugins/jb-sdlc-plugin/references/council.md:134 | Override example uses relative `python3 scripts/sdlc.py`. |
| 7 | nit | plugins/jb-sdlc-plugin/README.md:141 | Approach doesn't place Parallelism, Vault/ledger/routing (:185), Rules (:290), What the hooks stop (:44). |
| 8 | nit | docs/sdlc/2026-12-11-simplify-sdlc-and-marketplace-docs/plan.md:82 | Test plan class names incomplete (test_sdlc.py:1118). |
| 9 | nit | docs/sdlc/2026-12-11-simplify-sdlc-and-marketplace-docs/plan.md:73 | AC1 word check not reproducible; inline it. |
Seat verdict: REVISE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | docs/sdlc/2026-12-11-simplify-sdlc-and-marketplace-docs/plan.md:27 | Visible gate summary sits apart from the collapsed limits (README.md:318-321, :388-400); require a visible one-line limit statement linking to `## Details`. |
| 2 | important | plugins/jb-sdlc-plugin/README.md:311-316 | Fail-open note, python3-missing blocking and the `SDLC_ALLOW_PUSH=1` caveat (:305) have no destination; keep their meaning. |
| 3 | nit | plugins/jb-sdlc-plugin/references/council.md:92-124 | AC3 rests on an unnamed seat; keep normative words in council.md and the threat model. |
| 4 | nit | plugins/jb-sdlc-plugin/README.md:44-66 | Say whether the "What the hooks stop" diagram stays. |
| 5 | nit | plugins/jb-sdlc-plugin/hooks/gate.py:4 | Keep the exact "Threat model" label, ideally as a `<summary>` or heading. |
Seat verdict: REVISE

### Judge
Judge verdict: REVISE
Must-fix:
- A1, B3 plugins/jb-sdlc-plugin/scripts/sdlc.py:1002 add a byte-identical fenced-block check of council.md and diagrams.md against `git show main:<file>`, and list the rule text the seat must keep (council.md:92-124, README.md:318-321).
- B1, B5 docs/sdlc/2026-12-11-simplify-sdlc-and-marketplace-docs/plan.md:27 require a visible one-line limit statement linking to `## Details`, checked in AC1/AC3; keep the exact "Threat model" label (hooks/gate.py:4, skills/sdlc-review/SKILL.md:46).
- B2, A7, B4 plugins/jb-sdlc-plugin/README.md:44 name a destination for What the hooks stop (:44), Parallelism (:141), Vault, ledger and routing (:185), Rules (:290), the `SDLC_ALLOW_PUSH=1` caveat (:305) and the fail-open/python3 notes (:311-316), keeping safety statements in full meaning.
- A2, A4 plugins/jb-sdlc-plugin/README.md:131 list it and the root README two-plugin lines (README.md:3-4, :35-37, :41, :50, :57-58) in Evidence and widen the AC2 check.
- A5, A8, A9 plugins/jb-sdlc-plugin/tests/test_sdlc.py:1118 fix the 450-word figure, name TestDiagrams and TestSeventhReview, and inline the AC1 word check.
Dropped (uncited):
- none

## Round 2 (delta)

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | README.md:3-4 | The AC2 root grep misses the "pair with jb_gateway_mcp" intro. |
| 2 | nit | plugins/jb-sdlc-plugin/README.md:357-368 | The uv exemption sits inside the threat-model range `:318-386`; say whether it moves out or stays. |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/README.md:290-298 | Add Rules (`:290-298`) and the uv exemption (`:357-368`) to AC3's explicit list. |
| 2 | nit | `grep -n "## Details" plugins/jb-sdlc-plugin/README.md` | The word check strips `<details>`, so the visible limit line needs its own grep for a fixed phrase. |
Seat verdict: APPROVE
