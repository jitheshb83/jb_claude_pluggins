# Plan: Gate support for other repos and uv installs

## Evidence
All paths under `plugins/jb-sdlc-plugin/`.
- `hooks/publish.py:42-51`: `ask_commit` requires `words[:2] == ["git","commit"]`. `:66-98`: `ask_publish` requires `["git","push"]`, computes root, branch, base and refs from `cwd`, and writes the token to `sdlc.push_token_path(root)`.
- `hooks/gate.py:181`: publish check runs first; `:197-219`: `root` is the session repo, set to `None` when the command has `git -C`, which skips commit checks and the prompt.
- `hooks/gate.py:50-52`: `GIT_SUB` already finds `push`/`commit` after `-C <dir>`.
- `hooks/drift.py`: after each Bash call, clears the token only for the `cwd` repo; `scripts/sdlc.py` `push_token_path` is `<absolute git dir>/sdlc-push-ok`.
- `githooks/githook.py:64-75`: base-branch refusal in `reference-transaction`; `pre-push` at `:50-60` is separate.
- `tests/test_sdlc.py:465`: `git -C . push` is in the refused list; helpers `Repo`, `gate`, `claude_env`, `TestAskBeforePublish`.
- `.claude-plugin/plugin.json:4`: version 0.2.0; `marketplace.json` has no per-plugin version.
- This session: `uv` checkout under `~/.cache/uv/git-v0/checkouts/<hash>/<sha>`, branch `main`, no remote-tracking ref.

## Approach
One strict parser in `publish.py` recognises exactly `git -C <dir> push|commit …` (no shell metacharacters, no `~ * ? [ {` in `<dir>`, a real git repo) and returns the target root plus normalised words; the existing rules then run against that root. In `reference-transaction`, skip only the base-branch refusal when both the work tree and git dir resolve inside `<uv cache>/git-v0/checkouts` (`UV_CACHE_DIR`, else `XDG_CACHE_HOME/uv`, else `~/.cache/uv`; relative values ignored).
Rejected: adding the other repo to the session workspace; no code, but it doesn't fix commits' `-C` prompt or `uv` installs.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart TD
    subgraph H["hooks"]
        G["gate.py"]:::changed --> P["publish.py parser"]:::risk
        D["drift.py"]:::external --> C["sdlc.py token cleanup"]:::changed
    end
    subgraph GH["githooks"]
        R["githook.py uv exemption"]:::risk
    end
    P --> C
    UV[("uv git cache")]:::external --> R
    T["tests/test_sdlc.py"]:::test -.-> P
    T -.-> R
    T -.-> C
    DOC["README, plugin.json"]:::changed
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef external fill:#F3F4F6,stroke:#6B7280,color:#111827,stroke-dasharray:4 3
    classDef risk fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef test fill:#F3E8FF,stroke:#9333EA,color:#581C87
```

## Changes
| File | Change |
|---|---|
| `hooks/publish.py` | `-C` parser; push and commit prompts use the target root and name its path and branch; for another repo, note the token path in the session repo's git dir (`sdlc-push-elsewhere`) |
| `hooks/gate.py` | A plain `-C` commit runs the commit checks and prompt on the target; other `-C` commit forms behave as today; docstring |
| `scripts/sdlc.py` | `clear_push_token` also deletes the noted token (only a file named `sdlc-push-ok`) and the note |
| `githooks/githook.py` | uv-checkout exemption for the base-branch refusal only |
| `tests/test_sdlc.py` | New cases; move `git -C . push` out of the refused list into the ask cases |
| `README.md`, `.claude-plugin/plugin.json` | Rules row, threat model, uv exemption and its limit; version 0.3.0 |

## Steps
1. Tests for `-C` push (ask, reason text, token in target, one use, refusals), red; parser and push path (verify: `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -k PushOtherRepo`).
2. Denied-prompt cleanup tests, red; token note and cleanup.
3. `-C` commit tests, red; gate and prompt.
4. uv exemption tests, red; hook change. Add a real `uv tool install` smoke test (temp cache, tool and bin dirs, local git repo, installed twice with a new commit between), run when `UVSMOKE=1` since building may need the network.
5. README and version (verify: full suite, `claude plugin validate plugins/jb-sdlc-plugin`).

## Test plan
| AC | Test (tests/test_sdlc.py) | Kind |
|---|---|---|
| AC1 | `TestPushOtherRepo::test_asks_with_repo_and_branch`, `::test_prepush_accepts_once`, `::test_denied_token_cleared_by_next_command` | integration |
| AC2 | `TestPushOtherRepo::test_unsafe_forms_refused` (force, delete, base, second `-C`, other options, compound, glob or `~` dir, non-repo) | unit |
| AC3 | `TestCommitOtherRepo::test_plain_commit_asks`, `::test_failing_checks_refused`, `::test_allow_push_skips_prompt` | integration |
| AC4 | `TestUvCache::test_main_may_move_inside_cache`, `::test_real_uv_install` | integration + smoke |
| AC5 | `TestUvCache::test_outside_lookalike_symlink_protected`, `::test_push_still_refused_inside` | integration |
| AC6 | full suite; `claude plugin validate` | smoke |

## Verification
- `python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests`
- `UVSMOKE=1 python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -k test_real_uv_install`
- `claude plugin validate plugins/jb-sdlc-plugin`
- Not covered: a live permission prompt; check once after merge, plugin update and a new session.

## Risks & rollback
- Loosens a guardrail; a parsing mistake could prompt for a command that does more than shown. Mitigated by refusing anything unrecognised and a security review.
- Someone setting `UV_CACHE_DIR` and placing a repo under it escapes base protection; deliberate evasion, outside the threat model, documented.
- `evals/` (model-run) are not run.
- Rollback: revert the commits; plugin stays at 0.2.0 until updated.

## Decisions
- Which gaps? → A: push with -C, B: commit prompt, C: uv installs
- How narrow is the uv exemption? → Only uv's cache (recommended option)
- Which target repos may `-C` reach? → Any git repo (recommended option)
- Approval lifetime after a denied cross-repo push? → Same as today (recommended option)

## Open questions
None
