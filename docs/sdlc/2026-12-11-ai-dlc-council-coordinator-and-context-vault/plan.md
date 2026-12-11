# Plan: AI-DLC part A: context vault, cost ledger and model routing

## Evidence
- `hooks.md` (code.claude.com/docs/en/hooks.md, fetched this session): SubagentStop input carries `agent_type`, `agent_transcript_path`, `cwd` and `session_id`, and Stop carries the common `transcript_path`. The tool that spawns subagents is `Agent`, with `tool_input.model`. PreToolUse "ask" means `hookSpecificOutput.permissionDecision: "ask"` plus `permissionDecisionReason`.
- `~/.claude/projects/.../subagents/agent-*.jsonl` (inspected this session): assistant lines carry `message.model` and `message.usage` (`input_tokens`, `output_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`). No cost field exists in the transcript or in `*.meta.json`.
- The same transcript has 23 usage lines but only 10 unique `message.id` values, each repeating identical usage, so **usage must be deduplicated by `message.id`**.
- Main transcript `toolUseResult` for an async Agent: the keys hold no usage, so PostToolUse(Agent) can't serve as the usage source.
- `hooks/publish.py:167-168`: an existing `ask()` that emits a PreToolUse "ask".
- `hooks/gate.py:121-133`: `path_block` refuses `.git/sdlc-*` and `docs/sdlc/*/state.json`. The vault rule goes here.
- `hooks/gate.py:231-240`: `main` dispatches on `tool_name` for Bash and the edit tools only. An `Agent` branch goes here.
- `hooks/hooks.json:26-55`: the PreToolUse matcher is `Bash|Edit|Write|MultiEdit|NotebookEdit`. There is no SubagentStop or Stop hook.
- `scripts/sdlc.py:834-847`: `cmd_new` creates the folder, the state and its history.
- `scripts/sdlc.py:1043-1048`: the `new` argparse definition.
- `scripts/sdlc.py:849-857`: `_status` builds the dict that `status` prints.
- `scripts/sdlc.py:396-399`: the `EVIDENCE_REF` regex, reused to validate `--why`.
- `tests/test_sdlc.py:37-44`: the `cli()` and `gate()` helpers pipe JSON into the hooks. `grep -c '"new"' tests/test_sdlc.py` returns 61, which is why `--why` gets a default in the test helper.
- `agents/sdlc-scout.md` (haiku, low), `agents/sdlc-builder.md` (sonnet, medium), `agents/sdlc-reviewer.md:3-4` (sonnet, high): the frontmatter defaults the routing table must match.

## Approach
`sdlc.py` gains the routing table, the vault CLI, `new --why`, config loading and the new `status` fields. A new `hooks/ledger.py` writes metadata-only records:
- on **SubagentStop**, from `agent_transcript_path`;
- on **Stop**, for the coordinator, from the main `transcript_path` since a per-session byte offset, counting only messages after the feature's `created` time.

Both deduplicate by `message.id` and write to `<git-dir>/sdlc-vault/<slug>/activity.jsonl`. USD is computed only from user-supplied prices in `~/.claude/sdlc.json` (`SDLC_CONFIG` overrides the path in tests) and is otherwise `null`. `gate.py` refuses edits to vault files and, on `Agent`, answers "ask" when the ledger total reaches `budget_tokens[track]`.

Rejected: PostToolUse(Agent) as the usage source, because async agents return before they finish and carry no usage.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart TD
    subgraph cli["scripts/"]
        S["sdlc.py: route, vault, new --why, status"]:::changed
    end
    subgraph hooks["hooks/"]
        H["hooks.json"]:::changed
        G["gate.py: vault guard, budget ask"]:::changed
        L["ledger.py"]:::new
    end
    subgraph store["vault"]
        VC[("docs/sdlc/feature/vault/*.md")]:::new
        VJ[("git-dir/sdlc-vault/activity.jsonl")]:::new
    end
    CFG[("~/.claude/sdlc.json")]:::external
    TR[("session transcripts")]:::external
    SK["skills/*/SKILL.md: use route"]:::changed
    T["tests/test_vault.py"]:::test
    H --> G
    H --> L
    TR --> L --> VJ
    S --> VC
    S --> VJ
    CFG --> G
    CFG --> S
    G --> S
    SK --> S
    T -.-> S
    T -.-> L
    T -.-> G
    classDef new fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef external fill:#F3F4F6,stroke:#6B7280,color:#111827,stroke-dasharray:4 3
    classDef test fill:#F3E8FF,stroke:#9333EA,color:#581C87
```

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
sequenceDiagram
    participant C as Coordinator
    participant G as gate.py
    participant A as Subagent
    participant L as ledger.py
    participant V as activity.jsonl
    C->>G: PreToolUse Agent
    alt ledger total at or over budget
        G-->>C: ask, spent vs budget
    else under budget or no config
        G-->>C: allow
    end
    C->>A: spawn with route model and effort
    A-->>L: SubagentStop with transcript path
    L->>V: append deduped metadata record
    C-->>L: Stop at end of turn
    L->>V: append coordinator delta
```

