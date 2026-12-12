"""Council and judge: routes, round validation, ledger proof, gates, diffs and the marks lock.
Round files and ledger records here are synthetic fixtures."""
import datetime as dt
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

from test_sdlc import ENV, GOOD_PLAN_NODIAG, GOOD_SPEC, PLUGIN, Repo, cli, sh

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
        self.assertEqual(tools, {"sdlc-seat": "Read, Grep, Glob", "sdlc-judge": "Read, Grep, Glob"})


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
        self.assertNotIn("sdlc-" + "reviewer", (PLUGIN / "skills" / "sdlc-review" / "SKILL.md").read_text())
        council = (PLUGIN / "docs" / "council.md").read_text()
        self.assertIn("## Council and judge", council)
        for needle in ("`sdlc-seat` agent", "`sdlc-judge` agent", "ESCALATED", "council diff"):
            self.assertIn(needle, council)
        for doc in (council, (PLUGIN / "references" / "council.md").read_text(),
                    *((PLUGIN / "skills" / k / "SKILL.md").read_text() for k in ("sdlc-plan", "sdlc-review"))):
            self.assertIn("council override", doc)
        self.assertNotIn("still to come", (PLUGIN / "README.md").read_text().split("\n## ", 1)[0])

    def test_round_three_rerecord_documented(self):
        doc = " ".join((PLUGIN / "references" / "council.md").read_text().split())
        self.assertIn("re-record round 3", doc)
        self.assertIn("no round 4", doc)

    def test_seat_input_files_documented(self):
        seat = (PLUGIN / "agents" / "sdlc-seat.md").read_text()
        self.assertNotIn("Bash", seat)
        self.assertNotIn("a `command` you ran", seat)
        review = (PLUGIN / "skills" / "sdlc-review" / "SKILL.md").read_text()
        for needle in ("council diff review --write", '> "$(dirname "$P")/review-tests.txt"', "umask 077",
                       '&& [ -n "$P" ] &&'):
            self.assertIn(needle, review, needle)
        self.assertIn("skills/sdlc-review/SKILL.md", (PLUGIN / "references" / "council.md").read_text())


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

    def start(self, track="lite", mode="auto"):
        cli(self.repo, "new", "Thing", "--track", track, "--mode", mode)
        self.d = self.feature_dir()
        (self.d / "plan.md").write_text(GOOD_PLAN_NODIAG)
        self.ledger = self.repo / ".git" / "sdlc-vault" / self.d.name / "activity.jsonl"

    def state(self):
        return json.loads((self.d / "state.json").read_text())

    def write_round(self, *blocks, n=1, phase="plan"):
        f = self.d / f"council-{phase}.md"
        prev = f.read_text() if f.exists() else f"# Council: {phase}\n\n"
        f.write_text(prev + f"## Round {n}\n\n" + "".join(blocks))

    def seed(self, seats=2, judges=0, ts=None, agent="jb-sdlc-plugin:sdlc-seat", phase="plan", status="ok"):
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        rec = {"ts": ts or sdlc.now(), "kind": "agent", "phase": phase, "status": status}
        recs = [{**rec, "agent": agent}] * seats + [{**rec, "agent": "jb-sdlc-plugin:sdlc-judge"}] * judges
        with self.ledger.open("a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in recs))

    def record(self, phase="plan"):
        return cli(self.repo, "council", "record", phase, check=False)


class EconomyTest(CouncilBase):
    def setUp(self):
        super().setUp()
        self.start(mode="economy")

    def test_economy_review_needs_one_seat(self):
        self.write_round(n=1, phase="review")
        self.assertIn("needs 1", self.record("review").stderr)
        (self.d / "council-review.md").write_text("# Council: review\n\n## Round 1\n\n" + seat("A"))
        self.assertIn("ledger", self.record("review").stderr)
        self.seed(seats=1, phase="review")
        r = self.record("review")
        self.assertEqual(r.returncode, 0, r.stderr)
        v = self.state()["verdicts"]["review"]
        self.assertEqual((v["verdict"], v["mode"], v["round"]), ("APPROVE", "economy", 1))

    def test_economy_seat_verdict_is_the_round_verdict_without_judge(self):
        for n in (1, 2, 3):
            self.seed(seats=1, phase="review")
            self.write_round(seat("A", CITED, verdict="REVISE"), n=n, phase="review")
            r = self.record("review")
            self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.state()["verdicts"]["review"]["verdict"], "ESCALATED")

    def test_economy_important_row_is_revise_even_if_seat_says_approve(self):
        self.seed(seats=1, phase="review")
        self.write_round(seat("A", CITED, verdict="APPROVE"), phase="review")
        r = self.record("review")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.state()["verdicts"]["review"]["verdict"], "REVISE")

    def test_economy_has_no_plan_council(self):
        self.write_round(seat("A"))
        self.seed(seats=1)
        r = self.record("plan")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("economy", r.stderr)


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
        self.rewrite("## Round 1\n\n" + seat("A", ("important", "somewhere in the loop", "x leaks")) + seat("B")
                     + judge(dropped=("- A1: no citation",)))
        r = self.record()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.write_round(seat("A", CITED, verdict="REVISE"), seat("B"),
                         judge("REVISE", must=("- A1 the loop never resets x",)), n=2)
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("must-fix", r.stderr)

    def test_evidence_ref_loose_citation_refused(self):
        self.write_round(seat("A", ("important", "and/or", "x leaks")), seat("B"), judge())
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("seat A finding 1", r.stderr)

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

    def test_rerecord_round_three_after_approve_and_no_round_four(self):
        rev = (seat("A", CITED, verdict="REVISE"), seat("B"), judge("REVISE", must=("- A1 app.py:1 x",)))
        for n in (1, 2):
            self.write_round(*rev, n=n)
            self.assertEqual(self.record().returncode, 0)
            self.seed(seats=2, judges=1)
        self.rewrite("## Round 3\n\n" + seat("A") + seat("B"))
        self.assertEqual(self.record().returncode, 0)
        self.assertEqual(self.state()["verdicts"]["plan"]["verdict"], "APPROVE")
        self.seed(seats=2, judges=1)
        self.rewrite("## Round 3\n\n" + seat("A") + seat("B"))
        self.assertEqual(self.record().returncode, 0)
        self.rewrite("## Round 4\n\n" + seat("A") + seat("B"))
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("round 4", r.stderr)
        self.seed(seats=2, judges=1)
        self.rewrite("## Round 3\n\n" + "".join(rev))
        self.assertEqual(self.record().returncode, 0)
        self.assertEqual(self.state()["verdicts"]["plan"]["verdict"], "ESCALATED")

    def test_round_above_3_refused(self):
        self.write_round(seat("A"), seat("B"), n=4)
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("round 4", r.stderr)

    def test_round3_revise_escalates(self):
        block = (seat("A", CITED, verdict="REVISE"), seat("B"), judge("REVISE", must=("- A1 app.py:1 x leaks",)))
        for n in (1, 2):
            self.write_round(*block, n=n)
            self.assertEqual(self.record().returncode, 0)
            self.assertEqual(self.state()["verdicts"]["plan"]["verdict"], "REVISE")
            self.seed(seats=2, judges=1)
        self.write_round(*block, n=3)
        self.assertEqual(self.record().returncode, 0)
        self.assertEqual(self.state()["verdicts"]["plan"]["verdict"], "ESCALATED")

    def rewrite(self, *rounds):
        (self.d / "council-plan.md").write_text("# Council: plan\n\n" + "".join(rounds))

    def test_round_must_follow_stored_round(self):
        rev = (seat("A", CITED, verdict="REVISE"), seat("B"), judge("REVISE", must=("- A1 app.py:1 x",)))
        for n in (1, 2):
            self.write_round(*rev, n=n)
            self.assertEqual(self.record().returncode, 0)
            self.seed(seats=2, judges=1)
        self.rewrite("## Round 1\n\n" + seat("A") + seat("B"))
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("round 1 is below the recorded round 2", r.stderr)
        self.rewrite("## Round 2\n\n" + seat("A") + seat("B"))
        self.assertIn("must be round 3", self.record().stderr)
        self.rewrite("## Round 3\n\n" + "".join(rev))
        self.assertEqual(self.record().returncode, 0)
        self.assertEqual(self.state()["verdicts"]["plan"]["verdict"], "ESCALATED")
        self.seed(seats=2, judges=1)
        self.rewrite("## Round 3\n\n" + seat("A") + seat("B"))
        self.assertIn("council override", self.record().stderr)

    def test_approve_rerecord_of_same_round_allowed(self):
        self.write_round(seat("A"), seat("B"))
        self.assertEqual(self.record().returncode, 0)
        self.seed(seats=2)
        self.rewrite("## Round 1\n\n" + seat("A") + seat("B"))
        r = self.record()
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_first_round_must_be_1(self):
        self.write_round(seat("A"), seat("B"), n=2)
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("the first round must be round 1", r.stderr)
        self.assertNotIn("plan", self.state().get("verdicts", {}))

    def test_after_approve_only_same_or_next_round(self):
        self.write_round(seat("A"), seat("B"))
        self.assertEqual(self.record().returncode, 0)
        self.seed(seats=2)
        self.rewrite("## Round 1\n\n" + seat("A") + seat("B"), "## Round 3\n\n" + seat("A") + seat("B"))
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("round 1 or 2", r.stderr)
        self.assertEqual(self.state()["verdicts"]["plan"]["round"], 1)

    def test_must_fix_none_on_heading_line(self):
        for head in ("Must-fix: none", "Must-fix items: none"):
            self.rewrite("## Round 1\n\n" + seat("A", ("important", "somewhere", "x leaks")) + seat("B")
                         + f"### Judge\nJudge verdict: APPROVE\n{head}\nDropped (uncited):\n- A1: no citation\n")
            self.seed(seats=2, judges=1)
            r = self.record()
            self.assertEqual(r.returncode, 0, f"{head}: {r.stderr}")

    def test_round_heading_with_trailing_text(self):
        self.write_round(seat("A"), seat("B"))
        self.assertEqual(self.record().returncode, 0)
        self.seed(seats=2)
        self.rewrite("## Round 1\n\n" + seat("A") + seat("B"), "## Round 2 (delta)\n\n" + seat("A") + seat("B"))
        r = self.record()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.state()["verdicts"]["plan"]["round"], 2)

    def test_unknown_heading_and_duplicate_round_refused(self):
        self.rewrite("## Round 1\n\n" + seat("A") + seat("B") + "### Notes\n| 1 | important | x | y |\n")
        self.assertIn("### Notes", self.record().stderr)
        self.rewrite("## Round 1\n\n" + seat("A") + seat("B"), "## Round 1\n\n" + seat("A") + seat("B"))
        r = self.record()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("round 1 appears more than once", r.stderr)

    def test_no_ledger_dir_exits_cleanly(self):
        self.write_round(seat("A"), seat("B"))
        state = sdlc.load(self.d / "state.json")
        with mock.patch.object(sdlc, "_root_or_die", return_value=self.repo), \
                mock.patch.object(sdlc, "_feature_or_die", return_value=state), \
                mock.patch.object(sdlc, "ledger_dir", return_value=None):
            for action in ("record", "diff"):
                with self.assertRaises(SystemExit) as e:
                    sdlc.main(["council", action, "plan"])
                self.assertIn("no local ledger dir", str(e.exception.code))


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

    def test_only_ok_runs_after_last_verdict_count(self):
        past = time.time() - 60
        os.utime(self.d / "plan.md", (past, past))
        self.seed(seats=2, status="no_transcript")
        self.write_round(seat("A"), seat("B"))
        self.assertIn("0 sdlc-seat run(s)", self.record().stderr)
        ago = (dt.datetime.now().astimezone() - dt.timedelta(seconds=20)).isoformat(timespec="seconds")
        self.seed(seats=2, ts=ago)
        r = self.record()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.write_round(seat("A"), seat("B"), n=2)
        self.assertIn("0 sdlc-seat run(s)", self.record().stderr)
        self.seed(seats=2)
        self.assertEqual(self.record().returncode, 0)

    def test_runs_from_another_phase_dont_count(self):
        self.seed(seats=2, phase="review")
        self.write_round(seat("A"), seat("B"))
        self.assertIn("0 sdlc-seat run(s)", self.record().stderr)
        self.seed(seats=2)
        self.assertEqual(self.record().returncode, 0)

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
        self.seed(seats=2, phase=phase)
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
        self.escalate("review")
        self.assertIn("--note", self.approve("review").stderr)
        r = self.approve("review", "--note", "user: ship it, A1 deferred")
        self.assertEqual(r.returncode, 0, r.stderr)

    def escalate(self, phase):
        rnd = (seat("A", CITED, verdict="REVISE"), seat("B"), judge("REVISE", must=("- A1 app.py:1 x",)))
        for n in (1, 2):
            self.seed(seats=2, judges=1, phase=phase)
            self.write_round(*rnd, n=n, phase=phase)
            self.assertEqual(self.record(phase).returncode, 0)
            self.assertIn("REVISE", self.approve(phase, "--note", "user: yes").stderr)
        self.seed(seats=2, judges=1, phase=phase)
        self.write_round(*rnd, n=3, phase=phase)
        self.assertEqual(self.record(phase).returncode, 0)
        self.assertEqual(self.state()["verdicts"][phase]["verdict"], "ESCALATED")

    def override(self, phase, *note):
        return cli(self.repo, "council", "override", phase, *note, check=False)

    def test_override_after_escalation_review(self):
        self.to_review()
        self.assertIn("not ESCALATED", self.override("review", "--note", "user: accept").stderr)
        self.escalate("review")
        (self.repo / "app.py").write_text("x = 3\n")
        sh(self.repo, "git", "commit", "-qam", "fix: x")
        self.assertIn("code changed", self.approve("review", "--note", "user: ok").stderr)
        self.assertIn("--note", self.override("review").stderr)
        r = self.override("review", "--note", "user: A1 fixed by hand, accept")
        self.assertEqual(r.returncode, 0, r.stderr)
        v = self.state()["verdicts"]["review"]
        head = sh(self.repo, "git", "rev-parse", "HEAD").stdout.strip()
        self.assertEqual((v["verdict"], v["head"], v["track"], v["round"], v["note"]),
                         ("OVERRIDDEN", head, "lite", 3, "user: A1 fixed by hand, accept"))
        self.assertIn("council review: OVERRIDDEN", self.state()["history"][-1]["event"])
        self.assertIn("--note", self.approve("review").stderr)
        r = self.approve("review", "--note", "user: ship it")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_override_after_escalation_plan(self):
        self.escalate("plan")
        (self.d / "plan.md").write_text(GOOD_PLAN_NODIAG.replace("do it", "do it v2"))
        self.assertIn("plan.md changed", self.approve("plan", "--note", "user: yes").stderr)
        r = self.override("plan", "--note", "user: plan fixed, go")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.state()["verdicts"]["plan"]["sha256"], sdlc.sha(self.d / "plan.md"))
        r = self.approve("plan", "--note", "user: yes")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_track_change_clears_verdict(self):
        self.clean_round()
        self.clean_round(n=2)
        self.assertEqual(self.state()["verdicts"]["plan"]["track"], "lite")
        cli(self.repo, "track", "full")
        self.assertNotIn("plan", self.state().get("verdicts", {}))
        (self.d / "spec.md").write_text(GOOD_SPEC)
        self.assertEqual(self.approve("spec", "--note", "user: yes").returncode, 0)
        self.assertIn("council record plan", self.approve("plan", "--note", "user: yes").stderr)
        self.assertFalse((self.d / "council-plan.md").exists())
        lite1 = (self.d / "council-plan.lite.1.md").read_text()
        self.assertIn("## Round 2", lite1)
        full4 = [seat(k) for k in "ABCD"]
        self.seed(seats=4)
        self.write_round(*full4)
        self.assertEqual(self.record().returncode, 0, self.record().stderr)
        self.assertEqual(self.state()["verdicts"]["plan"]["round"], 1)
        cli(self.repo, "track", "lite", "--note", "user: small after all")
        self.assertTrue((self.d / "council-plan.full.1.md").exists())
        self.clean_round()
        cli(self.repo, "track", "full")
        self.assertIn("## Round 1", (self.d / "council-plan.lite.2.md").read_text())
        self.assertEqual((self.d / "council-plan.lite.1.md").read_text(), lite1)

    def test_track_refuses_unknown_old_track(self):
        self.clean_round()
        state = self.state()
        state["track"] = "huge"
        sdlc.save({**state, "_dir": self.d})
        r = cli(self.repo, "track", "full", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("huge", r.stderr)
        self.assertEqual(self.state(), state)
        self.assertTrue((self.d / "council-plan.md").exists())

    def test_gate_refuses_verdict_from_other_track(self):
        self.clean_round()
        state = sdlc.load(self.d / "state.json")
        self.assertIsNone(sdlc.council_gate(self.repo, state, "plan"))
        state["track"] = "full"
        self.assertIn("lite track", sdlc.council_gate(self.repo, state, "plan"))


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

    def test_review_diff_excludes_docs_and_refuses_git_errors(self):
        self.to_review()
        self.clean_round("review")
        sh(self.repo, "git", "add", "docs")
        (self.repo / "app.py").write_text("x = 3\n")
        sh(self.repo, "git", "commit", "-qam", "fix: x, council round")
        out = self.diff("review").stdout
        self.assertIn("+x = 3", out)
        self.assertNotIn("Seat verdict", out)
        self.assertNotIn("docs/sdlc", out)
        state = sdlc.load(self.d / "state.json")
        state["verdicts"]["review"]["head"] = "0" * 40
        sdlc.save(state)
        r = self.diff("review")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("git diff failed", r.stderr)


class DiffWriteTest(Flow):
    def write(self, phase="review"):
        return cli(self.repo, "council", "diff", phase, "--write", check=False)

    def saved(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        return Path(r.stdout.strip())

    def test_diff_write_saves_file_and_prints_path(self):
        self.to_review()
        self.clean_round("review")
        (self.repo / "app.py").write_text("x = 3\n")
        sh(self.repo, "git", "commit", "-qam", "fix: x")
        r = self.write()
        f = self.saved(r)
        self.assertEqual(len(r.stdout.strip().splitlines()), 1)
        self.assertEqual(f.name, "review-input.diff")
        self.assertEqual(f.parent.name, "council")
        self.assertIn("sdlc-vault", f.parts)
        self.assertNotIn("docs", f.parts)
        self.assertIn("+x = 3", f.read_text())
        self.assertEqual(f.stat().st_mode & 0o777, 0o600)
        self.assertEqual(f.parent.stat().st_mode & 0o777, 0o700)

    def test_diff_write_round_one_uses_base_without_docs_sdlc(self):
        self.to_review()
        sh(self.repo, "git", "add", "docs")
        sh(self.repo, "git", "commit", "-qm", "docs")
        text = self.saved(self.write()).read_text()
        self.assertIn("+x = 2", text)
        self.assertNotIn("docs/sdlc", text)
        state = sdlc.load(self.d / "state.json")
        state["base"] = "nope"
        sdlc.save(state)
        r = self.write()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("base 'nope'", r.stderr)

    def test_diff_write_overwrites_each_round(self):
        self.to_review()
        first = self.saved(self.write())
        self.assertIn("+x = 2", first.read_text())
        self.clean_round("review")
        (self.repo / "app.py").write_text("x = 3\n")
        sh(self.repo, "git", "commit", "-qam", "fix: x")
        second = self.saved(self.write())
        self.assertEqual(second, first)
        text = second.read_text()
        self.assertIn("+x = 3", text)
        self.assertEqual(text.strip(), cli(self.repo, "council", "diff", "review").stdout.strip())

    def test_diff_write_refuses_plan_and_symlinks(self):
        self.to_review()
        self.clean_round("review")
        r = self.write("plan")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("review", r.stderr)
        council = self.saved(self.write()).parent
        target = self.repo / "elsewhere.diff"
        target.write_text("keep\n")
        (council / "review-input.diff").unlink()
        (council / "review-input.diff").symlink_to(target)
        self.assertNotEqual(self.write().returncode, 0)
        self.assertEqual(target.read_text(), "keep\n")
        (council / "review-input.diff").unlink()
        moved = self.repo / "moved"
        council.rename(moved)
        council.symlink_to(moved)
        self.assertNotEqual(self.write().returncode, 0)
        self.assertEqual(list(moved.glob("review-input.diff")), [])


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
