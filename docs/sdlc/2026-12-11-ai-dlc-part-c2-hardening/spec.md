# Spec: AI-DLC part C2: hardening

## Problem
C1 (PR #19, 0.6.0) left deferred hardening items. A re-review after an APPROVE at round 3 is undocumented, so it looks like a forbidden round 4. `EVIDENCE_REF` accepts any `word/word`, so a council "citation" of `and/or` passes. Seats run with Bash although they only need to read. `status` can spend up to five 4-second `gh` calls on unmerged shipped features. A few C1 nits remain (unguarded write, `git()` stripping, duplicated skill and README text, a skeleton `pr.md` passes `approve ship`).

## User flow
```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart LR
    CO["coordinator"]:::core --> SV["saves diff + test output<br/>to the local ledger dir"]:::new
    SV --> ST["seats Read the file<br/>(no Bash)"]:::changed
    ST --> RC["council record:<br/>strict citations"]:::changed
    RC --> V{"APPROVE at round 3<br/>then later change?"}:::risk
    V -- yes --> RR["re-record round 3<br/>(documented)"]:::new
    V -- no --> NX["next round or done"]:::core
    SS["status"]:::core --> CA{"merge cache hit?"}:::risk
    CA -- yes --> FAST["no gh call"]:::new
    CA -- no --> GH["gh lookup, then cache"]:::changed
    classDef new fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef core fill:#F3F4F6,stroke:#6B7280,color:#111827
    classDef risk fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
```

## Context
- `MAX_ROUNDS = 3` caps rounds; after an APPROVE at round k only round k or k+1 is accepted, so at round 3 a later re-review can only overwrite round 3.
- `EVIDENCE_REF` is shared by council citations, `## Evidence`, the `--why` rationale and conformance cells.
- Only `sdlc-seat` and `sdlc-judge` are council agents; the judge already has no Bash.
- `merge_state` already checks local containment in the base first and calls `gh` only when that proof is missing (squash merges, open PRs).

## Evidence
- `plugins/jb-sdlc-plugin/references/council.md:108-109,118-119`: after APPROVE at round k only k or k+1; re-recording the stored round replaces its verdict. `plugins/jb-sdlc-plugin/scripts/sdlc.py:1000,1029`: `MAX_ROUNDS = 3`, round 4 refused. `README.md:499-501` lists N-2 as planned.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:441-444`: `EVIDENCE_REF`; its first alternative `(?:[\w.-]+/)+[\w.-]+` matches `and/or`. Used at `:459` (Evidence), `:753` and `:1404` (rationale), `:1052` and `:1070` (council), `:1192` (conformance).
- `plugins/jb-sdlc-plugin/agents/sdlc-seat.md:7` has `tools: Read, Grep, Glob, Bash`; `tests/test_council.py:37` asserts that string. The seat prompt says "Each row cites a `path:line` or a `command` you ran" and "use Bash only for git inspection and running tests".
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1716-1723`: `council diff` refuses until a round is recorded. `:581-584`: `ledger_dir` is `<git-common-dir>/sdlc-vault/<feature>`, local only; `:1715` already keeps `council/plan.md` there. `README.md:362-367`: the ledger is metadata-only by rule; the gate blocks edit tools on it, not Bash.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:213-228`: `merge_state`; `:188-204`: one `gh pr list` per call, `timeout=4`; `:1490`: `status` lists the last 5 features with `merge=True`; `:248-257`: `refresh_remote` stamp file under the git common dir.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1305`: `conformance.md` written without a symlink check; `:1361-1363`: `pr.md` has one.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:66`: `git()` returns `stdout.strip()`; `:1229`: the one `-z` caller (file names).
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:1345-1353`: `pr_ship_check` checks the heading and generated lines only; `:1536-1540`: only for features with `conformance` set.
- `plugins/jb-sdlc-plugin/README.md:226-229`: `--accept` words "in `state.json` only", with no note that `state.json` is committed. `skills/sdlc/SKILL.md:53-55`, `skills/sdlc-review/SKILL.md:66-70,96`, `skills/sdlc-ship/SKILL.md:34-37`: the duplicated and long lines.

## Acceptance criteria
- AC1: Given an APPROVE recorded at round 3, when the docs are read, then `references/council.md` and the README state that re-reviewing a later change re-records round 3 (replacing its verdict, so a judge REVISE escalates) and that there is no round 4. A test pins that re-recording round 3 after an APPROVE at round 3 is accepted and round 4 is refused.
- AC2: Given a citation or evidence line, when `EVIDENCE_REF` is applied, then it matches only `path:line`, a path with a file extension (with or without a directory), or a backticked command. Bare `word/word` and directory-only paths no longer count. `nothing existing` still counts for `## Evidence`. The change applies to every use of `EVIDENCE_REF`, and the full suite passes with fixtures updated where they relied on the loose form.
- AC3: Given `agents/sdlc-seat.md`, when it is read, then its tools are `Read, Grep, Glob`, its prompt cites only `path:line` or a command shown in the brief, and `tests/test_council.py` asserts the new list. The sdlc-plan, sdlc-review skills and `references/council.md` tell the coordinator to save the diff (`sdlc.py council diff`, or `git diff <base>...HEAD` at round 1) and the test output to a file under the feature's local ledger dir and to name that file in each seat brief.
- AC4: Given a shipped feature, when `sdlc.py status` runs twice within the cache window, then the second run makes no `gh` call. `merged #N` is cached permanently, `awaiting` for a short TTL, and `unknown` is never cached. A test counts `gh` invocations with a stub. `SDLC_NO_GH` and local-containment behaviour are unchanged.
- AC5: Given the C1 leftovers, when they are checked, then: `sdlc.py conformance` refuses a symlinked `conformance.md`; `git()` no longer strips a leading space from the first `-z` file name (test with a file named ` x.py`); the README warns that `--accept` words are committed in `state.json` and must hold no private data; the coordinator bullet, the no-gaps rule and the README conformance section are each stated once; the sdlc-ship step 4 line is re-wrapped.
- AC6: Given a feature with `conformance` set, when `approve ship` runs on a `pr.md` whose only content outside `## Council and cost` is headings or blank lines, then it refuses and says to write the description; any non-heading line (a bullet counts) passes.
- AC7: Given the change, when the full test suite runs, then it passes, the code uses only the standard library, the README roadmap no longer lists C2 as planned, and the plugin version is 0.6.1.

## Non-goals
- A round 4, a new council role, or any change to `MAX_ROUNDS`.
- Changing which models the routes pick (the full-track judge stays `opus` at medium).
- New gate or publish-path rules; changing `phase()`.
- Catching a citation that looks valid but points nowhere: the check is by shape, not by existence.

## Constraints
- Standard library only; model names stay aliases.
- Seat inputs live in the local ledger dir under `.git/`, never committed. The ledger's metadata-only rule gets one stated exception for the seat-input file, which is overwritten each round.
- `merge_state` keeps its 4-second `gh` cap and never writes `state.json`; the cache lives beside the fetch stamp in the git common dir.
- Existing approved artifacts and features created before 0.6.0 are not re-validated.
- Never push, open a PR or merge without the user's confirmation.

## Decisions
- N-2: document or add a round 4? → Document the default (re-record round 3).
- How far does the stricter `EVIDENCE_REF` reach? → "Everywhere (Recommended)".
- How do seats get the diff and test output? → "File in the ledger dir (Recommended)"; for round 1 the coordinator uses `git diff <base>...HEAD`.
- How is `status` latency fixed? → "Cache file with TTL (Recommended)".
- Should `pr_ship_check` require description text? → "Yes, include it (Recommended)".
- Version → 0.6.1 (hardening, no new commands).

## Open questions
None
