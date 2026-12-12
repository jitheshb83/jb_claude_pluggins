# Plan: SDLC docs: accuracy, user guide and reference split

## Evidence
- `plugins/jb-sdlc-plugin/README.md`: 632 lines, 6132 words, 14 `##` headings (lines 18, 44, 77, 113, 134, 219, 256, 331, 382, 433, 457, 476, 486, 519); the only anchor links are `](#details)` (4 uses). Section sizes: intro 114 words, Quick start 177, How a task flows with the track table 245, which leaves about 1,660 words of a 2,200 cap.
- `grep -o 'sub.add_parser("[a-z-]*"' plugins/jb-sdlc-plugin/scripts/sdlc.py | wc -l` prints 14 top-level subcommands; `README.md:408` lists 12, so `conformance` and `pr-body` are missing. Nested subcommands (`vault note|log|show|cost`, `council record|diff|override`) use separate parsers. `hooks/publish.py:1-4` and the five `evals/` folders are not named in the README.
- Tests that pin README text: `tests/test_council.py:55-83` (`DocsTest`: needles, `test_round_three_rerecord_documented`, `test_seat_input_files_documented`), `tests/test_conformance.py:810-850` (`DocsTest`: needles, section slices across headings, the version pin), `tests/test_sdlc.py:1135-1136` (`TestSeventhReview::test_readme_names_aliases_not_versions`, reads only `README.md`), and `tests/test_sdlc.py::TestDiagrams::test_check_diagrams_cli_and_shipped_templates` (runs `check-diagrams` on `README.md`).
- Existing tests that a loose `-k` would also select: `tests/test_conformance.py:325` (`test_docs_only_commit_keeps_binding`), `tests/test_council.py:405` (`test_docs_commit_keeps_review_verdict`), and both `DocsTest` classes. Every step below therefore verifies with explicit node ids.
- Refusal literals in source: `hooks/gate.py:177` "this would switch the SDLC git hooks or gates off", `:202` "this would delete uncommitted SDLC docs"; `githooks/githook.py:75` "base branches change only via a PR", `:109` and `:123` "was edited outside sdlc.py", `:137` "has no approved plan; refusing to commit code" (`:117` says "refusing to move", not commit); `scripts/sdlc.py:1583` "has no 'Verdict: PASS' line", `:1587` "not ready to approve", `:1589` "the review council escalated: --note is required", `:1597` "approving build needs --evidence". `hooks/gate.py:185` and `:194` begin with a backticked command or hold an `{what}` placeholder, so the builder picks single-line literal fragments from them (for example "never pushes except a plain feature-branch push" if that is the literal at `:185`; the test enforces it).
- Source behaviour the old README states wrongly: `README.md:468` "If a hook hits an internal error, it allows the action", but `hooks/gate.py:248-253` refuses git and gh commands on an internal error and allows everything else; `README.md:462` says `SDLC_ALLOW_PUSH=1` lets through "the ones that are otherwise refused", but `githooks/githook.py:70-73` still refuses pushes to base branches and `hooks/gate.py:177-180` still refuses hook-off and expansion forms. `README.md:42` "the kit never merges" must be scoped to what the gate enforces.
- Plugin commands (`claude plugin --help`, `claude plugin update --help`, `claude plugin uninstall --help`, `claude plugin marketplace --help`): `claude plugin marketplace update [name]`, `claude plugin update <plugin>` ("restart required to apply"), `claude plugin uninstall <plugin>`, `claude plugin eval [target]`; marketplace name `jb-claude-plugins` (`.claude-plugin/marketplace.json:2`).
- Prices (`claude-api` reference, cached 2026-11-03): Opus 5.5 $4/$20, Sonnet 5.5 $2/$10, Haiku 5.5 $0.10/$0.50 up to 100K-token prompts ($0.50/$2.50 beyond); equal to `README.md:261-265` except the Haiku caveat.
- `skills/sdlc/SKILL.md:50-55` has no "`approve review` refuses gaps" sentence (it was trimmed in C2); `tests/test_conformance.py:835` already asserts its absence and `skills/sdlc-review/SKILL.md:111` holds the single "no gaps", so that dedupe needs no edit.
- `skills/sdlc-review/SKILL.md:59` and `hooks/gate.py:4` point at the "README threat model", which moves to `docs/security.md`; `gate.py` cannot change (AC9), so only the skill pointer is updated.
- `python3 -m pytest -q` in `plugins/jb-sdlc-plugin`: 348 passed, 1 skipped on `main` (53b159f).

