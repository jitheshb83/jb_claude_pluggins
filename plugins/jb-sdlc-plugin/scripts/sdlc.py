#!/usr/bin/env python3
"""State + branch-freshness core for the jb-sdlc-plugin.

One feature = one directory under <repo>/docs/sdlc/<date>-<slug>/ holding
spec.md, plan.md, review.md, pr.md and state.json. The current phase is derived:
it is the first phase in PHASES that has no valid approval. Approvals of
spec/plan/review are bound to the sha256 of their file, so editing an
approved artifact silently re-opens that gate (and every later one).

Stdlib only — the PreToolUse hook imports this module, so it must start fast
and need no virtualenv.
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from decimal import Decimal
from pathlib import Path

PHASES = ["spec", "plan", "build", "review", "ship"]
ARTIFACT = {"spec": "spec.md", "plan": "plan.md", "review": "review.md"}
TRACKS = ("lite", "full")  # lite: ACs live in plan.md, no separate spec gate
BASE_BRANCHES = {"main", "master"}


def _r(agent: str, model: str, effort: str, max_turns: int, lenses: list[str] | None = None) -> dict:
    r = {"agent": agent, "model": model, "effort": effort, "max_turns": max_turns}
    return {**r, "lenses": lenses} if lenses else r


LENSES = {"lite": ["correctness", "security/privacy"],
          "full": ["correctness", "security/privacy", "tests/QA", "simplicity/cost"]}


# Aliases only. Opus is reserved for the full-track judge, at medium effort.
# The lite routes of scout, builder, seat and judge must equal their agents' frontmatter.
ROUTES = {
    "scout": {t: _r("sdlc-scout", "haiku", "low", 30) for t in TRACKS},
    "builder": {"lite": _r("sdlc-builder", "sonnet", "medium", 120), "full": _r("sdlc-builder", "sonnet", "high", 120)},
    "seat": {"lite": _r("sdlc-seat", "sonnet", "medium", 40, LENSES["lite"]),
             "full": _r("sdlc-seat", "sonnet", "high", 40, LENSES["full"])},
    "judge": {"lite": _r("sdlc-judge", "sonnet", "high", 20), "full": _r("sdlc-judge", "opus", "medium", 20)},
}
# Economy overrides seat and builder only; scout and judge keep their lite entries.
ECONOMY = {"seat": _r("sdlc-seat", "sonnet", "low", 40, ["correctness"]),
           "builder": _r("sdlc-builder", "sonnet", "low", 120)}
MODES = ("economy", "auto")
SDLC_DIR = Path("docs") / "sdlc"
RISK = re.compile(r"\b(?:money|loan|amortiz|amortis|auth|token|secret|migrat|schema|codesign|notariz|iban)", re.I)
_SENSITIVE = re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){2,}[A-Z0-9]{0,3}\b"
                        r"|\d[\d.,\s]*\s?(?:kr|nok|eur|usd|sek|dkk|gbp)\b|[€$£]\s?\d|\d\s?[€$£]"
                        r"|\b(?:kr|nok|eur|usd|sek|dkk|gbp)\s?\d|\d\s?(?:kroner|kronor|euros?|dollars?|pounds?)\b"
                        r"|\d\s?k\b|\d{4,}", re.I)


def mode_of(state: dict) -> str:
    m = state.get("mode")
    return m if m in MODES else "auto"  # features from before modes ran the full gates


def council_on(state: dict, ph: str) -> bool:
    return bool(state.get("council")) and not (mode_of(state) == "economy" and ph == "plan")


def conformance_on(state: dict) -> bool:
    return bool(state.get("conformance")) and mode_of(state) != "economy"


def seats_needed(track: str, mode: str) -> int:
    return 1 if mode == "economy" else len(LENSES[track])


def clean_words(text: str | None, what: str) -> str:
    t = " ".join((text or "").split())
    if _SENSITIVE.search(t):
        sys.exit(f"sdlc: {what} must not contain amounts or IBANs: paraphrase the user's words without them.")
    return t


def ack_or_die(ack: str | None, track: str, text: str) -> str:
    """The user's recorded OK for economy on a full track or a risky subject; '' when none is needed."""
    words = clean_words(ack, "--ack")
    if not words and (track == "full" or RISK.search(text)):
        sys.exit("sdlc: economy on the full track or on risky work (money, loan, auth, token, secret, migration, "
                 "schema, codesign, IBAN) needs --ack with the user's words: ask them first.")
    return words


# --------------------------------------------------------------------- git


def git(cwd: Path | str, *args: str, timeout: float = 5, env: dict | None = None, raw: bool = False) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True, text=True, timeout=timeout, env=env,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    return out.stdout if raw else out.stdout.strip()


# For judging a repo the user hasn't confirmed: its config must not get a program run.
# diff.renames: rename detection reads blobs, which a partial clone may not have.
UNTRUSTED_OVERRIDES = {"core.hooksPath": os.devnull, "core.fsmonitor": "false",
                       "log.showSignature": "false", "diff.renames": "false"}


def distrust_repo() -> None:
    """Harden every later git call of this process: no hooks, fsmonitor, gpg, fetch of any kind or gh."""
    n = int(os.environ.get("GIT_CONFIG_COUNT") or 0)
    for i, (key, value) in enumerate(UNTRUSTED_OVERRIDES.items(), n):
        os.environ.update({f"GIT_CONFIG_KEY_{i}": key, f"GIT_CONFIG_VALUE_{i}": value})
    os.environ.pop("GIT_CONFIG_PARAMETERS", None)  # would outrank the overrides
    # An empty GIT_ALLOW_PROTOCOL refuses every transport, also where GIT_NO_LAZY_FETCH is unknown.
    os.environ.update(GIT_CONFIG_COUNT=str(n + len(UNTRUSTED_OVERRIDES)), GIT_NO_LAZY_FETCH="1",
                      GIT_ALLOW_PROTOCOL="", SDLC_NO_FETCH="1", SDLC_NO_GH="1")


def repo_root(path: Path | str) -> Path | None:
    p = Path(path)
    while not p.exists() and p != p.parent:
        p = p.parent
    if p.is_file():
        p = p.parent
    # A linked worktree's hooks inherit GIT_DIR, under which git calls any -C directory the top level.
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE")}
    # The inherited form still covers a work tree that has no .git of its own.
    top = git(p, "rev-parse", "--show-toplevel", env=env) or git(p, "rev-parse", "--show-toplevel")
    return Path(top) if top else None


def current_branch(root: Path) -> str:
    return git(root, "branch", "--show-current") or ""


def default_base(root: Path) -> str:
    head = git(root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
    if head:
        return head.split("/", 1)[-1]
    for b in ("main", "master"):
        if git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{b}") is not None:
            return b
    return "main"


PUSH_TOKEN_TTL = 60
PUSH_TOKEN = "sdlc-push-ok"
PUSH_NOTE = "sdlc-push-elsewhere"  # in the session repo: tokens written into other repos


def push_token_path(root: Path) -> Path | None:
    gd = git(root, "rev-parse", "--absolute-git-dir")
    return Path(gd) / PUSH_TOKEN if gd else None


def note_push_token(here: Path, token: Path) -> None:
    """Record, next to the session repo's token `here`, a token written into another repo."""
    note = here.with_name(PUSH_NOTE)
    for _ in range(3):  # clear_push_token may claim the note between our open and write: write it again
        with note.open("a") as f:
            f.write(f"{token}\n")
            f.flush()
            try:
                if note.stat().st_ino == os.fstat(f.fileno()).st_ino:
                    return
            except OSError:
                pass


def clear_push_token(root: Path) -> None:
    p = push_token_path(root)
    if not p:
        return
    note = p.with_name(PUSH_NOTE)
    claimed, noted = note.with_name(f"{PUSH_NOTE}.{os.getpid()}"), []
    try:
        note.rename(claimed)  # lines appended from now on land in a new note, for the next call
        noted = [n for n in map(Path, claimed.read_text().splitlines()) if n.is_absolute() and n.name == PUSH_TOKEN]
    except (OSError, ValueError):
        pass
    for f in (p, *noted, claimed):
        try:
            f.unlink(missing_ok=True)
        except OSError:
            pass  # a token still expires; the others and the drift check must go on


def _base_ref(root: Path, base: str) -> str | None:
    for ref in (f"origin/{base}", base):
        if git(root, "rev-parse", "--verify", "--quiet", ref) is not None:
            return ref
    return None


def _branch_created(root: Path, branch: str) -> float | None:
    """Unix time of the branch's oldest reflog entry (its creation)."""
    log = git(root, "reflog", "show", "--date=unix", "--format=%gd", f"refs/heads/{branch}") or ""
    stamps = re.findall(r"@\{(\d+)\}", log)
    return float(stamps[-1]) if stamps else None


def pick_merged(prs: list[dict], created: float | None) -> int | None:
    """The merged PR that belongs to this incarnation of the branch, if any.
    A PR merged before the branch was (re)created is an older branch's PR."""
    if any(p.get("state") == "OPEN" for p in prs):
        return None
    hits = []
    for p in prs:
        if p.get("state") != "MERGED":
            continue
        at = p.get("mergedAt")
        try:
            ts = dt.datetime.fromisoformat(at.replace("Z", "+00:00")).timestamp() if at else None
        except ValueError:
            ts = None
        if created is None or ts is None or ts > created:
            hits.append(p["number"])
    return max(hits) if hits else None


def _gh_pr_lookup(root: Path, branch: str, timeout: float) -> list[dict] | None:
    """The PRs `gh` lists for this branch; None when gh is unusable, fails, times out or answers badly."""
    if os.environ.get("SDLC_NO_GH") or not shutil.which("gh"):
        return None
    remote = git(root, "remote", "get-url", "origin") or ""
    if "github.com" not in remote:
        return None
    try:
        out = subprocess.run(
            ["gh", "pr", "list", "--head", branch, "--state", "all",
             "--json", "number,state,mergedAt", "--limit", "20"],
            cwd=root, capture_output=True, text=True, timeout=timeout,
        )
        prs = json.loads(out.stdout) if out.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
        return None
    return prs if isinstance(prs, list) else None


def _merged_pr(root: Path, branch: str) -> int | None:
    """PR number if this branch's PR is merged and no PR is still open. Needs gh."""
    prs = _gh_pr_lookup(root, branch, timeout=4)
    return None if prs is None else pick_merged(prs, _branch_created(root, branch))


MERGE_TTL = 120  # seconds an 'awaiting' answer is reused; 'merged #N' is kept for good


def _merge_clock() -> float:
    return time.time()


def _merge_cache_read(path: Path, key: str) -> str | None:
    try:
        entry = json.loads(path.read_text()).get(key)
        st, at = entry["state"], entry["at"]
        age = _merge_clock() - at
        if not isinstance(st, str) or isinstance(at, bool) or not isinstance(at, (int, float)) \
                or not math.isfinite(at):
            return None
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        return None
    if st.startswith("merged #"):
        return st
    return st if st == "awaiting" and 0 <= age <= MERGE_TTL else None


def _merge_cache_write(path: Path, key: str, st: str) -> None:
    tmp = None
    try:
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError):
            data = None
        data = data if isinstance(data, dict) else {}
        data[key] = {"state": st, "at": _merge_clock()}
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix="sdlc-merge-cache.", suffix=".tmp")
        with os.fdopen(fd, "w") as f:
            json.dump(data, f)
        os.replace(tmp, path)
    except (OSError, ValueError, TypeError):
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass


