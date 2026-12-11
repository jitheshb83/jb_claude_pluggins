"""Vault, ledger, routing and budget tests. Transcripts here are synthetic fixtures."""
import json
import shutil
import subprocess
import sys
import unittest
from unittest import mock
from pathlib import Path

from test_sdlc import CLI, ENV, GOOD_PLAN, PLUGIN, Repo, cli, council_fixture, gate, sh

sys.path.insert(0, str(PLUGIN / "scripts"))
import sdlc  # noqa: E402


def raw_new(repo, *args):
    return sh(repo, sys.executable, str(CLI), "new", *args, check=False)


class WhyTest(Repo):
    def test_new_requires_why(self):
        r = raw_new(self.repo, "Thing")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--why", r.stderr)

    def test_why_needs_evidence_ref(self):
        r = raw_new(self.repo, "Thing", "--why", "feels small")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("evidence", r.stderr)
        cli(self.repo, "new", "Thing", "--why", "app.py:1 one file, no money math")
        d = self.feature_dir()
        state = json.loads((d / "state.json").read_text())
        self.assertIn("rationale: app.py:1 one file, no money math", [h["event"] for h in state["history"]])
        self.assertIn("app.py:1 one file, no money math", (d / "vault" / "progress.md").read_text())
        self.assertEqual(self.status()["rationale"], "app.py:1 one file, no money math")

    def test_status_flags_missing_rationale(self):
        cli(self.repo, "new", "Legacy")
        d = self.feature_dir()
        state = json.loads((d / "state.json").read_text())
        state["history"] = [h for h in state["history"] if not h["event"].startswith("rationale")]
        sdlc.save({**state, "_dir": d})
        st = self.status()
        self.assertIsNone(st["rationale"])
        self.assertTrue(any("rationale" in f for f in st["flags"]))


class VaultTest(Repo):
    def setUp(self):
        super().setUp()
        cli(self.repo, "new", "Thing")
        self.d = self.feature_dir()
        self.ledger = self.repo / ".git" / "sdlc-vault" / self.d.name

    def test_new_scaffolds_vault(self):
        for kind in ("context", "decisions", "progress"):
            self.assertTrue((self.d / "vault" / f"{kind}.md").is_file(), kind)
        self.assertTrue(self.ledger.is_dir())

    def test_note_appends_bullet(self):
        cli(self.repo, "vault", "note", "decisions", "currency? -> NOK only")
        lines = (self.d / "vault" / "decisions.md").read_text().splitlines()
        self.assertRegex(lines[-1], r"^- \d{4}-\d\d-\d\dT\S+ currency\? -> NOK only$")
        self.assertNotEqual(cli(self.repo, "vault", "note", "secrets", "x", check=False).returncode, 0)
        cli(self.repo, "vault", "log", "build started")
        rec = json.loads((self.ledger / "activity.jsonl").read_text().splitlines()[-1])
        self.assertEqual((rec["kind"], rec["event"], rec["phase"]), ("event", "build started", "plan"))
        self.assertIn("currency? -> NOK only", cli(self.repo, "vault", "show").stdout)

    def test_note_creates_vault_for_legacy_feature(self):
        shutil.rmtree(self.d / "vault")
        cli(self.repo, "vault", "note", "context", "scout: app.py:1 holds x")
        self.assertIn("app.py:1 holds x", (self.d / "vault" / "context.md").read_text())

    def test_gate_refuses_vault_edit(self):
        for p in (self.d / "vault" / "progress.md", self.ledger / "activity.jsonl"):
            r = gate(self.repo, "Write", {"file_path": str(p), "content": "x"})
            self.assertEqual(r.returncode, 2, p)
            self.assertIn("sdlc.py vault", r.stderr)

    def test_gate_refuses_vault_edit_any_case(self):
        p = self.repo / ".git" / "SDLC-VAULT" / self.d.name / "marks.json"
        self.assertEqual(gate(self.repo, "Write", {"file_path": str(p), "content": "{}"}).returncode, 2)


