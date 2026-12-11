# Plan: Simplify SDLC and marketplace docs

## Goal
Make the SDLC plugin README, the marketplace README and the two SDLC references simple and readable for the kit's user, without losing any rule. The README leads with usage; the exhaustive gate detail moves into collapsible blocks at the end.

## Acceptance criteria
- AC1: Given `plugins/jb-sdlc-plugin/README.md`, its first section after the title says what the kit does, how to install it and what a first task looks like (what you type, what you approve) before any internals. Outside `<details>` blocks and fenced code, the word check (Verification) prints no paragraph, list item or table cell over 80 words. The visible "What's protected" section contains one line stating the limits: the gates stop mistakes, not a determined adversary, and some publish commands aren't matched. That line links to `## Details`.
- AC2: Given the stale text, the README no longer says the review phase runs `sdlc-reviewer` or that fixes re-run "the reviewer". The root README describes all three plugins, says which need `jb_gateway_mcp`, and lists the SDLC install line. Both AC2 greps (Verification) pass.
- AC3: Given the old README and references, every rule, switch, refusal and threat-model point is still stated, with its normative words ("never", "refuses", "must", "fails open/closed"). In particular this covers `council.md:92-124` and `README.md:305`, `:311-321` and `:388-400`. Every fenced block in council.md and diagrams.md is byte-identical to main. The README keeps the label `Threat model` as a `<summary>` inside `## Details`.
- AC4: The full suite passes, including the doc checks, and `check-diagrams` is clean on the README and diagrams.md.