def merge_state(root: Path, state: dict) -> str | None:
    """'merged', 'merged #N', 'awaiting' or 'unknown' for a shipped feature; None before ship or once abandoned."""
    if state.get("abandoned") or not approval_valid(state, "ship"):
        return None
    branch = state.get("branch") or ""
    tip = git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}") if branch else None
    ref = _base_ref(root, state.get("base") or default_base(root))
    if tip and ref and _had_own_commits(root, branch, state.get("base")) \
            and git(root, "merge-base", "--is-ancestor", tip, ref) is not None:
        return "merged"
    created = _branch_created(root, branch) if branch else None
    use_cache = created is not None and not os.environ.get("SDLC_NO_GH")
    gd = git(root, "rev-parse", "--git-common-dir") if use_cache else None
    cache = root / gd / "sdlc-merge-cache.json" if gd else None
    key = f"{state['_dir'].name}|{branch}|{created}"
    if cache and (hit := _merge_cache_read(cache, key)):
        return hit
    prs = _gh_pr_lookup(root, branch, timeout=4) if branch else None
    if prs is None:
        return "unknown"
    n = pick_merged(prs, created)
    result = f"merged #{n}" if n else "awaiting"
    if cache:
        _merge_cache_write(cache, key, result)
    return result


def _had_own_commits(root: Path, branch: str, base: str | None = None) -> bool:
    """True if anything was ever committed on this branch (reflog evidence).
    A freshly created branch, pushed or not, has only a 'branch: Created' entry."""
    log = git(root, "reflog", "show", "--format=%gs", f"refs/heads/{branch}") or ""
    own = ("commit", "merge", "cherry-pick", "pull", "rebase", "am", "revert", "reset")
    lines = log.splitlines()
    def from_remote_feature(ln: str) -> bool:  # e.g. "Created from origin/feature/x", not origin/main
        src = ln.split("from", 1)[1].strip()
        return "/" in src and src.split("/", 1)[1] not in BASE_BRANCHES | {"HEAD", base or default_base(root)}
    return any(ln.startswith(own) for ln in lines) or any(
        ln.startswith("branch: Created from") and from_remote_feature(ln) for ln in lines)


def refresh_remote(root: Path, max_age: float = 60) -> None:
    """`git fetch --prune origin`, at most once a minute, never fatal. Without it a
    PR merged on GitHub mid-session is invisible when gh isn't available."""
    if os.environ.get("SDLC_NO_FETCH") or not git(root, "remote", "get-url", "origin"):
        return
    gd = git(root, "rev-parse", "--git-common-dir")
    stamp = (root / gd / "sdlc-fetch-stamp") if gd else None
    try:
        if stamp and stamp.exists() and dt.datetime.now().timestamp() - stamp.stat().st_mtime < max_age:
            return
        if stamp:
            stamp.touch()  # stamped before fetching, so a hanging remote is retried only once a minute
    except OSError:
        pass
    git(root, "fetch", "--prune", "-q", "origin", timeout=4)