class RouteTest(Repo):
    def route(self, *args):
        return json.loads(cli(self.repo, "route", *args).stdout)

    def test_route_by_track(self):
        self.assertEqual(self.route("judge", "--track", "full"),
                         {"agent": "sdlc-judge", "model": "opus", "effort": "medium", "max_turns": 20})
        self.assertEqual(self.route("judge", "--track", "lite")["model"], "sonnet")
        self.assertEqual(self.route("scout")["model"], "haiku")
        cli(self.repo, "new", "Big", "--track", "full")
        self.assertEqual(self.route("judge")["model"], "opus")
        self.assertNotEqual(cli(self.repo, "route", "wizard", check=False).returncode, 0)

    def test_opus_only_full_judge_medium(self):
        for role, tracks in sdlc.ROUTES.items():
            self.assertEqual(set(tracks), set(sdlc.TRACKS), role)
            for track, r in tracks.items():
                self.assertEqual(r["model"] == "opus", (role, track) == ("judge", "full"), (role, track))
                if r["model"] == "opus":
                    self.assertEqual(r["effort"], "medium")
        self.assertTrue({"scout", "builder", "reviewer", "seat", "judge", "conformance"} <= set(sdlc.ROUTES))

    def test_aliases_only(self):
        for role, tracks in sdlc.ROUTES.items():
            for r in tracks.values():
                self.assertIn(r["model"], ("haiku", "sonnet", "opus"), role)

    def test_frontmatter_matches_routes(self):
        for role in ("scout", "builder", "reviewer", "seat", "judge"):
            text = (PLUGIN / "agents" / f"sdlc-{role}.md").read_text().split("---")[1]
            fm = dict(ln.split(": ", 1) for ln in text.strip().splitlines() if ": " in ln)
            r = sdlc.ROUTES[role]["lite"]
            self.assertEqual((fm["name"], fm["model"], fm["effort"], int(fm["maxTurns"])),
                             (r["agent"], r["model"], r["effort"], r["max_turns"]), role)


LEDGER = PLUGIN / "hooks" / "ledger.py"
BEFORE, AFTER = "2000-01-01T00:00:00Z", "2999-01-01T00:00:"


def usage(i, o, cw=0, cr=0):
    return {"input_tokens": i, "output_tokens": o, "cache_creation_input_tokens": cw, "cache_read_input_tokens": cr}


def turn(mid, use=None, ts=AFTER + "00Z", model="claude-haiku-test", side=False, text="SECRET-TEXT",
         branch="feature/thing"):
    msg = {"id": mid, "model": model, "role": "assistant", "content": [{"type": "text", "text": text}]}
    if use is not None:
        msg["usage"] = use
    return {"type": "assistant", "timestamp": ts, "isSidechain": side, "gitBranch": branch, "message": msg}


class LedgerBase(Repo):
    def setUp(self):
        super().setUp()
        cli(self.repo, "new", "Thing")
        self.d = self.feature_dir()
        self.activity = self.repo / ".git" / "sdlc-vault" / self.d.name / "activity.jsonl"
        self.config = Path(self.tmp.name) / "sdlc.json"
        self.env = {**ENV, "SDLC_CONFIG": str(self.config)}

    def transcript(self, name, lines, mode="w"):
        p = Path(self.tmp.name) / name
        with p.open(mode) as f:
            f.writelines(json.dumps(ln) + "\n" for ln in lines)
        return p

    def hook(self, event, cwd=None):
        event = {"session_id": "s1", "cwd": str(cwd or self.repo), **event}
        return subprocess.run([sys.executable, str(LEDGER)], input=json.dumps(event), env=self.env,
                              capture_output=True, text=True)

    def subagent(self, lines, agent="sdlc-scout", **extra):
        p = self.transcript(f"{agent}.jsonl", lines)
        r = self.hook({"hook_event_name": "SubagentStop", "agent_type": agent,
                       "agent_transcript_path": str(p), **extra})
        self.assertEqual(r.returncode, 0, r.stderr)

    def stop(self, path):
        self.assertEqual(self.hook({"hook_event_name": "Stop", "transcript_path": str(path)}).returncode, 0)

    def records(self):
        return [json.loads(ln) for ln in self.activity.read_text().splitlines()] if self.activity.exists() else []


