# Spec: Gate support for other repos and uv installs

## Problem
From a session in one repo, a push to another repo is refused, a commit there gets no permission prompt, and `uv tool install git+…` is refused by the base-branch hook.

## User flow
```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart LR
    U(["User asks to publish"]):::actor --> C["git -C push or commit"]:::changed
    C --> P{"Target repo checks pass?"}:::risk
    P -- yes --> A["Prompt names repo, branch"]:::new
    A --> D["User confirms, git runs"]:::new
    P -- no --> R["Refused with reason"]:::changed
    I(["User runs uv install"]):::actor --> H{"Inside uv git cache?"}:::risk
    H -- yes --> OK["Install completes"]:::new
    H -- no --> R
    classDef new fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px
    classDef changed fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef risk fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
```

## Context
- Only a command starting `git push` or `git commit` can reach the prompt; `-C` refusal is documented as intended.
- For `git -C … commit` the gate skips its commit checks and leaves them to the target repo's git hooks.
- The shell returns to the session folder after `cd` outside the workspace, so a plain push cannot target another repo.
- The base-branch hook applies to every git process in the session, including `uv`'s cached checkout.

## Evidence
- `plugins/jb-sdlc-plugin/hooks/publish.py:50,66`: prompts match `git commit` and `git push` as the first words.
- `plugins/jb-sdlc-plugin/hooks/gate.py:203-219`: `-C` clears the repo, so no commit check or prompt.
- `plugins/jb-sdlc-plugin/README.md` "Ask before publishing" row: lists `-C` among refused forms; `tests/test_sdlc.py:465` expects `git -C . push` refused.
- `plugins/jb-sdlc-plugin/githooks/githook.py:70-75`: refuses moving `main`/`master` to a commit no remote-tracking ref has.
- This session: `uv tool install git+…` failed with that message on `git reset --hard`; `git -C … push` was refused; `cd` outside the workspace reported "Shell cwd was reset".
- `uv cache dir`: `~/.cache/uv`; a checkout under `git-v0/checkouts/` has branch `main`, a local-path `origin` and no remote-tracking ref.

## Acceptance criteria
- AC1: Given a feature branch in another repo, when `git -C <dir> push -u origin <branch>` runs, then the gate asks, naming the absolute repo path and branch, and that repo's `pre-push` hook accepts exactly that push once.
- AC2: Given a `-C` push that is forced, deletes, targets the base branch, has a second `-C` or another global option, is compound, or names a directory that is not a git repo, then it is refused.
- AC3: Given a plain `git -C <dir> commit`, when the target repo's commit checks pass, then the gate asks, naming repo and branch; when they fail (base branch, merged branch, code before plan approval), it is refused with the reason. `SDLC_ALLOW_PUSH=1` skips the prompt as today.
- AC4: Given a repo inside `uv`'s git checkout cache, when its `main` moves to a commit no remote has, then the hook allows it, and a real `uv tool install` from a local git repo succeeds with the session hooks active.
- AC5: Given a repo outside that cache, including a path that only looks like it or a symlink inside the cache pointing out, then base-branch protection is unchanged; push checks apply inside the cache too.
- AC6: Given the change, then the existing tests pass (with the `-C` expectation updated), the README describes the new behaviour, the plugin version is bumped, and `claude plugin validate` passes.

## Non-goals
- `bash -c`, wrappers, chains, `--git-dir`/`--work-tree` and other global options stay refused.
- No change to PR, release, merge or `gh api` rules.
- Editing the installed plugin cache.

## Constraints
- Guardrail change: when unsure, refuse.
- The cache location comes from the environment or `uv`'s default; a `--cache-dir` flag may not be visible to the hook (unverified) and then stays refused.
- Takes effect after merge, plugin update and a new session.

## Decisions
- Which gaps? → A: push with -C, B: commit prompt, C: uv installs
- How narrow is the uv exemption? → Only uv's cache (recommended option)
- Which target repos may `-C` reach? → Any git repo (recommended option)

## Open questions
None
