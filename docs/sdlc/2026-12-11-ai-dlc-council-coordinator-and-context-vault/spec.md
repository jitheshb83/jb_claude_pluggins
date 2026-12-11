# Spec: AI-DLC part A: context vault, cost ledger and model routing

## Problem
The SDLC kit records no record of which agent ran, on which model, or what it cost. Agents share no context beyond chat, and the track choice (quick, lite or full) and model choice are prose rules in the skills, not something enforced. Part A lays the evidence-based, token-aware foundation that the council (part B) and the conformance and ship work (part C) build on.

## User flow
```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart LR
    U(["User request"]):::actor --> N["sdlc.py new + track evidence"]:::changed
    N --> R["sdlc.py route: model, effort"]:::new
    R --> G{"Budget left?"}:::risk
    G -- yes --> A["Subagent runs"]:::external
    G -- no --> Q["Pause: ask user"]:::actor
    A --> L[("Vault: activity + cost")]:::new
    L --> S["sdlc.py status: spend, progress"]:::changed
    classDef new fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef external fill:#F3F4F6,stroke:#6B7280,color:#111827,stroke-dasharray:4 3
    classDef risk fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
```

## Context
- Phases are spec → plan → build → review → ship. The phase is derived from which approvals exist, and each approval is bound to the artifact's sha256.
- The track (quick, lite or full) and each phase's model are chosen from prose tables in `skills/sdlc/SKILL.md`. Nothing records why a track was chosen.
- No hook watches the Agent tool, and no token, cost or per-agent activity is recorded. The only audit trail is `history[]` in `state.json`.
- `gate.py` can already answer "ask" to raise a permission prompt (ship uses it for push and PR).
- Whether subagents can nest depends on the Claude Code version, so the main session stays the coordinator.

## Evidence
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:26`: `PHASES = ["spec", "plan", "build", "review", "ship"]`.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:717-724`: `phase()` returns the first phase without a valid approval.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:860-870`: `cmd_status` prints state only, with no progress or cost.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:13-24`: only standard-library imports.
- `plugins/jb-sdlc-plugin/hooks/hooks.json:4-55`: hooks on SessionStart, UserPromptSubmit, PreToolUse (Bash/Edit/Write) and PostToolUse (Edit/Write, Bash), and none on Agent.
- `plugins/jb-sdlc-plugin/skills/sdlc-ship/SKILL.md:53-55`: "the gate answers \"ask\", so the user confirms each in the permission prompt".
- `plugins/jb-sdlc-plugin/agents/sdlc-reviewer.md:1-8`: model and effort are set per agent in frontmatter (`sonnet`, `high`).
- `grep -niE 'cost|usage|token' scripts/sdlc.py`: only push-token matches, so there is no usage tracking.
- This session's background-agent notification carried `subagent_tokens`. The exact hook payload field is to be confirmed by a spike in the plan.

## Acceptance criteria
- AC1 **Vault scaffold:** given a new lite or full feature, `sdlc.py new` creates a committed `docs/sdlc/<feature>/vault/` (`context.md`, `decisions.md`, `progress.md`) and a local-only `<git-dir>/sdlc-vault/<slug>/activity.jsonl`. Agents write to the vault only through `sdlc.py vault note|log`, and `gate.py` refuses direct Edit/Write on vault files.
- AC2 **Activity and cost ledger:** given any Agent run during a feature, a hook appends one JSONL record holding only allowlisted metadata: ts, phase, agent type, model, duration, status, input/output/cache tokens and cost. Usage fields missing from the payload are `null`, never estimated, and prompt or output text is never stored (a test feeds a payload containing a prompt and asserts it is absent). `sdlc.py vault cost` prints totals per phase and per agent.
- AC3 **Routing table:** given a feature's track, `sdlc.py route <role>` prints `{agent, model, effort, max_turns}` from one table in `sdlc.py`. Models are aliases only (`haiku`, `sonnet`, `opus`), and the table includes the council seat, judge and conformance roles for parts B and C. **Opus is minimised:** the full-track judge is the only role routed to `opus`, always at `effort: medium`. Every other role, including the lite judge, uses `haiku` or `sonnet`, and a test asserts both rules. The skills call `route` instead of hard-coding models.
- AC4 **Evidence-based depth:** given `sdlc.py new`, the track rationale (file count, risk triggers, with `path:line` or command evidence) is required and recorded in `vault/progress.md` and `history`. `status` flags any feature without one.
- AC5 **Budget pause:** given a per-track budget in a config file, when the ledger's cumulative tokens or cost reach it, the PreToolUse hook answers "ask" before the next Agent spawn, showing spent against budget. With no budget configured, it never blocks.
- AC6 **Status and coordinator:** given an active feature, `sdlc.py status` adds the track rationale, progress, cumulative tokens and cost, and budget remaining. The `sdlc` skill describes the main session as a coordinator that delegates phase work through `route` and records progress through `vault note`.
- AC7 **No regressions:** the existing unittest suite passes, and the new code uses the standard library only.

## Non-goals
- **Part B (next feature):** council and judge on spec, plan and code, evidence discipline for findings (uncited findings dropped), delta-only re-review, judge skipped on a unanimous clean round, round cap 3.
- **Part C (after B):** `conformance.md` and its gate, the coordinator running push and PR behind the prompt, verdicts and cost in the PR body, `status` showing `done` after merge.
- OpenTelemetry export, a dashboard, an Operations phase, other model providers, and auto-merge.

## Constraints
- Standard library only. Model ids are aliases, never pinned.
- Privacy: the vault and ledger hold metadata only, never balances, transactions, prompts or outputs. Raw JSONL stays inside the `.git` directory.
- Don't rely on nested subagents. Existing gates, githooks, the publish prompt and the never-merge rule stay as they are.
- Token-lean: vault files are short tables and bullets, and `status` output stays compact.

## Decisions
- Foundation: extend our kit or adopt AWS aidlc-workflows? → Extend our kit, borrowing AI-DLC concepts.
- Council size per track? → Scale by track: none on quick, 2 seats plus judge on lite, 4 seats plus judge on full. Seats on Sonnet, judge on Opus, round cap 3, then escalate (part B).
- Vault location? → Split: the summary is committed under `docs/sdlc/<feature>/vault/`, and the raw JSONL stays local in `.git/sdlc-vault/`.
- Push and PR after a pass? → The coordinator runs them itself, keeping the permission prompt. It never merges (part C).
- Should the judge run when every seat approves with no important findings? → Skip it on a unanimous clean round (part B).
- What happens on a budget overrun? → Pause before the next spawn and ask. The user sets the numbers in config.
- Delivery? → Three sequential features. This one is part A.
- Opus usage? → Avoid Opus as much as possible, and whenever it is used, run it at medium effort. Only the full-track judge uses `opus`, at `effort: medium`, and only when the seats disagree or raise important findings. The lite judge uses `sonnet`. The main session's own model comes from the user's settings, outside this feature.
- Additional rules from the user: optimise token use, everything evidence-based with no assumptions, optimal model use, size task depth and never overdo → AC3, AC4 and AC5 here, plus evidence discipline in part B.

## Open questions
None