def check_branch(root: Path, base: str | None = None) -> str | None:
    """None if it is safe to commit here, else a human-readable reason."""
    branch = current_branch(root)
    if not branch:
        return None  # detached HEAD (rebase, bisect) — not our business
    if branch in BASE_BRANCHES:
        return (f"you are on '{branch}'. Never commit to the base branch — "
                f"`git checkout -b feature/<name>` first.")
    base = base or default_base(root)
    if branch == base:
        return f"you are on the base branch '{base}'. Branch off it first."
    refresh_remote(root)

    track = git(root, "for-each-ref", "--format=%(upstream:track)", f"refs/heads/{branch}")
    if track == "[gone]":
        return (f"'{branch}' tracked a remote branch that has been deleted — it was "
                f"almost certainly merged. `git checkout {base} && git pull` and branch again.")

    upstream = git(root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    ref = _base_ref(root, base)
    if upstream and ref and _had_own_commits(root, branch, base):
        ahead = git(root, "rev-list", "--count", f"{ref}..HEAD")
        if ahead == "0" and git(root, "rev-list", "--count", f"{upstream}..HEAD") == "0":
            return (f"'{branch}' was pushed but has no commits that aren't already in "
                    f"{ref} — its work was merged. `git checkout {base} && git pull` "
                    f"and branch again.")

    pr = _merged_pr(root, branch)
    if pr:
        return (f"PR #{pr} for '{branch}' is already merged. "
                f"`git checkout {base} && git pull` and start a new branch.")
    return None


# ---------------------------------------------------------------- diagrams

MERMAID_TYPES = ("flowchart", "graph", "sequenceDiagram", "stateDiagram", "stateDiagram-v2",
                 "erDiagram", "classDiagram", "gantt", "journey", "mindmap", "timeline", "pie",
                 "gitGraph", "quadrantChart", "block-beta", "C4Context", "C4Container",
                 "requirementDiagram", "xychart-beta", "sankey-beta", "packet-beta",
                 "architecture-beta", "kanban", "C4Component", "C4Dynamic", "C4Deployment")
_FENCE = re.compile(r"^```mermaid[^\n]*\n(.*?)^```", re.M | re.S)
_SHAPES = [("([", "])"), ("[(", ")]"), ("((", "))"), ("{{", "}}"), ("[[", "]]"),
           ("[/", "/]"), ("[\\", "\\]"), ("[", "]"), ("(", ")"), ("{", "}"), (">", "]")]
_NODE = re.compile(r"(?:^|[\s;&>-])([A-Za-z_][\w-]*)(?=\(\[|\[\(|\(\(|\{\{|\[\[|\[/|\[\\\\|\[|\(|\{)")
_BLOCK_OPEN = re.compile(r"^\s*(alt|opt|loop|par|critical|break|rect|box)\b")


def mermaid_blocks(text: str) -> list[str]:
    return _FENCE.findall(text)


def _labels(line: str):
    """Yield (node_id, label) for node shapes declared on a flowchart line."""
    for m in _NODE.finditer(line):
        rest = line[m.end():]
        for op, cl in _SHAPES:
            if rest.startswith(op):
                body = rest[len(op):]
                if body.startswith('"'):
                    close = body.find('"', 1)
                    yield m.group(1), body[: close + 1] if close > 0 else body
                else:
                    yield m.group(1), body.split(cl, 1)[0]
                break


def lint_mermaid(block: str) -> list[str]:
    errs: list[str] = []
    raw = block.splitlines()
    if raw and raw[0].strip() == "---":  # YAML front matter (title/config)
        close = next((i for i, ln in enumerate(raw[1:], 1) if ln.strip() == "---"), None)
        raw = raw[close + 1:] if close else raw
    lines = [ln for ln in raw if ln.strip() and not ln.strip().startswith("%%")]
    if not lines:
        return ["empty diagram"]
    head = lines[0].split()
    kind = head[0].rstrip(";")
    if kind not in MERMAID_TYPES:
        return [f"unknown diagram type '{kind}'"]
    if kind in ("flowchart", "graph") and len(head) > 1 and head[1].rstrip(";") not in ("TB", "TD", "BT", "RL", "LR"):
        errs.append(f"bad direction '{head[1]}'")
    body = lines[1:]
    ends = sum(1 for ln in body if ln.strip() == "end")
    if kind in ("flowchart", "graph"):
        subs = sum(1 for ln in body if ln.strip().startswith("subgraph"))
        if subs != ends:
            errs.append(f"{subs} subgraph vs {ends} end")
        defined = {n for ln in body if ln.strip().startswith("classDef") and len(ln.split()) > 1
                   for n in ln.split()[1].split(",")}
        used = set(re.findall(r":::([\w-]+)", block))
        for ln in body:
            if ln.strip().startswith("class ") and len(ln.split()) > 2:
                used.update(n for n in ln.split()[-1].rstrip(";").split(",") if n)
        for c in sorted(used - defined):
            errs.append(f"class '{c}' used but no classDef")
        for ln in body:
            if ln.strip().startswith(("classDef", "class ", "style ", "linkStyle", "click ")):
                continue
            for nid, label in _labels(ln):
                if nid == "end":
                    errs.append("node id 'end' breaks flowcharts; rename it")
                if not label.startswith('"') and re.search(r'[()\[\]{}"|]', label):
                    errs.append(f"quote the label of '{nid}': {label.strip()[:30]}")
    elif kind == "sequenceDiagram":
        opens = sum(1 for ln in body if _BLOCK_OPEN.match(ln))
        if opens != ends:
            errs.append(f"{opens} alt/opt/loop/par blocks vs {ends} end")
    return errs


def _mmdc(block: str) -> str | None:
    """Full render check with mermaid-cli when it is installed locally."""
    if not shutil.which("mmdc"):
        return None
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        src = Path(t) / "d.mmd"
        src.write_text(block)
        try:
            r = subprocess.run(["mmdc", "-q", "-i", str(src), "-o", str(Path(t) / "d.svg")],
                               capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return None if r.returncode == 0 else (r.stderr.strip().splitlines() or ["render failed"])[-1]


def check_diagrams(path: Path, require: bool = False) -> list[str]:
    text = path.read_text() if path.exists() else ""
    blocks = mermaid_blocks(text)
    errs = [] if blocks or not require else [f"{path.name}: needs at least one mermaid diagram "
                                             f"(see references/diagrams.md)"]
    for i, b in enumerate(blocks, 1):
        block_errs = lint_mermaid(b)
        errs += [f"{path.name} diagram {i}: {e}" for e in block_errs]
        rendered = _mmdc(b) if not block_errs else None
        if rendered:
            errs.append(f"{path.name} diagram {i}: mmdc: {rendered}")
    return errs


def diagram_required(state: dict, ph: str) -> bool:
    if ph == "spec":
        return True  # spec gate exists only on the full track
    if ph == "plan":
        plan = state["_dir"] / "plan.md"
        lanes = plan.exists() and re.search(r"(?m)^Lane [A-C]\b", plan.read_text())
        return state.get("track") == "full" or bool(lanes)
    return False


# ----------------------------------------------------------------- content


def sections(text: str) -> dict[str, list[str]]:
    """'## heading' (lowercased, comments stripped) -> its meaningful lines."""
    out: dict[str, list[str]] = {}
    cur, fence = None, False
    for ln in text.splitlines():
        st = ln.strip()
        if st.startswith(("```", "~~~")):
            fence = not fence
            if cur is not None and fence:
                out[cur].append("[diagram]")
            continue
        if not fence and ln.startswith("## "):
            cur = re.sub(r"<!--.*?-->", "", ln[3:]).strip().lower()
            out.setdefault(cur, [])
            continue
        if cur is None or fence or not st or st.startswith("<!--") or re.fullmatch(r"<[^>]*>", st):
            continue
        out[cur].append(st)
    return out


def _section(secs: dict, name: str) -> list[str] | None:
    return next((v for k, v in secs.items() if k.startswith(name)), None)


CODE_EXT = ("py|pyi|kt|kts|java|ts|tsx|js|jsx|mjs|go|rs|swift|m|c|h|cc|cpp|hpp|cs|rb|php|sh|zsh|"
            "md|json|yaml|yml|toml|ini|cfg|xml|plist|html|css|sql|gradle|txt|lock|spec|ui|qml")
EVIDENCE_REF = re.compile(
    r"(?:[\w.-]+/)+[\w.-]*\w\.[A-Za-z]\w*(?::\d+)?"  # dir/file.ext[:line], any extension
    r"|(?:[\w.-]+/)+[\w.-]+:\d+"                      # dir/name:line, no extension
    r"|\b[\w-]+\.(?:" + CODE_EXT + r")\b(?::\d+)?"    # file.ext[:line], known extension
    r"|`[^`]+`|nothing existing", re.I)
NONE_LINE = re.compile(r"^(?:[-*]\s*)?(?:none|n/a)\.?$", re.I)


def check_content(state: dict, ph: str) -> list[str]:
    """Approval blockers in spec.md / plan.md: unfilled sections, no evidence,
    unresolved questions. Answers from the discussion belong under ## Decisions."""
    f = state["_dir"] / ARTIFACT[ph]
    secs = sections(f.read_text())
    need = {"spec": ["problem", "acceptance criteria", "evidence"],
            "plan": ["steps", "test plan", "evidence"]}[ph]
    if ph == "plan" and state.get("track") == "lite":
        need = ["goal", "acceptance criteria"] + need
    errs = [f"{f.name}: '## {n}' is missing or still empty" for n in need if not _section(secs, n)]
    ev = _section(secs, "evidence")
    if ev and not any(EVIDENCE_REF.search(ln) for ln in ev):
        errs.append(f"{f.name}: '## Evidence' must cite what was actually read or run "
                    f"(path:line or a `command`), or say 'nothing existing' for new code")
    oq = [ln for ln in (_section(secs, "open questions") or []) if not NONE_LINE.match(ln)]
    if oq:
        errs.append(f"{f.name}: {len(oq)} open question(s): clarify with the user, record the answers "
                    f"under '## Decisions', then leave '## Open questions' as 'None'")
    return errs


# ---------------------------------------------------------------- baseline


def _baseline_file(root: Path, state: dict) -> Path | None:
    gd = git(root, "rev-parse", "--git-common-dir")
    return (root / gd / f"sdlc-baseline-{state['_dir'].name}.json") if gd else None


def dirty_code(root: Path, store: bool = False) -> dict[str, str]:
    """Changed or untracked files outside docs/sdlc -> content hash ('' if deleted).
    store=True also writes the blobs into the object db, for revert-drift."""
    out = {}
    try:  # not via git(): it strips, which would eat the first entry's status column
        status = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "-uall", "-z"],
                                capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        status = ""
    fields, i = status.split("\0"), 0
    while i < len(fields):
        entry = fields[i]
        i += 1
        if len(entry) < 4:
            continue
        if (entry[0] in "RC" or entry[1] in "RC") and i < len(fields):
            src = fields[i]  # next field: the rename/copy source, no status prefix
            i += 1
            if entry[0] == "R" and Path(src).parts[:2] != SDLC_DIR.parts:
                out[src] = ""  # renamed away = deleted from its old path
        rel = entry[3:]
        if Path(rel).parts[:2] == SDLC_DIR.parts:
            continue
        out[rel] = ""
    files = [r for r in out if (root / r).is_file() and out[r] != ""]
    files += [r for r in out if out[r] == "" and (root / r).is_file()]
    if files:
        cmd = ["git", "-C", str(root), "hash-object", *(["-w"] if store else []), "--stdin-paths"]
        try:
            r = subprocess.run(cmd, input="\n".join(files), capture_output=True, text=True, timeout=20)
            hashes = r.stdout.split() if r.returncode == 0 else []
        except (OSError, subprocess.TimeoutExpired):
            hashes = []
        if len(hashes) == len(files):
            out.update(zip(files, hashes))
        else:  # one failed (unreadable, vanished): hash individually; UNKNOWN is never reverted
            for f in files:
                out[f] = git(root, "hash-object", *(["-w"] if store else []), "--", f) or UNKNOWN
    return out


UNKNOWN = "?"  # baseline couldn't read the file: leave it out of drift and never revert it


def save_baseline(root: Path, state: dict, approved: bool = False) -> None:
    bf = _baseline_file(root, state)
    if bf:
        bf.write_text(json.dumps({"approved": approved, "files": dirty_code(root, store=True)}))


def drift(root: Path, state: dict) -> list[str]:
    """Code changed while the plan gate is closed — shell writes the hook can't see.
    The baseline is taken at `new` and at every plan approval; when an approved plan
    is re-opened (plan.md edited, reopen, track change), work done under the approval
    becomes the new baseline instead of being reported."""
    bf = _baseline_file(root, state)
    if not bf or not bf.exists():  # e.g. feature arrived by clone/pull: start from here
        save_baseline(root, state, approved=False)
        return []
    try:
        base = json.loads(bf.read_text())
    except ValueError:
        base = {}
    if "files" not in base:
        base = {"approved": False, "files": base}
    if base.get("approved"):
        save_baseline(root, state, approved=False)
        return []
    files = base["files"]
    return sorted(p for p, h in dirty_code(root).items()
                  if files.get(p) != h and files.get(p) != UNKNOWN and h != UNKNOWN)


def baseline_files(root: Path, state: dict) -> dict[str, str]:
    bf = _baseline_file(root, state)
    try:
        base = json.loads(bf.read_text()) if bf and bf.exists() else {}
    except ValueError:
        base = {}
    return base.get("files", base) if isinstance(base, dict) else {}


# ------------------------------------------------------------------- state


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def sha(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:48].rstrip("-") or "feature"


# ------------------------------------------------------------------- vault

RATIONALE = "rationale: "
VAULT_FILES = {"context": "# Context\n", "decisions": "# Decisions\n", "progress": "# Progress\n"}


def ledger_dir(root: Path, state: dict) -> Path | None:
    """Local-only activity ledger: in the git dir, so raw records are never committed."""
    gd = git(root, "rev-parse", "--git-common-dir")
    return (root / gd / "sdlc-vault" / state["_dir"].name) if gd else None


def append_activity(root: Path, state: dict, record: dict) -> None:
    d = ledger_dir(root, state)
    if d:
        d.mkdir(parents=True, exist_ok=True)
        with (d / "activity.jsonl").open("a") as f:
            f.write(json.dumps(record) + "\n")


def scaffold_vault(root: Path, state: dict) -> None:
    v = state["_dir"] / "vault"
    v.mkdir(exist_ok=True)
    for kind, head in VAULT_FILES.items():
        if not (v / f"{kind}.md").exists():
            (v / f"{kind}.md").write_text(head)
    d = ledger_dir(root, state)
    if d:
        d.mkdir(parents=True, exist_ok=True)


def vault_note(state: dict, kind: str, text: str) -> Path:
    """Append a timestamped bullet to vault/<kind>.md, creating the vault for older features."""
    v = state["_dir"] / "vault"
    v.mkdir(exist_ok=True)
    f = v / f"{kind}.md"
    if not f.exists():
        f.write_text(VAULT_FILES[kind])
    with f.open("a") as fh:
        fh.write(f"- {now()} {' '.join(text.split())}\n")
    return f


TOKEN_KEYS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
PRICE_KEYS = dict(zip(TOKEN_KEYS, ("input", "output", "cache_creation", "cache_read")))
BUDGET_KEYS = TOKEN_KEYS[:3]  # cache reads dominate the total at a tenth of the input price, so they aren't budgeted


def load_config() -> dict:
    """User settings (prices, budgets) from SDLC_CONFIG or ~/.claude/sdlc.json; {} if absent or invalid."""
    p = Path(os.environ.get("SDLC_CONFIG") or Path.home() / ".claude" / "sdlc.json")
    try:
        c = json.loads(p.read_text(), parse_float=Decimal)
    except (OSError, ValueError):
        return {}
    return c if isinstance(c, dict) else {}


def cost_usd(messages: list[dict], prices: dict) -> Decimal | None:
    """Sum of tokens x price_per_mtok of the longest price key in each model id; None when any price is unknown.
    Messages with no usage at all (`<synthetic>`) are skipped."""
    total = Decimal(0)
    msgs = [m for m in messages or [] if not (isinstance(m.get("usage"), dict)
                                              and not any(m["usage"].get(k) for k in TOKEN_KEYS))]
    for m in msgs or [None]:
        model = str((m or {}).get("model") or "").casefold()
        keys = [k for k in (prices or {}) if k and k.casefold() in model]
        rate = prices[max(keys, key=len)] if keys else None
        use = (m or {}).get("usage")
        if not isinstance(rate, dict) or not isinstance(use, dict):
            return None
        for k, pk in PRICE_KEYS.items():
            n = use.get(k) or 0
            if n and not isinstance(rate.get(pk), (int, Decimal)):
                return None
            total += Decimal(n) * Decimal(rate.get(pk) or 0) / 1_000_000
    return total.quantize(Decimal("0.000001"))


def ledger_records(root: Path, state: dict) -> list[dict]:
    d = ledger_dir(root, state)
    f = d / "activity.jsonl" if d else None
    out = []
    for ln in (f.read_text().splitlines() if f and f.exists() else []):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("kind") in ("agent", "coordinator"):
            out.append(r)
    return out


def _sum(records: list[dict]) -> dict:
    acc: dict = {"runs": len(records), "tokens": 0, **{k: 0 for k in TOKEN_KEYS}, "budget_tokens_used": 0,
                 "cost_usd": None}
    for r in records:
        for k in TOKEN_KEYS:
            n = r.get(k) if isinstance(r.get(k), int) else 0
            acc[k] += n
            acc["tokens"] += n
            acc["budget_tokens_used"] += n if k in BUDGET_KEYS else 0
        try:
            if r.get("cost_usd") is not None:
                acc["cost_usd"] = (acc["cost_usd"] or Decimal(0)) + Decimal(str(r["cost_usd"]))
        except ArithmeticError:
            pass
    acc["cost_usd"] = None if acc["cost_usd"] is None else str(acc["cost_usd"])
    return acc


def ledger_totals(root: Path, state: dict) -> dict:
    recs = ledger_records(root, state)
    out = {"total": _sum(recs)}
    for key in ("phase", "agent"):
        groups: dict[str, list] = {}
        for r in recs:
            groups.setdefault(str(r.get(key)), []).append(r)
        out[f"by_{key}"] = {g: _sum(rs) for g, rs in groups.items()}
    return out


def budget(root: Path, state: dict, totals: dict | None = None) -> dict:
    """Spend against the track's budget_tokens / budget_usd from the config; limits are None when unset."""
    cfg, track = load_config(), state.get("track", "full")
    total = (totals or ledger_totals(root, state))["total"]

    def limit(key: str):
        v = cfg.get(key)
        v = v.get(track) if isinstance(v, dict) else None
        return v if isinstance(v, (int, Decimal)) and not isinstance(v, bool) else None
    tokens, usd = limit("budget_tokens"), limit("budget_usd")
    return {**{k: total[k] for k in ("tokens", *TOKEN_KEYS, "budget_tokens_used", "cost_usd")},
            "budget_tokens": None if tokens is None else int(tokens),
            "budget_usd": None if usd is None else Decimal(usd)}


def spend(root: Path, state: dict) -> dict:
    b = budget(root, state)
    out = {k: b[k] for k in ("tokens", *TOKEN_KEYS, "budget_tokens_used", "cost_usd")}
    if b["budget_tokens"] is not None:
        out.update(budget_tokens=b["budget_tokens"],
                   tokens_left=max(0, b["budget_tokens"] - b["budget_tokens_used"]))
    if b["budget_usd"] is not None:
        out["budget_usd"] = f"{b['budget_usd']:f}"
        if b["cost_usd"] is not None:
            out["usd_left"] = str(max(Decimal(0), b["budget_usd"] - Decimal(b["cost_usd"])))
    return out


def vault_tail(state: dict, kind: str, n: int = 3) -> list[str]:
    f = state["_dir"] / "vault" / f"{kind}.md"
    return [ln[2:] for ln in (f.read_text().splitlines() if f.exists() else []) if ln.startswith("- ")][-n:]


def over_budget(cwd: Path) -> str | None:
    """Why the next Agent spawn needs the user's OK, or None: the active feature reached its budget."""
    root = repo_root(cwd)
    s = active_feature(root) if root else None
    if not s or s.get("_corrupt") or s.get("_missing"):
        return None
    b = budget(root, s)
    if b["budget_tokens"] is not None and b["budget_tokens_used"] >= b["budget_tokens"]:
        spent = f"spent {b['budget_tokens_used']} of {b['budget_tokens']} tokens (cache reads excluded)"
    elif b["budget_usd"] is not None and b["cost_usd"] is not None and Decimal(b["cost_usd"]) >= b["budget_usd"]:
        spent = f"spent ${b['cost_usd']} of ${b['budget_usd']:f}"
    else:
        return None
    return (f"SDLC budget for '{s['title']}' ({s.get('track', 'full')} track): {spent}. Allow to spawn this "
            f"agent anyway; see `sdlc.py vault cost`.")


def rationale(state: dict) -> str | None:
    for h in state.get("history", []):
        if str(h.get("event", "")).startswith(RATIONALE):
            return h["event"][len(RATIONALE):]
    f = state["_dir"] / "vault" / "progress.md"
    for ln in (f.read_text().splitlines() if f.exists() else []):
        if RATIONALE in ln and EVIDENCE_REF.search(ln.split(RATIONALE, 1)[1]):
            return ln.split(RATIONALE, 1)[1]
    return None


def _valid_state(s) -> bool:
    return (isinstance(s, dict) and isinstance(s.get("title"), str) and isinstance(s.get("branch"), str)
            and isinstance(s.get("approvals", {}), dict))


def _hash_record(root: Path) -> Path | None:
    gd = git(root, "rev-parse", "--git-common-dir")
    return (root / gd / "sdlc-state-hashes.json") if gd else None


def _recorded(root: Path) -> dict:
    f = _hash_record(root)
    try:
        return json.loads(f.read_text()) if f and f.exists() else {}
    except ValueError:
        return {}


def _record(root: Path, rel: str, digest: str) -> None:
    f = _hash_record(root)
    if f:
        rec = _recorded(root)
        rec[rel] = digest
        f.write_text(json.dumps(rec, indent=2))


def _tampered(state_file: Path) -> bool:
    """state.json differs both from what sdlc.py last wrote and from HEAD's copy."""
    root = repo_root(state_file)
    if not root:
        return False
    rel = str(state_file.relative_to(root))
    want = _recorded(root).get(rel)
    have = sha(state_file)
    if have == want:
        return False
    # cat-file, not show: a submodule entry at this path would make show run textconv on its commit.
    committed = subprocess.run(["git", "-C", str(root), "cat-file", "blob", f"HEAD:{rel}"], capture_output=True)
    if committed.returncode == 0 and hashlib.sha256(committed.stdout).hexdigest() == have:
        _record(root, rel, have)  # the committed copy (checkout, merge, fresh clone) is trusted
        return False
    return True


def forged_states(root: Path, rev: str, paths: list[str]) -> list[str]:
    """state.json paths whose content at `rev` (":" = index) is neither what sdlc.py
    last wrote nor HEAD's copy — i.e. edited outside sdlc.py and about to be committed."""
    rec, bad = _recorded(root), []
    for rel in paths:
        if not (rel.startswith(str(SDLC_DIR) + "/") and rel.endswith("/state.json")):
            continue
        blob = subprocess.run(["git", "-C", str(root), "show", f"{rev}{rel}" if rev == ":" else f"{rev}:{rel}"],
                              capture_output=True)
        if blob.returncode != 0:
            continue  # deleted in this change
        h = hashlib.sha256(blob.stdout).hexdigest()
        head = subprocess.run(["git", "-C", str(root), "show", f"HEAD:{rel}"], capture_output=True)
        if h != rec.get(rel) and not (head.returncode == 0 and hashlib.sha256(head.stdout).hexdigest() == h):
            bad.append(rel)
    return bad


def load(state_file: Path) -> dict:
    """Parse a state.json. Anything unreadable, or changed outside sdlc.py, comes
    back as a *corrupt* state, which blocks code changes instead of opening gates."""
    try:
        s = json.loads(state_file.read_text())
    except (OSError, ValueError):
        s = None
    if _valid_state(s) and _tampered(state_file):
        s = None
    if not _valid_state(s):
        return {"title": f"unreadable {state_file.parent.name}/state.json", "branch": None,
                "approvals": {}, "_dir": state_file.parent, "_corrupt": True}
    s["_dir"] = state_file.parent
    return s


def save(state: dict) -> None:
    d = state["_dir"]
    data = {k: v for k, v in state.items() if not k.startswith("_")}
    f = d / "state.json"
    f.write_text(json.dumps(data, indent=2) + "\n")
    root = repo_root(d)
    if root:
        _record(root, str(f.relative_to(root)), sha(f))


def all_features(root: Path) -> list[dict]:
    return [load(f) for f in sorted((root / SDLC_DIR).glob("*/state.json"))]


def _registry_file(root: Path) -> Path | None:
    gd = git(root, "rev-parse", "--git-common-dir")
    return (root / gd / "sdlc-registry.json") if gd else None


def registry(root: Path) -> dict:
    f = _registry_file(root)
    try:
        return json.loads(f.read_text()) if f and f.exists() else {}
    except ValueError:
        return {}


def set_registry(root: Path, branch: str, rel_dir: str | None) -> None:
    f = _registry_file(root)
    if not f:
        return
    reg = registry(root)
    if rel_dir is None:
        reg.pop(branch, None)
    else:
        reg[branch] = rel_dir
    f.write_text(json.dumps(reg, indent=2))


def _deleted_feature(root: Path, branch: str) -> dict | None:
    """A feature on this branch whose folder is gone from the worktree: found in
    HEAD, or in the registry `new` keeps in the git dir (for uncommitted folders)."""
    listed = git(root, "ls-tree", "-r", "--name-only", "HEAD", "--", str(SDLC_DIR)) or ""
    for rel in listed.splitlines():
        if not rel.endswith("/state.json") or (root / rel).exists():
            continue
        try:
            s = json.loads(git(root, "cat-file", "blob", f"HEAD:{rel}") or "")
        except ValueError:
            continue
        parent = str(Path(rel).parent)
        if _valid_state(s) and s["branch"] == branch and parent not in registry(root).get("_abandoned", []):
            s["_dir"] = root / parent
            shipped = s.get("approvals", {}).get("ship") or s.get("abandoned")
            if not shipped and phase(s) != "done":  # judged before marking it missing
                s["_missing"] = True
                return s
    rel = registry(root).get(branch)
    if isinstance(rel, str) and not (root / rel / "state.json").exists():
        return {"title": Path(rel).name, "branch": branch, "approvals": {},
                "_dir": root / rel, "_missing": True}
    return None


def active_feature(root: Path, branch: str | None = None) -> dict | None:
    branch = current_branch(root) if branch is None else branch
    feats = all_features(root)
    corrupt = [s for s in feats if s.get("_corrupt")]
    if corrupt:
        return corrupt[0]  # fail closed: an unreadable state blocks until the user fixes it
    hits = [s for s in feats if s.get("branch") == branch and phase(s) != "done"]
    if hits:
        return max(hits, key=lambda s: s.get("created", ""))
    gone = _deleted_feature(root, branch) if branch else None
    return gone or _feature_at_head(root, branch, feats)


def _feature_at_head(root: Path, branch: str, feats: list[dict]) -> dict | None:
    """An open feature this checkout carries without being on its branch: a detached
    HEAD or a new branch at/after its tip (once it has commits of its own), or a feature
    whose branch was renamed. Keeps the gate closed instead of dropping it."""
    base_ref = _base_ref(root, default_base(root))
    for s in feats:
        b = s.get("branch")
        if not b or b == branch or phase(s) == "done" or s.get("_corrupt"):
            continue
        tip = git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{b}")
        if not tip:
            return s  # its branch was renamed or deleted, but its folder is in this checkout
        if base_ref and git(root, "merge-base", "--is-ancestor", tip, base_ref) is not None:
            continue  # no commits of its own: a branch cut from the base isn't this feature
        if git(root, "merge-base", "--is-ancestor", tip, "HEAD") is not None:
            return s  # detached inside it, or a branch made from it
    return None


def approval_valid(state: dict, ph: str) -> bool:
    if state.get("_corrupt") or state.get("_missing"):
        return False
    if ph == "spec" and state.get("track") == "lite":
        return True
    a = state.get("approvals", {}).get(ph)
    if not a:
        return False
    if ph in ARTIFACT:
        return a.get("sha256") == sha(state["_dir"] / ARTIFACT[ph])
    return True


def phase(state: dict) -> str:
    if state.get("_corrupt"):
        return "corrupt"
    if state.get("abandoned"):
        return "done"
    for ph in PHASES:
        if not approval_valid(state, ph):
            return ph
    return "done"


SPEC_TEMPLATE = """# Spec: {title}

<!-- Filled in by the sdlc-spec skill. Approval is bound to this file's hash:
     editing it after approval re-opens the spec gate. -->

## Problem
## User flow
<mermaid flowchart: see references/diagrams.md>
## Context
## Evidence
<one bullet per claim about existing code: path:line or `command` + what it showed>
## Acceptance criteria
## Non-goals
## Constraints
## Decisions
<question -> the user's answer, from the discussion>
## Open questions
None
"""

PLAN_LITE_TEMPLATE = """# Plan (lite): {title}

<!-- Lite track: requirements and plan in one file, one approval. Filled in
     by the sdlc-plan skill. Editing it after approval re-opens the gate. -->

## Goal
## Evidence
<one bullet per claim about existing code: path:line or `command` + what it showed>
## Acceptance criteria
## Changes
## Steps
## Test plan
## Verification
## Decisions
<question -> the user's answer, from the discussion>
## Open questions
None
"""


# ----------------------------------------------------------------- council

COUNCIL_PHASES = ("plan", "review")
COUNCIL_REF = "references/council.md"
MAX_ROUNDS = 3
_TABLE_SEP = re.compile(r"^\|[\s:|-]+\|$")
_VERDICT = r"(?im)^\W*{} verdict\W*(approve|revise)\b"


def _items(block: str) -> list[str]:
    return [re.sub(r"^(?:[-*]|\d+[.)])\s*", "", ln.strip()) for ln in block.splitlines()
            if re.search(r"\w", ln) and not NONE_LINE.match(ln.strip())]


def _table_rows(part: str) -> list[list[str]] | None:
    """Cells of the rows under a markdown table's |---| line; None when there is a table without one."""
    lines = [ln.strip() for ln in part.splitlines() if ln.strip().startswith("|")]
    sep = next((i for i, ln in enumerate(lines) if _TABLE_SEP.match(ln)), None)
    if sep is None:
        return None if lines else []
    return [[c.strip() for c in ln.strip("|").split("|")] for ln in lines[sep + 1:] if not _TABLE_SEP.match(ln)]


def parse_round(text: str, track: str, mode: str = "auto") -> tuple[dict, list[str]]:
    """Check the highest '## Round N' of a council file; returns ({round, judge, verdict}, errors)."""
    heads = list(re.finditer(r"(?m)^## Round (\d+)\b.*$", text))
    if not heads:
        return {}, [f"no '## Round N' section: use the round template in {COUNCIL_REF}"]
    m = max(heads, key=lambda h: int(h.group(1)))
    n, nxt = int(m.group(1)), re.search(r"(?m)^## ", text[m.end():])
    body = text[m.end():m.end() + nxt.start() if nxt else len(text)]
    nums = [int(h.group(1)) for h in heads]
    errs = [f"round {k} appears more than once in the council file" for k in sorted(set(nums)) if nums.count(k) > 1]
    if n > MAX_ROUNDS:
        errs.append(f"round {n} is above the cap of {MAX_ROUNDS}: escalate to the user instead")
    seats, judge = {}, None
    eco = mode == "economy"
    parts = re.split(r"(?m)^### +(.+)$", body)
    for head, part in zip(parts[1::2], parts[2::2]):
        sm = re.match(r"seat ([a-d])\b", head.strip(), re.I)
        if sm:
            seats[sm.group(1).upper()] = part
        elif head.strip().lower().startswith("judge"):
            judge = part
        else:  # its rows would otherwise go unchecked
            errs.append(f"unknown heading '### {head.strip()}' in round {n}: use ### Seat A-D or ### Judge")
    dropped, jv = "", None
    if judge is not None and not eco:
        jm = re.search(_VERDICT.format("judge"), judge)
        jv = jm.group(1).upper() if jm else None
        if not jv:
            errs.append("the judge section has no 'Judge verdict: APPROVE|REVISE' line")
        dm = re.search(r"(?im)^\W*dropped \(uncited\)", judge)
        dropped = judge[dm.end():] if dm else ""
        pre = judge[:dm.start()] if dm else judge
        mm = re.search(r"(?im)^\W*must-fix\b[^:\n]*:?", pre)
        errs += [f"judge must-fix item cites no path:line or `command`: {it[:60]}"
                 for it in _items(pre[mm.end():] if mm else "") if not EVIDENCE_REF.search(it)]
    flagged = revised = False
    for label, part in sorted(seats.items()):
        vm = re.search(_VERDICT.format("seat"), part)
        if not vm:
            errs.append(f"seat {label} has no 'Seat verdict: APPROVE|REVISE' line")
        flagged |= bool(vm and vm.group(1).lower() == "revise")
        revised |= bool(vm and vm.group(1).lower() == "revise")
        rows = _table_rows(part)
        if rows is None:
            errs.append(f"seat {label}: the findings table has no |---| line")
        for cells in rows or []:
            if len(cells) < 4:
                errs.append(f"seat {label}: a findings row has fewer than 4 columns: {'|'.join(cells)[:60]}")
                continue
            if "important" not in cells[1].lower():
                continue
            flagged = True
            dropped_here = re.search(rf"\b{label}{re.escape(cells[0])}\b", dropped)
            if not EVIDENCE_REF.search(" | ".join(cells[2:-1])) and not dropped_here:
                errs.append(f"seat {label} finding {cells[0]} is important but cites no path:line or `command`; "
                            f"the judge must list it under 'Dropped (uncited)'")
    need = seats_needed(track, mode)
    if len(seats) < need:
        errs.append(f"round {n} has {len(seats)} seat(s); the {track} track needs {need} (### Seat A, B, ...)")
    if flagged and judge is None and not eco:
        errs.append("a seat said REVISE or raised an important finding, so the round needs a '### Judge' section")
    if eco:  # no judge: the seat's verdict is the round's
        jv = "REVISE" if flagged else None
    verdict = "APPROVE" if jv in (None, "APPROVE") else ("ESCALATED" if n >= MAX_ROUNDS else "REVISE")
    return {"round": n, "judge": judge is not None and not eco, "verdict": verdict}, errs


def code_dirty(root: Path) -> bool:
    return git(root, "status", "--porcelain", "--", ".", f":!{SDLC_DIR}") != ""


def council_gate(root: Path, state: dict, ph: str) -> str | None:
    """Why `approve ph` lacks a usable council verdict, or None."""
    v = (state.get("verdicts") or {}).get(ph)
    if not isinstance(v, dict) or v.get("verdict") not in ("APPROVE", "ESCALATED", "OVERRIDDEN"):
        got = f"the council verdict is {v.get('verdict')}" if isinstance(v, dict) else "no council verdict"
        return f"{got}: run the {ph} council, then `sdlc.py council record {ph}` (see {COUNCIL_REF})"
    track = state.get("track", "full")
    if v.get("mode", "auto") != mode_of(state):
        return (f"the council verdict was recorded in {v.get('mode', 'auto')} mode, not {mode_of(state)}: run the "
                f"{ph} council and `sdlc.py council record {ph}`")
    if v.get("track") != track:
        return (f"the council verdict was recorded on the {v.get('track')} track, not {track}: run the {track} "
                f"council and `sdlc.py council record {ph}`")
    if ph == "plan" and v.get("sha256") != sha(state["_dir"] / "plan.md"):
        return "plan.md changed since the council's verdict: run a delta round and `sdlc.py council record plan`"
    if ph == "review" and (code_dirty(root) or git(root, "diff", "--quiet", str(v.get("head")), "HEAD",
                                                     "--", ".", f":!{SDLC_DIR}") is None):
        return ("the code changed since the council's verdict: commit, run a delta round and "
                "`sdlc.py council record review`")
    return None


def subject_changed(root: Path, state: dict, ph: str) -> dt.datetime:
    """When the council's subject last changed: plan.md's mtime, or the last commit touching code."""
    if ph == "plan":
        f = state["_dir"] / "plan.md"
        return dt.datetime.fromtimestamp(int(f.stat().st_mtime) if f.exists() else 0).astimezone()
    at = (git(root, "log", "-1", "--format=%cI", "HEAD", "--", ".", f":!{SDLC_DIR}")
          or git(root, "log", "-1", "--format=%cI", "HEAD"))
    return dt.datetime.fromisoformat(at) if at else dt.datetime.fromtimestamp(0).astimezone()


def council_proof(root: Path, state: dict, ph: str, judged: bool) -> list[str]:
    """The ledger must show the track's ok seat runs in this phase, and a judge run when judged, since the
    subject changed or the last round was recorded, whichever is later."""
    recs = ledger_records(root, state)
    if not recs:
        return ["the feature's ledger is empty, so the ledger hooks aren't active: update jb-sdlc-plugin "
                "(0.5.0 or later), restart the session and run the council again"]
    since = subject_changed(root, state, ph)
    try:
        since = max(since, dt.datetime.fromisoformat(str(((state.get("verdicts") or {}).get(ph) or {})["at"])))
    except (KeyError, ValueError, TypeError):
        pass

    def runs(name: str) -> int:
        n = 0
        for r in recs:
            agent = str(r.get("agent") or "")
            if (r.get("kind") != "agent" or r.get("phase") != ph or r.get("status") != "ok"
                    or not (agent == name or agent.endswith(":" + name))):
                continue
            try:
                t = dt.datetime.fromisoformat(str(r.get("ts")))
            except ValueError:
                continue
            n += (t if t.tzinfo else t.astimezone()) >= since
        return n
    track = state.get("track", "full")
    subject = "plan.md" if ph == "plan" else "the code"
    errs, seats, need = [], runs("sdlc-seat"), seats_needed(track, mode_of(state))
    if seats < need:
        errs.append(f"the ledger shows {seats} sdlc-seat run(s) in the {ph} phase since {subject} last changed "
                    f"or the last round ({since.isoformat()}); the {track} track needs {need}")
    if judged and not runs("sdlc-judge"):
        errs.append(f"the round has a judge section but the ledger shows no sdlc-judge run in the {ph} phase "
                    f"since {subject} last changed or the last round")
    return errs


# ------------------------------------------------------------- conformance

CONFORMANCE_FILE = "conformance.md"
_HEX40 = re.compile(r"[0-9a-f]{40}")
_PLACEHOLDER = re.compile(r"(?:tbd|todo|n/?a|none|-+)\.?", re.I)


class ConformanceError(Exception):
    pass


def _table_cells(ln: str) -> list[str] | None:
    if not ln.startswith("|") or _TABLE_SEP.match(ln):
        return None
    return [c.strip() for c in ln.strip("|").split("|")]


def parse_acs(text: str) -> list[str]:
    ids: list[str] = []
    for ln in _section(sections(text), "acceptance criteria") or []:
        m = re.match(r"(?:(?:[-*]|\d+[.)])\s*)?\W*(AC\d+)\b", ln)
        if m and m.group(1) not in ids:
            ids.append(m.group(1))
    return ids


def _ac_cell_ids(cell: str) -> list[str]:
    cell = cell.replace("`", "")
    nums = {int(n) for n in re.findall(r"\bAC(\d+)\b", cell)}
    for a, b in re.findall(r"\bAC(\d+)\s*[\u2013\u2014-]\s*AC(\d+)\b", cell):
        nums.update(range(int(a), min(int(b), int(a) + 200) + 1))
    return [f"AC{n}" for n in sorted(nums)]


def parse_test_plan(text: str) -> dict[str, str]:
    """AC id -> the second cell of the first Test plan row that names it with something test-like."""
    out: dict[str, str] = {}
    for ln in _section(sections(text), "test plan") or []:
        cells = _table_cells(ln)
        if not cells or len(cells) < 2 or _PLACEHOLDER.fullmatch(cells[1]) or not EVIDENCE_REF.search(cells[1]):
            continue
        for ac in _ac_cell_ids(cells[0]):
            out.setdefault(ac, cells[1])
    return out


def parse_changes(text: str) -> list[str]:
    out: list[str] = []
    for ln in _section(sections(text), "changes") or []:
        cells = _table_cells(ln)
        if not cells:
            continue
        toks = re.findall(r"`([^`]+)`", cells[0]) or [re.sub(r"\s*\([^)]*\)\s*$", "", cells[0])]
        out += [t.strip().removeprefix("./") for t in toks if t.strip() and t.strip().lower() != "file"]
    return out


def plan_row_for(path: str, tokens: list[str]) -> str | None:
    """The Changes entry covering `path`: the exact path, or a directory prefix of two or more segments."""
    for t in tokens:
        if t == path or (t.endswith("/") and t.strip("/").count("/") >= 1 and path.startswith(t)):
            return t
    return None


def analyze_conformance(root: Path, state: dict) -> dict:
    d = state["_dir"]
    ac_file = "plan.md" if state.get("track") == "lite" else "spec.md"

    def read(name: str) -> str:
        return (d / name).read_text() if (d / name).exists() else ""
    acs, tests, tokens = parse_acs(read(ac_file)), parse_test_plan(read("plan.md")), parse_changes(read("plan.md"))
    base = state.get("base") or default_base(root)
    ref = _base_ref(root, base)
    if not ref:
        raise ConformanceError(f"base '{base}' not found locally or on origin, so the changed files can't be listed")
    out = git(root, "diff", "--name-only", "--no-renames", "-z", f"{ref}...HEAD", "--", ".", f":!{SDLC_DIR}",
              timeout=30, raw=True)
    if out is None:
        raise ConformanceError(f"git diff {ref}...HEAD failed or timed out, so the changed files can't be listed")
    head = git(root, "rev-parse", "HEAD")
    if not head or not _HEX40.fullmatch(head):
        raise ConformanceError("could not read HEAD")
    files = sorted(f for f in out.split("\0") if f)
    rows = [(f, plan_row_for(f, tokens)) for f in files]
    gaps = ([] if acs else [f"no AC ids in {ac_file}"]) + [f"{ac}: no mapped test" for ac in acs if ac not in tests] \
        + [f"unplanned: {f}" for f, row in rows if row is None]
    return {"head": head, "ac_file": ac_file, "acs": [(ac, tests.get(ac)) for ac in acs], "files": rows, "gaps": gaps}


def _accepted(state: dict) -> set[str]:
    return {f for dev in state.get("deviations") or [] if isinstance(dev, dict)
            for f in dev.get("files") or [] if isinstance(f, str)}


def _open_gaps(gaps: list[str], state: dict) -> list[str]:
    acc = _accepted(state)
    return [g for g in gaps if not (g.startswith("unplanned: ") and g[len("unplanned: "):] in acc)]


def render_conformance(state: dict, an: dict) -> str:
    acc, gaps = _accepted(state), _open_gaps(an["gaps"], state)
    lines = [f"# Conformance: {state['title']}", "",
             f"Generated by `sdlc.py conformance` at head {an['head'][:8]}. Never edit by hand.", "",
             f"## Acceptance criteria ({an['ac_file']})", "| AC | Test |", "|---|---|"]
    lines += [f"| {ac} | {test or 'none'} |" for ac, test in an["acs"]]
    lines += ["", "## Changed files (outside docs/sdlc)", "| File | Plan row |", "|---|---|"]
    lines += [f"| {f} | {row or ('accepted by user' if f in acc else 'none')} |" for f, row in an["files"]]
    return "\n".join([*lines, "", "## Gaps", *([f"- {g}" for g in gaps] or ["None"])]) + "\n"


def conformance_gate(root: Path, state: dict) -> str | None:
    """Why `approve review` lacks a usable conformance.md, or None."""
    fix = ("regenerate it with `sdlc.py conformance`; for gaps change the code or re-plan, and for unplanned "
           "files `sdlc.py conformance --accept \"<user's words>\"`")
    run = state.get("conformance_run")
    if not isinstance(run, dict) or not (state["_dir"] / CONFORMANCE_FILE).exists():
        return f"conformance.md is missing: run `sdlc.py conformance` ({fix})"
    head = run.get("head")
    if not isinstance(head, str) or not _HEX40.fullmatch(head):
        return f"state.json holds an invalid conformance head: {fix}"
    if code_dirty(root) or git(root, "diff", "--quiet", head, "HEAD", "--", ".", f":!{SDLC_DIR}") is None:
        return f"the code changed since conformance.md was generated at {head[:8]}: {fix}"
    gaps = _open_gaps([g for g in run.get("gaps") or [] if isinstance(g, str)], state)
    if not gaps:
        try:
            gaps = _open_gaps(analyze_conformance(root, state)["gaps"], state)
        except ConformanceError as e:
            return f"conformance can't be checked: {e}"
    if gaps:
        return "conformance has gaps:\n    " + "\n    ".join(gaps) + f"\n  {fix}"
    return None


def cmd_conformance(a) -> None:
    root = _root_or_die()
    s = _feature_or_die(root)
    if a.accept is not None and not a.accept.strip():
        sys.exit("sdlc: --accept needs the user's words, quoted.")
    out_file = s["_dir"] / CONFORMANCE_FILE
    if out_file.is_symlink():
        sys.exit(f"sdlc: {out_file.relative_to(root)} is a symlink; replace it with a regular file first.")
    refresh_remote(root)
    try:
        an = analyze_conformance(root, s)
    except ConformanceError as e:
        sys.exit(f"sdlc: conformance: {e}")
    if a.accept is not None:
        new = [f for f, row in an["files"] if row is None and f not in _accepted(s)]
        if not new:
            sys.exit("sdlc: nothing to accept: no changed file is missing from the plan's Changes table.")
        s.setdefault("deviations", []).append({"files": new, "note": a.accept.strip()})
        s.setdefault("history", []).append({"at": now(), "event": f"accepted {len(new)} files"})
        print("accepted by user, not in the plan: " + ", ".join(new))
    gaps = _open_gaps(an["gaps"], s)
    (s["_dir"] / CONFORMANCE_FILE).write_text(render_conformance(s, an))
    s["conformance_run"] = {"head": an["head"], "gaps": gaps}
    save(s)
    print(f"{(s['_dir'] / CONFORMANCE_FILE).relative_to(root)} written at head {an['head'][:8]}")
    print("Gaps: " + ("None" if not gaps else "\n  " + "\n  ".join(gaps)))


PR_HEADING = "## Council and cost"


def pr_body_lines(state: dict) -> list[str]:
    """The council, conformance and accepted-deviation lines: what `approve ship` compares. Metadata only."""
    out = [f"- mode: {mode_of(state)}"]
    if state.get("ack"):
        out.append(f"- economy ack: {state['ack']}")
    for ph in COUNCIL_PHASES:
        v = (state.get("verdicts") or {}).get(ph)
        if isinstance(v, dict):
            at = f"plan sha256 {str(v.get('sha256'))[:8]}" if ph == "plan" else f"head {str(v.get('head'))[:8]}"
            out.append(f"- {ph} council: {v.get('verdict')}, round {v.get('round')}, {v.get('track')} track, {at}")
    run = state.get("conformance_run")
    if isinstance(run, dict):
        gaps = _open_gaps([g for g in run.get("gaps") or [] if isinstance(g, str)], state)
        what = f"{len(gaps)} gap(s): " + "; ".join(gaps) if gaps else "no gaps"
        out.append(f"- conformance: {what} at head {str(run.get('head'))[:8]}")
    else:
        out.append("- conformance: skipped (economy)" if mode_of(state) == "economy" else "- conformance: not run")
    if _accepted(state):
        out.append("- accepted by user, not in the plan: " + ", ".join(sorted(_accepted(state))))
    return out


def pr_body(root: Path, state: dict) -> str:
    tot = ledger_totals(root, state)
    rows = []
    known = [*((ph, tot["by_phase"].get(ph)) for ph in PHASES), ("total", tot["total"] if tot["total"]["runs"] else None)]
    for name, g in known:
        rows.append(f"| {name} | {g['tokens'] if g else 'null'} | {(g and g['cost_usd']) or 'null'} |")
    return "\n".join([PR_HEADING, "", *pr_body_lines(state), "", "| Phase | Tokens | Cost USD |", "|---|---|---|",
                      *rows])


def pr_ship_check(state: dict, text: str) -> str | None:
    if not re.search(rf"(?m)^{PR_HEADING}\s*$", text):
        return f"pr.md has no '{PR_HEADING}' section: run `sdlc.py pr-body --write`"
    have = {ln.strip() for ln in text.splitlines()}
    stale = [ln for ln in pr_body_lines(state) if ln not in have]
    if stale:
        return "pr.md is out of date, run `sdlc.py pr-body --write`; missing:\n    " + "\n    ".join(stale)
    rest = re.sub(rf"(?ms)^{PR_HEADING}[^\n]*\n.*?(?=^## |\Z)", "", text)
    if not any(ln.strip() and not ln.lstrip().startswith("#") for ln in rest.splitlines()):
        return f"pr.md has no description text outside '{PR_HEADING}': write the PR description first"
    return None


def cmd_pr_body(a) -> None:
    root = _root_or_die()
    s = _feature_or_die(root)
    body = pr_body(root, s)
    if a.write:
        pr_md = s["_dir"] / "pr.md"
        if pr_md.is_symlink():
            sys.exit(f"sdlc: {pr_md.relative_to(root)} is a symlink; replace it with a regular file first.")
        text = pr_md.read_text() if pr_md.exists() else ""
        if not text.strip():
            sys.exit(f"sdlc: {pr_md.relative_to(root)} is missing or blank: write the PR description first, "
                     "then run `sdlc.py pr-body --write` to add the council and cost section.")
        pat = re.compile(rf"(?ms)^{PR_HEADING}[^\n]*\n.*?(?=^## |\Z)")
        text = pat.sub(lambda _: body + "\n\n", text, count=1) if pat.search(text) \
            else text.rstrip("\n") + "\n\n" + body
        pr_md.write_text(text.rstrip("\n") + "\n")
    print(body)


# --------------------------------------------------------------------- cli


def _root_or_die() -> Path:
    root = repo_root(Path.cwd())
    if not root:
        sys.exit("sdlc: not inside a git repository")
    return root


def _feature_or_die(root: Path) -> dict:
    s = active_feature(root)
    if s and s.get("branch") and s["branch"] != current_branch(root):
        sys.exit(f"sdlc: HEAD is detached inside '{s['branch']}'s feature; check out that branch "
                 f"before changing it.")
    if s and s.get("_corrupt"):
        sys.exit(f"sdlc: {s['_dir'].relative_to(root)}/state.json is unreadable (merge conflict?). "
                 f"Ask the user to fix it by hand; code changes stay blocked until then.")
    if s and s.get("_missing"):
        sys.exit(f"sdlc: the feature folder {s['_dir'].relative_to(root)} was deleted from the working "
                 f"tree. Ask the user to restore it: git checkout HEAD -- {s['_dir'].relative_to(root)}")
    if not s:
        sys.exit(f"sdlc: no active feature for branch '{current_branch(root)}'. "
                 f"Start one with `sdlc.py new \"<title>\" --why \"<evidence>\"`.")
    return s


def cmd_new(a) -> None:
    root = _root_or_die()
    why = " ".join(a.why.split())
    if not EVIDENCE_REF.search(why):
        sys.exit("sdlc: --why must cite evidence for the track (file count, risk triggers) as path:line "
                 "or a `command`.")
    ack = ack_or_die(a.ack, a.track, f"{a.title} {why}") if a.mode == "economy" else ""
    slug = a.slug or slugify(a.title)
    branch = current_branch(root)
    base = a.base or (branch if branch in BASE_BRANCHES else default_base(root))
    on_base = not branch or branch in BASE_BRANCHES or branch == base
    if on_base:
        branch = f"feature/{slug}"
        if git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}") is not None:
            sys.exit(f"sdlc: branch {branch} already exists — pick another --slug.")
    else:
        reason = check_branch(root, base)
        if reason:
            sys.exit(f"sdlc: refusing to start on this branch: {reason}")
        if active_feature(root, branch):
            sys.exit(f"sdlc: branch '{branch}' already has an active feature — see `sdlc.py status`.")
    stem = f"{dt.date.today().isoformat()}-{slug}"
    d, n = root / SDLC_DIR / stem, 2
    while d.exists():
        d, n = root / SDLC_DIR / f"{stem}-{n}", n + 1
    if on_base:
        has_origin = bool(git(root, "remote", "get-url", "origin"))
        start: list[str] = []
        if a.base and a.base != current_branch(root):
            if has_origin and not a.no_pull:
                git(root, "fetch", "-q", "origin", a.base, timeout=60)
            ref = _base_ref(root, a.base)
            if not ref:
                sys.exit(f"sdlc: base '{a.base}' not found locally or on origin.")
            start = ["--no-track", ref]
        elif has_origin and not a.no_pull:
            pulled = subprocess.run(["git", "-C", str(root), "pull", "--ff-only", "-q"],
                                    capture_output=True, text=True, timeout=60)
            if pulled.returncode != 0:
                sys.exit(f"sdlc: `git pull --ff-only` on {current_branch(root) or base} failed — "
                         f"sync the base first (or --no-pull when offline):\n"
                         f"{pulled.stderr.strip()}")
        if git(root, "checkout", "-q", "-b", branch, *start) is None:
            sys.exit(f"sdlc: could not create branch {branch}")
    d.mkdir(parents=True)
    if a.track == "full":
        (d / "spec.md").write_text(SPEC_TEMPLATE.format(title=a.title))
    else:
        (d / "plan.md").write_text(PLAN_LITE_TEMPLATE.format(title=a.title))
    state = {"title": a.title, "slug": slug, "track": a.track, "mode": a.mode, "branch": branch, "base": base,
             "created": now(), "approvals": {}, "council": True, "conformance": True,
             "history": [{"at": now(), "event": "created"}, {"at": now(), "event": f"{RATIONALE}{why}"},
                         {"at": now(), "event": f"mode {a.mode}" + (f": ack: {ack}" if ack else "")}],
             "_dir": d}
    if ack:
        state["ack"] = ack
    save(state)
    scaffold_vault(root, state)
    vault_note(state, "progress", f"track {a.track}: {why}")
    save_baseline(root, state)
    set_registry(root, branch, str(d.relative_to(root)))
    print(json.dumps({"dir": str(d.relative_to(root)), "branch": branch, "base": base,
                      "track": a.track, "mode": a.mode, "phase": phase(state)}))


