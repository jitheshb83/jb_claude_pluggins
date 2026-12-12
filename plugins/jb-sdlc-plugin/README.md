# jb-sdlc-plugin

A plugin for Claude Code that makes Claude work in small, checked steps. It writes a [plan](#glossary) first and waits for your yes before it changes any code. A [council](#glossary) of reviewers checks the plan and the code, and a [ledger](#glossary) records what each step costs. It works in any git repo. Words in this guide are explained in the [glossary](#glossary).

The design follows AWS's AI-Driven Development Lifecycle: humans approve before any execution, and every step leaves an audit trail.

## Quick start

Install, inside Claude Code:

```
/plugin marketplace add jitheshb83/jb_claude_pluggins
/plugin install jb-sdlc-plugin@jb-claude-plugins
/reload-plugins
```

You need `python3` and `git`. `gh`, the GitHub command-line tool, is recommended.

Then ask for work as usual, for example "fix the date parsing in import.py". A small hook sees a development request and points Claude at the `sdlc` skill. The skill sizes the task and walks it through the steps. Claude runs the kit's script for you. The hook gives Claude the active feature and phase at each prompt; `python3 .../scripts/sdlc.py status` shows them to you.

## A worked example

Everything here is invented: the project, the files and the output.

You ask: "Add a --dry-run flag to import.py, our small CSV import script."

1. **Size.** Claude reads `import.py`, finds a change touching about three files (`import.py`, a test file and a short README note) and no new dependency, and picks the lite [track](#glossary). It starts the feature, which creates a branch and the [feature directory](#glossary) `docs/sdlc/2026-12-12-add-dry-run-to-import/`.
2. **Plan.** Claude writes `plan.md`: the goal, acceptance criteria, the files, the steps, and the test that proves each criterion. Two council [seats](#glossary), each with its own [lens](#glossary), read it and their findings go to `council-plan.md`.
3. **You approve.** Claude shows you the plan. You say "approved". Claude records your words. Until then, the plan [gate](#glossary) is closed and code edits are refused.
4. **Build.** A builder agent writes the test first, then the flag, and reports the test result as evidence.
5. **Review.** The council reads the code. A check writes `conformance.md`, the [conformance](#glossary) report, which maps each criterion to a test and flags any file the plan never named. Claude records the review, and you approve only a fix list if the review finds problems.
6. **Ship.** Claude writes `pr.md` and makes a local commit. Claude then asks to push and to open the PR, and you confirm each prompt.

Invented status after step 6 (`sdlc.py status`, shortened):

```json
{"track": "lite", "phase": "done", "gates": {"plan": "approved", "build": "approved", "review": "approved", "ship": "approved"}}
```

The feature folder now holds `plan.md`, `council-plan.md`, `review.md`, `council-review.md`, `conformance.md`, `pr.md`, `state.json` and a `vault/` folder of [vault](#glossary) notes. See [Files it writes](docs/components.md#files-it-writes).

## How a task flows

Every task gets a size, a plan you approve, a build, a review and a ship step. Bigger tasks get more checks. The diagram shows the path and the table shows the three sizes.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "fontSize": "14px", "lineColor": "#64748B", "edgeLabelBackground": "#F1F5F9"}}}%%
flowchart TD
    P(["implement, fix, take a task"]):::actor --> Z{"sdlc skill:<br/>size it"}:::gate
    Z -- quick --> Q["2-4 line plan in chat"]:::core
    Z -- lite --> PL["plan + acceptance criteria"]:::core
    Z -- full --> SP["spec"]:::core
    SP -- "you approve" --> PL
    Q -- "you approve" --> QD["change, test,<br/>local commit"]:::local
    PL -- "council, then you approve" --> B["build, test-first<br/>sdlc-builder"]:::core
    B -- "evidence recorded" --> RV{"review<br/>code council"}:::gate
    RV -- "FAIL: you approve fixes" --> B
    RV -- "Verdict: PASS" --> SH["ship: version, pr.md,<br/>local commit"]:::local
    SH -- "you confirm each prompt" --> PUB(["push + PR"]):::actor
    B -. "usage" .-> V[("vault + ledger")]:::store
    RV -. "usage" .-> V
    V -. "budget spent: ask" .-> B

    classDef store fill:#F3F4F6,stroke:#6B7280,color:#111827,stroke-dasharray:4 3
    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    classDef gate fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef local fill:#DCFCE7,stroke:#16A34A,color:#14532D
```

| Track | When | What you approve |
|---|---|---|
| quick | One file, an obvious change, no behaviour ambiguity | A 2–4 line plan in chat |
| lite (default) | About 5 files or fewer; no new dependency, migration, auth, token or money-math change | `plan.md` with acceptance criteria, after a 2-seat plan council |
| full | Any of: ambiguous requirements, a new module, a migration, auth, tokens or MCP tool exposure, money or loan math, packaging or codesigning, cross-repo work, more than about 5 files | `spec.md`, then `plan.md`, after a 4-seat plan council |

Claude also asks for a mode with the track. `economy` skips the plan council and reviews with one seat, for cheap and fast work; `auto` keeps the full councils and runs build, review and up to two fix rounds without pausing. Both stop for your plan approval and each push and PR. Economy on a full-track or risky task needs your recorded OK. See [cost and models](docs/cost-and-models.md).

## What you decide at each step

| Step | The kit | You |
|---|---|---|
| Size | Sizes it as quick, lite or full, citing evidence | Answer its questions |
| Plan | Writes the plan; a council checks it | Approve the plan (and the [spec](#glossary) on full) |
| Build | Builds test-first in a subagent | Decide anything it reports BLOCKED |
| Review | Reviews the code with the council, then checks it against the plan | Approve any fix list |
| Ship | Bumps the version, writes `pr.md` with the council and cost section, commits locally | Confirm each push and PR prompt |

If the council cannot agree after three [rounds](#glossary), the [judge](#glossary) marks it [ESCALATED](#glossary) and you decide. See [the council reference](docs/council.md).

## What it will never do

- Change code before you approve the plan. On lite and full, hooks refuse edits outside `docs/sdlc/` until then; on quick, the skill asks for your yes in chat.
- Push or open a PR without your confirmation. A plain feature-branch push or `gh pr create` waits in Claude Code's permission prompt.
- Merge, force-push, or push to the base branch. The gate and the git hooks refuse these, unless you deliberately switch the push check off yourself ([docs/security.md](docs/security.md#details)).
- Commit on `main`, or on a branch whose PR has already merged.
- Approve for you. The skill never approves a spec or plan without a note quoting your words, and `approve` refuses without one.

The gates stop mistakes, not a determined adversary. They are enforced inside Claude Code sessions, not in your own terminal. The limits are in [docs/security.md](docs/security.md#details).

## When something is refused

The first column is text from the refusal message. Search for it here.

| Symptom | Cause | Fix |
|---|---|---|
| `this would switch the SDLC git hooks or gates off` | The command contained a flag such as `--no-verify` that turns checks off | Run it yourself in your own terminal if you mean it |
| `never pushes except a plain feature-branch push` | A force, compound or unusual push | Run the plain `git push -u origin HEAD` and confirm the prompt, or push from your own terminal |
| `refused — only a plain` | A `gh` command other than a plain `gh pr create` | Run a plain `gh pr create` and confirm the prompt, or do it from your own terminal |
| `base branches change only via a PR` | A push to `main` or `master` | Push a feature branch and open a PR; you merge it |
| `has no approved plan; refusing to commit code` | Code was staged before the plan was approved | Approve the plan, or unstage the code |
| `not ready to approve` | The approval check found a problem, such as an empty section, evidence that cites no file or command, an open question, or a review with gaps | Fix what the message lists, write the review if it is missing, and approve again |
| `the review council escalated: --note is required` | The judge still said REVISE at round 3 | Tell Claude your decision in your own words, then approve |
| `approving build needs --evidence` | Build approval needs the test command and its result | Ask Claude to run the tests and approve with the result |

Rarer refusals are in [docs/security.md](docs/security.md).

## Glossary

- **gate**: a checkpoint that stays closed until it is approved. You approve the spec, the plan and any fix list; Claude records build and review from evidence; you confirm each push and PR at ship. The `gate.py` hook is a different thing: it refuses unsafe commands.
- **track**: how much ceremony a task gets: quick, lite or full.
- **spec**: a one-page statement of the problem and testable acceptance criteria. Full track only.
- **plan**: `plan.md`, with the files to change, the steps and the test for each criterion. You approve it before any code changes.
- **lane**: a group of plan steps that touch their own files, so builders can work at the same time in separate worktrees.
- **council**: read-only reviewers that check a plan or code before you approve it.
- **seat**: one council reviewer, an agent with no shell that reads through one lens.
- **lens**: the angle a seat reviews from, such as correctness or security.
- **judge**: an agent that settles the seats' disagreements and lists what must be fixed.
- **round**: one pass of the council. A fix starts another, up to three.
- **ESCALATED**: the verdict when the judge still says REVISE at round 3. You decide.
- **OVERRIDDEN**: the verdict recorded when you decide after an escalation.
- **conformance**: `conformance.md`, a generated map of each acceptance criterion to a test and each changed file to the plan.
- **vault**: the feature's `vault/` notes: context, decisions and progress.
- **ledger**: a local, never-committed record of the tokens and cost of every agent run.
- **feature directory**: `docs/sdlc/<date>-<name>/`, where one feature's files live.

## Update and uninstall

```
claude plugin marketplace update jb-claude-plugins
claude plugin update jb-sdlc-plugin@jb-claude-plugins
```

Then restart Claude Code. To remove the plugin:

```
claude plugin uninstall jb-sdlc-plugin
```

It leaves `docs/sdlc/` in your repos and `~/.claude/sdlc.json`, if you made one. The ledger under `<git-dir>/sdlc-vault` is local and safe to delete between features.

## Reference

- [Everyday commands, components, files, evals and release history](docs/components.md)
- [Council and judge](docs/council.md)
- [Conformance and the PR body](docs/conformance-and-pr.md)
- [Cost and models](docs/cost-and-models.md)
- [Vault, ledger and budgets](docs/vault-and-ledger.md)
- [Security: what is protected, switches and limits](docs/security.md)
