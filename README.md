# jb_claude_pluggins

A Claude Code plugin marketplace with three plugins. Two of them package
skills and agents on top of
[jb_gateway_mcp](https://github.com/jitheshb83/jb_gateway_mcp), a
standalone, credential-holding MCP gateway to Google APIs (Gmail, Calendar,
Drive) and read-only bank data (Enable Banking: DNB, Nordea, Revolut). The
third, the SDLC plugin, works in any git repo on its own.

`jb_gateway_mcp` lives in its own repo and stays a plain, standalone MCP
server, with no plugin-specific code in it. The finance and Google plugins
only package skills and agents and declare how to launch it. Nothing in
either repo carries credentials or account data; every user connects their
own accounts locally.

## Plugins in this marketplace

| Plugin | Purpose | Needs `jb_gateway_mcp` |
|---|---|---|
| [`jb-finance-mcp-plugin`](plugins/jb-finance-mcp-plugin/) | Bank account onboarding + local HTML finance reports | yes |
| [`jb-google-notify-plugin`](plugins/jb-google-notify-plugin/) | Google account onboarding + report/notification delivery via Gmail | yes |
| [`jb-sdlc-plugin`](plugins/jb-sdlc-plugin/) | Lean AI SDLC (Spec → Plan → Build → Review → Ship) with hook-enforced gates, a council of read-only reviewers, a conformance check, a generated PR body, a per-feature context vault, a token/cost ledger with budgets, and one model-routing table | no |

Each plugin is independently installable and doesn't depend on the others.
The finance and Google plugins need `jb_gateway_mcp` installed standalone.
See each plugin's own README for setup.

## Install

```
/plugin marketplace add jitheshb83/jb_claude_pluggins
/plugin install jb-finance-mcp-plugin@jb-claude-plugins
/plugin install jb-google-notify-plugin@jb-claude-plugins
/plugin install jb-sdlc-plugin@jb-claude-plugins
/reload-plugins
```

Install only the lines you need. The finance and Google plugins declare the
same `jb-gateway-mcp` MCP server command. If you install both, Claude Code
connects to it once (dedup by matching command), not twice.

## Prerequisite: jb_gateway_mcp

Skip this section if you only use the SDLC plugin.

The finance and Google plugins don't bundle the MCP server itself. Install
it standalone first, so `jb-gateway-mcp`, `onboard-google`, `onboard-bank`
and `uninstall-google` are on your `PATH`:

```bash
uv tool install --python 3.13 git+https://github.com/jitheshb83/jb_gateway_mcp.git
```

Then create a policy file. The server won't start without one, even to
serve `ping`, and the plugins' `.mcp.json` files don't override the default
path:

```bash
mkdir -p ~/.jb_gateway_mcp
echo 'callers: {}' > ~/.jb_gateway_mcp/policy.yaml
```

That's a valid, safe, deny-everything starting point. The finance and
Google plugins share it, since they declare the identical server command.

Then follow
[jb_gateway_mcp's README](https://github.com/jitheshb83/jb_gateway_mcp#readme)
for:

- the one-time Google OAuth client / Enable Banking application
  registration;
- `policy.yaml` grants;
- connecting your first account.

Or just ask Claude: each of those plugins has a `connect-*` skill that walks
through it.
