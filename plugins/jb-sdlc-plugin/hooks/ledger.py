#!/usr/bin/env python3
"""SubagentStop / Stop hook for jb-sdlc-plugin: the activity and cost ledger.

SubagentStop  one record per subagent run, from agent_transcript_path (byte-offset mark per transcript,
              so a resumed agent's earlier messages aren't recounted; only the newest KEEP_AGENTS marks
              are kept, so an agent pruned after 50 others and then resumed is counted again in full)
Stop          one record for the coordinator's usage since the last Stop, from transcript_path
              (byte-offset mark per session; only messages on the feature's branch after it was created)

Records are tagged with the phase at the time the hook ran (turn end).

Records go to <git-common-dir>/sdlc-vault/<feature>/activity.jsonl and hold only the KEYS below:
metadata, never prompts or output text. Usage is summed once per message.id, because one API
response spans several transcript lines that repeat the same usage. Always exits 0.
"""
from __future__ import annotations

import datetime as dt
import fcntl
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import sdlc  # noqa: E402

KEYS = ("ts", "kind", "phase", "agent", "model", "duration_s", "status", *sdlc.TOKEN_KEYS, "cost_usd")
MARKS = "marks.json"
KEEP_IDS = 200
KEEP_AGENTS = 50


def _ts(value) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.astimezone()


def read_lines(path: Path, offset: int = 0) -> tuple[list[dict], int]:
    with path.open("rb") as f:
        f.seek(offset)
        data = f.read()
    end = data.rfind(b"\n") + 1  # a half-written last line waits for the next Stop
    out = []
    for ln in data[:end].splitlines():
        try:
            e = json.loads(ln)
        except ValueError:
            continue
        if isinstance(e, dict):
            out.append(e)
    return out, offset + end


def summarize(lines: list[dict], seen: dict, since: dt.datetime | None = None, main: bool = False,
              branch: str | None = None) -> dict:
    stamps, msgs = [], []
    for e in lines:
        if main and e.get("isSidechain") or branch and e.get("gitBranch") != branch:
            continue
        t = _ts(e.get("timestamp"))
        if since and (t is None or t < since):
            continue
        if t:
            stamps.append(t)
        m = e.get("message")
        if e.get("type") != "assistant" or not isinstance(m, dict):
            continue
        mid = m.get("id")
        if mid in seen:
            continue
        if mid:
            seen[mid] = None
        msgs.append(m)
    uses = [m["usage"] for m in msgs if isinstance(m.get("usage"), dict)]
    tokens = {}
    for k in sdlc.TOKEN_KEYS:
        vals = [u[k] for u in uses if isinstance(u.get(k), int)]
        tokens[k] = sum(vals) if vals else None
    models = [m["model"] for m in msgs if isinstance(m.get("model"), str)]
    cost = sdlc.cost_usd(msgs, sdlc.load_config().get("price_per_mtok") or {})
    return {"messages": len(msgs), "model": max(models, key=models.count) if models else None,
            "duration_s": round((max(stamps) - min(stamps)).total_seconds()) if stamps else None,
            **tokens, "cost_usd": None if cost is None else str(cost)}


def record(root: Path, feat: dict, kind: str, agent, status: str, s: dict) -> None:
    rec = {**s, "ts": sdlc.now(), "kind": kind, "phase": sdlc.phase(feat), "agent": agent, "status": status}
    sdlc.append_activity(root, feat, {k: rec.get(k) for k in KEYS})


def delta(d: Path, key: str, path: Path, since: dt.datetime | None = None, **kw) -> dict:
    """Usage in `path` since its mark under `key` in marks.json, advancing the mark."""
    d.mkdir(parents=True, exist_ok=True)
    with (d / "marks.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # parallel seats' SubagentStop hooks would drop each other's marks
        return _delta(d, key, path, since, **kw)


def _delta(d: Path, key: str, path: Path, since: dt.datetime | None, **kw) -> dict:
    try:
        marks = json.loads((d / MARKS).read_text())
    except (OSError, ValueError):
        marks = {}
    marks = marks if isinstance(marks, dict) else {}
    mark = marks.get(key) if isinstance(marks.get(key), dict) else {}
    offset = mark.get("offset", 0) if isinstance(mark.get("offset"), int) else 0
    hw = _ts(mark.get("hw")) if mark.get("hw") else None
    if offset > path.stat().st_size:
        # replaced or truncated: kept ids cover only the last KEEP_IDS, so also skip lines up to the high water
        offset = 0
        if hw:
            since = max(since, hw + dt.timedelta(microseconds=1)) if since else hw + dt.timedelta(microseconds=1)
    lines, offset = read_lines(path, offset)
    seen = dict.fromkeys(mark.get("ids") or [])
    s = summarize(lines, seen, since, **kw)
    hw = max([t for e in lines if (t := _ts(e.get("timestamp")))] + ([hw] if hw else []), default=None)
    marks.pop(key, None)  # re-insert, so key order is recency order
    marks[key] = {"offset": offset, "ids": list(seen)[-KEEP_IDS:], "hw": hw.isoformat() if hw else None}
    for k in [k for k in marks if k.startswith("agent:")][:-KEEP_AGENTS]:
        del marks[k]
    tmp = d / f"{MARKS}.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(marks))
    os.replace(tmp, d / MARKS)
    return s


def on_subagent(root: Path, feat: dict, event: dict) -> None:
    p, d = event.get("agent_transcript_path"), sdlc.ledger_dir(root, feat)
    if not d:
        return
    s, status = summarize([], {}), "no_transcript"
    if isinstance(p, str) and p:
        path = Path(p).expanduser()
        try:
            s, status = delta(d, f"agent:{path}", path), "ok"
        except OSError:
            pass
    agent = event.get("agent_type")
    record(root, feat, "agent", agent if isinstance(agent, str) else None, status, s)


def on_stop(root: Path, feat: dict, event: dict) -> None:
    p, sid = event.get("transcript_path"), str(event.get("session_id") or "")
    d = sdlc.ledger_dir(root, feat)
    if not p or not d:
        return
    s = delta(d, sid, Path(p).expanduser(), _ts(feat.get("created")), main=True, branch=feat.get("branch"))
    if s["messages"]:
        record(root, feat, "coordinator", "coordinator", "ok", s)


def main() -> None:
    try:
        event = json.loads(sys.stdin.read())
    except ValueError:
        return
    if not isinstance(event, dict):
        return
    root = sdlc.repo_root(event.get("cwd") or Path.cwd())
    feat = sdlc.active_feature(root) if root else None
    if not feat or feat.get("_corrupt") or feat.get("_missing"):
        return
    if event.get("hook_event_name") == "SubagentStop" or "agent_transcript_path" in event:
        on_subagent(root, feat, event)
    elif event.get("transcript_path"):
        on_stop(root, feat, event)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # a ledger failure must never block the session
        print(f"sdlc ledger: {e}", file=sys.stderr)
    sys.exit(0)
