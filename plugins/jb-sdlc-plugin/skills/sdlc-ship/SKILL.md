---
name: sdlc-ship
description: SDLC phase 5. Prepares a reviewed feature for publishing, covering the fresh-branch check, version bump, a final local commit including the docs/sdlc artifacts, and a pr.md PR description. It offers to run the push and PR commands, only with the user's confirmation each time, and never merges. Use when the active SDLC feature is in the ship phase, or the user asks to ship, wrap up or prepare the PR.
effort: low
---

# Phase 5: Ship (publish only on confirmation)

The SDLC never pushes or opens a PR without the user's confirmation, every
time: a plain feature-branch `git push` or `gh pr create` goes to the
permission prompt (step 6), as does `gh release create`. It never runs
`gh pr merge`, never merges into the base branch and never pushes to it. The
hooks enforce this for `git push`, local merges into the base branch
(refused), `gh pr create|new|merge`, `gh release` creation and changes, and
`gh api` writes to PRs, merges and releases, not for other publishing commands
such as `gh repo` or `gh gist`.

## Steps

1. **Check the branch is fresh.** The user's global rule requires this
   before every commit:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" check-branch
   ```
   If it prints `STALE`, stop. Explain the situation and ask how to move the
   work onto a fresh branch.
2. **Bump the version,** only where the repo versions its releases:
   - Claude Code plugin: `version` in `.claude-plugin/plugin.json`. Use a
     minor bump for a new skill, agent or feature, a patch bump for a fix.
   - Python: `version` in `pyproject.toml`, then `uv lock`.
   - Android: `versionCode` +1 and `versionName` in `app/build.gradle(.kts)`.
3. **Re-run the verification** if anything changed since the build evidence
   was recorded, including the version bump.
4. **Write `<feature dir>/pr.md`,** the PR description, then append the council
   and cost section with `sdlc.py pr-body --write`. Run it after the version
   bump: it replaces its own section on a re-run, `approve ship` refuses a
   stale one or a `pr.md` with no description text, and `--write` refuses a
   missing or blank `pr.md`. Run push and `gh pr create` only as plain
   commands behind the permission prompt. The description holds:
   - a 2–4 line summary;
   - the acceptance criteria;
   - links to the plan, the review and (full track) the spec;
   - the build evidence line;
   - the session's PR attribution line.

   Economy mode: the summary and the evidence line are enough.

   Leave out real financial figures.
5. **Close the gate,** then **commit everything locally**, `docs/sdlc/<feature>/`
   included, ending the message with the session's attribution lines:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" approve ship
   git add -A
   git commit -m "<summary>"
   ```
   Run them as two separate plain commands with a single-line message and no
   heredoc: a compound command skips the commit prompt.
6. **Hand over** in five lines or fewer: the branch, the commit count, the
   verification status, and the publish step. Offer to run a plain
   `git push -u origin <branch>` and `gh pr create --base <base> --title "<title>" --body-file docs/sdlc/<feature>/pr.md`
   yourself: the gate answers "ask", so the user confirms each in the
   permission prompt. Quoted titles may contain `(`, `;` and `&`; `$`, backticks,
   `&&`, `;` and `|` outside quotes are refused. If the gate refuses, or the
   user prefers their own terminal (or `!` inside Claude Code), give them:
   ```bash
   ! SDLC_ALLOW_PUSH=1 git push -u origin <branch>
   ! SDLC_ALLOW_PUSH=1 gh pr create --base <base> --title "<title>" --body-file docs/sdlc/<feature>/pr.md
   ```
   `SDLC_ALLOW_PUSH=1` lets the session's git hooks pass the user's own push.
   Claude can't run this form: the gate refuses inline `SDLC_*` variables.
   Then remind them of two things:
   - After the PR merges, run `git checkout main && git pull`. The hook
     blocks further commits on this branch.
   - Run `/clear` before the next task. State lives on disk.
