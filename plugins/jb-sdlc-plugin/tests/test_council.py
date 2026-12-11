"""Council and judge: routes, round validation, ledger proof, gates, diffs and the marks lock.
Round files and ledger records here are synthetic fixtures."""
import fcntl
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from test_sdlc import ENV, GOOD_PLAN_NODIAG, PLUGIN, Repo, cli, sh

sys.path.insert(0, str(PLUGIN / "scripts"))
sys.path.insert(0, str(PLUGIN / "hooks"))
import ledger  # noqa: E402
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


class DocsTest(unittest.TestCase):
    def test_skills_and_readme_describe_the_council(self):
        for skill in ("sdlc-plan", "sdlc-review"):
            self.assertIn("council record", (PLUGIN / "skills" / skill / "SKILL.md").read_text(), skill)
        self.assertNotIn("sdlc-reviewer", (PLUGIN / "skills" / "sdlc-review" / "SKILL.md").read_text())
        readme = (PLUGIN / "README.md").read_text()
        self.assertIn("## Council and judge", readme)
        for needle in ("`sdlc-seat` agent", "`sdlc-judge` agent", "ESCALATED", "council diff"):
            self.assertIn(needle, readme)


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


class Flow(CouncilBase):
    def setUp(self):
        super().setUp()
        self.start()

    def approve(self, ph, *extra):
        return cli(self.repo, "approve", ph, *extra, check=False)

    def clean_round(self, phase="plan", n=1):
        self.seed(seats=2)
        self.write_round(seat("A"), seat("B"), n=n, phase=phase)
        r = self.record(phase)
        self.assertEqual(r.returncode, 0, r.stderr)

    def to_review(self):
        self.clean_round()
        self.assertEqual(self.approve("plan", "--note", "user: yes").returncode, 0)
        (self.repo / "app.py").write_text("x = 2\n")
        sh(self.repo, "git", "commit", "-qam", "feat: x")
        cli(self.repo, "approve", "build", "--evidence", "unittest: 1 passed")
        (self.d / "review.md").write_text("# Review\n## Verdict: PASS\n")


class GateTest(Flow):
    def test_approve_plan_needs_verdict_for_current_sha(self):
        r = self.approve("plan", "--note", "user: yes")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("council record plan", r.stderr)
        self.clean_round()
        (self.d / "plan.md").write_text(GOOD_PLAN_NODIAG.replace("do it", "do it v2"))
        self.assertIn("plan.md changed", self.approve("plan", "--note", "user: yes").stderr)
        self.clean_round(n=2)
        r = self.approve("plan", "--note", "user: yes")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_approve_review_needs_verdict_code_only_binding(self):
        self.to_review()
        self.assertIn("council record review", self.approve("review").stderr)
        self.clean_round("review")
        (self.repo / "app.py").write_text("x = 3\n")
        self.assertIn("code changed", self.approve("review").stderr)
        sh(self.repo, "git", "commit", "-qam", "fix: x")
        self.assertIn("code changed", self.approve("review").stderr)
        self.clean_round("review", n=2)
        r = self.approve("review")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_docs_commit_keeps_review_verdict(self):
        self.to_review()
        self.clean_round("review")
        sh(self.repo, "git", "add", "docs")
        sh(self.repo, "git", "commit", "-qm", "docs: council round")
        r = self.approve("review")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_legacy_feature_unaffected(self):
        state = self.state()
        del state["council"]
        sdlc.save({**state, "_dir": self.d})
        r = self.approve("plan", "--note", "user: yes")
        self.assertEqual(r.returncode, 0, r.stderr)
        cli(self.repo, "approve", "build", "--evidence", "ok")
        (self.d / "review.md").write_text("# Review\n## Verdict: PASS\n")
        self.assertEqual(self.approve("review").returncode, 0)

    def test_escalated_needs_note(self):
        self.to_review()
        rnd = (seat("A", CITED, verdict="REVISE"), seat("B"), judge("REVISE", must=("- A1 app.py:1 x",)))
        self.seed(seats=2, judges=1)
        self.write_round(*rnd, n=2, phase="review")
        self.assertEqual(self.record("review").returncode, 0)
        self.assertIn("REVISE", self.approve("review").stderr)
        self.write_round(*rnd, n=3, phase="review")
        self.assertEqual(self.record("review").returncode, 0)
        self.assertIn("--note", self.approve("review").stderr)
        r = self.approve("review", "--note", "user: ship it, A1 deferred")
        self.assertEqual(r.returncode, 0, r.stderr)


class DiffTest(Flow):
    def diff(self, phase):
        return cli(self.repo, "council", "diff", phase, check=False)

    def test_plan_diff_against_snapshot(self):
        self.assertIn("no recorded plan round", self.diff("plan").stderr)
        self.clean_round()
        (self.d / "plan.md").write_text(GOOD_PLAN_NODIAG.replace("1. do it", "1. do it v2"))
        out = self.diff("plan").stdout
        self.assertIn("-1. do it\n", out)
        self.assertIn("+1. do it v2\n", out)

    def test_review_diff_since_round_head(self):
        self.to_review()
        self.clean_round("review")
        (self.repo / "app.py").write_text("x = 3\n")
        sh(self.repo, "git", "commit", "-qam", "fix: x")
        out = self.diff("review").stdout
        self.assertIn("-x = 2", out)
        self.assertIn("+x = 3", out)


class MarksTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name) / "vault"
        self.t = Path(tmp.name) / "t.jsonl"
        self.t.write_text(json.dumps({"type": "assistant", "timestamp": "2026-01-01T00:00:00Z",
                                      "message": {"id": "m1", "model": "m", "usage": {"input_tokens": 1}}}) + "\n")

    def spawn(self, key):
        code = (f"import sys; sys.path.insert(0, {str(PLUGIN / 'hooks')!r}); import ledger; from pathlib import Path; "
                f"ledger.delta(Path({str(self.d)!r}), {key!r}, Path({str(self.t)!r}))")
        return subprocess.Popen([sys.executable, "-c", code], env=ENV)

    def marks(self):
        return json.loads((self.d / "marks.json").read_text())

    def test_lock_serialises_concurrent_deltas(self):
        self.d.mkdir()
        with (self.d / "marks.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            held = self.spawn("agent:held")
            time.sleep(1)
            self.assertIsNone(held.poll())
        self.assertEqual(held.wait(10), 0)
        procs = [self.spawn(f"agent:{i}") for i in range(8)]
        self.assertEqual([p.wait(10) for p in procs], [0] * 8)
        self.assertEqual(set(self.marks()), {"agent:held", *(f"agent:{i}" for i in range(8))})

    def test_agent_keys_pruned_to_50(self):
        self.d.mkdir()
        old = {"session": {"offset": 0}, **{f"agent:{i}": {"offset": 0} for i in range(60)}}
        (self.d / "marks.json").write_text(json.dumps(old))
        ledger.delta(self.d, "agent:new", self.t)
        marks = self.marks()
        agents = [k for k in marks if k.startswith("agent:")]
        self.assertEqual(len(agents), 50)
        self.assertEqual((agents[0], agents[-1]), ("agent:11", "agent:new"))
        self.assertIn("session", marks)


if __name__ == "__main__":
    unittest.main()
