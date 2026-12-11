"""Council and judge: routes, round validation, ledger proof, gates, diffs and the marks lock.
Round files and ledger records here are synthetic fixtures."""
import json
import os
import re
import sys
import unittest
from unittest import mock

from test_sdlc import PLUGIN, Repo, cli

sys.path.insert(0, str(PLUGIN / "scripts"))
import sdlc  # noqa: E402

LENSES_LITE = ["correctness", "security/privacy"]
LENSES_FULL = LENSES_LITE + ["tests/QA", "simplicity/cost"]


class AgentsTest(Repo):
    def test_seat_judge_routes_and_lenses(self):
        lite = json.loads(cli(self.repo, "route", "seat", "--track", "lite").stdout)
        full = json.loads(cli(self.repo, "route", "seat", "--track", "full").stdout)
        self.assertEqual((lite["agent"], lite["lenses"]), ("sdlc-seat", LENSES_LITE))
        self.assertEqual((full["agent"], full["lenses"]), ("sdlc-seat", LENSES_FULL))
        for t in sdlc.TRACKS:
            self.assertEqual(sdlc.ROUTES["judge"][t]["agent"], "sdlc-judge")
        tools = {name: re.search(r"(?m)^tools: (.+)$", (PLUGIN / "agents" / f"{name}.md").read_text()).group(1)
                 for name in ("sdlc-seat", "sdlc-judge")}
        self.assertEqual(tools, {"sdlc-seat": "Read, Grep, Glob, Bash", "sdlc-judge": "Read, Grep, Glob"})


class FormatTest(unittest.TestCase):
    def test_reference_defines_lenses_and_blocks(self):
        ref = (PLUGIN / "references" / "council.md").read_text()
        for lens in LENSES_FULL:
            self.assertIn(lens, ref)
        for needle in ("Seat verdict: APPROVE", "Judge verdict: APPROVE", "Must-fix", "Dropped (uncited)",
                       "## Round 1", "### Seat A", "### Seat D", "### Judge", "path:line"):
            self.assertIn(needle, ref)
        for name in ("sdlc-seat", "sdlc-judge"):
            self.assertIn("references/council.md", (PLUGIN / "agents" / f"{name}.md").read_text())


if __name__ == "__main__":
    unittest.main()