## Evidence
- `wc -l`: README.md 62, plugins/jb-sdlc-plugin/README.md 430, references/council.md 140, references/diagrams.md 143.
- `plugins/jb-sdlc-plugin/README.md:1-15`: opens with internals (vault, ledger, routing, AI-DLC) before any usage; there is no quick start.
- `awk 'NR==294{print NF}' plugins/jb-sdlc-plugin/README.md`: a single 450-word table cell on push and commit forms.
- The word check (Verification), run on the current README, prints 9 passages over 80 words: the AC1 baseline.
- Stale lines in `plugins/jb-sdlc-plugin/README.md`:
  - `:150`: "`sdlc-reviewer` alongside `code-review`".
  - `:131`: "`lean.py` and the reviewer both check for this".
  - `:133`: "re-run only the reviewer".

  The code council replaced the reviewer (`test_council.py:56` asserts that the sdlc-review skill doesn't name it). `:84` is a correct row for the agent, which still exists, and stays.
- Stale lines in `README.md` (root), all written when there were two plugins:
  - `:3-4`: "pair with jb_gateway_mcp".
  - `:22-24`: "depends only on `jb_gateway_mcp`".
  - `:28-33`: the install block has no SDLC line.
  - `:35-37`: "Both plugins".
  - `:41`: "Neither plugin".
  - `:50`: "neither plugin's `.mcp.json`".
  - `:57-58`: "shared by both plugins".

  Meanwhile `:20` already says the SDLC plugin needs no `jb_gateway_mcp`.
- Safety notes with no section of their own:
  - `README.md:305`: setting `SDLC_ALLOW_PUSH=1` before the session lets Claude push.
  - `:311-316`: a hook error allows the action, but the commit/push gate blocks instead (`onFailure: block`, 30 s, network calls capped at 4 s); a missing `python3` blocks every call.
  - `:318-321`: the threat model.
  - `:388-400`: what the hooks can't check.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1002`, `:1486`: refusals point users at "the round template in references/council.md" (`council.md:67-90`), and `council record` parses rounds written from it. The only automated check, `test_council.py:43-46`, looks for a few required strings and nothing else.
- `plugins/jb-sdlc-plugin/tests/test_council.py:57-66`: README must contain `## Council and judge`, `` `sdlc-seat` agent ``, `` `sdlc-judge` agent ``, `ESCALATED`, `council diff`, `council override`, `B: council and judge** (0.5.0, shipped)`, and no "still to come" before the first `## `.
- `plugins/jb-sdlc-plugin/tests/test_sdlc.py:264,287` (`TestDiagrams`): `check-diagrams` is clean on diagrams.md and the README. `:1049,1119` (`TestSeventhReview`): no versioned model names.
- `plugins/jb-sdlc-plugin/hooks/gate.py:4` and `skills/sdlc-review/SKILL.md:46` refer to the README's "Threat model" by name.

## Approach
Rewrite the SDLC README top-down. Each new section, and where today's content goes:

| New section | Takes from today's README |
|---|---|
| intro + **Quick start** (install, "say 'fix X'", what you approve) | `:1-15`, Install `:401-409` |
| **How a task flows** | flow diagram `:17-42`, plus a plain table of the three tracks |
| **What's protected** | "What the hooks stop" diagram `:44-65`; "Rules the kit enforces" `:290-298` as short rows; **one visible limit line** linking to `## Details` |
| **Everyday commands** | `sdlc.py` subcommands from Components `:94` |
| **Council and judge** | `:228-288`, same facts in shorter bullets |
| **Cost and models** | Cost model `:98-139` (stale `:131`, `:133` fixed) and Parallelism `:141-161` (stale `:150` fixed) |
| **Vault, ledger and budgets** | `:185-226`, config JSON kept |
| **Components** | `:67-96` |
| **Files it writes** | Artifacts `:163-183` |
| **Switches and failure behaviour** | `:300-316`, including the `SDLC_ALLOW_PUSH=1` caveat (`:305`), fail-open, `onFailure: block`, the 30 s and 4 s limits, and python3 missing, all kept in full meaning |
| **Tests**, **Roadmap** | `:411-430` |
| **`## Details`** | `<details>` blocks: `<summary>Threat model</summary>` (`:318-386`), push and commit forms (`:294`), the uv cache exemption (`:357-368`), what the hooks can't check (`:388-400`) |

In the root README, describe all three plugins and add the SDLC install line. Say that the finance and Google plugins need `jb_gateway_mcp` and the SDLC plugin doesn't, and reword the two-plugin lines listed in Evidence.

In council.md and diagrams.md, change only the prose outside the fenced blocks. Split dense paragraphs into bullets (`council.md:92-124`), keeping every heading, needle and normative word. The council.md:134 relative path is out of scope; the judge dropped it as pre-existing.

Rejected: moving the gate detail to a new `references/gates.md`. It would need edits to `sdlc-review/SKILL.md:46` and `gate.py:4`, and you chose to collapse it instead.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart TD
    subgraph SDLC["plugins/jb-sdlc-plugin"]
        RM["README.md"]:::changed
        CM["references/council.md"]:::changed
        DG["references/diagrams.md"]:::changed
    end
    ROOT["README.md (marketplace)"]:::changed --> RM
    SK["skills, agents, sdlc.py"]:::external -.->|read as instructions| CM
    SK -.-> DG
    T1["tests: test_council DocsTest, FormatTest"]:::test -.-> RM
    T1 -.-> CM
    T2["tests: TestDiagrams, fence check"]:::test -.-> DG
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef external fill:#F3F4F6,stroke:#6B7280,color:#111827,stroke-dasharray:4 3
    classDef test fill:#F3E8FF,stroke:#9333EA,color:#581C87
```

## Changes
| File | Change |
|---|---|
| `plugins/jb-sdlc-plugin/README.md` | Restructure per the section table; visible limit line; gate detail in `<details>` under `## Details`; stale lines fixed |
| `README.md` | Three plugins, SDLC install line, two-plugin wording fixed |
| `plugins/jb-sdlc-plugin/references/council.md` | Prose only: bullets for the round rules; fences, headings and rules unchanged |
| `plugins/jb-sdlc-plugin/references/diagrams.md` | Prose only; fences, table, classes unchanged |

## Steps
1. Rewrite `plugins/jb-sdlc-plugin/README.md` per the section table. (verify: the word check, AC2 greps, `python3 -m unittest test_council test_sdlc.TestDiagrams test_sdlc.TestSeventhReview -q` from `plugins/jb-sdlc-plugin/tests`)
2. Rewrite `README.md` (root). (verify: AC2 greps)
3. Edit the prose in `references/council.md` and `references/diagrams.md`. (verify: the fence check, `test_council.FormatTest`)
4. Run the full Verification list.

## Test plan
| AC | Test (file::name) | Kind |
|---|---|---|
| AC1 | word check (Verification) prints `0 over 80 words`; `grep -n "## Details" plugins/jb-sdlc-plugin/README.md` and the limit line above it | smoke |
| AC2 | AC2 greps (Verification) | smoke |
| AC3 | fence check (Verification); `test_council.py::FormatTest::test_reference_defines_lenses_and_blocks`; `grep -n "<summary>Threat model" plugins/jb-sdlc-plugin/README.md`; code-council seat A compares `git show main:<file>` with each new file, rule by rule, against the AC3 list | smoke + unit + review |
| AC4 | `test_council.py::DocsTest::test_skills_and_readme_describe_the_council`, `test_sdlc.py::TestDiagrams::test_check_diagrams_cli_and_shipped_templates`, `test_sdlc.py::TestSeventhReview::test_readme_names_aliases_not_versions`, full suite | unit |

## Verification
Run from the repo root.
- Full suite: `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -q`
- Diagrams: `python3 <sdlc.py> check-diagrams plugins/jb-sdlc-plugin/README.md plugins/jb-sdlc-plugin/references/diagrams.md`
- `claude plugin validate plugins/jb-sdlc-plugin`
- Word check (AC1), which must print `0 over 80 words`:
  ```bash
  python3 -c "import re,sys;t=open(sys.argv[1]).read();t=re.sub(r'(?s)<details>.*?</details>|\`\`\`.*?\`\`\`','',t);bad=[s.strip()[:60] for b in re.split(r'\n\s*\n',t) for s in re.split(r'\n(?=\s*(?:[-*]|\d+\.) )|\|',b) if len(s.split())>80];print(len(bad),'over 80 words');[print(' -',x) for x in bad]" plugins/jb-sdlc-plugin/README.md
  ```
- Fence check (AC3), which must print `fences same` twice:
  ```bash
  for f in plugins/jb-sdlc-plugin/references/council.md plugins/jb-sdlc-plugin/references/diagrams.md; do python3 -c "import re,subprocess,sys;f=sys.argv[1];F=lambda t:re.findall(r'(?ms)^\`\`\`.*?^\`\`\`',t);o=subprocess.run(['git','show','main:'+f],capture_output=True,text=True,check=True).stdout;sys.exit('fences differ: '+f if F(o)!=F(open(f).read()) else 0)" $f && echo "fences same: $f"; done
  ```
- AC2 greps:
  - `grep -nE "only the reviewer|the reviewer both|sdlc-reviewer. alongside" plugins/jb-sdlc-plugin/README.md` prints nothing.
  - `grep -nE "Both plugins|[Nn]either plugin|shared by both|depends only on" README.md` prints nothing.
  - `grep -n "jb-sdlc-plugin@" README.md` prints one line.

## Decisions
- Where should the gate and threat-model detail go? → "Collapse at the end (Recommended)": keep it in the README, in `<details>` blocks under `## Details`.
- How far should the council.md and diagrams.md rewrite go? → "Plainer wording only (Recommended)": same rules, structure and template text.
- Which docs? → SDLC plugin README, repo root README, SDLC references. The finance and Google READMEs are out of scope.
- Reader and branch? → "You; add to PR #17": written for the user of the kit, committed onto this branch.

## Open questions
None
