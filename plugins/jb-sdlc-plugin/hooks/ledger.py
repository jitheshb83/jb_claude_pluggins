#!/usr/bin/env python3
"""SubagentStop / Stop hook for jb-sdlc-plugin: the activity and cost ledger.

SubagentStop  one record per subagent run, from agent_transcript_path
Stop          one record for the coordinator's usage since the last Stop, from transcript_path
              (byte-offset mark per session; only messages after the feature was created)

Records go to <git-common-dir>/sdlc-vault/<feature>/activity.jsonl and hold only the KEYS below:
metadata, never prompts or output text. Usage is summed once per message.id, because one API
response spans several transcript lines that repeat the same usage. Always exits 0.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import sdlc  # noqa: E402

KEYS = ("ts", "kind", "phase", "agent", "model", "duration_s", "status", *sdlc.TOKEN_KEYS, "cost_usd")
MARKS = "marks.json"
KEEP_IDS = 200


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


def summarize(lines: list[dict], seen: dict, since: dt.datetime | None = None, main: bool = False) -> dict:
    stamps, msgs = [], []
    for e in lines:
        if main and e.get("isSidechain"):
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


def on_subagent(root: Path, feat: dict, event: dict) -> None:
    p = event.get("agent_transcript_path")
    try:
        lines, _ = read_lines(Path(p)) if p else ([], 0)
        status = "ok"
    except OSError:
        lines, status = [], "no_transcript"
    agent = event.get("agent_type")
    record(root, feat, "agent", agent if isinstance(agent, str) else None, status, summarize(lines, {}))


def on_stop(root: Path, feat: dict, event: dict) -> None:
    p, sid = event.get("transcript_path"), str(event.get("session_id") or "")
    d = sdlc.ledger_dir(root, feat)
    if not p or not d:
        return
    marks_file = d / MARKS
    try:
        marks = json.loads(marks_file.read_text())
    except (OSError, ValueError):
        marks = {}
    mark = marks.get(sid) if isinstance(marks, dict) and isinstance(marks.get(sid), dict) else {}
    offset = mark.get("offset", 0) if isinstance(mark.get("offset"), int) else 0
    path = Path(p)
    if offset > path.stat().st_size:
        offset = 0  # the transcript was replaced
    lines, offset = read_lines(path, offset)
    seen = dict.fromkeys(mark.get("ids") or [])
    s = summarize(lines, seen, since=_ts(feat.get("created")), main=True)
    if s["messages"]:
        record(root, feat, "coordinator", "coordinator", "ok", s)
    marks = marks if isinstance(marks, dict) else {}
    marks[sid] = {"offset": offset, "ids": list(seen)[-KEEP_IDS:]}
    d.mkdir(parents=True, exist_ok=True)
    marks_file.write_text(json.dumps(marks))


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