## Approach
One sequential builder, test-first. Content is moved before it is rewritten, and every claim is re-checked against the code as it moves.

**README** (at most 2,200 words by `len(text.split())`, Mermaid text included). A short introduction (what the kit is, who it is for, link `[glossary](#glossary)`), then exactly these `##` headings, in this order: Quick start; A worked example; How a task flows; What you decide at each step; What it will never do; When something is refused; Glossary; Update and uninstall; Reference.
- Worked example: one lite feature with invented content (a `--dry-run` flag for a small CSV import script): request, sizing, plan and council, your approval, build, review, ship, then the `docs/sdlc/<feature>/` files it left. Every status or ledger line shown is invented and labelled so.
- What it will never do: five bullets, each scoped to what the gate and hooks enforce (no code before you approve a plan; a plain feature-branch push or PR waits for your confirmation; merges, force pushes and pushes to the base branch are refused; commits on `main` or a merged branch are refused; approving needs a note quoting your words), then the caveat "the gates stop mistakes, not a determined adversary; they are enforced inside Claude Code sessions" and a link to the limits in `docs/security.md`.
- When something is refused: a table of seven refusals a newcomer hits (columns symptom, cause, fix). The first column holds one backticked fragment, a single-line literal from the source with no backticks or `{}` inside it. The fix column, and the README as a whole, never mention `SDLC_GATES` or `SDLC_ALLOW_PUSH` (they live in `docs/security.md`, labelled user-only); the only fixes are "run the plain form and confirm the prompt", "approve the plan", "write the review", or "run it yourself in your own terminal". The rarer refusals (hooks off, delete uncommitted docs) live in `docs/security.md`.
- Glossary: 16 terms (gate, track, spec, plan, lane, council, seat, lens, judge, round, ESCALATED, OVERRIDDEN, conformance, vault, ledger, feature directory), one or two sentences each, each as a `**term**` row.
- Update and uninstall: `claude plugin marketplace update jb-claude-plugins`, `claude plugin update jb-sdlc-plugin@jb-claude-plugins` then restart; `claude plugin uninstall jb-sdlc-plugin`; one sentence on what it leaves behind (`docs/sdlc/` in your repos, the vault and ledger under `<git-dir>/sdlc-vault`, which are local and safe to delete, and `~/.claude/sdlc.json`); `claude plugin eval` is in `docs/components.md`.

