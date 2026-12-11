# Council: review

## Round 1

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/README.md:75 | Full-track triggers omit MCP tool exposure and codesigning (skills/sdlc/SKILL.md:27). |
| 2 | nit | plugins/jb-sdlc-plugin/README.md:120 | `new` row omits the required title (`sdlc.py new --help`). |
| 3 | nit | plugins/jb-sdlc-plugin/README.md:124 | `reopen` needs a gate argument (`sdlc.py reopen --help`). |
| 4 | nit | plugins/jb-sdlc-plugin/README.md:42 | "Nothing is pushed, merged or published without you" weakens the never-merge rule. |
| 5 | nit | plugins/jb-sdlc-plugin/README.md:365 | "see the threat model" has no link to the collapsed block. |
| 6 | nit | plugins/jb-sdlc-plugin/references/council.md:92-112 | Verdict sentence splits the refusal lists. |
| 7 | nit | plugins/jb-sdlc-plugin/README.md:367-377 | Push/commit rules appear three times. |
| 8 | nit | plugins/jb-sdlc-plugin/README.md:34-40 | Flow described three ways (:46-69, :71-75). |
| 9 | nit | plugins/jb-sdlc-plugin/README.md:437-455 | Roadmap part B repeats Council and judge. |
| 10 | nit | plugins/jb-sdlc-plugin/README.md:354 | Components sdlc.py row repeats Everyday commands. |
| 11 | nit | `git show 76ef16a~1:plugins/jb-sdlc-plugin/README.md` | Rule-by-rule: nothing lost; new claims accurate. |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | plugins/jb-sdlc-plugin/README.md:42 | Absolute publish claim contradicts Details (:558, :407); qualify or link to #details. |
| 2 | nit | plugins/jb-sdlc-plugin/README.md:102 | Visible publish row drops the non-plain-commit caveat (kept at :377, :549). |
| 3 | nit | plugins/jb-sdlc-plugin/README.md:10 | "Hooks refuse unapproved code" not true on quick (:103). |
| 4 | nit | plugins/jb-sdlc-plugin/README.md:407 | Safety statements kept. |
| 5 | nit | plugins/jb-sdlc-plugin/references/council.md:92-124 | Rules and seat/judge instructions kept. |
| 6 | nit | `git show 76ef16a -- docs/sdlc` | No private data. |
Seat verdict: REVISE

### Judge
Judge verdict: REVISE
Must-fix:
- A4, B1 plugins/jb-sdlc-plugin/README.md:42 qualify the absolute publish claim or link it to #details (Details :558-559, :407).
- A1 plugins/jb-sdlc-plugin/README.md:75 add MCP tool exposure and codesigning (skills/sdlc/SKILL.md:27).
- A2 plugins/jb-sdlc-plugin/README.md:120 `new "<title>" --why "<evidence>"` (scripts/sdlc.py:1538).
- A3 plugins/jb-sdlc-plugin/README.md:124 `reopen <gate>` (scripts/sdlc.py:1554).
- B3 plugins/jb-sdlc-plugin/README.md:10 "on lite and full" (:103).
- A5 plugins/jb-sdlc-plugin/README.md:365 link "threat model" to #details.
- A6 plugins/jb-sdlc-plugin/references/council.md:101-102 move the Verdict sentence below the second refusal list.
Dropped (uncited):
- none

## Round 2 (delta)

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/README.md:42 | Fix 1 done: claim qualified and `#details` resolves (heading at :457). |
| 2 | nit | plugins/jb-sdlc-plugin/README.md:75 | Fix 2 done: MCP tool exposure and codesigning listed (skills/sdlc/SKILL.md:27). |
| 3 | nit | plugins/jb-sdlc-plugin/README.md:120 | Fix 3 done: `new "<title>" --why` matches the parser (scripts/sdlc.py:1537-1543). |
| 4 | nit | plugins/jb-sdlc-plugin/README.md:124 | Fix 4 done: `reopen <gate>` matches the parser (scripts/sdlc.py:1553-1555). |
| 5 | nit | plugins/jb-sdlc-plugin/README.md:10 | Fix 5 done: "On lite and full". |
| 6 | nit | plugins/jb-sdlc-plugin/README.md:365 | Fix 6 done: threat model linked. |
| 7 | nit | plugins/jb-sdlc-plugin/references/council.md:101-112 | Fix 7 done: only the Verdict sentence moved. |
| 8 | nit | `git diff` of README.md and references/council.md | No fenced block touched; nothing new introduced. |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | plugins/jb-sdlc-plugin/README.md:10 | The qualifier now also covers the git-hook protections that apply on quick too (README:103); understates, safe direction. Suggest "refuse unapproved code (lite and full)". |
| 2 | nit | plugins/jb-sdlc-plugin/README.md:42 | "the kit never merges" is still absolute (`SDLC_GATES=off` :407, limits :558-559), but it links to the limits. Acceptable. |
| 3 | nit | plugins/jb-sdlc-plugin/README.md:365 | Link works; the target block is collapsed. |
| 4 | nit | plugins/jb-sdlc-plugin/README.md:407 | Allow-push caveat unchanged and covered. |
| 5 | nit | plugins/jb-sdlc-plugin/references/council.md:98-111 | Only the Verdict sentence moved; no rule weakened. |
Seat verdict: APPROVE