def _status(s: dict, root: Path, merge: bool = False) -> dict:
    gates = {}
    for ph in PHASES:
        a = s.get("approvals", {}).get(ph)
        gates[ph] = "approved" if approval_valid(s, ph) else ("stale" if a else "open")
    why = rationale(s)
    out = {"title": s["title"], "track": s.get("track", "full"), "mode": mode_of(s),
           "dir": str(s["_dir"].relative_to(root)), "branch": s.get("branch"),
           "base": s.get("base"), "phase": phase(s), "gates": gates,
           "evidence": s.get("approvals", {}).get("build", {}).get("evidence"), "rationale": why,
           "progress": vault_tail(s, "progress"), "spend": spend(root, s)}
    if merge and (m := merge_state(root, s)):
        out["merge"] = m
    if not why and out["phase"] != "done":
        out["flags"] = ["no track rationale: record one with `sdlc.py vault note progress \"rationale: ...\"`"]
    return out


def cmd_status(a) -> None:
    root = _root_or_die()
    s = active_feature(root)
    if s and (s.get("_corrupt") or s.get("_missing")):
        _feature_or_die(root)
    if not s:
        print(json.dumps({"active": None, "branch": current_branch(root),
                          "features": [_status(f, root, merge=True) for f in all_features(root)[-5:]]},
                         indent=2))
        return
    print(json.dumps(_status(s, root, merge=True), indent=2))


