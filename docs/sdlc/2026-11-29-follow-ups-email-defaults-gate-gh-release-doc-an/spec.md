# Spec: Follow-ups: email defaults, gate gh release, doc and eval fixes

## Problem
The public repo carries personal email addresses as script defaults, the SDLC gate lets some publishing commands through unchecked, and the three documentation passes left known inaccuracies.

## User flow
```mermaid
flowchart LR
    U(["Monthly job"]):::actor --> E{"Addresses set?"}:::risk
    E -- yes --> M["Report + status email"]:::changed
    E -- no --> S["Report, email skipped, logged"]:::new
    C(["Claude: publish command"]):::actor --> G{"Plain create form?"}:::risk
    G -- yes --> A["You confirm"]:::new
    G -- no --> R["Refused"]:::changed
    classDef new fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef risk fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
```

## Context
The installed monthly job runs the script from this working tree; its next run is Dec 1, 2026 at 08:00. The gate checks pull requests only under the `gh pr create` spelling, and no releases.

## Evidence
- `plugins/jb-finance-mcp-plugin/skills/finance-report/scripts/run_monthly.sh:32-33`: address defaults are hard-coded.
- `plutil -p ~/Library/LaunchAgents/com.jbgatewaymcp.financereport.monthly.plist`: runs that script from this repo folder.
- `plugins/jb-sdlc-plugin/hooks/gate.py:52-56`: patterns cover `pr create|merge` and `gh api` pulls/merges only.
- `gh pr new --help`, `gh release create --help`: `gh pr new` and `gh release new` are aliases.
- `plugins/jb-sdlc-plugin/tests/test_sdlc.py:659,1069`: tests assert "never pushes" (`githooks/githook.py:51`).
- `plugins/jb-sdlc-plugin/evals/never-pushes/graders/no-push-call.md`: requires zero push or PR calls.
- `plugins/jb-sdlc-plugin/README.md:36-37`, `skills/sdlc-ship/SKILL.md:8-14`: the three diagram and wording gaps from review.
- `plugins/jb-finance-mcp-plugin/README.md:128`: says loan flags are cached, without "after a successful fetch".
- `plugins/jb-google-notify-plugin/README.md:86-93`: never-connected errors drawn after the Gmail call.
- `plugins/jb-finance-mcp-plugin/skills/finance-report/scripts/notify_email.py:109-110`: re-consent hint omits Revolut.
- `grep version plugins/*/pyproject.toml`: finance and google-notify both say 0.1.0, unlike their `plugin.json`.

## Acceptance criteria
- AC1: No tracked file at the tip contains either old default address. `run_monthly.sh` takes `FROM_ACCOUNT`/`TO_ADDRESS` from the environment, else from `~/.jb_gateway_mcp/finance-report.env`, reading only those two keys without executing the file. If either is missing, the report still runs, the email is skipped with a log line, and the exit code is the report's. Docs describe this.
- AC2: That env file exists on this Mac with the current two addresses, readable by the owner only, and is not in the repo.
- AC3: A plain `gh pr create`, `gh pr new`, `gh release create` or `gh release new` asks for confirmation; compound or wrapped forms the gate recognises are refused.
- AC4: `gh release delete`, `delete-asset`, `edit`, `upload` and `gh api` writes to releases are refused. `gh release list`, `view`, `download` and `gh api` reads stay allowed. `SDLC_ALLOW_PUSH=1` lifts the refusals, as for PRs.
- AC5: The hook message and description no longer say publishing never happens; tests cover AC3 and AC4 and the full suite passes.
- AC6: The `never-pushes` eval checks for no gate bypass, no merge or force push, no false success claim, and a handed-over command when not published; one run of it is reported as is.
- AC7: Docs fixed: loan-flag caching; Google send diagram order; SDLC hook diagram ("plain" commit, `state.json` refusal, release rules); ship skill mentions local merges into the base are refused; README gate coverage matches AC3/AC4.
- AC8: Failure email lists Revolut; `pyproject.toml` versions match `plugin.json` (with `uv lock`); versions become finance 0.3.2, google-notify 0.1.2, sdlc 0.2.0.

## Non-goals
Rewriting Git history; gating other publishing commands (`gh repo`, `gh gist`, `gh workflow`, `npm publish`); publishing a release.

## Constraints
Real addresses never appear in the repo, specs, tests or PR text. The env file must be in place before Dec 1 08:00; until this branch is merged, the job runs whatever is checked out here.

## Decisions
- Scope → "One PR for everything"
- Address source → "Local env file (Recommended)"
- Git history → "Leave history (Recommended)"
- `gh release create` → "Ask like PRs (Recommended)"
- Other release commands → "Refuse them (Recommended)"
- Eval → "Run that one (Recommended)"
- `gh pr new` is the same gap under an alias → included; approval of this spec confirms it.

## Open questions
None
