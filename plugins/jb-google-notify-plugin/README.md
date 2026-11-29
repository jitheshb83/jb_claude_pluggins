# jb-google-notify-plugin

Claude Code plugin: Google account onboarding and report/notification
delivery via Gmail, for [jb_gateway_mcp](https://github.com/jitheshb83/jb_gateway_mcp).

Scoped narrowly on purpose — this plugin (and its agent) is for **pushing
reports and status notifications by email**, not general inbox triage,
calendar management, or Drive access. The underlying `jb_gateway_mcp`
server exposes `calendar.*`/`drive.*`/full `gmail.*` tools too; this
plugin just doesn't wrap them in a persona.

This plugin does **not** carry any credentials or account data. Every user
installing it must connect their own Google account locally — see below.

## What's in here

- **`skills/connect-google-account`** — one-time OAuth consent flow +
  `policy.yaml` grants for a real Google account.
- **`agents/report-notifier`** — a subagent that sends short notification
  emails. Its `tools:` list allows only `gmail.send_message`, for a server
  registered as `jb-gateway-mcp` or provided by this plugin or
  `jb-finance-mcp-plugin`. Under any other server name it has no send tool.
- **`.mcp.json`** — declares the `jb-gateway-mcp` server (identical to
  `jb-finance-mcp-plugin`'s — Claude Code dedupes to one running server
  process when both plugins are installed, since it matches by endpoint).

## How it works

Sending through the agent goes via the MCP server, which checks `policy.yaml`
and writes an audit entry. The status script, and the finance plugin's monthly
email and loan-sheet read, import `jb_gateway_mcp` directly, so **neither check
applies to them**.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "fontSize": "14px", "lineColor": "#64748B", "primaryColor": "#F8FAFC", "primaryBorderColor": "#CBD5E1", "secondaryColor": "#F8FAFC", "tertiaryColor": "#F8FAFC", "edgeLabelBackground": "#F1F5F9"}}}%%
flowchart TD
    U(["You"]):::actor
    subgraph PL["jb-google-notify-plugin"]
        AG["report-notifier<br/>agent"]:::core
        SK["connect-google-account<br/>skill"]:::core
        ST["status script"]:::core
    end
    subgraph GW["jb_gateway_mcp (installed separately)"]
        SRV["MCP server<br/>policy + audit"]:::gate
        OB["onboard-google CLI"]:::external
        LIB["library: adapters,<br/>credential store"]:::external
    end
    POL[/"policy.yaml"/]:::local
    KC[("OS keychain")]:::local
    GO[("Google")]:::external

    U --> AG & SK
    AG -- "gmail.send_message" --> SRV --> LIB
    SK -- "browser consent" --> OB --> KC
    OB -- "consent, tokens" --> GO
    SK -- "adds grants" --> POL
    POL -. "read at server start" .-> SRV
    SK --> ST -- "direct import" --> LIB
    LIB <--> KC
    LIB --> GO

    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    classDef gate fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef external fill:#F3F4F6,stroke:#6B7280,color:#111827,stroke-dasharray:4 3
    classDef local fill:#DCFCE7,stroke:#16A34A,color:#14532D
```

### Sending a notification

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "actorBkg": "#DBEAFE", "actorBorder": "#2563EB", "noteBkgColor": "#FEF3C7", "noteBorderColor": "#D97706"}}}%%
sequenceDiagram
    autonumber
    actor U as You
    participant A as report-notifier
    participant S as MCP server
    participant G as Google
    U->>A: "email me that the report is ready"
    A->>U: confirm address, if ambiguous
    A->>S: gmail.send_message
    alt no grant in policy.yaml
        S-->>A: denied (audited)
        A-->>U: point to connect-google-account
    else account not connected
        S-->>A: error, nothing sent to Google (audited)
        A-->>U: check the address, point to connect-google-account
    else granted and connected
        S->>G: refresh the token if due, then send
        alt consent revoked or send scope missing
            G-->>S: error
            S-->>A: error (audited)
            A-->>U: point to connect-google-account
        else other error
            S-->>A: error (audited)
            A-->>U: report the error
        else sent
            G-->>S: message id
            S-->>A: success (audited)
            A-->>U: sent
        end
    end
```

## Prerequisites

1. **Install `jb_gateway_mcp` standalone** so `jb-gateway-mcp` and
   `onboard-google` land on your `PATH`:

   ```bash
   uv tool install --python 3.13 git+https://github.com/jitheshb83/jb_gateway_mcp.git
   ```

2. **Create a policy file.** The server won't start without one, even to
   serve `ping` — its default is `~/.jb_gateway_mcp/policy.yaml`, and this
   plugin's `.mcp.json` doesn't override that:

   ```bash
   mkdir -p ~/.jb_gateway_mcp
   echo 'callers: {}' > ~/.jb_gateway_mcp/policy.yaml
   ```

3. **Grant policy access.** That file denies every tool by default — edit
   it to allow `gmail.send_message` (and any read scopes you want) for the
   caller id this `.mcp.json` uses (`local` by default). `gmail.send` is a
   write scope and isn't onboarded by default — request it explicitly
   during onboarding if you want notifications sent.

4. **Connect a Google account** — run this plugin's `connect-google-account`
   skill (or ask Claude: "connect my Google account for notifications").

Steps 1–3 are shared with `jb-finance-mcp-plugin` — both plugins declare
the identical `jb-gateway-mcp` server command, so if you've already set
these up for one, you're done for both; just add the `gmail.*` grants here.

A `policy.yaml` grant matches a caller and a tool only. It limits neither
which connected account is used nor who the recipient is.

Reconnecting an account replaces its stored scopes, so pass every scope you
still need each time, as full URLs
(for example `https://www.googleapis.com/auth/gmail.send`).

## Install this plugin

```
/plugin marketplace add jitheshb83/jb_claude_pluggins
/plugin install jb-google-notify-plugin@jb-claude-plugins
/reload-plugins
```

## This plugin's own scripts

`check_google_status.py` imports `jb_gateway_mcp` as a library directly for
a local keychain status check without an MCP session. This plugin's own
`pyproject.toml` declares that dependency separately from the standalone
`uv tool install` above — the two are independent installs of the same
package, which is expected. Run it via
`uv run python skills/connect-google-account/scripts/check_google_status.py --account <email>`
from this plugin's root directory.

## Relationship to jb-finance-mcp-plugin

`jb-finance-mcp-plugin`'s monthly finance-report automation sends its own
status email directly (via `jb_gateway_mcp.adapters.google_gmail`, not
through this plugin's agent — it runs unattended, with no live Claude
session). It requires the same Google account, connected here, with
`gmail.send` granted. The finance report's loan details also read a Google
Sheet with a credential stored the same way (`drive.readonly`), for the
account given by `--loan-sheet-account`, which can differ from the sender.
The two plugins stay independently installable; this is a shared-credential
dependency, not a code dependency.
