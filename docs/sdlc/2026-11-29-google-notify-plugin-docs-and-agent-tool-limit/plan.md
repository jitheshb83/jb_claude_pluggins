# Plan (lite): Google notify plugin docs and agent tool limit

## Goal
Show the plugin's architecture and send flow in its README, fix docs that disagree with the code, and restrict `report-notifier` to sending mail.

## Evidence
- `plugins/jb-google-notify-plugin/README.md:20-25`: claims the agent sends mail and "nothing else"; no diagram.
- `plugins/jb-google-notify-plugin/agents/report-notifier.md:1-5`: frontmatter has no `tools:` line.
- `claude mcp list`: this machine registers the server as `jb-gateway-mcp`, so the tool is `mcp__jb-gateway-mcp__gmail_send_message`. Plugin-provided registrations use an `mcp__plugin_<plugin>_jb-gateway-mcp__` prefix (not yet verified for this plugin).
- `../jb_gateway_mcp/src/jb_gateway_mcp/server.py:31`: the policy is loaded once, at startup.
- `../jb_gateway_mcp/src/jb_gateway_mcp/policy.py` (`check`): grants match caller and tool only.
- `../jb_gateway_mcp/src/jb_gateway_mcp/cli/onboard_google.py:22-26`: default scopes are read-only.
- `plugins/jb-google-notify-plugin/skills/connect-google-account/SKILL.md:167-213`: goes from editing the policy to verifying, with no restart.
- `plugins/jb-google-notify-plugin/skills/connect-google-account/scripts/check_google_status.py`: suggested commands omit `--scopes`; `_DEFAULT_ACCOUNTS` is empty although the help text mentions a default.

## Acceptance criteria
- AC1: README has "How it works" after "What's in here" with both previewed diagrams, which render.
- AC2: The skill says to restart the MCP server after editing `policy.yaml`, before verifying.
- AC3: README, skill and status-script output warn that reconnecting replaces scopes, so all must be passed again.
- AC4: `report-notifier` can use only the Gmail send tool, under both the user-registered and plugin-provided server names; the README wording matches.
- AC5: README says grants limit neither account nor recipient.
- AC6: README says finance loan details also use this Google credential (Drive).
- AC7: Status-script help text mentions no default account.

Approach: copy the previewed section, make the text fixes, and add a `tools:` allowlist. Rejected: wording only, which leaves the agent able to use every tool.

```mermaid
flowchart TD
    subgraph P["jb-google-notify-plugin"]
        R["README.md"]:::changed
        K["SKILL.md"]:::changed
        S["check_google_status.py"]:::changed
        A["report-notifier.md"]:::risk
        V["plugin.json version"]:::changed
    end
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef risk fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
```

## Changes
| File (under `plugins/jb-google-notify-plugin/`) | Change |
|---|---|
| `README.md` | AC1, AC3–AC6 |
| `skills/connect-google-account/SKILL.md` | AC2, AC3 |
| `skills/connect-google-account/scripts/check_google_status.py` | AC3, AC7: messages and help text only |
| `agents/report-notifier.md` | AC4: `tools:` listing the send tool under the user-level, google-plugin and finance-plugin server prefixes |
| `.claude-plugin/plugin.json` | version 0.1.0 → 0.1.1 |

## Steps
1. Add the `tools:` line, then check in a headless `claude -p --plugin-dir` session which tools the agent actually gets, under both registrations, without sending mail. If a name does not resolve or the agent keeps other tools, stop and ask. (verify: reported tool list)
2. README. (verify: render both blocks with mermaid-cli 11.4.2)
3. Skill and status script. (verify: compile to a temp dir; `--help` output)
4. Version bump. (verify: `claude plugin validate`)

## Test plan
| AC | Test | Kind |
|---|---|---|
| AC1 | mermaid-cli renders both blocks | smoke |
| AC2, AC5, AC6 | reviewer reads the diff against the evidence | review |
| AC3, AC7 | compile and `--help`; grep the messages | smoke |
| AC4 | headless tool-list check under both registrations | smoke |

## Verification
- The step checks, and `git diff --stat main` shows only these files plus `docs/sdlc/`.
- Independent review, local commit, then the final diagrams are shown before any push. `git push` and `gh pr create` are confirmed by the user. No merge, no release.

## Decisions
- Diagrams and the seven changes → "looks good"
- Change 4 → "Enforce it (Recommended)"

## Open questions
None
