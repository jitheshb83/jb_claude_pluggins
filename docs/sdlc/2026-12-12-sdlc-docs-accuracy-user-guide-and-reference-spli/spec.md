# Spec: SDLC docs: accuracy, user guide and reference split

## Problem
The jb-sdlc-plugin README is one 632-line, 6,100-word file that mixes the user guide with exhaustive reference. It has drifted from the code (missing subcommands, an undocumented helper hook and eval folder, stale plugin descriptions), has no update, uninstall, refusal-troubleshooting or glossary section, uses its own terms (gate, council, seat, lane, vault, ledger) before defining them, and assumes the reader already knows the kit. Anyone who finds the repo cannot get started or recover from a refusal without reading the whole file.

## User flow
```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart LR
    R(["reader opens README"]):::actor --> G["guide: what it is, quick start,<br/>worked example"]:::new
    G --> D["what you decide at each step"]:::new
    D --> X{"something refused<br/>or unclear?"}:::gate
    X -- refusal --> T["when something is refused"]:::new
    X -- term --> GL["glossary"]:::new
    X -- depth --> DOCS["docs/: council, conformance,<br/>cost, vault, components, security"]:::changed
    T --> DOCS
    classDef new fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef gate fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
```

## Context
- Audience: anyone who finds the repo, so no prior knowledge of Claude Code plugins or AI-DLC is assumed.
- Behaviour is unchanged: only documentation, two plugin descriptions and the doc-pinning tests change.
- Tests pin README wording, so moving text means updating those tests to the new files.

## Evidence
- `plugins/jb-sdlc-plugin/README.md`: 632 lines; `wc -w` reports 6132 words; 14 `##` sections (Quick start at `:18`, Details at `:519`), only one anchor target (`#details`, used 4 times: `grep -o "](#[a-z-]*)" README.md`).
- `plugins/jb-sdlc-plugin/README.md:408` lists 12 `scripts/sdlc.py` commands; `grep -o 'sub.add_parser("[a-z-]*"' scripts/sdlc.py` finds 14: `conformance` and `pr-body` are missing.
- `plugins/jb-sdlc-plugin/hooks/publish.py:1-4` (the ask-before-publish logic for the gate) and the five folders under `plugins/jb-sdlc-plugin/evals/` are not named in the README (`grep -n -i "evals\|publish.py" README.md` finds nothing).
- `grep -n -i "update\|uninstall\|troubleshoot\|glossary\|faq" plugins/jb-sdlc-plugin/README.md` finds nothing.
- `plugins/jb-sdlc-plugin/.claude-plugin/plugin.json:3` and `.claude-plugin/marketplace.json` (sdlc entry) describe the vault, ledger and routing but not the council, conformance or generated PR body.
- `plugins/jb-sdlc-plugin/README.md:258-265`: the price table is "as of 2026-11-03", unverified since.
- Duplicated text: the seat-input recipe is in `skills/sdlc-review/SKILL.md:30-31` and `references/council.md:44-45`; the round-3 rule is in `references/council.md:142-146` and `README.md:205-207`; the no-gaps rule is in `skills/sdlc-review/SKILL.md:111` and `README.md:231`. Baseline `wc -w`: `references/council.md` 1177, `skills/sdlc-review/SKILL.md` 910, `skills/sdlc/SKILL.md` 2036 (total 4123).
- Tests pinning README text: `tests/test_council.py:57,68`, `tests/test_conformance.py:815,834`, `tests/test_sdlc.py:1136`.
- `python3 -m pytest -q` in `plugins/jb-sdlc-plugin`: 348 passed, 1 skipped on `main` (53b159f).

## Acceptance criteria
- AC1: Given the repo, when `plugins/jb-sdlc-plugin/README.md` is read, then it is a user guide of at most 2,200 words (counted with `len(text.split())`) whose `##` headings are exactly, in order: Quick start, A worked example, How a task flows, What you decide at each step, What it will never do, When something is refused, Glossary, Update and uninstall, Reference; a short introduction before the first heading says what the kit is. The reference lives in `plugins/jb-sdlc-plugin/docs/` as `council.md`, `conformance-and-pr.md`, `cost-and-models.md`, `vault-and-ledger.md`, `components.md` and `security.md`, and nothing in them is lost: each of the 14 old `##` headings has a stated new home, with the old text moved under it (Quick start and How a task flows stay in the README; Roadmap is renamed Release history in `components.md`).
- AC2: Given the docs, when a docs test runs, then every relative link and `#anchor` in the README and `docs/*.md` resolves, and every `scripts/sdlc.py` subcommand (read from the argparse table), every file under `hooks/`, `agents/`, `skills/`, `references/` and every folder under `evals/` is named in `docs/components.md`.
- AC3: Given the refusal table, when it is read, then each row names the symptom, the cause and the fix, and a docs test asserts that each quoted refusal or error string appears in `scripts/`, `hooks/` or `githooks/`.
- AC4: Given the glossary, when it is read, then it defines each of: gate, track, spec, plan, lane, council, seat, lens, judge, round, ESCALATED, OVERRIDDEN, conformance, vault, ledger and feature directory in one or two plain sentences, and the guide links to it on first use of the term; a docs test asserts that each term has an entry.
- AC5: Given the worked example, when it is read, then it follows one lite feature from request to PR with fake data only, lists the files it creates under `docs/sdlc/<feature>/`, and a docs test asserts that every file name in the example is one the kit writes.
- AC6: Given the plugin and marketplace manifests, when they are read, then the sdlc `description` in both mentions the council, conformance and the generated PR body, both files still parse as JSON, and `claude plugin validate plugins/jb-sdlc-plugin` passes.
- AC7: Given the cost table, when it is read, then each price matches the `claude-api` reference, the table is marked with its source and date, and the Haiku price notes its 100K-token prompt limit; the README and `docs/*.md` name models only by alias (a test over both, extending `tests/test_sdlc.py:1136`).
- AC8: Given the duplicated text, when the docs are read, then the seat-input recipe is stated once in `skills/sdlc-review/SKILL.md` and `references/council.md` links to it, the round-3 rule is stated once, in `references/council.md` (the file the coordinator reads during a council), with `docs/council.md` and the README linking to it, and the combined word count of `references/council.md`, `skills/sdlc-review/SKILL.md` and `skills/sdlc/SKILL.md` is below the 4,123 baseline; the tests that pinned the old locations are updated.
- AC9: Given the change, when the full test suite runs, then it passes, no code under `scripts/`, `hooks/` or `githooks/` changed, the plugin version is 0.6.2, and `docs/` contains no real figures, no email address and no secrets.

## Non-goals
- Any behaviour change to `sdlc.py`, the hooks or the agents; the other two plugins' docs; marketing copy or screenshots.
- Rewriting the council or gate design; translating the docs.
- New Mermaid style: the existing house style in `references/diagrams.md` is kept.

## Constraints
- Standard library only for any test; model names stay aliases.
- Private data never appears: the worked example uses fake file names and numbers, and the seat input files and ledger stay out of the docs.
- Approved artifacts and features created before this version are unaffected.
- Never push, open a PR or merge without the user's confirmation.

## Decisions
- One README or a split? → "Split: short guide + docs/ (Recommended)".
- Who is the audience? → "Anyone who finds the repo".
- Extras? → all four: refresh the plugin and marketplace descriptions, re-check the price table, dedupe the skill and council text, add a worked example.
- Version → 0.6.2 (documentation only).

## Open questions
None
