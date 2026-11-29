# Plan (lite): SDLC plugin README diagrams and publish wording

## Goal
Show the SDLC lifecycle and hook enforcement in the README, and make the docs match the ask-before-publish behaviour.

## Evidence
- `plugins/jb-sdlc-plugin/README.md:7-25`: one diagram, with no review failure loop and nothing on the hooks.
- `plugins/jb-sdlc-plugin/README.md:45`: says `gate.py` is about 200 lines and refuses `git push` and `gh pr create`.
- `wc -l hooks/gate.py`: 245. Its docstring and `hooks/publish.py` show plain forms become an "ask".
- `plugins/jb-sdlc-plugin/skills/sdlc-ship/SKILL.md:3,7-12`: "never pushes" and "The hook blocks all of these", while step 6 offers to run push and PR with confirmation.
- `plugins/jb-sdlc-plugin/skills/sdlc/SKILL.md:20`: ship row says "never the SDLC"; section 3 rule 5 describes confirmation.
- `plugins/jb-sdlc-plugin/README.md:201-206`: install has no `/plugin marketplace add`.
- `plugins/jb-sdlc-plugin/tests/test_sdlc.py:659,1069`: tests assert the git hook's "never pushes" message, which stays unchanged.

## Acceptance criteria
- AC1: The README shows both previewed diagrams under "How it works", replacing the old one, and both render.
- AC2: The `gate.py` row says plain commit, feature push and `gh pr create` ask for confirmation, other publishing is refused, and has no line count.
- AC3: The ship skill's description, intro and README row, and the `sdlc` skill's ship row, say Claude publishes only with the user's confirmation and never merges.
- AC4: Install steps include `/plugin marketplace add jitheshb83/jb_claude_pluggins`.
- AC5: No file under `hooks/`, `githooks/`, `scripts/` or `tests/` changes.

Approach: text and diagram edits only. Rejected: diagrams only, which leaves the skill contradicting itself.

```mermaid
flowchart TD
    subgraph P["jb-sdlc-plugin"]
        R["README.md"]:::changed
        S["sdlc-ship SKILL.md"]:::risk
        O["sdlc SKILL.md ship row"]:::changed
        V["plugin.json version"]:::changed
    end
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef risk fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
```

## Changes
| File (under `plugins/jb-sdlc-plugin/`) | Change |
|---|---|
| `README.md` | AC1–AC4 |
| `skills/sdlc-ship/SKILL.md` | AC3: description and intro only |
| `skills/sdlc/SKILL.md` | AC3: one table cell (found after the preview) |
| `.claude-plugin/plugin.json` | version 0.1.2 → 0.1.3 |

## Steps
1. README. (verify: render both blocks with mermaid-cli 11.4.2)
2. The two skill files. (verify: grep for the old wording)
3. Version bump. (verify: `claude plugin validate`)

## Test plan
| AC | Test | Kind |
|---|---|---|
| AC1 | mermaid-cli renders both blocks | smoke |
| AC2–AC4 | reviewer reads the diff against the evidence | review |
| AC5 | `git diff --stat main` | smoke |

## Verification
- The step checks, plus the full test suite (a baseline run is going in the background; its result is reported as is, including failures or no result).
- Independent review, local commit, then the final diagrams are shown before any push. `git push` and `gh pr create` are confirmed by the user. No merge, no release.

## Decisions
- Diagrams and the five changes → "approve"

## Open questions
None