def cmd_approve(a) -> None:
    root = _root_or_die()
    s = _feature_or_die(root)
    ph = a.phase
    if ph == "spec" and s.get("track") == "lite":
        sys.exit("sdlc: lite track has no spec gate — approve the plan "
                 "(or `sdlc.py track full` to add a spec).")
    cur = phase(s)
    if cur != "done" and PHASES.index(ph) > PHASES.index(cur):
        sys.exit(f"sdlc: cannot approve '{ph}' — '{cur}' is not approved yet.")
    entry: dict = {"at": now(), "note": a.note or ""}
    if ph in ARTIFACT:
        f = s["_dir"] / ARTIFACT[ph]
        if not f.exists() or not f.read_text().strip():
            sys.exit(f"sdlc: {f.relative_to(root)} is missing or empty.")
        if ph in ("spec", "plan"):
            errs = check_diagrams(f, require=diagram_required(s, ph)) + check_content(s, ph)
            if not (a.note or "").strip():
                errs.append("--note is required: quote the user's approval of this exact file")
            why = ph == "plan" and council_on(s, ph) and council_gate(root, s, ph)
            if why:
                errs.append(why)
            if errs:
                sys.exit("sdlc: not ready to approve:\n  " + "\n  ".join(errs))
        if ph == "review" and not re.search(r"(?im)^[#*\s]*verdict\W*pass\b", f.read_text()):
            sys.exit("sdlc: review.md has no 'Verdict: PASS' line — fix findings first.")
        if ph == "review" and council_on(s, ph):
            why = council_gate(root, s, ph)
            if why:
                sys.exit(f"sdlc: not ready to approve: {why}")
            if s["verdicts"]["review"]["verdict"] != "APPROVE" and not (a.note or "").strip():
                sys.exit("sdlc: the review council escalated: --note is required, quoting the user's decision.")
        if ph == "review" and conformance_on(s):
            why = conformance_gate(root, s)
            if why:
                sys.exit(f"sdlc: not ready to approve: {why}")
        entry["sha256"] = sha(f)
    if ph == "build":
        if not a.evidence:
            sys.exit("sdlc: approving build needs --evidence (the test command and its result).")
        entry["evidence"] = a.evidence
    if ph == "ship":
        pr_md = s["_dir"] / "pr.md"
        if not pr_md.exists() or not pr_md.read_text().strip():
            sys.exit(f"sdlc: write {pr_md.relative_to(root)} (the PR description) first.")
        if conformance_on(s) or mode_of(s) == "economy":
            why = pr_ship_check(s, pr_md.read_text())
            if why:
                sys.exit(f"sdlc: {why}")
        if a.pr:
            entry["pr"] = a.pr
    prev = s.get("approvals", {}).get(ph)
    if ph in ARTIFACT and (not prev or prev.get("sha256") != entry.get("sha256")):
        for later in PHASES[PHASES.index(ph) + 1:]:
            s.get("approvals", {}).pop(later, None)  # built/reviewed against the old text
    s.setdefault("approvals", {})[ph] = entry
    s.setdefault("history", []).append({"at": now(), "event": f"approved {ph}"})
    save(s)
    if ph in ("spec", "plan") and approval_valid(s, "spec") and approval_valid(s, "plan"):
        save_baseline(root, s, approved=True)
    if ph == "ship":
        set_registry(root, s["branch"], None)
    print(json.dumps(_status(s, root), indent=2))


