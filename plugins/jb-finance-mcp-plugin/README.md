# jb-finance-mcp-plugin

Claude Code plugin: bank account onboarding (Enable Banking — DNB, Nordea,
Revolut, or any Enable Banking-supported institution) and local HTML
finance-report generation, for [jb_gateway_mcp](https://github.com/jitheshb83/jb_gateway_mcp).

This plugin does **not** carry any credentials, bank app registration, or
account data. Every user installing it must connect their own accounts
locally — see below.

## What's in here

- **`skills/connect-bank-account`** — onboard/refresh an Enable Banking
  institution (90-day SCA consent).
- **`skills/finance-report`** — generate a local HTML spending/income
  report with a next-month forecast, cached under `~/Documents/MyFinance/`;
  optional monthly `launchd` automation with an email status notification.
  Also includes a "Loan details" section (balance, rate, next payment) from
  a manually-maintained Google Sheet — Enable Banking doesn't expose loan/
  mortgage accounts, so this data isn't pulled from the bank tools; see
  "Loan details" in `skills/finance-report/SKILL.md`.
  Credit-card statement PDFs (re:member/Entercard) that you drop into
  `~/Documents/MyFinance/data/cards/<card>/` are imported too, so the card
  bill is split into real purchase categories.
- **`agents/finance-analyst`** — a subagent scoped to spending analysis,
  balance checks, and forecasts using the `bank.*` tools.
- **`.mcp.json`** — declares the `jb-gateway-mcp` server (see prerequisite
  below).

## How it works

Two paths reach your data. Direct `bank.*` tool calls go through the MCP
server, where `policy.yaml` decides what is allowed. The skill scripts import
`jb_gateway_mcp` as a library and use your stored credentials directly, so
**`policy.yaml` does not apply to them**, including when a chat question leads
Claude to run one.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "fontSize": "14px", "lineColor": "#64748B", "primaryColor": "#F8FAFC", "primaryBorderColor": "#CBD5E1", "secondaryColor": "#F8FAFC", "tertiaryColor": "#F8FAFC", "edgeLabelBackground": "#F1F5F9"}}}%%
flowchart TD
    U(["You"]):::actor
    subgraph PL["jb-finance-mcp-plugin"]
        AG["finance-analyst<br/>agent"]:::core
        SK["finance-report<br/>skill + scripts"]:::core
        CB["connect-bank-account<br/>skill + status script"]:::core
    end
    subgraph GW["jb_gateway_mcp (installed separately)"]
        SRV["MCP server<br/>checks policy.yaml"]:::gate
        LIB["adapters"]:::external
        OB["onboard-bank CLI"]:::external
    end
    EB[("Enable Banking")]:::external
    GO[("Google Drive + Gmail")]:::external
    FS[("~/Documents/MyFinance")]:::local

    U --> AG & SK & CB
    AG -- "full report" --> SK
    CB -- "you run it" --> OB
    CB -- "status check,<br/>no policy check" --> LIB
    AG -- "bank.* tools" --> SRV
    SRV --> LIB
    SK -- "direct import,<br/>no policy check" --> LIB
    SK <--> FS
    OB --> EB
    LIB --> EB & GO
    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    classDef gate fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef external fill:#F3F4F6,stroke:#6B7280,color:#111827,stroke-dasharray:4 3
    classDef local fill:#DCFCE7,stroke:#16A34A,color:#14532D
```

### Report run

Balance is cached for 60 minutes and the loan sheet for a day.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "fontSize": "14px", "lineColor": "#64748B", "primaryColor": "#F8FAFC", "primaryBorderColor": "#CBD5E1", "secondaryColor": "#F8FAFC", "tertiaryColor": "#F8FAFC", "edgeLabelBackground": "#F1F5F9"}}}%%
flowchart TD
    T(["You, or launchd on the 1st"]):::actor --> C{"Month cached?"}:::gate
    C -- no --> F["Fetch from Enable Banking"]:::external --> M
    C -- yes --> M["Merge months, recategorize"]:::core
    M --> P{"Statement PDFs?"}:::gate
    P -- yes --> D["Split card bill into purchases"]:::core --> S
    P -- no --> S["Totals, signals, forecast"]:::core
    S --> X["Add balance and loan details<br/>live calls when cache expired"]:::external
    X --> O[("summary JSON + HTML report")]:::local
    O -. "monthly run, addresses set" .-> E["Status email with headline figures"]:::external
    T -. "monthly run failed, addresses set" .-> FE["Failure email with reason, log path"]:::external
    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    classDef gate fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef external fill:#F3F4F6,stroke:#6B7280,color:#111827,stroke-dasharray:4 3
    classDef local fill:#DCFCE7,stroke:#16A34A,color:#14532D
```

## Prerequisites

1. **Install `jb_gateway_mcp` standalone** so `jb-gateway-mcp`,
   `onboard-bank`, `onboard-google`, and `uninstall-google` land on your
   `PATH`:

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
   it to allow the `bank.*` tools for the caller id this `.mcp.json` uses
   (`local` by default). See the jb_gateway_mcp README §7c for the
   bank-tool grant shape.

4. **Connect a bank account** — run this plugin's `connect-bank-account`
   skill (or ask Claude: "connect my DNB account").

For the report's loan details (optional), you also need a stored Google
credential with the `drive.readonly` scope for the account that can read the
Loan Tracker sheet (run `jb-google-notify-plugin`'s
`connect-google-account` skill). The first run also needs
`--loan-sheet-account` and `--loan-sheet-id`; both are cached after a
successful fetch.
Re-consenting replaces the stored scopes, so include every scope you already
use (such as `gmail.send` for the status email).

Steps 1–3 are shared with `jb-google-notify-plugin` — both plugins declare
the identical `jb-gateway-mcp` server command, so if you've already set
these up for one, you're done for both; just add the `bank.*` grants here.

## Install this plugin

```
/plugin marketplace add jitheshb83/jb_claude_pluggins
/plugin install jb-finance-mcp-plugin@jb-claude-plugins
/reload-plugins
```

## This plugin's own scripts

The skill scripts (`check_bank_status.py`, `generate_report.py`, ...) import
`jb_gateway_mcp` as a library directly, for direct-adapter calls without an
MCP session (see each script's docstring). This plugin's own
`pyproject.toml` declares that dependency separately from the standalone
`uv tool install` above — the two are independent installs of the same
package, which is expected. Run them via `uv run python skills/.../script.py`
from this plugin's root directory (wherever it ends up installed/cloned).

## Notes

- Bank tools are read-only by design — see jb_gateway_mcp's own README/
  DESIGN.md for the full security model.
- The monthly `launchd` automation and its email notification are optional
  and require manual setup per machine — see
  `skills/finance-report/references/automation.md`. The addresses come from
  `FROM_ACCOUNT`/`TO_ADDRESS` in the environment or
  `~/.jb_gateway_mcp/finance-report.env`; without both, the report runs and
  the email is skipped.
