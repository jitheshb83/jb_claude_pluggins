# Security reference

Part of the [jb-sdlc-plugin README](../README.md).

## What's protected

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "fontSize": "14px", "lineColor": "#64748B", "edgeLabelBackground": "#F1F5F9"}}}%%
flowchart TD
    C(["Claude runs Bash or edits a file"]):::actor --> G{"gate.py<br/>before the call"}:::gate
    G -- "early code edit, state.json edit,<br/>bad commit, gh merge, hooks off,<br/>other push, PR or release forms,<br/>changes to existing releases,<br/>deleting uncommitted docs" --> X["Refused"]:::stop
    G -- "plain commit that passes checks,<br/>plain feature push,<br/>plain PR or release creation" --> A{"You confirm?"}:::gate
    A -- no --> N["Not run"]:::stop
    A -- yes --> RUN["Call runs"]:::core
    G -- otherwise --> RUN
    RUN -- "git commands" --> H{"session git hooks"}:::gate
    H -- "stale or base branch,<br/>unapproved code,<br/>unconfirmed push" --> X
    H -- pass --> OK["Done"]:::local
    RUN -- "after any Bash call" --> DR["drift.py reports code changed<br/>before plan approval"]:::core

    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    classDef gate fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef local fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef stop fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
```

| Rule | How |
|---|---|
| **Ask before publishing** | A plain `git push` of a feature branch, a plain `gh pr create\|new` or `gh release create\|new`, and a plain `git commit` that passes the commit checks are not refused. The gate answers "ask", so you confirm each one in Claude Code's permission prompt. Merges, release changes, force pushes, deletes, pushes to the base branch and any compound or unclassified publish form stay refused. The exact forms are in [Details](#details). |
| **Every plan approved first** | **Lite and full:** code changes outside `docs/sdlc/` are blocked until you approve `plan.md`. That covers Edit, Write, MultiEdit and NotebookEdit, and shell writes (`>`, `tee`, `sed -i`, `cp`, `mv`, `rm`, `touch`, `patch`, `git apply`). **Quick:** a 2–4 line plan in chat needs your explicit yes. The skill requires this, since there are no files for a hook to check. Re-plans and review fix lists need approval too. |
| **Discussion, with evidence** | Spec and plan start with a discussion round: the evidence found, the approach and its alternative, and questions for you. `approve` refuses when a required section is empty, when `## Evidence` cites nothing that was actually read or run (`path:line` or a `` `command` ``), when `## Open questions` isn't `None`, or when `--note` doesn't carry your words. |
| **Approvals can't be forged** | Only `sdlc.py approve` writes `state.json`; the hook blocks edits to it. Approvals are tied to each file's sha256. Re-approving an edited spec or plan clears the build and review approvals after it. Dropping from full to lite needs `--note` with your words and re-opens the plan. |
| **Fresh branch** | Before judging, it runs `git fetch --prune` (at most once a minute) so a merge on GitHub is seen. Commits are blocked on `main`/`master`. They're also blocked on a branch whose upstream is `[gone]`, whose PR merged after the branch was created (checked with `gh`), or whose own commits, recorded in its reflog, are all in the base already. A branch that was just created and pushed counts as fresh. `new` runs `git pull --ff-only` on the base before branching. |

