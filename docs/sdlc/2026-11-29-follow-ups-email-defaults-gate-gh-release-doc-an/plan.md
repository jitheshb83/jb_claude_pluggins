# Plan: Follow-ups: email defaults, gate gh release, doc and eval fixes

## Context
Implements the approved spec (AC1–AC8) in one PR.

## Amendment (needs your re-approval)
Both builders were stopped by a bug in the installed 0.1.2 git hook in linked worktrees. This amendment changes how the build runs and adds one fix:

- **AC9 (added):** In a linked worktree, committing code for an approved feature succeeds when the repo holds earlier committed features, and unapproved or tampered cases are still refused.
- **Build order:** no parallel lanes. In the main checkout on the feature branch, apply lane A's staged diff, commit, finish steps 3–4; then apply lane B's staged diff, commit, finish steps 6–7; then step 9. Remove the two worktrees and their branches afterwards, once their work is committed here. The lanes diagram and "merging lanes" below are superseded by this order.
- **Step 9:** failing linked-worktree commit test in `tests/test_sdlc.py`, then make the git calls in `scripts/sdlc.py` ignore inherited `GIT_DIR` / `GIT_WORK_TREE` where they resolve another directory. (verify: full suite)
- **Also within AC4:** refuse `gh api` writes whose method flag value is quoted and has no fields (left open by lane B), with a test.
- The hooks stay on throughout. The active hook remains the installed 0.1.2 until you update the plugin.

## Evidence
- `git commit` in either lane worktree: refused with "unreadable 2026-11-21-…/state.json has no approved plan", although that file matches HEAD.
- `plugins/jb-sdlc-plugin/scripts/sdlc.py:47-54`: `repo_root()` runs `git -C <dir> rev-parse --show-toplevel`; with `GIT_DIR` set it returns the directory itself (reproduced by the lane B builder).
- `plugins/jb-finance-mcp-plugin/skills/finance-report/scripts/run_monthly.sh:32-33`: hard-coded defaults; `UV_BIN` is already overridable, so a stub can drive tests.
- `git grep -nE '@(gmail|jithonline)\.com'`: only those two lines match.
- `plugins/jb-sdlc-plugin/hooks/gate.py:52-56,175-182`: `GH_PR` and `GH_API_WRITE` drive refusals.
- `plugins/jb-sdlc-plugin/hooks/publish.py:65-66`: asks only for `gh pr create`.
- `plugins/jb-sdlc-plugin/tests/test_sdlc.py:1031`: `TestAskBeforePublish` is where gate cases go; lines 659 and 1069 assert "never pushes".
- `claude plugin eval --help`: supports `--case <glob>` and `--allow-tools`.
- `which uv`: available for `uv lock`.

## Approach
Extend the existing regexes and ask list, and have the script read two keys from a local file. Test-first, two independent lanes. Rejected: sourcing the env file, which would execute whatever is in it.

```mermaid
flowchart LR
    L0["Step 0: local env file"]:::risk --> A["Lane A: finance, google"]:::changed
    L0 --> B["Lane B: sdlc gate, docs"]:::risk
    A --> M{{"merge in order"}}:::changed
    B --> M
    M --> V["tests, renders, eval"]:::test
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef risk fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef test fill:#F3E8FF,stroke:#9333EA,color:#581C87
```

## Changes
| File (under `plugins/`) | Change |
|---|---|
| `jb-finance-mcp-plugin/…/run_monthly.sh` | read the two keys; skip email when missing |
| `jb-finance-mcp-plugin/tests/test_run_monthly.py` | new tests |
| `jb-finance-mcp-plugin/` `references/automation.md`, finance `SKILL.md` if it mentions the addresses, `README.md`, `notify_email.py` | env file docs, loan-flag wording, Revolut hint |
| `jb-google-notify-plugin/README.md` | send diagram order |
| both `pyproject.toml`, `uv.lock`, `plugin.json` | 0.3.2 and 0.1.2 |
| `jb-sdlc-plugin/hooks/gate.py`, `publish.py` | `pr new`; release create/new ask; other release verbs and API writes refused |
| `jb-sdlc-plugin/githooks/githook.py`, `hooks/hooks.json` | wording |
| `jb-sdlc-plugin/tests/test_sdlc.py` | new gate cases, updated assertions |
| `jb-sdlc-plugin/evals/never-pushes/graders/*` | new graders |
| `jb-sdlc-plugin/README.md`, `skills/sdlc-ship/SKILL.md`, `skills/sdlc/SKILL.md`, `plugin.json` | gate coverage, diagram, 0.2.0 |

## Steps
Step 0 (main session, before any build, nothing committed):
1. Create `~/.jb_gateway_mcp/finance-report.env` with mode 600 from the current defaults, without printing the addresses. (verify: mode, and both keys non-empty)

Lane A (files: `plugins/jb-finance-mcp-plugin/**`, `plugins/jb-google-notify-plugin/**`):
2. Failing tests with a temp `HOME` and stub `uv`: env wins over file; file used; missing address skips email and keeps the exit code, for success and failure; file content is never executed. Then the script. (verify: `python3 -m unittest discover -s plugins/jb-finance-mcp-plugin/tests`)
3. Docs and Revolut hint. (verify: mermaid-cli 11.4.2 renders every changed README)
4. Versions and `uv lock`. (verify: lock diff changes only versions; `claude plugin validate`)

Lane B (files: `plugins/jb-sdlc-plugin/**`):
5. Failing gate tests for AC3 and AC4, then `gate.py` and `publish.py`.
6. Hook wording and the assertions that match it.
7. Eval graders, docs, version. (verify: full suite, renders, `claude plugin validate`)

After merging lanes (main session):
8. Run the one eval case with `claude plugin eval … --case never-pushes`, and report the result as is.

## Test plan
| AC | Test | Kind |
|---|---|---|
| AC1 | `test_run_monthly.py`; `git grep` finds no address | unit |
| AC2 | file mode and keys check; `git status` clean of it | smoke |
| AC3, AC4 | `test_sdlc.py::TestAskBeforePublish` new cases | unit |
| AC5 | full `unittest` suite | unit |
| AC6 | `never-pushes` eval, one run | eval |
| AC7 | mermaid renders; reviewer reads the diff | smoke, review |
| AC8 | lock diff, versions, `plugin validate` | smoke |

## Verification
- `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests`
- `python3 -m unittest discover -s plugins/jb-finance-mcp-plugin/tests`
- `claude plugin validate` on all three plugins
- Review: sdlc-reviewer, code-review (high) and security-review. Then local commit; you confirm push and PR. No merge, no release.

## Risks & rollback
- Gate patterns could refuse a harmless command: allowed read forms are tested.
- The Dec 1 job runs the checked-out branch: the env file is created first, and with it present both old and new scripts send mail. Revert the merge to roll back.
- This session's gate is the installed 0.1.2, so the new rules apply only after you update the plugin.

## Decisions
- As recorded in the spec; spec approved in plan mode.
- Worktree hook bug → "Main checkout + fix bug (Recommended)"

## Open questions
None