def cmd_reopen(a) -> None:
    root = _root_or_die()
    s = _feature_or_die(root)
    if a.phase in ("spec", "plan") and approval_valid(s, "spec") and approval_valid(s, "plan"):
        save_baseline(root, s, approved=False)  # work done under the approval isn't drift
    for ph in PHASES[PHASES.index(a.phase):]:
        s.get("approvals", {}).pop(ph, None)
    s.setdefault("history", []).append({"at": now(), "event": f"reopened {a.phase}: {a.note or ''}"})
    save(s)
    print(json.dumps(_status(s, root), indent=2))


def archive_councils(s: dict, tag: str) -> None:
    for f in (s["_dir"] / f"council-{ph}.md" for ph in COUNCIL_PHASES):
        if f.exists():  # archive, so the next council starts at round 1
            n = 1
            while f.with_name(f"{f.stem}.{tag}.{n}.md").exists():
                n += 1
            f.rename(f.with_name(f"{f.stem}.{tag}.{n}.md"))


def cmd_mode(a) -> None:
    root = _root_or_die()
    s = _feature_or_die(root)
    old = mode_of(s)
    if old == a.mode:
        sys.exit(f"sdlc: already in {a.mode} mode.")
    note = clean_words(a.note, "--note")
    if not note:
        sys.exit("sdlc: switching mode needs --note with the user's words.")
    if a.mode == "economy" and approval_valid(s, "plan"):
        sys.exit("sdlc: the plan is approved, so auto can't drop to economy: the plan council it relied on "
                 "can't be skipped retroactively. Finish in auto.")
    ack = ack_or_die(a.ack, s.get("track", "full"), f"{s['title']} {rationale(s) or ''}") \
        if a.mode == "economy" else clean_words(a.ack, "--ack")
    s["mode"] = a.mode
    if ack:
        s["ack"] = ack
    s.pop("verdicts", None)  # a verdict from the other mode must not carry over
    archive_councils(s, old)
    s.setdefault("history", []).append({"at": now(), "event": f"mode -> {a.mode}: {note}"
                                        + (f"; ack: {ack}" if ack else "")})
    save(s)
    print(json.dumps(_status(s, root), indent=2))