**Limits:** the gates stop mistakes, not a determined adversary, and some
publish commands (such as `gh repo`, `gh gist` or `npm publish`) aren't
matched. See [Details](#details) for the threat model and what the hooks
can't check.

## Switches and failure behaviour

These switches are for you only. Set them in your own terminal or settings, not through Claude.

| Switch | Effect |
|---|---|
| `SDLC_GATES=off` | Disables every gate. |
| `SDLC_ALLOW_PUSH=1` | Lets a push, PR or release command through without the prompt, including the force and compound forms the gate otherwise refuses, and skips the commit prompt. It does not lift everything: pushes to base branches stay refused (the `pre-push` git hook), and so do the hook-off and shell-expansion forms the gate refuses. Claude can't set it inline, but **you** can: `! SDLC_ALLOW_PUSH=1 git push …`. Setting it before the session starts lets Claude push too. |
| `SDLC_AUTOROUTE=off` | Disables the router. |
| `SDLC_LEAN=off` | Disables the output-token watchdog. |
| `SDLC_NO_GH=1` | Skips the merged-PR lookup; `status` then shows `merge: unknown`. |
| `SDLC_NO_FETCH=1` | Skips the pre-check `git fetch`, for offline use. |

- If `hooks/gate.py` hits an internal error, it refuses git and gh commands and
  allows everything else. The other hooks only report or record: they never
  refuse a call.
- The gate also runs with `"onFailure": "block"` (needs Claude Code v2.1.295 or
  later) and a 30-second limit.
- Its own network calls (`git fetch`, `gh`) are capped at 4 seconds each,
  so a slow network can't time the gate out and let a commit through.
- The gate needs `python3` on `PATH`. If it's missing, every Bash and edit
  call is blocked until you disable the plugin.

## Details

The exhaustive gate behaviour, collapsed. Nothing here changes how you use
the kit.

<details>
<summary>Threat model</summary>

The gates protect against *mistakes*: a push you didn't confirm, a commit on a
stale branch, or code written before you approved the plan. They don't
protect against a determined adversary; any process with shell access can
undo local controls. Enforcement works in layers, strongest first:

0. **Planning in native plan mode** (interactive sessions). It's read-only,
   and leaving it needs your approval through `ExitPlanMode`. In headless
   runs the `AskUserQuestion` approval is used instead.
1. **Git hooks (`githooks/`).** Git runs these however a command is spelled:
   aliases, absolute paths, wrappers, `bash -c`, heredocs, `eval`. They're
   active only while `CLAUDECODE=1` is set, so your own terminal is
   unaffected. `--no-verify` and `core.hooksPath`/`GIT_CONFIG_*` overrides
   are refused by the text gate, as are inline `CLAUDECODE`/`SDLC_*` assignments and `env -i`/`env -u`.
   Publishing is ask-before-publish: when you confirm a push in the permission
   prompt, the gate writes a token (`<git-dir>/sdlc-push-ok`: commit sha, ref,
   60-second expiry) that `pre-push` accepts once and deletes. `drift.py` also
   deletes it after every Bash call. If you deny the prompt, it stays valid
   until it expires or the next Bash call, but only for that exact ref and sha.
   A `git -C` push writes the token into the target repo and notes its path in
   the session repo (`<git-dir>/sdlc-push-elsewhere`), so `drift.py` deletes
   it the same way. Only a Bash call whose working directory is in that same
   session repo reads the note; until one runs, a denied cross-repo token
   lasts until it expires.

   To judge a `-C` command the gate runs git in the target repo before you're
   asked, so that repo is not trusted: its hooks, `core.fsmonitor`, signature
   display and every transport are switched off for those calls (no fetch, no
   lazy fetch in a partial clone, so no `core.sshCommand`, upload-pack, proxy
   or remote helper), `gh` isn't asked, and HEAD's `state.json` is read with
   `git cat-file`. The unstaged files of a `-a` commit aren't diffed there
   (that would run clean filters); the target repo's own commit hooks check
   them. The tests cover these with marker programs, including settings that
   come from `include.path` and worktree config. Remaining limit: git still
   reads that repo's config and objects, and the gate writes its token and
   state records into its git dir; a config-driven program that git 2.50
   doesn't have, or that the tests don't cover, could still run. The
   fresh-branch check there is local only, so a PR merged on GitHub shows up
   only when the commit's own git hooks run.

   `reference-transaction` skips its base-branch refusal, and nothing else,
   when the work tree, git dir and common dir all resolve inside
   `<uv cache>/git-v0/checkouts`: uv resets `main` in those clones during
   `uv tool install git+…`. The cache is `UV_CACHE_DIR`, else
   `$XDG_CACHE_HOME/uv`, else `~/.cache/uv`; relative values are ignored.
   A `git-v0` or `checkouts` that is a symlink out of the cache isn't
   exempt. The hook doesn't see uv's `--cache-dir` flag or a `cache-dir` in
   `uv.toml` or `pyproject.toml`, so such an install stays refused. `HOME`,
   `XDG_CACHE_HOME` or `UV_CACHE_DIR` set inline for a git command
   (`HOME=… git …`, `env UV_CACHE_DIR=… git …`) is refused by the gate; an
   earlier `export` in the same command isn't caught. Anyone who points `UV_CACHE_DIR` somewhere and puts a repo under
   it escapes base protection; that is deliberate evasion, outside this model.
2. **Results check (`drift.py`).** After every Bash command it compares
   `git status` against the baseline recorded by `sdlc.py new`. Claude is
   told about unapproved code changes and reverts its own with
   `sdlc.py revert-drift <paths>`, which only touches reported files. It
   asks you before reverting anything that could be your own edit. The
   pre-commit hook won't commit such changes either way.
3. **Early warning (`gate.py`).** A few patterns checked before a command
   runs. They give a clear message before git or drift would catch the
   same thing. Shell writes aren't parsed at all; layers 1, 2 and 4 cover
   them by checking results. On an internal error it refuses git and gh commands
   and allows everything else.
4. **State integrity.** `sdlc.py` records a hash of every `state.json` it
   writes. A copy changed by anything else, unless it's the committed
   version, counts as tampered and blocks code. If `state.json` is unreadable, or the feature folder
   has been deleted (whether committed or not, since the git dir keeps a
   registry), code changes are blocked rather than the gates switching off.
   `git clean` and `git stash -u` are refused while the feature docs are
   uncommitted. `sdlc.py abandon --note` drops a feature on your say-so.

</details>

<details>
<summary>Push and commit forms</summary>

- A plain `git push` of a feature branch (not forced, not to `main`/`master`), a plain `gh pr create|new` or `gh release create|new`, and a plain `git commit` (once the commit checks pass) are not refused: the gate answers "ask", so you confirm each one in Claude Code's permission prompt.
- `( ) ; & | < >` inside quotes (a title like `"feat(ci): x"`) is fine; `$`, backticks and `\` stay refused, as do unbalanced quotes.
- `git -C <dir> push` and `git -C <dir> commit` are plain too when `<dir>` is an existing git repo and nothing else precedes the verb: the same rules and commit checks run against that repo, and the prompt names its path and branch.
- `<dir>` can't contain `~ * ? [ {` or start with `=`, and `GIT_DIR`, `GIT_WORK_TREE` and `GIT_COMMON_DIR` must be unset. A `-C` push also needs the session to be in a git repo.
- Any push is refused with unquoted `~ * ? [ { # ^`, a word starting with `=`, or a lone `-` (so write `HEAD~1` in quotes).
- A commit is refused, even with `SDLC_ALLOW_PUSH=1`, with unquoted `{ * ? [ #` or `$'…'`, a word starting with `~ ^ =`, or a lone `-` other than `-F -`: the shell could turn these into other words, such as `--no-verify`. Quoted text, `HEAD~1` and `HEAD^` are fine there.
- A refused `-C` commit names the target repo, and the branch it mentions is that repo's.
- `SDLC_ALLOW_PUSH=1` (set by you) skips the commit prompt. A `deny` rule in `settings.json` pre-empts the hook's ask.
- Merges (`gh pr merge`, gh api writes to pulls/merges, `git merge` on `main`/`master`), changes to releases (`gh release delete|delete-asset|edit|upload`, gh api writes to releases), force pushes, deletes, pushes to the base branch, and any push or PR or release creation that is compound or not confidently classified (wrappers, a second `-C`, other global options such as `-c` or `--git-dir`, `bash -c`, `$(…)`, chains) stay refused.
- A non-plain commit that passes the commit checks is not refused: it runs without the prompt. Other `-C` commit forms get no prompt. With `-C` right after `git`, the gate doesn't check them either and leaves them to the target repo's git hooks; with another global option first (`git -c x=y -C <dir> commit`), the gate checks the session repo instead.
- `gh release list|view|download` and `gh api` reads (no write method or field flag) stay allowed; on PR, merge and release paths a field flag counts as a write, even with an explicit GET.
- Ship ends with a local commit, a `pr.md`, and the push and PR commands. Merging plan lanes into the feature branch is still allowed.

</details>

<details>
<summary>What the hooks can't check</summary>

- other commands that publish, such as `gh repo`, `gh gist`, `gh workflow`,
  `gh api graphql` mutations or `npm publish`: the gate doesn't match them;
- whether an approval was really typed by you (the skills require your
  words in `--note`);
- a `gh` PR or release command spelled so that no pattern matches, for
  example through a script, an alias or a variable. For a PR whose branch
  isn't pushed yet, `gh` has to push, which the git hook refuses;
- quoted verbs or flags (`gh release "delete"`, `gh api "-X" DELETE …`);
- bundled short flags (`gh api -iXDELETE …`);
- a `gh api` write with a quoted `;`, `&` or `|` in a command that also uses
  `$(…)`.

</details>
