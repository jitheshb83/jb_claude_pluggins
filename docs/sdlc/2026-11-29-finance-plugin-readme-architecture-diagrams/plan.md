# Plan (lite): Finance plugin README architecture diagrams

## Goal
Show the finance plugin's architecture and report flow in its README, and fix the docs that disagree with the code.

## Evidence
- `plugins/jb-finance-mcp-plugin/README.md:11-56`: no diagram and no card import.
- `plugins/jb-finance-mcp-plugin/skills/finance-report/scripts/generate_report.py:67`: imports the bank adapter directly.
- `../jb_gateway_mcp/src/jb_gateway_mcp/router.py:50`: the policy check happens in the MCP router.
- `plugins/jb-finance-mcp-plugin/skills/finance-report/scripts/loans.py:155`: builds a Drive client from stored credentials.
- `../jb_gateway_mcp/src/jb_gateway_mcp/cli/onboard_google.py:25`: `drive.readonly` is in the scope list there.
- `plugins/jb-finance-mcp-plugin/skills/finance-report/scripts/notify_email.py:11`: the incorrect policy claim.
- `plugins/jb-finance-mcp-plugin/skills/finance-report/SKILL.md:16`: only mentions `gmail.send`, so it stays unchanged.

## Acceptance criteria
- AC1: The README has "How it works" after "What's in here", with the two previewed Mermaid diagrams, both of which render.
- AC2: "What's in here" mentions credit-card statement PDF import.
- AC3: The README says the skill scripts bypass `policy.yaml`.
- AC4: Prerequisites say loan details need a stored Google credential with `drive.readonly`.
- AC5: The `notify_email.py` docstring requires the `gmail.send` OAuth scope and no longer claims a `policy.yaml` grant.

Approach: copy the previewed section into the README and make the small text fixes. Rejected: diagrams only, which leaves the docs wrong about `policy.yaml`.

```mermaid
flowchart TD
    subgraph P["jb-finance-mcp-plugin"]
        R["README.md"]:::changed
        N["notify_email.py docstring"]:::changed
        V["plugin.json version"]:::changed
    end
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
```

## Changes
| File (under `plugins/jb-finance-mcp-plugin/`) | Change |
|---|---|
| `README.md` | AC1–AC4 |
| `skills/finance-report/scripts/notify_email.py` | AC5, docstring only |
| `.claude-plugin/plugin.json` | version 0.3.0 → 0.3.1 |

## Steps
1. Edit the README, using the previewed section. (verify: render both Mermaid blocks with mermaid-cli 11.4.2)
2. Fix the docstring. (verify: `python3 -m py_compile` on the script, output to a temp dir)
3. Bump the version. (verify: `claude plugin validate plugins/jb-finance-mcp-plugin`)

## Test plan
| AC | Test | Kind |
|---|---|---|
| AC1 | mermaid-cli renders every README block | smoke |
| AC2–AC4 | reviewer reads the diff against the evidence | review |
| AC5 | compile, plus grep shows no `policy.yaml grant` claim | smoke |

## Verification
- The three step checks above, and `git diff --stat main` shows only these files plus `docs/sdlc/`.
- Then independent review, local commit, and `git push` / `gh pr create`, each confirmed in the permission prompt. No merge.

## Decisions
- Preview diagrams acceptable? → "looks okay"
- "Local repo" → read as a new local branch, `feature/finance-plugin-readme-architecture-diagrams`.
- Email defaults in `run_monthly.sh` → not requested, left out.

## Open questions
None