class LedgerTest(LedgerBase):
    def test_subagent_record_dedups_by_message_id(self):
        self.subagent([{"type": "user", "timestamp": AFTER + "00Z", "message": {"content": "go"}},
                       *[turn("m1", usage(10, 5, 100, 1000)) for _ in range(3)],
                       *[turn("m2", usage(1, 2, 0, 50), ts=AFTER + "30Z") for _ in range(2)]])
        [rec] = self.records()
        self.assertEqual({k: rec[k] for k in ("kind", "agent", "phase", "model", "duration_s", "status")},
                         {"kind": "agent", "agent": "sdlc-scout", "phase": "plan", "model": "claude-haiku-test",
                          "duration_s": 30, "status": "ok"})
        self.assertEqual([rec[k] for k in sdlc.TOKEN_KEYS], [11, 7, 100, 1050])

    def test_missing_usage_is_null(self):
        self.subagent([turn("m1"), turn("m2")])
        [rec] = self.records()
        self.assertEqual([rec[k] for k in (*sdlc.TOKEN_KEYS, "cost_usd")], [None] * 5)

    def test_prompt_text_never_stored(self):
        self.subagent([turn("m1", usage(1, 1))], prompt="SECRET-PROMPT", last_assistant_message="SECRET-OUT")
        raw = self.activity.read_text()
        for secret in ("SECRET-PROMPT", "SECRET-OUT", "SECRET-TEXT"):
            self.assertNotIn(secret, raw)
        self.assertEqual(set(self.records()[0]), set(ledger_keys()))

    def test_coordinator_delta_uses_mark_and_created(self):
        main = self.transcript("main.jsonl", [turn("m0", usage(1000, 1000), ts=BEFORE),
                                              turn("m9", usage(500, 500), side=True),
                                              turn("m1", usage(10, 1), model="claude-sonnet-test")])
        stop = {"hook_event_name": "Stop", "transcript_path": str(main)}
        self.hook(stop)
        self.hook(stop)
        self.transcript("main.jsonl", [turn("m1", usage(10, 1)), turn("m2", usage(20, 2), ts=AFTER + "09Z")], "a")
        self.hook(stop)
        recs = self.records()
        self.assertEqual([(r["kind"], r["agent"], r["input_tokens"], r["output_tokens"]) for r in recs],
                         [("coordinator", "coordinator", 10, 1), ("coordinator", "coordinator", 20, 2)])
        self.assertEqual(recs[0]["model"], "claude-sonnet-test")

    def test_branch_switch_away_and_back_does_not_recount(self):
        main = self.transcript("main.jsonl", [turn("m1", usage(10, 1))])
        self.stop(main)
        self.transcript("main.jsonl", [turn("m2", usage(500, 500), ts=AFTER + "05Z", branch="main"),
                                       turn("m3", usage(20, 2), ts=AFTER + "09Z")], "a")
        self.stop(main)
        self.assertEqual([(r["input_tokens"], r["output_tokens"]) for r in self.records()], [(10, 1), (20, 2)])

    def test_resumed_subagent_counts_each_message_once(self):
        p = self.transcript("agent.jsonl", [turn("m1", usage(10, 1))])
        event = {"hook_event_name": "SubagentStop", "agent_type": "sdlc-scout", "agent_transcript_path": str(p)}
        self.hook(event)
        self.transcript("agent.jsonl", [turn("m1", usage(10, 1)), turn("m2", usage(20, 2), ts=AFTER + "09Z")], "a")
        self.hook(event)
        self.assertEqual([(r["input_tokens"], r["output_tokens"]) for r in self.records()], [(10, 1), (20, 2)])

    def test_subagent_without_transcript_path(self):
        self.hook({"hook_event_name": "SubagentStop", "agent_type": "sdlc-scout"})
        self.assertEqual(self.records()[0]["status"], "no_transcript")
        home = Path(self.tmp.name) / "home"
        home.mkdir()
        (home / "a.jsonl").write_text(json.dumps(turn("m1", usage(3, 1))) + "\n")
        self.env["HOME"] = str(home)
        self.hook({"hook_event_name": "SubagentStop", "agent_type": "x", "agent_transcript_path": "~/a.jsonl"})
        self.assertEqual((self.records()[1]["status"], self.records()[1]["input_tokens"]), ("ok", 3))

    def test_half_written_last_line_waits(self):
        main = self.transcript("main.jsonl", [turn("m1", usage(10, 1))])
        line = json.dumps(turn("m2", usage(20, 2), ts=AFTER + "09Z"))
        with main.open("a") as f:
            f.write(line[:30])
        self.stop(main)
        with main.open("a") as f:
            f.write(line[30:] + "\n")
        self.stop(main)
        self.assertEqual([r["input_tokens"] for r in self.records()], [10, 20])
        self.assertEqual(sorted(f.name for f in self.activity.parent.iterdir()),
                         ["activity.jsonl", "marks.json", "marks.lock"])

    def test_truncated_transcript_counts_only_past_high_water(self):
        ts = [f"2999-01-01T00:{i // 60:02d}:{i % 60:02d}Z" for i in range(300)]
        lines = [turn(f"m{i}", usage(1, 0), ts=ts[i]) for i in range(205)]
        main = self.transcript("main.jsonl", lines)
        self.stop(main)
        self.transcript("main.jsonl", [*lines[:3], turn("new", usage(7, 0), ts=ts[299])])
        self.stop(main)
        self.assertEqual([r["input_tokens"] for r in self.records()], [205, 7])

    def test_cost_null_without_prices(self):
        self.subagent([turn("m1", usage(10, 5))])
        self.assertIsNone(self.records()[0]["cost_usd"])

    def test_cost_from_prices(self):
        self.config.write_text(json.dumps({"price_per_mtok": {"haiku": {
            "input": 1, "output": 5, "cache_creation": 1.25, "cache_read": 0.1}}}))
        self.subagent([turn("m1", usage(1_000_000, 200_000, 0, 1_000_000))])
        self.assertEqual(self.records()[0]["cost_usd"], "2.100000")
        self.subagent([turn("m2", usage(1, 1), model="claude-opus-test")])
        self.assertIsNone(self.records()[1]["cost_usd"])

    def test_cost_skips_zero_usage_and_matches_configured_key(self):
        self.config.write_text(json.dumps({"price_per_mtok": {"Fable": {
            "input": 1, "output": 5, "cache_creation": 1, "cache_read": 1}}}))
        self.subagent([turn("m1", usage(1_000_000, 0), model="claude-fable-test"),
                       turn("m2", usage(0, 0), model="<synthetic>")])
        self.assertEqual(self.records()[0]["cost_usd"], "1.000000")
        self.subagent([turn("m3", usage(1, 0), model="claude-unpriced-test")])
        self.assertIsNone(self.records()[1]["cost_usd"])

    def test_vault_cost_totals(self):
        self.subagent([turn("m1", usage(10, 5))])
        self.subagent([turn("m2", usage(20, 5, 0, 100), model="claude-sonnet-test")], agent="sdlc-builder")
        cli(self.repo, "vault", "log", "note only")
        out = json.loads(sh(self.repo, sys.executable, str(CLI), "vault", "cost").stdout)
        self.assertEqual((out["total"]["runs"], out["total"]["tokens"], out["total"]["cost_usd"]), (2, 140, None))
        self.assertEqual((out["total"]["budget_tokens_used"], out["total"]["cache_read_input_tokens"]), (40, 100))
        self.assertEqual(out["by_agent"]["sdlc-builder"]["tokens"], 125)
        self.assertEqual(out["by_phase"]["plan"]["runs"], 2)

    def test_no_active_feature_noop(self):
        other = Path(self.tmp.name) / "other"
        sh(Path(self.tmp.name), "git", "init", "-q", "-b", "main", str(other))
        p = self.transcript("x.jsonl", [turn("m1", usage(1, 1))])
        r = self.hook({"hook_event_name": "SubagentStop", "agent_type": "x", "agent_transcript_path": str(p)}, other)
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertFalse((other / ".git" / "sdlc-vault").exists())
        r = subprocess.run([sys.executable, str(LEDGER)], input="not json", env=self.env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)


