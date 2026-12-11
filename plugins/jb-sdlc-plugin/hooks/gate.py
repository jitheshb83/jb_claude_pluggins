#!/usr/bin/env python3
"""PreToolUse gate for jb-sdlc-plugin — the thin, early-warning layer.

Enforcement lives where the command's spelling doesn't matter (see README, "Threat model"): the
session's git hooks (push, commit, base-branch moves), drift detection after every Bash call, and
state-integrity checks. This gate only adds what those can't see before a tool runs:

Edit/Write/MultiEdit/NotebookEdit
  docs/sdlc/*/state.json, conformance.md, vault/**, .git/sdlc-*/** -> refused to edit tools; only sdlc.py writes them
  code outside docs/sdlc        -> refused until the branch's spec+plan are approved
Bash (pattern checks, not a shell parser; a plain `git -C <dir> push|commit` is judged on <dir>)
  git push (plain, not forced, not to main/master), gh pr create|new, gh release create|new
                                -> "ask": the user confirms in the permission prompt; a push
                                   also writes a 60s one-shot token the pre-push hook checks
  gh pr merge, gh release delete|delete-asset|edit|upload, gh api writes to
  pulls/merges/releases (a field flag counts as a write, even with GET),
  forced/base-branch/delete pushes, anything compound or not confidently classified
                                -> refused (SDLC_ALLOW_PUSH=1, set by the user, lifts)
  switching the git hooks off   -> refused: --no-verify, core.hooksPath, GIT_CONFIG_*,
                                   CLAUDECODE/SDLC_* assignments, env -i/-u, HOME or uv cache vars for git
  git commit                    -> refused with unquoted words the shell may expand, on main/master or a merged
                                   branch, or for code before plan approval; else a plain one asks (not if SDLC_ALLOW_PUSH=1)
Agent                           -> "ask" once the feature's ledger reaches its track budget (~/.claude/sdlc.json)

Exit 0 allows, exit 2 refuses (stderr to Claude); SDLC_GATES=off disables; an internal error refuses git/gh only.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import sdlc  # noqa: E402
from publish import EXPANDS_MSG, ask, ask_commit, ask_publish, commit_expands, commit_target, in_target  # noqa: E402

EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
_RAW = ""

# `<<` that opens a heredoc — not `<<<`, not a shift inside $((...)).
HEREDOC = re.compile(r"(?<![<])<<(?!<)-?\s*(['\"]?)([A-Za-z_][\w.-]*)\1")
# Text that runs other text: quoted payloads here are code, not data.
RUNS_TEXT = re.compile(r"(?:^|[\s;&|(`])(?:\S*/)?(?:bash|sh|zsh|dash|ksh)\s+-\w*c|\beval\b|\$\(|`"
                       r"|\|\s*(?:\S*/)?(?:bash|sh|zsh|dash|ksh|xargs|source)\b|(?:^|\s)(?:bash|sh|zsh)\s*<<")
CONTINUATION = re.compile(r"(?<!\\)((?:\\\\)*)\\\n")  # backslash-newline, not an escaped backslash
GIT = r"(?<![\w.-])[\"']?(?:\S*/)?git[\"']?"
GIT_OPTS = r"(?:\s+(?:-C|-c|--git-dir|--work-tree)\s+\S+|\s+-{1,2}[\w-]+(?:=\S+)?)*"
GIT_SUB = re.compile(GIT + GIT_OPTS + r"\s+(push|commit)(?![\w-])")
GH = r"(?<![\w.-])(?:\S*/)?gh\b[^;&|\n]*?\b"
GH_REPO = (r"(?:\s+(?:-R|--repo)[\s=]*(?:[^\s;&|]|\$\([^)\s]*\s[^)\n]*\)"  # or a quoted value with spaces
           r"|\"[^\"\s]*\s[^\"\n]*\"|'[^'\s]*\s[^'\n]*'|`[^`\s]*\s[^`\n]*`)+)*")
GH_PR = re.compile(GH + r"(pr)" + GH_REPO + r"\s+(create|new|merge)(?![\w-])")
GH_RELEASE = re.compile(r"(?<![\w.-])(?:\S*/)?gh[\"']?" + GH_REPO + r"\s+(release)" + GH_REPO  # gh's own subcommand
                        + r"\s+(create|new|delete-asset|delete|edit|upload)(?![\w-])")
GH_API_WRITE = re.compile(
    r"(?<![\w.-])(?:\S*/)?gh\b(?=[^;&|\n]*\bapi\b)(?=[^;&|\n]*/(?:pulls|merges|releases)\b)"
    r"(?=[^;&|\n]*(?:(?:-X|--method)[\s=]*(?:POST|PUT|PATCH|DELETE)\b|\s(?:-f|--field\b|--raw-field\b|--input\b)))", re.I)
# A quoted endpoint or method (also \"..\" in `bash -c`) still counts, so both are unquoted before masking.
API_PATH = re.compile(r"(?<=\s)([\"'])((?:/?repos/|https://)[^\"'\s]*)\1")
API_METHOD = re.compile(r"((?:-X|--method)[\s=]*)\\?([\"'])([A-Za-z]+)\\?\2")
HOOK_FLAGS = re.compile(  # flag forms: matched on the raw text, since their values are often quoted
    r"\s-c\s*[\"']?core\.hookspath"
    r"|\bconfig\b(?![^;&|\n]*--get)[^;&|\n]*\bcore\.hookspath|--config-env", re.I)
# Environment changes: matched on quote-masked text, so quoted mentions stay data.
HOOK_OFF = re.compile(
    r"(?<![\w.-])(?:CLAUDECODE|SDLC_[A-Z_]+|GIT_CONFIG_\w+)="
    r"|\b(?:unset|export)\b[^;&|\n]*\b(?:CLAUDECODE|SDLC_[A-Z_]+|GIT_CONFIG_\w+)\b"
    r"|(?<![\w.-])env\s+(?:\S+\s+)*?(?:-i\b|--ignore-environment|-u\s*(?:CLAUDECODE|SDLC_)|--unset)"
    r"|(?:^|[;&|(\n]|\benv\b)\s*(?:\S+=\S*\s+)*(?-i:HOME|XDG_CACHE_HOME|UV_CACHE_DIR)=\S*\s+(?:\S+=\S*\s+)*(?:\S*/)?git\b",
    re.I)
CLEANS_UNTRACKED = re.compile(GIT + GIT_OPTS + r"\s+(?:clean\b|stash\b[^;&|\n]*\s(?:-u|--include-untracked|-a|--all)\b)")
COMMIT_ALL = re.compile(r"\bcommit\b[^;&|\n]*\s(?:-[A-Za-z]*a[A-Za-z]*|--all)(?:\s|$)")


def block(msg: str) -> None:
    print(f"SDLC gate: {msg}", file=sys.stderr)
    sys.exit(2)


def strip_heredocs(cmd: str) -> str:
    """Drop heredoc bodies that are data (commit messages, file contents).
    Bodies fed to a shell are code and stay; an unterminated opener keeps its lines."""
    out, lines, i = [], cmd.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        m = HEREDOC.search(line)
        if m and line[:m.start()].count("$((") <= line[:m.start()].count("))") \
                and not RUNS_TEXT.search(line):
            end = next((j for j in range(i + 1, len(lines)) if lines[j].strip() == m.group(2)), None)
            if end is not None:
                i = end
        i += 1
    return "\n".join(out)


def mask_quotes(text: str) -> str:
    """Same length as text, with quoted contents blanked (escapes respected)."""
    out, q, i = [], None, 0
    while i < len(text):
        c = text[i]
        if c == "\\" and i + 1 < len(text) and q != "'":
            out.append("xx" if q else text[i:i + 2])
            i += 2
            continue
        if q:  # placeholder, not a space, so a quoted value stays one token
            out.append(c if c == q else "x")
            q = None if c == q else q
        else:
            q = c if c in "'\"" else None
            out.append(c)
        i += 1
    return "".join(out)


def path_block(path: Path) -> str | None:
    """Why an Edit/Write to `path` must be refused, or None."""
    if ".git" in (ps := [p.casefold() for p in path.parts]) and (ps[-1].startswith("sdlc-") or "sdlc-vault" in ps):
        return f"{path.name} is SDLC gate state in the git dir; only sdlc.py (and `sdlc.py vault log`) writes it."
    root = sdlc.repo_root(path)
    if not root:
        return None
    try:
        rel = path.relative_to(root)
    except ValueError:
        return None
    in_sdlc = [p.casefold() for p in rel.parts[:2]] == [p.casefold() for p in sdlc.SDLC_DIR.parts]
    if in_sdlc and (rel.name.casefold() == "state.json" or [p.casefold() for p in rel.parts[3:4]] == ["vault"]):
        return (f"{rel} is written only by `sdlc.py approve` (state) or `sdlc.py vault note` (vault). "
                f"Approvals come from the user, never from editing state.")
    if in_sdlc and rel.name.casefold() == sdlc.CONFORMANCE_FILE:
        return f"{rel} is generated by `sdlc.py conformance`; never edit it by hand."
    feat = sdlc.active_feature(root)
    if feat and in_sdlc and rel.name.casefold() in ("plan.md", "spec.md") \
            and sdlc.approval_valid(feat, "spec") and sdlc.approval_valid(feat, "plan"):
        sdlc.save_baseline(root, feat, approved=False)  # editing re-opens the gate: build work isn't drift
    if not feat or in_sdlc:
        return None
    return approval_block(root, feat, f"code edits ({rel})")


def approval_block(root: Path, feat: dict, what: str) -> str | None:
    where = feat["_dir"].relative_to(root)
    if feat.get("_corrupt"):
        return (f"{where}/state.json is unreadable or was changed outside sdlc.py. No {what} until "
                f"the user fixes it by hand; tell them which file.")
    if feat.get("_missing"):
        return (f"the SDLC folder {where} was deleted. No {what} until the user restores it "
                f"(`git checkout HEAD -- {where}`) or abandons the feature (`sdlc.py abandon --note`).")
    if sdlc.approval_valid(feat, "spec") and sdlc.approval_valid(feat, "plan"):
        return None
    ph = sdlc.phase(feat)
    stale = " (it was approved, but the file changed since — re-approve it)" \
        if feat.get("approvals", {}).get(ph) else ""
    return (f"'{feat['title']}' is still in the {ph} phase{stale}. No {what} until the user "
            f"approves {where}/{sdlc.ARTIFACT.get(ph, 'plan.md')} — run the sdlc-{ph} skill.")


def gate_bash(command: str, cwd: Path) -> None:
    allow_push = os.environ.get("SDLC_ALLOW_PUSH", "").lower() in ("1", "true", "yes")
    # Bash joins continued lines. The unjoined text is scanned too, so joining only adds refusals.
    plain, rejoined = strip_heredocs(command), strip_heredocs(CONTINUATION.sub(r"\1", command))
    parts = list(dict.fromkeys((plain, CONTINUATION.sub(r"\1", plain), rejoined)))
    text = "\n;\n".join(parts)
    # Quoted text is data (grep patterns, -m messages) unless the command runs text.
    runs = RUNS_TEXT.search(text)
    scan = text if runs else "\n;\n".join(map(mask_quotes, parts))
    found, words = {m.group(1) for m in GIT_SUB.finditer(scan)}, []
    for part in parts:  # split one by one: unbalanced quotes in one variant mustn't loosen another
        try:  # exact shell words: a quoted "--no-verify" is still a flag, a -m message isn't
            words += shlex.split(part)
        except ValueError:
            words += part.split()
    no_verify = any(w.startswith("--no-v") and "--no-verify".startswith(w.split("=")[0]) for w in words)
    if HOOK_OFF.search(scan) or HOOK_FLAGS.search(text) or no_verify:
        block("refused: this would switch the SDLC git hooks or gates off (--no-verify, core.hooksPath, "
              "GIT_CONFIG_*, CLAUDECODE / SDLC_* changes, env -i, HOME or uv cache variables for git). Only the user "
              "changes those, before the session starts.")
    if any(commit_expands(scan[m.start():]) for m in GIT_SUB.finditer(scan) if m[1] == "commit"):
        block(EXPANDS_MSG)
    if not allow_push:
        ask_publish(command, cwd)
        if "push" in found:
            block("`git push` refused — the SDLC never pushes except a plain feature-branch push the user confirms "
                  "in the permission prompt (no force, no `;`/`&&`/`$(...)`). Run the plain `git push -u origin HEAD` so "
                  "the user can confirm it, or hand them the command (`! SDLC_ALLOW_PUSH=1 git push ...` in Claude Code, or their own terminal).")
        found_gh = GH_PR.search(scan) or GH_RELEASE.search(scan)
        api_parts = [API_METHOD.sub(r"\1\3", p) for p in parts]
        if not runs:
            api_parts = [mask_quotes(API_PATH.sub(lambda m: re.sub(r"[;&|]", "x", m[2]), p)) for p in api_parts]
        if found_gh or GH_API_WRITE.search("\n;\n".join(api_parts)):
            what = f"{found_gh[1]} {found_gh[2]}" if found_gh else "api"
            block(f"`gh {what}` refused — only a plain `gh pr create|new` or `gh release create|new` "
                  f"(no `;`/`&&`/`$(...)`) reaches the permission prompt; the SDLC never merges PRs or "
                  f"changes existing releases. Run a create plain, or hand the user the command (and any "
                  f"body or notes file).")
    root = sdlc.repo_root(cwd)
    if root and CLEANS_UNTRACKED.search(scan):
        untracked = sdlc.git(root, "ls-files", "--others", "--exclude-standard", "--", str(sdlc.SDLC_DIR))
        if untracked:
            block(f"refused: this would delete uncommitted SDLC docs ({untracked.splitlines()[0]}). "
                  f"Commit docs/sdlc first.")
    target = commit_target(command, cwd)
    if target or re.search(GIT + r"\s+-C\b", scan.split("\n;\n")[0]):  # unjoined only: this one loosens
        root = target  # another repo: unless the commit is plain, only its own git hooks check it
    if root and (target or "commit" in found):
        feat = sdlc.active_feature(root)
        reason = sdlc.check_branch(root, (feat or {}).get("base"))
        if feat and not reason:
            changed = (sdlc.git(root, "diff", "--cached", "--name-only") or "").splitlines()
            if COMMIT_ALL.search(scan) and not target:  # a worktree diff runs the target's clean filters
                changed += (sdlc.git(root, "diff", "--name-only") or "").splitlines()
            code = [p for p in changed if Path(p).parts[:2] != sdlc.SDLC_DIR.parts]
            reason = approval_block(root, feat, f"code commits ({', '.join(code[:3])})") if code else None
        if reason:
            block(f"`git commit` refused — {reason}{in_target(target)}")
        if not allow_push:
            ask_commit(command, target)


def main() -> None:
    global _RAW
    if os.environ.get("SDLC_GATES", "").lower() in ("off", "0", "false"):
        return
    _RAW = sys.stdin.read()
    try:
        event = json.loads(_RAW)
    except ValueError:
        return
    tool = event.get("tool_name", "")
    inp = event.get("tool_input") or {}
    cwd = Path(event.get("cwd") or os.getcwd())
    if tool == "Bash":
        gate_bash(inp.get("command", ""), cwd)
    elif tool == "Agent" and (reason := sdlc.over_budget(cwd)):
        ask(reason)
    elif tool in EDIT_TOOLS:
        fp = inp.get("file_path") or inp.get("notebook_path")
        if fp and (reason := path_block((cwd / os.path.expanduser(fp)).resolve())):
            block(reason)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        try:
            cmd = (json.loads(_RAW or "{}").get("tool_input") or {}).get("command", "")
        except ValueError:
            cmd = ""
        if re.search(r"(?<![\w.-])(?:\S*/)?(?:git|gh)\b", cmd or ""):
            print(f"SDLC gate: internal error on a git/gh command, refusing to be safe: {e}",
                  file=sys.stderr)
            sys.exit(2)
        print(f"sdlc gate internal error (allowing): {e}", file=sys.stderr)
        sys.exit(0)
