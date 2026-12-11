"""Vault, ledger, routing and budget tests. Transcripts here are synthetic fixtures."""
import json
import shutil
import sys
import unittest

from test_sdlc import CLI, PLUGIN, Repo, cli, gate, sh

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


class RouteTest(Repo):
    def route(self, *args):
        return json.loads(cli(self.repo, "route", *args).stdout)

    def test_route_by_track(self):
        self.assertEqual(self.route("judge", "--track", "full"),
                         {"agent": "sdlc-reviewer", "model": "opus", "effort": "medium", "max_turns": 40})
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
        for role in ("scout", "builder", "reviewer"):
            text = (PLUGIN / "agents" / f"sdlc-{role}.md").read_text().split("---")[1]
            fm = dict(ln.split(": ", 1) for ln in text.strip().splitlines() if ": " in ln)
            r = sdlc.ROUTES[role]["lite"]
            self.assertEqual((fm["name"], fm["model"], fm["effort"], int(fm["maxTurns"])),
                             (r["agent"], r["model"], r["effort"], r["max_turns"]), role)


if __name__ == "__main__":
    unittest.main()
