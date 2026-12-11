"""Vault, ledger, routing and budget tests. Transcripts here are synthetic fixtures."""
import json
import sys
import unittest

from test_sdlc import CLI, PLUGIN, Repo, cli, sh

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


if __name__ == "__main__":
    unittest.main()
