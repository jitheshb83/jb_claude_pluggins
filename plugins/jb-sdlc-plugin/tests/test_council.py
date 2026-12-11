"""Council and judge: routes, round validation, ledger proof, gates, diffs and the marks lock.
Round files and ledger records here are synthetic fixtures."""
import json
import os
import re
import sys
import time
import unittest
from unittest import mock

from test_sdlc import GOOD_PLAN_NODIAG, PLUGIN, Repo, cli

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


TABLE = "| # | severity | ref | finding |\n|---|---|---|---|\n"
CITED = ("important", "app.py:1", "x is never reset")


def seat(label, *rows, verdict="APPROVE"):
    body = "".join(f"| {i} | {sev} | {ref} | {txt} |\n" for i, (sev, ref, txt) in enumerate(rows, 1))
    return f"### Seat {label}\nLens: correctness\n{TABLE}{body}Seat verdict: {verdict}\n\n"


def judge(verdict="APPROVE", must=("- none",), dropped=()):
    return (f"### Judge\nJudge verdict: {verdict}\nMust-fix:\n" + "".join(f"{m}\n" for m in must)
            + "Dropped (uncited):\n" + "".join(f"{d}\n" for d in dropped))


class CouncilBase(Repo):
    def setUp(self):
        super().setUp()
        patcher = mock.patch.dict(os.environ, {"SDLC_TEST_NO_COUNCIL_FIXTURE": "1"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def start(self, track="lite"):
        cli(self.repo, "new", "Thing", "--track", track)
        self.d = self.feature_dir()
        (self.d / "plan.md").write_text(GOOD_PLAN_NODIAG)
        self.ledger = self.repo / ".git" / "sdlc-vault" / self.d.name / "activity.jsonl"

    def state(self):
        return json.loads((self.d / "state.json").read_text())

    def write_round(self, *blocks, n=1, phase="plan"):
        f = self.d / f"council-{phase}.md"
        prev = f.read_text() if f.exists() else f"# Council: {phase}\n\n"
        f.write_text(prev + f"## Round {n}\n\n" + "".join(blocks))

    def seed(self, seats=2, judges=0, ts=None, agent="jb-sdlc-plugin:sdlc-seat"):
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        recs = [{"ts": ts or sdlc.now(), "kind": "agent", "phase": "plan", "agent": agent, "status": "ok"}] * seats
        recs += [{"ts": ts or sdlc.now(), "kind": "agent", "phase": "plan", "agent": "jb-sdlc-plugin:sdlc-judge",
                  "status": "ok"}] * judges
        with self.ledger.open("a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in recs))

    def record(self, phase="plan"):
        return cli(self.repo, "council", "record", phase, check=False)


class RecordTest(CouncilBase):
    def setUp(self):
        super().setUp()
        self.start()
        self.seed(seats=2, judges=1)

    def test_uncited_important_refused(self):
        self.write_round(seat("A", ("important", "somewhere in the loop", "x leaks")), seat("B"), judge())
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("seat A finding 1", r.stderr)
        self.write_round(seat("A", ("important", "somewhere in the loop", "x leaks")), seat("B"),
                         judge(dropped=("- A1: no citation",)), n=2)
        r = self.record()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.write_round(seat("A", CITED, verdict="REVISE"), seat("B"),
                         judge("REVISE", must=("- A1 the loop never resets x",)), n=3)
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("must-fix", r.stderr)

    def test_too_few_seats_refused(self):
        self.write_round(seat("A"))
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("needs 2", r.stderr)

    def test_judge_required_when_not_unanimous_clean(self):
        self.write_round(seat("A", CITED), seat("B"))
        self.assertIn("Judge", self.record().stderr)
        self.write_round(seat("A"), seat("B", verdict="REVISE"), n=2)
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Judge", r.stderr)

    def test_judge_skipped_when_unanimous_clean(self):
        self.assertIs(self.state()["council"], True)
        self.write_round(seat("A", ("nit", "`git diff`", "typo")), seat("B"))
        r = self.record()
        self.assertEqual(r.returncode, 0, r.stderr)
        v = self.state()["verdicts"]["plan"]
        self.assertEqual((v["round"], v["verdict"], v["sha256"]), (1, "APPROVE", sdlc.sha(self.d / "plan.md")))

    def test_round_above_3_refused(self):
        self.write_round(seat("A"), seat("B"), n=4)
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("round 4", r.stderr)

    def test_round3_revise_escalates(self):
        block = (seat("A", CITED, verdict="REVISE"), seat("B"), judge("REVISE", must=("- A1 app.py:1 x leaks",)))
        self.write_round(*block, n=2)
        self.assertEqual(self.record().returncode, 0)
        self.assertEqual(self.state()["verdicts"]["plan"]["verdict"], "REVISE")
        self.write_round(*block, n=3)
        self.assertEqual(self.record().returncode, 0)
        self.assertEqual(self.state()["verdicts"]["plan"]["verdict"], "ESCALATED")


class LedgerProofTest(CouncilBase):
    def setUp(self):
        super().setUp()
        self.start()

    def test_refused_without_seat_runs_after_change(self):
        self.seed(seats=2, ts="2000-01-01T00:00:00+00:00")
        self.write_round(seat("A"), seat("B"))
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("0 sdlc-seat run(s)", r.stderr)
        self.seed(seats=1, agent="sdlc-seat")
        self.assertIn("1 sdlc-seat run(s)", self.record().stderr)
        self.seed(seats=1)
        self.assertEqual(self.record().returncode, 0)
        later = time.time() + 120
        os.utime(self.d / "plan.md", (later, later))
        self.assertIn("0 sdlc-seat run(s)", self.record().stderr)

    def test_refused_when_ledger_empty(self):
        self.write_round(seat("A"), seat("B"))
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ledger hooks", r.stderr)

    def test_judge_run_required(self):
        self.seed(seats=2)
        self.write_round(seat("A", CITED, verdict="REVISE"), seat("B"), judge("REVISE", must=("- A1 app.py:1 x",)))
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("sdlc-judge", r.stderr)
        self.seed(seats=0, judges=1)
        self.assertEqual(self.record().returncode, 0)


if __name__ == "__main__":
    unittest.main()