class BudgetTest(LedgerBase):
    def spawn(self):
        r = gate(self.repo, "Agent", {"subagent_type": "sdlc-scout", "prompt": "find x"}, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else None

    def test_agent_asks_when_over_budget(self):
        self.config.write_text(json.dumps({"budget_tokens": {"lite": 100, "full": 10_000}}))
        self.subagent([turn("m1", usage(100, 50))])
        out = self.spawn()
        self.assertEqual(out["permissionDecision"], "ask")
        self.assertIn("spent 150 of 100 tokens", out["permissionDecisionReason"])
        self.config.write_text(json.dumps({"budget_usd": {"lite": 0.5}, "price_per_mtok": {
            "haiku": {"input": 1, "output": 5, "cache_creation": 1, "cache_read": 1}}}))
        self.subagent([turn("m2", usage(1_000_000, 0))], agent="sdlc-reviewer")
        self.assertIn("spent $1.000000 of $0.5", self.spawn()["permissionDecisionReason"])

    def test_agent_allowed_under_budget(self):
        self.config.write_text(json.dumps({"budget_tokens": {"lite": 1000}, "budget_usd": {"lite": 9}}))
        self.subagent([turn("m1", usage(100, 50))])
        self.assertIsNone(self.spawn())

    def test_cache_reads_not_budgeted(self):
        self.config.write_text(json.dumps({"budget_tokens": {"lite": 1000}}))
        self.subagent([turn("m1", usage(100, 50, 10, 100_000))])
        self.assertIsNone(self.spawn())

    def test_no_config_never_blocks(self):
        self.subagent([turn("m1", usage(10**9, 10**9))])
        self.assertIsNone(self.spawn())
        self.config.write_text("{not json")
        self.assertIsNone(self.spawn())


class StatusTest(LedgerBase):
    def status_with(self, config):
        r = subprocess.run([sys.executable, str(CLI), "status"], cwd=self.repo, capture_output=True, text=True,
                           env={**ENV, "SDLC_CONFIG": str(config)}, check=True)
        return json.loads(r.stdout)

    def test_status_shows_spend_and_budget(self):
        self.config.write_text(json.dumps({"budget_tokens": {"lite": 1000}, "budget_usd": {"lite": 5},
                                           "price_per_mtok": {"haiku": {"input": 1, "output": 5}}}))
        self.subagent([turn("m1", usage(100, 50))])
        cli(self.repo, "vault", "note", "progress", "plan drafted")
        st = self.status_with(self.config)
        self.assertEqual(st["spend"], {"tokens": 150, **dict(zip(sdlc.TOKEN_KEYS, (100, 50, 0, 0))),
                                       "budget_tokens_used": 150, "cost_usd": "0.000350", "budget_tokens": 1000,
                                       "tokens_left": 850, "budget_usd": "5", "usd_left": "4.999650"})
        self.assertEqual(len(st["progress"]), 2)
        self.assertTrue(st["progress"][-1].endswith("plan drafted"))
        self.assertTrue(st["rationale"])
        st = self.status_with(self.config.with_name("missing.json"))
        self.assertNotIn("budget_tokens", st["spend"])

    def test_float_budget_does_not_crash(self):
        self.config.write_text('{"budget_tokens": {"lite": 2e6}, "budget_usd": {"lite": 1e1}}')
        self.subagent([turn("m1", usage(100, 50))])
        spend = self.status_with(self.config)["spend"]
        self.assertEqual((spend["budget_tokens"], spend["tokens_left"], spend["budget_usd"]), (2000000, 1999850, "10"))
        (self.d / "plan.md").write_text(GOOD_PLAN)
        council_fixture(self.repo, "plan")
        r = subprocess.run([sys.executable, str(CLI), "approve", "plan", "--note", "user: go"], cwd=self.repo,
                           capture_output=True, text=True, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_status_without_active_feature_slices_first_and_skips_done(self):
        state = {**sdlc.load(self.d / "state.json"), "_dir": self.d}
        with mock.patch.object(sdlc, "phase", return_value="done"):
            self.assertNotIn("flags", sdlc._status({**state, "history": []}, self.repo))
        real = sdlc._status
        with mock.patch.object(sdlc, "_root_or_die", return_value=self.repo), \
                mock.patch.object(sdlc, "active_feature", return_value=None), \
                mock.patch.object(sdlc, "all_features", return_value=[state] * 7), \
                mock.patch.object(sdlc, "_status", side_effect=real) as st, \
                mock.patch("builtins.print"):
            sdlc.cmd_status(None)
        self.assertEqual(st.call_count, 5)


def ledger_keys():
    sys.path.insert(0, str(PLUGIN / "hooks"))
    import ledger
    return ledger.KEYS


if __name__ == "__main__":
    unittest.main()