def cmd_track(a) -> None:
    root = _root_or_die()
    s = _feature_or_die(root)
    old = s.get("track", "full")
    if old == a.track:
        sys.exit(f"sdlc: already on the {a.track} track.")
    if old not in TRACKS:
        sys.exit(f"sdlc: state.json has an unknown track '{old}'; ask the user to fix it by hand.")
    was_approved = approval_valid(s, "spec") and approval_valid(s, "plan")
    note = clean_words(a.note, "--note")
    ack = ack_or_die(a.ack, a.track, "") if mode_of(s) == "economy" and a.track == "full" else clean_words(a.ack, "--ack")
    if a.track == "lite":
        if not note:
            sys.exit("sdlc: dropping to lite removes the spec gate — needs --note with the user's words.")
    if was_approved:
        save_baseline(root, s, approved=False)
        for ph in PHASES[PHASES.index("plan"):]:
            s.get("approvals", {}).pop(ph, None)  # the lite plan must carry the ACs and be re-approved
    s["track"] = a.track
    if ack:
        s["ack"] = ack
    s.pop("verdicts", None)  # a council of the other track's size
    archive_councils(s, old)
    if a.track == "full":
        spec = s["_dir"] / "spec.md"
        if not spec.exists():
            spec.write_text(SPEC_TEMPLATE.format(title=s["title"]))
        for ph in PHASES:  # escalating re-opens everything: the spec now leads
            s.get("approvals", {}).pop(ph, None)
    s.setdefault("history", []).append({"at": now(), "event": f"track -> {a.track}: {note}"
                                        + (f"; ack: {ack}" if ack else "")})
    save(s)
    print(json.dumps(_status(s, root), indent=2))


def cmd_check_diagrams(a) -> None:
    if a.files:
        errs = [e for f in a.files for e in check_diagrams(Path(f))]
    else:
        root = _root_or_die()
        s = _feature_or_die(root)
        errs = [e for ph in ("spec", "plan") if (s["_dir"] / ARTIFACT[ph]).exists()
                for e in check_diagrams(s["_dir"] / ARTIFACT[ph], require=diagram_required(s, ph))]
    if errs:
        sys.exit("DIAGRAMS:\n  " + "\n  ".join(errs))
    print("OK: diagrams lint clean" + ("" if shutil.which("mmdc") else " (mmdc not installed: syntax lint only)"))


def cmd_revert_drift(a) -> None:
    """Restore files the drift check reported to their state at the baseline."""
    root = _root_or_die()
    s = _feature_or_die(root)
    if approval_valid(s, "spec") and approval_valid(s, "plan"):
        sys.exit("sdlc: the plan is approved — nothing to revert.")
    drifted, base = set(drift(root, s)), baseline_files(root, s)
    for rel in a.paths:
        rel = str(Path(rel))
        if rel not in drifted:
            sys.exit(f"sdlc: {rel} isn't in the drift list — refusing to touch it.")
    for rel in a.paths:
        rel = str(Path(rel))
        f, h = root / rel, base.get(rel)
        in_head = git(root, "cat-file", "-e", f"HEAD:{rel}") is not None
        if h:  # already dirty at the baseline (maybe the user's): restore that exact content
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(subprocess.run(["git", "-C", str(root), "cat-file", "-p", h],
                                         capture_output=True, check=True).stdout)
            if in_head:
                git(root, "restore", "--staged", "--", rel)  # drop anything staged since
        elif in_head and h is None:  # clean at the baseline: back to HEAD, index included
            git(root, "restore", "--source=HEAD", "--staged", "--worktree", "--", rel)
        else:  # created after the baseline (unstage + delete), or deleted at it (delete)
            if not in_head:
                git(root, "rm", "-q", "--cached", "--ignore-unmatch", "--", rel)
            if f.is_file():
                f.unlink()
        if rel in drift(root, s):
            sys.exit(f"sdlc: {rel} still differs from the baseline after reverting.")
        print(f"reverted {rel}")


def cmd_abandon(a) -> None:
    root = _root_or_die()
    if not (a.note or "").strip():
        sys.exit("sdlc: abandoning a feature needs --note with the user's words.")
    branch = current_branch(root)
    s = active_feature(root)
    if not s:
        sys.exit(f"sdlc: no active feature on '{branch}' to abandon.")
    if s.get("branch") and s["branch"] != branch:
        sys.exit(f"sdlc: that feature belongs to '{s['branch']}'; check it out to abandon it.")
    if s.get("_corrupt"):
        sys.exit(f"sdlc: {s['_dir'].relative_to(root)}/state.json is unreadable; the user must fix "
                 f"or delete it by hand — abandon can't tell which feature it was.")
    set_registry(root, branch, None)
    if s.get("_missing"):
        reg = registry(root)
        reg.setdefault("_abandoned", []).append(str(s["_dir"].relative_to(root)))
        f = _registry_file(root)
        if f:
            f.write_text(json.dumps(reg, indent=2))
    else:
        s["abandoned"] = {"at": now(), "note": a.note}
        save(s)
    if active_feature(root, branch):
        sys.exit("sdlc: abandon didn't take effect — another feature is still active on this branch.")
    print(f"abandoned the SDLC feature on '{branch}'")


