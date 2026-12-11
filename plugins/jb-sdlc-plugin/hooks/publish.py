"""Ask-before-publish for hooks/gate.py: a plain feature-branch `git push`, `gh pr create|new` or
`gh release create|new` becomes a permission prompt (and a push writes a one-shot token for the
pre-push hook).
Anything not confidently classified returns, so the gate's refusals apply."""
from __future__ import annotations

import json
import os
import re
import shlex
import sys
import time
from pathlib import Path

import sdlc

SHELL_META = re.compile(r"[;&|<>`$()\\\n\r]")
DQ_META = re.compile(r"[`$\\\n\r]")  # still run inside double quotes; ( ) ; & | < > are literal there
PUSH_FLAGS = {"-u", "--set-upstream", "-q", "--quiet", "-v", "--verbose", "-n", "--dry-run"}
QUOTED = re.compile(r"'[^']*'|\"[^\"]*\"")  # exact only once has_shell_meta has ruled out escapes
EXPANDS = re.compile(r"[~*?\[{#^]|(?<!\S)=")  # unquoted, the shell may turn these into other words
EXPANDS_DIR = re.compile(r"[~*?\[{]|^=")
EXPANDS_COMMIT = re.compile(r"[{*?\[#]|\$['\"]|(?<!\S)[~^=]")  # on quote-masked text; HEAD~1 and HEAD^ stay
EXPANDS_MSG = ("`git commit` refused — unquoted `{ * ? [ #`, `$'…'`, a word starting with `~ ^ =` or a lone `-` "
               "(except `-F -`) could expand into other words, such as flags. Quote them.")
GIT_LOCATION_ENV = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR")  # these override -C


def has_shell_meta(command: str) -> bool:
    """True if the command could run more than one plain command. Single quotes are literal,
    double quotes still expand $ ` and \\; an unbalanced quote counts as unsure."""
    quote = ""
    for ch in command:
        if ch in "\n\r":
            return True
        if quote == "'":
            quote = "" if ch == "'" else quote
        elif quote == '"':
            if ch == '"':
                quote = ""
            elif DQ_META.match(ch):
                return True
        elif ch in "'\"":
            quote = ch
        elif SHELL_META.match(ch):
            return True
    return bool(quote)


def other_repo(command: str, cwd: Path) -> tuple[Path, list[str]] | None:
    """(target root, words without -C) for a plain `git -C <dir> push|commit`; None if unsure."""
    if has_shell_meta(command) or any(v in os.environ for v in GIT_LOCATION_ENV):
        return None
    try:
        words = shlex.split(command)
    except ValueError:
        return None
    if words[:2] != ["git", "-C"] or words[3:4] not in (["push"], ["commit"]):
        return None
    sdlc.distrust_repo()
    name = words[2]
    target = cwd / name
    if not name or EXPANDS_DIR.search(name) or not target.is_dir():
        return None
    root = sdlc.repo_root(target)
    # core.worktree can report a top level that belongs to a different repository.
    if not root or sdlc.push_token_path(root) != sdlc.push_token_path(target):
        return None
    return root, ["git", *words[3:]]


def commit_expands(rest: str) -> bool:
    """True if a git commit (quote-masked text from its `git` on) has words the shell may turn into others."""
    seg = re.split(r"[;&|\n]", rest, maxsplit=1)[0]
    words = seg.split()
    return bool(EXPANDS_COMMIT.search(seg)) or any(
        w == "-" and not re.fullmatch(r"-[A-Za-z]*F|--file", prev) for prev, w in zip(["", *words], words))


def in_target(target: Path | None) -> str:
    return f" [repo: {target}, named by -C; any branch above is that repo's]" if target else ""


def commit_target(command: str, cwd: Path) -> Path | None:
    """The target repo of a plain `git -C <dir> commit`, else None."""
    other = other_repo(command, cwd)
    return other[0] if other and other[1][1] == "commit" else None


def ask_commit(command: str, target: Path | None = None) -> None:
    """Ask the user for a plain `git commit`; returns for anything not confidently plain.
    `target` is the root other_repo() returned for a `git -C` commit."""
    if target:
        ask(f"`git commit` will record a commit on {head_name(sdlc.current_branch(target))} of {target}.")
    if has_shell_meta(command):
        return
    try:
        words = shlex.split(command)
    except ValueError:
        return
    if words[:2] == ["git", "commit"]:
        ask("`git commit` will record a commit on this branch.")


def ask_publish(command: str, cwd: Path) -> None:
    """Ask the user (permission prompt) for a plain feature-branch push, PR or release creation.
    Returns for anything else, so the refusals below apply. Unsure means refuse."""
    if has_shell_meta(command):
        return
    try:
        words = shlex.split(command)
    except ValueError:
        return
    if words[:1] == ["gh"] and words[1:2] in (["pr"], ["release"]) and words[2:3] in (["create"], ["new"]):
        effect = "open a pull request" if words[1] == "pr" else "create a GitHub release"
        ask(f"`{' '.join(words[:3])}` will {effect}.")
    other = other_repo(command, cwd)
    if other:
        words = other[1]
    if words[:2] != ["git", "push"] or EXPANDS.search(QUOTED.sub("q", command)):
        return  # e.g. {origin,--force}: the shell would push other words than shown
    root = other[0] if other else sdlc.repo_root(cwd)
    if not root:
        return
    pos = []
    for w in words[2:]:
        if w.startswith("-"):
            if w not in PUSH_FLAGS and not re.fullmatch(r"-[uqvn]+", w):  # a lone - is a remote
                return
        else:
            pos.append(w)
    feat = sdlc.active_feature(root)
    bases = sdlc.BASE_BRANCHES | {sdlc.default_base(root)} | ({feat["base"]} if feat and feat.get("base") else set())
    branch = sdlc.current_branch(root)
    remote, specs = (pos[0], pos[1:]) if pos else ("the default remote", [])
    pushes = []
    for spec in specs or ["HEAD"]:
        src, _, dst = spec.partition(":")
        if spec.startswith(("+", ":")) or not src or (":" in spec and not dst):
            return
        dst = dst or src
        dst = branch if dst == "HEAD" else dst.removeprefix("refs/heads/")
        sha = sdlc.git(root, "rev-parse", "--verify", "--quiet", f"{src}^{{commit}}")
        if not dst or dst.startswith(("refs/", "-")) or dst in bases or not sha:
            return
        pushes.append({"ref": f"refs/heads/{dst}", "sha": sha})
    path = sdlc.push_token_path(root)
    if not path:
        return
    if other:  # drift.py only looks at the session repo, so leave it a pointer to this token
        session = sdlc.repo_root(cwd)
        here = session and sdlc.push_token_path(session)
        if not here:
            return
        if here != path:
            sdlc.note_push_token(here, path)
    path.write_text(json.dumps({"pushes": pushes, "expires": time.time() + sdlc.PUSH_TOKEN_TTL}))
    where = f" in {root} ({head_name(branch)})" if other else ""
    ask(f"`git push`{where} will publish {', '.join(p['ref'].removeprefix('refs/heads/') for p in pushes)} "
        f"to {remote}.")


def head_name(branch: str) -> str:
    return f"branch '{branch}'" if branch else "detached HEAD"


def ask(reason: str) -> None:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                             "permissionDecisionReason": reason}}))
    sys.exit(0)