**Old heading to new home** (14 headings; the heading text is kept verbatim unless a rename is shown):
| Old `##` heading | New file | New heading |
|---|---|---|
| Quick start | `README.md` | Quick start |
| How a task flows | `README.md` | How a task flows |
| What's protected | `docs/security.md` | What's protected |
| Everyday commands | `docs/components.md` | Everyday commands |
| Council and judge | `docs/council.md` | Council and judge |
| Conformance and the PR body | `docs/conformance-and-pr.md` | Conformance and the PR body |
| Cost and models | `docs/cost-and-models.md` | Cost and models |
| Vault, ledger and budgets | `docs/vault-and-ledger.md` | Vault, ledger and budgets |
| Components | `docs/components.md` | Components |
| Files it writes | `docs/components.md` | Files it writes |
| Switches and failure behaviour | `docs/security.md` | Switches and failure behaviour |
| Tests | `docs/components.md` | Tests and evals (adds `claude plugin eval` and the five `evals/` folders) |
| Roadmap | `docs/components.md` | Release history |
| Details | `docs/security.md` | Details (threat model, push and commit forms, what the hooks can't check) |

Corrections made while moving (each pinned by one phrase in `docs/security.md`: "refuses git and gh commands" for the internal-error behaviour, "stay refused" for the base-branch and hook-off limits under `SDLC_ALLOW_PUSH=1`): the gate's internal-error behaviour; the precise `SDLC_ALLOW_PUSH=1` limits (use the wording at old `README.md:607`); scoping "never merges"; the 14 subcommands; any restated round-3 sentence in the moved Details and Release history text becomes a link to `references/council.md`; `hooks/publish.py`; the five evals; the Haiku 100K caveat and a source and date line under the price table.

**Dedupe.** The seat-input recipe lives only in `skills/sdlc-review/SKILL.md`; `references/council.md` links to it by skill name and step. The round-3 rule (and its "no round 4" sentence) lives only in `references/council.md`; `docs/council.md`, `docs/security.md`, Release history and the README link to it. `skills/sdlc-review/SKILL.md` keeps the single "no gaps" statement, and its pointer to the README threat model now points at `docs/security.md`. `skills/sdlc/SKILL.md` is not edited. The combined words of `references/council.md`, `skills/sdlc-review/SKILL.md` and `skills/sdlc/SKILL.md` fall below 4,123.

**Repointing the existing pins.** Done in the same step that moves the text (Step 3), per needle, except the `test_seat_input_files_documented` row, which is done in Step 4 together with the dedupe that adds the link it requires:
| Existing assertion | New home |
|---|---|
| `## Council and judge`, `` `sdlc-seat` agent ``, `` `sdlc-judge` agent ``, `ESCALATED`, `council diff` (`test_council.py`) | `docs/council.md` |
| `council override` | `docs/council.md`, `references/council.md`, and the plan and review skills |
| `re-record round 3` and `no round 4` (`test_round_three_rerecord_documented`) | `references/council.md` only; `docs/council.md` links to it |
| the four recipe needles of `test_seat_input_files_documented` (`council diff review --write`, `> "$(dirname "$P")/review-tests.txt"`, `umask 077`, `&& [ -n "$P" ] &&`) | `skills/sdlc-review/SKILL.md` only; `references/council.md` must instead contain a link to `skills/sdlc-review/SKILL.md` |
| `still to come` absent from the README intro | README intro (unchanged) |
| `B: council and judge** (0.5.0, shipped)`, `C1: conformance`, `**C2: hardening** (0.6.1, shipped)`, the `plugin.json` version `0.6.1` | removed: they pin history and force an edit every release; the version is checked once by the verify command |
| `sdlc.py conformance`, `--accept`, `pr-body --write`, `## Council and cost`, `merged #`, `awaiting`, `unknown` | `docs/conformance-and-pr.md` |
| `conformance.md` inside `## Files it writes` | `docs/components.md`, sliced from `## Files it writes` to the next `##` |
| the `approve review` refuses paragraph and its "Your words are stored in the committed `state.json`" sentence | `docs/conformance-and-pr.md` |
| the Privacy sentence "The one exception is the seat input files" | `docs/vault-and-ledger.md`, sliced from `- **Privacy.**` to the next `##` or end of file |
| `TestSeventhReview::test_readme_names_aliases_not_versions` (`(?:Opus\|Sonnet\|Haiku) \d`) | extended to `README.md` and every `docs/*.md` (the only home of the alias regex; `test_docs_prices` does not repeat it) |

**`tests/test_docs.py`** (class `DocsTest`; stdlib only; `PLUGIN` = the plugin dir, repo root = `PLUGIN.parents[1]`):
- `test_docs_structure`: README `##` headings outside fenced blocks equal the exact list above; at most 2,200 words; an introduction before the first heading.
- `test_docs_mapping`: the table above as a dict; each new heading is a `##` heading in its file and its section holds at least 40 words; the six `docs/` files exist.
- `test_docs_coverage`: each top-level subcommand (regex `sub.add_parser("name"` over `scripts/sdlc.py`) appears as a backticked token in `docs/components.md`'s Everyday commands table; each nested name (`note`, `log`, `show`, `cost`, `record`, `diff`, `override`) appears in the row of its parent command; each `hooks/*.py` and `hooks/hooks.json`, `references/*.md`, `agents/*.md` (as the agent name), `skills/<dir>/` and `evals/<dir>/` is named as a backticked token or path in `docs/components.md`; `__pycache__` and `*.pyc` are excluded; `githooks/` is required as a directory plus the four hooks the old README documents.
- `test_docs_links`: strips fenced blocks; heading anchors by GitHub rules (lower-case, drop punctuation and backticks, spaces to hyphens, repeated headings get `-1`, `-2`); checks every inline relative link and `file.md#anchor` from README, `docs/*.md` and `references/council.md` (paths resolved from the file's directory, including `../references/`); fails if fewer than 20 links were checked.
- `test_docs_refusals`: the Refusals section exists, has at least 7 rows with 3 non-empty cells, every first-column fragment is a literal substring of the combined source of `scripts/sdlc.py`, `hooks/*.py` and `githooks/githook.py`, and the whole README contains neither `SDLC_GATES` nor `SDLC_ALLOW_PUSH`.
- `test_docs_never_do`: the What it will never do section has five bullets, contains "determined adversary" and "inside Claude Code sessions", and links to `docs/security.md`; `docs/security.md` contains the two correction phrases above.
- `test_docs_glossary`: the 16 terms each have a `**term**` row under `## Glossary`; the introduction links to `#glossary`. The "linked on first use" clause of AC4 is checked by reading the README (a manual step in the Verification list), not by a first-occurrence parser.
- `test_docs_example`: the A worked example section lists at least 5 backticked file names under `docs/sdlc/<feature>/` and each is in the allow-list read from the Files it writes section of `docs/components.md`.
- `test_docs_private_data`: the six `docs/` files exist; no email address and no `sk-ant-` string in the README or `docs/*.md`; the worked example section has no IBAN pattern and no currency amount.
- `test_docs_prices`: `docs/cost-and-models.md` holds the Haiku "100K" caveat and a source line.
- `test_docs_dedupe`: the substring `> "$(dirname "$P")/review-tests.txt"` (it sits mid-line) occurs once across README, `docs/`, `references/`, `skills/` and `agents/`; whitespace-normalised `re-records? round 3` occurs once there, and `docs/council.md` links to `references/council.md` and `references/council.md` links to `skills/sdlc-review/SKILL.md`; `skills/sdlc-review/SKILL.md` has "no gaps" once; the combined word count of the three agent-facing files is below 4,123.
- `test_docs_manifest`: both descriptions contain `council`, `conformance` and `PR` and both files parse as JSON (the repo-root marketplace file is skipped with a message if the plugin runs outside the repo).

Rejected: two parallel lanes (about 1.3x tokens, and README links depend on the new anchors); keeping the reference in one README (stays above 6,000 words).

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart TD
    subgraph PL["plugins/jb-sdlc-plugin"]
        RM["README.md: user guide"]:::changed
        subgraph DC["docs/ (new)"]
            D1["council.md"]:::new
            D2["conformance-and-pr.md"]:::new
            D3["cost-and-models.md"]:::new
            D4["vault-and-ledger.md"]:::new
            D5["components.md"]:::new
            D6["security.md"]:::new
        end
        AG["references/council.md, skills/sdlc*/SKILL.md"]:::changed
        MF["plugin.json, marketplace.json"]:::changed
    end
    CODE[("scripts/, hooks/, githooks/, evals/")]:::external
    RM --> DC
    DC -. "claims checked against" .-> CODE
    T["tests/test_docs.py + repointed tests"]:::test -.-> RM
    T -.-> DC
    T -.-> AG
    T -.-> MF
    classDef new fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef external fill:#F3F4F6,stroke:#6B7280,color:#111827,stroke-dasharray:4 3
    classDef test fill:#F3E8FF,stroke:#9333EA,color:#581C87
```

## Changes
| File | Change |
|---|---|
| `plugins/jb-sdlc-plugin/README.md` | rewritten as the user guide |
| `plugins/jb-sdlc-plugin/docs/council.md` | new: council and judge reference |
| `plugins/jb-sdlc-plugin/docs/conformance-and-pr.md` | new: conformance, PR body, `merge` field |
| `plugins/jb-sdlc-plugin/docs/cost-and-models.md` | new: cost levers, parallelism, price table |
| `plugins/jb-sdlc-plugin/docs/vault-and-ledger.md` | new: vault, ledger, budgets, privacy |
| `plugins/jb-sdlc-plugin/docs/components.md` | new: commands, components, files it writes, tests and evals, release history |
| `plugins/jb-sdlc-plugin/docs/security.md` | new: what's protected, switches, threat model, push forms, limits |
| `plugins/jb-sdlc-plugin/references/council.md` | recipe replaced by a link; round-3 rule stays here |
| `plugins/jb-sdlc-plugin/skills/sdlc-review/SKILL.md` | owns the recipe and the no-gaps rule once; threat-model pointer updated |
| `plugins/jb-sdlc-plugin/.claude-plugin/plugin.json` | description refreshed, version 0.6.2 |
| `.claude-plugin/marketplace.json` | sdlc description refreshed |
| `plugins/jb-sdlc-plugin/tests/test_docs.py` | new: docs checks |
| `plugins/jb-sdlc-plugin/tests/test_council.py` | repoint README and recipe needles |
| `plugins/jb-sdlc-plugin/tests/test_conformance.py` | repoint README needles, drop the history and version pins |
| `plugins/jb-sdlc-plugin/tests/test_sdlc.py` | extend `TestSeventhReview::test_readme_names_aliases_not_versions` to `docs/*.md` |

## Steps
Lane 0 (sequential, one builder; files: the Changes table). Verify commands use explicit node ids, run from `plugins/jb-sdlc-plugin`.
1. Red: write `tests/test_docs.py`. Verify: `python3 -m pytest -q tests/test_docs.py` fails, each test for the stated reason (missing headings, missing `docs/` files so the private-data test fails on its existence check, 6,132 README words, recipe line in two files). No other test file is touched.
2. Create the six `docs/` files by moving the old text under the mapped headings and making the listed corrections; leave the README untouched. Verify: `python3 -m pytest -q tests/test_docs.py::DocsTest::test_docs_mapping tests/test_docs.py::DocsTest::test_docs_coverage tests/test_docs.py::DocsTest::test_docs_prices` passes, and the old-README tests still pass: `python3 -m pytest -q tests/test_council.py::DocsTest tests/test_conformance.py::DocsTest`.
3. Rewrite the README as the guide and, in the same step, repoint the existing pins and extend the alias test per the table. Verify: `python3 -m pytest -q tests/test_docs.py::DocsTest::test_docs_structure tests/test_docs.py::DocsTest::test_docs_links tests/test_docs.py::DocsTest::test_docs_refusals tests/test_docs.py::DocsTest::test_docs_never_do tests/test_docs.py::DocsTest::test_docs_glossary tests/test_docs.py::DocsTest::test_docs_example tests/test_docs.py::DocsTest::test_docs_private_data tests/test_council.py::DocsTest::test_skills_and_readme_describe_the_council tests/test_council.py::DocsTest::test_round_three_rerecord_documented tests/test_conformance.py::DocsTest tests/test_sdlc.py::TestSeventhReview::test_readme_names_aliases_not_versions tests/test_sdlc.py::TestDiagrams::test_check_diagrams_cli_and_shipped_templates`.
4. Dedupe the recipe and the round-3 rule, repoint `test_seat_input_files_documented` (needles only in the review skill, link in `references/council.md`), and update the review skill's threat-model pointer. Verify: `python3 -m pytest -q tests/test_docs.py::DocsTest::test_docs_dedupe tests/test_docs.py::DocsTest::test_docs_links tests/test_council.py tests/test_conformance.py::DocsTest`.
5. Refresh both manifest descriptions and bump `plugin.json` to 0.6.2. Verify: `python3 -m pytest -q tests/test_docs.py::DocsTest::test_docs_manifest`, then `claude plugin validate plugins/jb-sdlc-plugin` from the repo root.
6. Run the full suite once; report old and new word counts per moved section and any section that shrank by more than 30%.

## Test plan
| AC | Test (file::name) | Kind |
|---|---|---|
| AC1 | `tests/test_docs.py::DocsTest::test_docs_structure`; `tests/test_docs.py::DocsTest::test_docs_mapping` | docs |
| AC2 | `tests/test_docs.py::DocsTest::test_docs_links`; `tests/test_docs.py::DocsTest::test_docs_coverage` | docs |
| AC3 | `tests/test_docs.py::DocsTest::test_docs_refusals`; `tests/test_docs.py::DocsTest::test_docs_never_do` | docs |
| AC4 | `tests/test_docs.py::DocsTest::test_docs_glossary` (the linked-on-first-use clause is a manual README read, listed under Verification) | docs, manual |
| AC5 | `tests/test_docs.py::DocsTest::test_docs_example`; `tests/test_docs.py::DocsTest::test_docs_private_data` | docs |
| AC6 | `tests/test_docs.py::DocsTest::test_docs_manifest`; `claude plugin validate plugins/jb-sdlc-plugin` | docs |
| AC7 | `tests/test_docs.py::DocsTest::test_docs_prices`; `tests/test_sdlc.py::TestSeventhReview::test_readme_names_aliases_not_versions` (extended to `docs/*.md`) | docs |
| AC8 | `tests/test_docs.py::DocsTest::test_docs_dedupe`; the repointed `tests/test_council.py::DocsTest` tests (including `test_seat_input_files_documented`) | docs |
| AC9 | full suite; `git diff main...HEAD --stat -- plugins/jb-sdlc-plugin/scripts plugins/jb-sdlc-plugin/hooks plugins/jb-sdlc-plugin/githooks` and `git status --porcelain -- plugins/jb-sdlc-plugin/scripts plugins/jb-sdlc-plugin/hooks plugins/jb-sdlc-plugin/githooks` both print nothing; `grep '"version"' plugins/jb-sdlc-plugin/.claude-plugin/plugin.json` shows 0.6.2 | suite |

## Verification
- From `plugins/jb-sdlc-plugin`: `python3 -m pytest -q`
- From the repo root: `claude plugin validate plugins/jb-sdlc-plugin`
- From the repo root: the two `git` commands in the AC9 row print nothing (`hooks/hooks.json` is under `hooks/`).
- Manual: read the README top to bottom once for tone and for the AC4 first-use links; run `python3 plugins/jb-sdlc-plugin/scripts/sdlc.py --help` and confirm the worked example's commands exist.

## Risks & rollback
- Moving text can drop a fact: `test_docs_mapping` requires every mapped section to exist with at least 40 words, and the builder reports old and new word counts per section and flags any that shrank by more than 30%.
- Links and anchors break when headings are renamed: `test_docs_links` fails fast.
- The refusal fragments are literal strings from the code and can drift later: `test_docs_refusals` fails then, which is intended.
- The agent-facing docs are loaded by agents at run time; changes there are limited to deduplication and the pointer fix, and `tests/test_council.py` is repointed so the recipe needles are pinned in the review skill and the link is pinned in `references/council.md`, and the `council override` needles stay.
- `hooks/gate.py:4` still names the "README threat model"; it cannot change under AC9, so it is left as a follow-up.
- Rollback: revert the branch; no code under `scripts/`, `hooks/` or `githooks/` changes.

## Decisions
- One README or a split? → "Split: short guide + docs/ (Recommended)".
- Audience → "Anyone who finds the repo".
- Extras → all four: manifest descriptions, price table re-check, dedupe, worked example.
- Lanes → "One sequential builder (Recommended)".
- Spec amended and re-approved after plan council round 1 ("Approve the amended spec"): corrected counts to 14, exact README heading list in AC1, alias check over README and `docs/` in AC7, and the round-3 rule kept in `references/council.md` in AC8.
- Council round 1 trims accepted: refusals table cut to seven rows, history and version pins dropped from the repointed tests, the price test reduced to the Haiku caveat and the alias check.

- Council round 3 escalated on one step-ordering defect (the seat-input repoint needs the Step 4 link); fixed by moving that row and its verify to Step 4, narrowing Step 3's verify to named tests, saying "substring" and naming both links in `test_docs_dedupe`; recorded as the user's override, then approved.
- Council round 2 resolved: explicit class-qualified node ids, the seat-input test repointed, the nonexistent `skills/sdlc/SKILL.md` edit dropped, `test_docs_private_data` merged, the alias regex kept in one place.

## Open questions
None