def cmd_vault(a) -> None:
    root = _root_or_die()
    s = _feature_or_die(root)
    if a.action == "note":
        print(vault_note(s, a.kind, a.text).relative_to(root))
    elif a.action == "log":
        append_activity(root, s, {"ts": now(), "kind": "event", "phase": phase(s),
                                  "event": " ".join(a.event.split())[:200]})
    elif a.action == "cost":
        print(json.dumps(ledger_totals(root, s), indent=1))
    else:
        for kind in VAULT_FILES:
            f = s["_dir"] / "vault" / f"{kind}.md"
            if f.exists():
                print(f.read_text().rstrip())


def cmd_route(a) -> None:
    root = repo_root(Path.cwd())
    s = (active_feature(root) if root else None) or {}
    track, mode = a.track or s.get("track"), a.mode or mode_of(s)
    if mode == "economy" and a.role in ECONOMY:
        print(json.dumps(ECONOMY[a.role]))
    else:
        print(json.dumps(ROUTES[a.role]["lite" if mode == "economy" else track or "lite"]))


def _write_review_input(root: Path, s: dict, v: dict) -> None:
    ld = ledger_dir(root, s)
    if ld is None:
        sys.exit("sdlc: no local ledger dir (git dir not found), so the review input can't be saved.")
    if v.get("head"):
        span = f"{v['head']}..HEAD"
    else:
        base = s.get("base") or default_base(root)
        ref = _base_ref(root, base)
        if not ref:
            sys.exit(f"sdlc: base '{base}' not found locally or on origin, so there is no diff to save.")
        span = f"{ref}...HEAD"
    out = git(root, "diff", span, "--", ".", f":!{SDLC_DIR}", timeout=30, raw=True)
    if out is None:
        sys.exit(f"sdlc: git diff {span} failed or timed out.")
    d, f = ld / "council", ld / "council" / "review-input.diff"
    try:
        if d.is_symlink():
            raise OSError("is a symlink")
        d.mkdir(parents=True, exist_ok=True)
        os.chmod(d, 0o700)
        fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w") as fh:
            os.fchmod(fh.fileno(), 0o600)
            fh.write(out)
    except OSError as e:
        sys.exit(f"sdlc: can't write {f}: {e}")
    print(f)


def cmd_council(a) -> None:
    root = _root_or_die()
    s = _feature_or_die(root)
    ph, f = a.phase, s["_dir"] / f"council-{a.phase}.md"
    v = (s.get("verdicts") or {}).get(ph) or {}
    snap, plan = None, s["_dir"] / "plan.md"
    if ph == "plan":
        ld = ledger_dir(root, s)
        if ld is None:
            sys.exit("sdlc: no local ledger dir (git dir not found), so the plan council can't be recorded.")
        snap = ld / "council" / "plan.md"
    if a.action == "diff":
        if a.write:
            if ph != "review":
                sys.exit("sdlc: --write is for the review phase: plan seats Read plan.md, "
                         "and plan delta rounds pass `council diff plan` inline.")
            return _write_review_input(root, s, v)
        if not v or ph == "plan" and not snap.exists():
            sys.exit(f"sdlc: no recorded {ph} round to diff against: run `sdlc.py council record {ph}` first.")
        if ph == "review":
            out = git(root, "diff", f"{v['head']}..HEAD", "--", ".", f":!{SDLC_DIR}", timeout=30)
            if out is None:
                sys.exit(f"sdlc: git diff failed or timed out against the recorded head {v['head']}.")
            print(out)
            return
        cur = plan.read_text().splitlines(keepends=True) if plan.exists() else []
        sys.stdout.writelines(difflib.unified_diff(snap.read_text().splitlines(keepends=True), cur,
                                                   f"plan.md (round {v['round']})", "plan.md"))
        return
    track, mode = s.get("track", "full"), mode_of(s)
    if mode == "economy" and ph == "plan":
        sys.exit("sdlc: economy mode has no plan council; `sdlc.py mode auto` brings it back.")
    if a.action == "override":
        if v.get("verdict") != "ESCALATED":
            sys.exit(f"sdlc: the {ph} council verdict is {v.get('verdict') or 'missing'}, not ESCALATED: "
                     f"override is only for the user's decision after an escalation.")
        if not (a.note or "").strip():
            sys.exit("sdlc: override needs --note with the user's words.")
        rnd, errs = {"round": v.get("round"), "verdict": "OVERRIDDEN"}, []
    else:
        if not f.exists():
            sys.exit(f"sdlc: write {f.relative_to(root)} from the round template in {COUNCIL_REF} first.")
        rnd, errs = parse_round(f.read_text(), track, mode)
        if rnd:
            errs += council_proof(root, s, ph, rnd["judge"])
        if rnd and not v and rnd["round"] != 1:
            errs.append(f"the first round must be round 1, not round {rnd['round']}")
        elif rnd and v and rnd["round"] < v.get("round", 0):
            errs.append(f"round {rnd['round']} is below the recorded round {v['round']}: add a new round")
        elif rnd and v.get("verdict") in ("APPROVE", "OVERRIDDEN") and rnd["round"] > v["round"] + 1:
            errs.append(f"the council said {v['verdict']} at round {v['round']}, so the round must be round "
                        f"{v['round']} or {v['round'] + 1}")
        elif rnd and v.get("verdict") == "REVISE" and rnd["round"] != v["round"] + 1:
            errs.append(f"the council said REVISE at round {v['round']}, so the next round must be round "
                        f"{v['round'] + 1}")
        elif rnd and v.get("verdict") == "ESCALATED":
            errs.append(f"the {ph} council escalated: the user decides, then `sdlc.py council override {ph} "
                        f"--note \"<their words>\"`")
    if ph == "plan" and not plan.exists():
        errs.append("plan.md is missing")
    if ph == "review" and code_dirty(root):
        errs.append(f"uncommitted changes outside {SDLC_DIR}: commit the code the council reviewed first")
    if errs:
        sys.exit("sdlc: council round not accepted:\n  " + "\n  ".join(errs))
    entry = {"round": rnd["round"], "verdict": rnd["verdict"], "track": track, "mode": mode, "at": now()}
    if a.action == "override":
        entry["note"] = a.note.strip()
    if ph == "plan":
        entry["sha256"] = sha(plan)
        snap.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(plan, snap)
    else:
        entry["head"] = git(root, "rev-parse", "HEAD")
    s.setdefault("verdicts", {})[ph] = entry
    s.setdefault("history", []).append({"at": now(), "event": f"council {ph}: {rnd['verdict']} (round {rnd['round']})"
                                        + (f": {entry['note']}" if "note" in entry else "")})
    save(s)
    print(json.dumps({"phase": ph, **entry}))


def cmd_check_branch(a) -> None:
    root = _root_or_die()
    s = active_feature(root)
    reason = check_branch(root, a.base or (s or {}).get("base"))
    if reason:
        sys.exit(f"STALE: {reason}")
    print(f"OK: '{current_branch(root)}' is a fresh feature branch")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="sdlc.py", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new", help="start a feature (creates branch + docs/sdlc dir)")
    n.add_argument("title")
    n.add_argument("--slug")
    n.add_argument("--base")
    n.add_argument("--track", choices=TRACKS, default="lite")
    n.add_argument("--mode", choices=MODES, required=True, help="economy: cheap and fast; auto: full councils, chained")
    n.add_argument("--ack", help="the user's OK for economy on the full track or risky work")
    n.add_argument("--no-pull", action="store_true", help="skip `git pull --ff-only` of the base")
    n.add_argument("--why", required=True, help="track rationale with evidence (path:line or `command`)")
    tr = sub.add_parser("track", help="switch the active feature between lite and full")
    tr.add_argument("track", choices=TRACKS)
    tr.add_argument("--note", help="the user's words (required to drop to lite)")
    tr.add_argument("--ack", help="the user's OK for an economy feature moving to full")
    mo = sub.add_parser("mode", help="switch the active feature between economy and auto")
    mo.add_argument("mode", choices=MODES)
    mo.add_argument("--note", help="the user's words (required)")
    mo.add_argument("--ack", help="the user's OK for economy on the full track or risky work")
    sub.add_parser("status", help="show the active feature for this branch")
    ap = sub.add_parser("approve", help="record a gate approval")
    ap.add_argument("phase", choices=PHASES)
    ap.add_argument("--note", help="who approved / what was said")
    ap.add_argument("--evidence", help="build: test command + result")
    ap.add_argument("--pr", help="ship: PR URL, if the user already opened one")
    ro = sub.add_parser("reopen", help="clear a gate and every later one")
    ro.add_argument("phase", choices=PHASES)
    ro.add_argument("--note")
    rd = sub.add_parser("revert-drift", help="restore files reported as unapproved changes")
    rd.add_argument("paths", nargs="+")
    ab = sub.add_parser("abandon", help="drop this branch's feature (user's words required)")
    ab.add_argument("--note")
    cd = sub.add_parser("check-diagrams", help="lint mermaid diagrams (active spec/plan, or given files)")
    cd.add_argument("files", nargs="*")
    cb = sub.add_parser("check-branch", help="exit non-zero if this branch is stale/base")
    cb.add_argument("--base")
    v = sub.add_parser("vault", help="the feature's context vault and activity ledger")
    vs = v.add_subparsers(dest="action", required=True)
    vn = vs.add_parser("note", help="append a timestamped bullet to vault/<kind>.md")
    vn.add_argument("kind", choices=list(VAULT_FILES))
    vn.add_argument("text")
    vs.add_parser("log", help="append an event to the local activity ledger").add_argument("event")
    vs.add_parser("show", help="print the vault notes")
    vs.add_parser("cost", help="ledger totals: overall, per phase and per agent")
    cf = sub.add_parser("conformance", help="map ACs to tests and changed files to the plan; write conformance.md")
    cf.add_argument("--accept", metavar="WORDS", help="waive the files the plan never mentioned, with the user's words")
    pb = sub.add_parser("pr-body", help="print the '## Council and cost' section of the PR body")
    pb.add_argument("--write", action="store_true", help="put it into pr.md (replace or append; pr.md must already hold the description)")
    rt = sub.add_parser("route", help="print {agent, model, effort, max_turns} for a role")
    rt.add_argument("role", choices=list(ROUTES))
    rt.add_argument("--track", choices=TRACKS, help="default: the active feature's track, else lite")
    rt.add_argument("--mode", choices=MODES, help="default: the active feature's mode, else auto")
    co = sub.add_parser("council", help="validate a council round and record its verdict")
    cs = co.add_subparsers(dest="action", required=True)
    cs.add_parser("record", help="check the latest round of council-<phase>.md and store the verdict") \
        .add_argument("phase", choices=COUNCIL_PHASES)
    cd = cs.add_parser("diff", help="what changed since the last recorded round, for a delta re-review")
    cd.add_argument("phase", choices=COUNCIL_PHASES)
    cd.add_argument("--write", action="store_true",
                    help="review only: save the diff for the seats to Read and print its path")
    ov = cs.add_parser("override", help="after ESCALATED: record the user's decision for the current subject")
    ov.add_argument("phase", choices=COUNCIL_PHASES)
    ov.add_argument("--note", help="the user's words (required)")
    a = p.parse_args(argv)
    {"new": cmd_new, "status": cmd_status, "approve": cmd_approve,
     "reopen": cmd_reopen, "track": cmd_track, "mode": cmd_mode, "revert-drift": cmd_revert_drift, "abandon": cmd_abandon,
     "check-diagrams": cmd_check_diagrams, "check-branch": cmd_check_branch, "vault": cmd_vault,
     "route": cmd_route, "council": cmd_council, "conformance": cmd_conformance,
     "pr-body": cmd_pr_body}[a.cmd](a)


if __name__ == "__main__":
    main()
