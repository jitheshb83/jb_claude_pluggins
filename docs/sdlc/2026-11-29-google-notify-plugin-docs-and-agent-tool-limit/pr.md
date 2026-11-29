## Summary
Adds architecture and send-flow Mermaid diagrams to the `jb-google-notify-plugin` README, fixes docs on policy loading, scope replacement and shared credentials, and restricts the `report-notifier` agent to the Gmail send tool. Version 0.1.0 → 0.1.1.

**Behaviour change:** the agent now has only `gmail.send_message`, under a server registered as `jb-gateway-mcp` or provided by this plugin or `jb-finance-mcp-plugin`. Under any other server name it has no send tool.

## Acceptance criteria
- AC1: two rendering diagrams
- AC2: restart after editing `policy.yaml`
- AC3: reconnecting replaces scopes
- AC4: agent limited to the send tool
- AC5: grants limit neither account nor recipient
- AC6: loan details use a Google credential
- AC7: no default-account help text

[Plan](plan.md) · [Review](review.md): PASS, one diagram nit deferred

## Verification
A headless session showed only the send tool under all three registrations; no email was sent, so a real send through the restricted agent is untested. mermaid-cli 11.4.2 renders both README blocks, the status script compiles, and `claude plugin validate` passes.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