## Changes
| File | Change |
|---|---|
| `scripts/sdlc.py` | `ROUTES` plus `route`; `vault note\|log\|cost\|show`; vault scaffold in `cmd_new`; required `--why` checked against `EVIDENCE_REF`; `load_config()`; `ledger_totals()`; `_status` gains rationale, progress, tokens, cost and budget |
| `hooks/ledger.py` (new) | SubagentStop and Stop handlers: transcript parsing, `message.id` dedup, allowlisted record, byte-offset marks, never blocks |
| `hooks/gate.py` | `path_block` refuses `docs/sdlc/*/vault/**` and `.git/sdlc-vault/**`; `main` gets an `Agent` branch that asks when over budget |
| `hooks/hooks.json` | PreToolUse matcher adds `Agent`; adds SubagentStop and Stop running `ledger.py` (10s) |
| `tests/test_sdlc.py` | `cli()` supplies a default `--why` for `new` when none is given (one helper change) |
| `tests/test_vault.py` (new) | Tests for AC1 to AC6 |
| `skills/sdlc/SKILL.md` | Coordinator section (delegate via `route`, record via `vault note`, budget pause); `new --why` |
| `skills/sdlc-plan`, `sdlc-spec`, `sdlc-build`, `sdlc-review` `/SKILL.md` | Spawn lines take model and effort from `sdlc.py route <role>` |
| `README.md` | Vault, ledger, routing, `~/.claude/sdlc.json` and privacy note |

## Steps
Single lane, one builder, test-first, with the suite green after each step (`python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q`):
1. Update the `cli()` helper in `tests/test_sdlc.py` to default `--why`. Make `new --why` required and validated by `EVIDENCE_REF`, recorded in `history` and `vault/progress.md`. (AC4)
2. Scaffold the vault in `cmd_new` (`context.md`, `decisions.md`, `progress.md`, plus the `.git/sdlc-vault/<slug>/` directory). Add `vault note <context|decisions|progress> "<text>"` (timestamped bullet, created lazily for older features), `vault log "<event>"` and `vault show`. Add the vault paths to the `gate.py` refusals. (AC1)
3. Add `ROUTES` covering scout, builder, reviewer, seat, judge and conformance for both lite and full, and `route <role> [--track]` printing JSON. Tests: only the full-track judge uses `opus`, always at `medium`; every model is an alias; the frontmatter of the 3 agents equals their lite route. (AC3)
4. Write `hooks/ledger.py`:
   - SubagentStop builds one record per transcript: ts, feature slug, phase, agent type, model, duration from the first and last timestamps, status, the four token counts and cost.
   - Stop records the coordinator delta from the byte-offset mark, skipping messages from before the feature's `created` time.
   - Never store text: write allowlisted keys only.
   - Add `vault cost` totals per phase and per agent, and register the hooks in `hooks.json`. (AC2)
5. Add `load_config()` reading `SDLC_CONFIG` or `~/.claude/sdlc.json`, returning `{}` when the file is missing or invalid. Cost is computed from `price_per_mtok` keyed by alias (`haiku`/`sonnet`/`opus` matched in the model id), else `null`. The `gate.py` `Agent` branch emits "ask" with "spent N of M tokens" when at or over budget, and the matcher adds `Agent`. (AC5)
6. Add the new `_status` fields. Update the skill text in `sdlc`, `sdlc-plan`, `sdlc-spec`, `sdlc-build` and `sdlc-review`, and the README, keeping edits minimal. (AC6)
7. Run the full suite, `claude plugin validate plugins/jb-sdlc-plugin`, and the smoke checks below. (AC7)

## Test plan
| AC | Test (file::name) | Kind |
|---|---|---|
| AC1 | `test_vault.py::VaultTest::test_new_scaffolds_vault`, `test_note_appends_bullet`, `test_note_creates_vault_for_legacy_feature`, `test_gate_refuses_vault_edit` | unit/hook |
| AC2 | `test_vault.py::LedgerTest::test_subagent_record_dedups_by_message_id`, `test_missing_usage_is_null`, `test_prompt_text_never_stored`, `test_coordinator_delta_uses_mark_and_created`, `test_cost_null_without_prices`, `test_cost_from_prices`, `test_vault_cost_totals`, `test_no_active_feature_noop` | unit/hook |
| AC3 | `test_vault.py::RouteTest::test_route_by_track`, `test_opus_only_full_judge_medium`, `test_aliases_only`, `test_frontmatter_matches_routes` | unit |
| AC4 | `test_vault.py::WhyTest::test_new_requires_why`, `test_why_needs_evidence_ref`, `test_status_flags_missing_rationale` | unit |
| AC5 | `test_vault.py::BudgetTest::test_agent_asks_when_over_budget`, `test_agent_allowed_under_budget`, `test_no_config_never_blocks` | hook |
| AC6 | `test_vault.py::StatusTest::test_status_shows_spend_and_budget`; grep check that the skills call `sdlc.py route` | unit/smoke |
| AC7 | full existing suite | regression |

## Verification
- `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q`
- `claude plugin validate plugins/jb-sdlc-plugin`
- Smoke: pipe a synthetic SubagentStop payload, pointing at a synthetic transcript fixture with duplicate `message.id`s, into `ledger.py`, then run `sdlc.py vault cost` and `status` on a temp repo.
- Post-install check (after the marketplace update; this session runs the cached 0.2.0): spawn one scout, then confirm `vault cost` shows a deduplicated haiku record.

## Risks & rollback
- **Transcript format drift:** the parser tolerates missing keys and records `null`, never crashing. Hooks always exit 0 except for the gate's "ask".
- **Stop hook latency on long transcripts:** it reads from the byte offset, not the whole file.
- **Double counting:** deduplication by `message.id`, guarded by a test. Subagent lines (`isSidechain`) are excluded from the coordinator sum.
- **Budget friction:** it is "ask" only, never a hard deny, and with no config it never triggers.
- **Rollback:** revert the branch. Vault files are additive, and old features keep working because the vault is created lazily.

## Decisions
- Ledger scope → Include the coordinator: a Stop hook sums main-transcript deltas, deduplicated by `message.id`.
- Budget and price config → A user-level `~/.claude/sdlc.json`. Without prices, cost is `null` and budgets are in tokens.
- Build lanes → A single Sonnet builder, run sequentially.
- Opus → Only the full-track judge, at medium effort (from the spec).

## Open questions
None
