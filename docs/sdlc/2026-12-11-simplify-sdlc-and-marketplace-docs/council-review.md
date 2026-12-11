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
