"""End-to-end tests for sdlc.py and the PreToolUse gate, against throwaway git repos."""
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parent.parent
CLI = PLUGIN / "scripts" / "sdlc.py"
GATE = PLUGIN / "hooks" / "gate.py"
sys.path.insert(0, str(PLUGIN / "scripts"))
import sdlc  # noqa: E402
ENV = {**os.environ, "SDLC_NO_GH": "1", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@e",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@e"}
for _k in [k for k in ENV if k.startswith(("SDLC_", "GIT_CONFIG_")) or k in ("CLAUDECODE", "GIT_CONFIG_COUNT")]:
    ENV.pop(_k)  # tests must not inherit a plugin-enabled session's hooks
ENV["SDLC_NO_GH"] = "1"
DIAG = '\n```mermaid\nflowchart LR\n    A["parse(x)"]:::new --> B\n    classDef new fill:#DCFCE7\n```\n'
GOOD_SPEC = ("# Spec\n## Problem\n- totals double count\n## User flow\n" + DIAG +
             "## Evidence\n- app.py:1 sets x = 1\n## Acceptance criteria\n- AC1: given x, then y\n"
             "## Decisions\n- currency? -> NOK only (user)\n## Open questions\nNone\n")
GOOD_PLAN = ("# Plan\n## Goal\n- fix totals\n## Change map\n" + DIAG +
             "## Evidence\n- app.py:1 sets x = 1\n## Acceptance criteria\n- AC1: given x, then y\n"
             "## Steps\n1. do it\n## Test plan\n| AC1 | tests/test_app.py::test_y |\n"
             "## Open questions\nNone\n")
GOOD_PLAN_NODIAG = GOOD_PLAN.replace(DIAG, "")



def sh(cwd, *args, check=True):
    return subprocess.run(args, cwd=cwd, env=ENV, capture_output=True, text=True, check=check)


def council_fixture(cwd, ph):
    """Stand-in for a real council on flagged features: a clean round, seat runs in the ledger, `council record`."""
    try:
        top = Path(sh(cwd, "git", "rev-parse", "--show-toplevel").stdout.strip())
        d = top / json.loads(sh(cwd, sys.executable, str(CLI), "status").stdout)["dir"]
        state = json.loads((d / "state.json").read_text())
    except (subprocess.CalledProcessError, ValueError, KeyError, OSError):
        return
    v = state.get("verdicts", {}).get(ph, {})
    plan = d / "plan.md"
    subject = (hashlib.sha256(plan.read_bytes()).hexdigest() if plan.exists() else None) if ph == "plan" \
        else sh(cwd, "git", "rev-parse", "HEAD").stdout.strip()
    if not state.get("council") or v.get("verdict") == "APPROVE" and subject in (v.get("sha256"), v.get("head")):
        return
    seats = "".join(f"### Seat {c}\n| # | severity | ref | finding |\n|---|---|---|---|\nSeat verdict: APPROVE\n\n"
                    for c in "ABCD")
    (d / f"council-{ph}.md").write_text(f"# Council: {ph}\n\n## Round 1\n\n{seats}")
    ledger = Path(cwd) / sh(cwd, "git", "rev-parse", "--git-common-dir").stdout.strip() / "sdlc-vault" / d.name
    ledger.mkdir(parents=True, exist_ok=True)
    rec = {"ts": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "kind": "agent", "phase": ph,
           "agent": "jb-sdlc-plugin:sdlc-seat", "status": "ok"}
    with (ledger / "activity.jsonl").open("a") as f:
        f.write((json.dumps(rec) + "\n") * 4)
    sh(cwd, sys.executable, str(CLI), "council", "record", ph, check=False)


def cli(cwd, *args, check=True):
    if args[:1] == ("new",) and "--why" not in args:
        args = (*args, "--why", "app.py:1 one file, no risk triggers")
    if args[:1] == ("new",) and "--mode" not in args:
        args = (*args, "--mode", "auto")
    fixture = os.environ.get("SDLC_TEST_NO_COUNCIL_FIXTURE") != "1"
    if fixture and args[:2] in (("approve", "plan"), ("approve", "review")):
        council_fixture(cwd, args[1])
    r = sh(cwd, sys.executable, str(CLI), *args, check=check)
    if args[:1] == ("new",) and r.returncode == 0 and os.environ.get("SDLC_TEST_KEEP_CONFORMANCE") != "1":
        # The conformance gate is exercised by test_conformance.py; the other tests approve review without it.
        f = Path(sh(cwd, "git", "rev-parse", "--show-toplevel").stdout.strip()) / json.loads(r.stdout)["dir"]
        state = sdlc.load(f / "state.json")
        state.pop("conformance", None)
        sdlc.save(state)
    return r


def gate(cwd, tool, tool_input, env=None):
    event = {"tool_name": tool, "tool_input": tool_input, "cwd": str(cwd)}
    return subprocess.run([sys.executable, str(GATE)], input=json.dumps(event),
                          env=env or ENV, capture_output=True, text=True)


class Repo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name).resolve()
        self.remote = base / "remote.git"
        self.repo = base / "repo"
        sh(base, "git", "init", "-q", "--bare", "-b", "main", str(self.remote))
        sh(base, "git", "init", "-q", "-b", "main", str(self.repo))
        (self.repo / "app.py").write_text("x = 1\n")
        sh(self.repo, "git", "add", ".")
        sh(self.repo, "git", "commit", "-qm", "init")
        sh(self.repo, "git", "remote", "add", "origin", str(self.remote))
        sh(self.repo, "git", "push", "-qu", "origin", "main")

    def tearDown(self):
        self.tmp.cleanup()

    def status(self):
        return json.loads(cli(self.repo, "status").stdout)

    def feature_dir(self):
        return self.repo / self.status()["dir"]


class TestLifecycle(Repo):
    def test_full_happy_path_and_hash_bound_approvals(self):
        out = json.loads(cli(self.repo, "new", "Card import", "--track", "full").stdout)
        self.assertEqual(out["branch"], "feature/card-import")
        self.assertEqual(sh(self.repo, "git", "branch", "--show-current").stdout.strip(),
                         "feature/card-import")
        self.assertEqual(self.status()["phase"], "spec")

        # cannot skip ahead
        r = cli(self.repo, "approve", "plan", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not approved yet", r.stderr)

        d = self.feature_dir()
        (d / "spec.md").write_text(GOOD_SPEC)
        cli(self.repo, "approve", "spec", "--note", "user: yes")
        r = cli(self.repo, "approve", "plan", check=False)
        self.assertIn("missing or empty", r.stderr)
        (d / "plan.md").write_text(GOOD_PLAN)
        cli(self.repo, "approve", "plan", "--note", "user: go")
        self.assertEqual(self.status()["phase"], "build")

        # editing an approved plan re-opens it
        (d / "plan.md").write_text(GOOD_PLAN.replace("do it", "do it v2"))
        st = self.status()
        self.assertEqual(st["phase"], "plan")
        self.assertEqual(st["gates"]["plan"], "stale")
        cli(self.repo, "approve", "plan", "--note", "re-approved")

        self.assertIn("--evidence", cli(self.repo, "approve", "build", check=False).stderr)
        cli(self.repo, "approve", "build", "--evidence", "pytest: 3 passed")

        (d / "review.md").write_text("# Review\n\n## Verdict: FAIL\n")
        self.assertIn("Verdict: PASS", cli(self.repo, "approve", "review", check=False).stderr)
        (d / "review.md").write_text("# Review\n\n## Verdict: PASS\n")
        cli(self.repo, "approve", "review")

        self.assertIn("pr.md", cli(self.repo, "approve", "ship", check=False).stderr)
        (d / "pr.md").write_text("Fix totals.\n")
        st = json.loads(cli(self.repo, "approve", "ship").stdout)  # no push, no PR URL needed
        self.assertEqual(st["gates"]["ship"], "approved")
        self.assertIsNone(self.status()["active"])  # done features aren't active

    def test_reopen_clears_later_gates(self):
        cli(self.repo, "new", "Thing", "--track", "full")
        d = self.feature_dir()
        (d / "spec.md").write_text(GOOD_SPEC)
        cli(self.repo, "approve", "spec", "--note", "user: yes")
        (d / "plan.md").write_text(GOOD_PLAN)
        cli(self.repo, "approve", "plan", "--note", "user: yes")
        cli(self.repo, "approve", "build", "--evidence", "ok")
        cli(self.repo, "reopen", "plan", "--note", "scope change")
        g = self.status()["gates"]
        self.assertEqual((g["spec"], g["plan"], g["build"]), ("approved", "open", "open"))


class TestLiteTrack(Repo):
    def test_lite_is_default_and_skips_spec(self):
        out = json.loads(cli(self.repo, "new", "Small tweak").stdout)
        self.assertEqual((out["track"], out["phase"]), ("lite", "plan"))
        d = self.feature_dir()
        self.assertFalse((d / "spec.md").exists())
        self.assertIn("Acceptance criteria", (d / "plan.md").read_text())
        self.assertIn("no spec gate", cli(self.repo, "approve", "spec", check=False).stderr)
        self.assertEqual(gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")}).returncode, 2)
        self.assertIn("still empty", cli(self.repo, "approve", "plan", "--note", "ok", check=False).stderr)
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG)
        cli(self.repo, "approve", "plan", "--note", "user: ok")
        self.assertEqual(self.status()["phase"], "build")
        self.assertEqual(gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")}).returncode, 0)

    def test_escalating_to_full_adds_spec_and_reopens(self):
        cli(self.repo, "new", "Grows")
        (self.feature_dir() / "plan.md").write_text(GOOD_PLAN_NODIAG)
        cli(self.repo, "approve", "plan", "--note", "user: yes")
        st = json.loads(cli(self.repo, "track", "full").stdout)
        self.assertEqual((st["track"], st["phase"]), ("full", "spec"))
        self.assertTrue((self.feature_dir() / "spec.md").exists())
        self.assertEqual(gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")}).returncode, 2)


ROUTE = PLUGIN / "hooks" / "route.py"


def route(cwd, prompt, env=None):
    event = {"hook_event_name": "UserPromptSubmit", "prompt": prompt, "cwd": str(cwd)}
    return subprocess.run([sys.executable, str(ROUTE)], input=json.dumps(event),
                          env=env or ENV, capture_output=True, text=True)


class TestRouter(Repo):
    def test_dev_prompts_get_a_pointer(self):
        for p in ["Implement CSV export for the loan schedule",
                  "can you fix the bug where totals double count",
                  "take this task: add a dark mode setting",
                  "Build a script that renames statement PDFs",
                  "please work on issue 14"]:
            r = route(self.repo, p)
            self.assertEqual(r.returncode, 0)
            self.assertIn("sdlc skill", r.stdout, p)

    def test_non_dev_prompts_add_nothing(self):
        for p in ["what does amortization mean?", "how does the gate hook work?",
                  "summarise my calendar for tomorrow", "/sdlc status", "thanks!"]:
            r = route(self.repo, p)
            self.assertEqual((r.returncode, r.stdout), (0, ""), p)

    def test_active_feature_is_announced_on_any_prompt(self):
        cli(self.repo, "new", "Card import")
        r = route(self.repo, "ok, continue")
        self.assertIn('"Card import"', r.stdout)
        self.assertIn("phase: plan", r.stdout)

    def test_off_switch_and_garbage(self):
        self.assertEqual(route(self.repo, "implement X", env={**ENV, "SDLC_AUTOROUTE": "off"}).stdout, "")
        r = subprocess.run([sys.executable, str(ROUTE)], input="{bad", env=ENV,
                           capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, ""))


class TestWorktrees(Repo):
    def approved_feature(self):
        cli(self.repo, "new", "Lanes")
        d = self.feature_dir()
        (d / "plan.md").write_text(GOOD_PLAN.replace("1. do it", "Lane A (files: a.py)\n1. do it\nLane B (files: b.py)\n2. more"))
        cli(self.repo, "approve", "plan", "--note", "user: yes")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "docs: plan")

    def test_parallel_lanes_build_commit_and_merge(self):
        self.approved_feature()
        lanes = {}
        for lane, fname in (("a", "a.py"), ("b", "b.py")):
            wt = Path(self.tmp.name) / f"wt-{lane}"
            sh(self.repo, "git", "worktree", "add", "-q", "-b", f"lane-{lane}", str(wt))
            # gates inside a lane worktree: edits and commits allowed
            self.assertEqual(gate(wt, "Write", {"file_path": str(wt / fname)}).returncode, 0)
            (wt / fname).write_text(f"{lane} = 1\n")
            sh(wt, "git", "add", fname)
            self.assertEqual(gate(wt, "Bash", {"command": f"git commit -m lane-{lane}"}).returncode, 0)
            sh(wt, "git", "commit", "-qm", f"lane {lane}")
            lanes[lane] = wt
        for lane in lanes:  # merge in lane order on the feature branch
            sh(self.repo, "git", "merge", "--no-ff", "--no-edit", "-q", f"lane-{lane}")
        self.assertTrue((self.repo / "a.py").exists() and (self.repo / "b.py").exists())
        self.assertEqual(self.status()["phase"], "build")  # approvals survive the merges
        for lane, wt in lanes.items():
            sh(self.repo, "git", "worktree", "remove", str(wt))
            sh(self.repo, "git", "branch", "-d", f"lane-{lane}")

    def test_multi_task_worktree_gets_its_own_gated_feature(self):
        wt = Path(self.tmp.name) / "repo-task2"
        sh(self.repo, "git", "worktree", "add", "-q", "-b", "feature/task2", str(wt), "main")
        out = json.loads(cli(wt, "new", "Task two").stdout)
        self.assertEqual(out["branch"], "feature/task2")  # adopted, not re-branched
        self.assertEqual(gate(wt, "Edit", {"file_path": str(wt / "app.py")}).returncode, 2)
        # main checkout is unaffected by the other worktree's feature
        sh(self.repo, "git", "checkout", "-qb", "feature/other")
        self.assertEqual(gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")}).returncode, 0)


class TestDiagrams(Repo):
    def test_full_track_requires_valid_diagrams(self):
        cli(self.repo, "new", "Diagrammed", "--track", "full")
        d = self.feature_dir()
        r = cli(self.repo, "approve", "spec", check=False)
        self.assertIn("needs at least one mermaid diagram", r.stderr)
        (d / "spec.md").write_text("# Spec\n```mermaid\nflowchart TD\n  A[parse(x)] --> end\n```\n")
        r = cli(self.repo, "approve", "spec", check=False)
        self.assertIn("quote the label", r.stderr)
        (d / "spec.md").write_text(GOOD_SPEC)
        cli(self.repo, "approve", "spec", "--note", "user: yes")
        (d / "plan.md").write_text("# Plan, no diagram\n")
        self.assertIn("needs at least one", cli(self.repo, "approve", "plan", check=False).stderr)

    def test_lite_plan_diagram_optional_but_linted(self):
        cli(self.repo, "new", "Small")
        d = self.feature_dir()
        (d / "plan.md").write_text("# Plan\n```mermaid\nflowchart LR\n  A:::ghost --> B\n```\n")
        self.assertIn("no classDef", cli(self.repo, "approve", "plan", check=False).stderr)
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG)
        cli(self.repo, "approve", "plan", "--note", "user: yes")

    def test_check_diagrams_cli_and_shipped_templates(self):
        ok = cli(self.repo, "check-diagrams", str(PLUGIN / "references" / "diagrams.md"),
                 str(PLUGIN / "README.md"))
        self.assertIn("lint clean", ok.stdout)
        bad = self.repo / "bad.md"
        bad.write_text("```mermaid\nsequenceDiagram\n  alt x\n  A->>B: hi\n```\n")
        self.assertIn("blocks vs 0 end", cli(self.repo, "check-diagrams", str(bad), check=False).stderr)


LEAN = PLUGIN / "hooks" / "lean.py"


def lean(tool, tool_input, env=None):
    event = {"hook_event_name": "PostToolUse", "tool_name": tool, "tool_input": tool_input}
    r = subprocess.run([sys.executable, str(LEAN)], input=json.dumps(event),
                       env=env or ENV, capture_output=True, text=True)
    assert r.returncode == 0
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""


NOISY_PY = """# Import os
import os
# Define the function
def total(xs):
    # Initialize the sum
    s = 0
    # Loop over items
    for x in xs:
        # Add x to s
        s += x
    # Return the sum
    return s
"""
CLEAN_PY = """import os


def total(xs):
    # Decimal, not float: statement amounts must round like the bank does.
    return sum(xs, start=Decimal(0))


def load(path):
    with open(path) as f:
        return [Decimal(line) for line in f if line.strip()]
"""


class TestLeanHook(Repo):
    def test_flags_narrating_comment_heavy_code(self):
        msg = lean("Write", {"file_path": "/x/calc.py", "content": NOISY_PY})
        self.assertIn("are comments", msg)
        self.assertIn("restate the code", msg)

    def test_clean_code_and_non_code_files_are_silent(self):
        self.assertEqual(lean("Write", {"file_path": "/x/calc.py", "content": CLEAN_PY}), "")
        self.assertEqual(lean("Write", {"file_path": "/x/README.md", "content": NOISY_PY}), "")

    def test_flags_commented_out_code_in_kotlin_edit(self):
        new = "val a = 1\n// val b = compute(a)\n// println(b);\n// if (a > 0) {\nval c = a\n"
        msg = lean("Edit", {"file_path": "/x/Main.kt", "old_string": "val a = 1", "new_string": new})
        self.assertIn("commented-out code", msg)

    def test_edit_counts_only_added_lines(self):
        old = "\n".join(f"# note {i}" for i in range(10)) + "\nx = 1"
        new = old + "\ny = 2"
        self.assertEqual(lean("Edit", {"file_path": "/x/a.py", "old_string": old, "new_string": new}), "")

    def test_flags_whole_file_rewrite_of_tracked_file(self):
        f = self.repo / "big.py"
        f.write_text("".join(f"v{i} = {i}\n" for i in range(100)))
        sh(self.repo, "git", "add", "big.py")
        sh(self.repo, "git", "commit", "-qm", "big")
        content = f.read_text().replace("v5 = 5", "v5 = 50")
        f.write_text(content)
        msg = lean("Write", {"file_path": str(f), "content": content})
        self.assertIn("use Edit", msg)

    def test_off_switch(self):
        env = {**ENV, "SDLC_LEAN": "off"}
        self.assertEqual(lean("Write", {"file_path": "/x/calc.py", "content": NOISY_PY}, env=env), "")


class TestReviewFindings(Repo):
    """Regression tests for the code-review findings on PR #6."""

    def test_pushed_fresh_branch_is_not_mistaken_for_merged(self):  # finding 1
        sh(self.repo, "git", "checkout", "-qb", "feature/early-push")
        sh(self.repo, "git", "push", "-qu", "origin", "feature/early-push")
        self.assertEqual(gate(self.repo, "Bash", {"command": "git commit -m first"}).returncode, 0)
        out = json.loads(cli(self.repo, "new", "Early push").stdout)
        self.assertEqual(out["branch"], "feature/early-push")
        sh(self.repo, "git", "checkout", "-q", "main")
        sh(self.repo, "git", "checkout", "-qb", "feature/tracks-main", "origin/main")
        self.assertEqual(gate(self.repo, "Bash", {"command": "git commit -m x"}).returncode, 0)

    def test_state_json_cannot_be_edited_to_forge_approval(self):  # finding 3
        cli(self.repo, "new", "Forge")
        d = self.feature_dir()
        state = d / "state.json"
        r = gate(self.repo, "Edit", {"file_path": str(state)})
        self.assertEqual(r.returncode, 2)
        self.assertIn("only by `sdlc.py approve`", r.stderr)
        state.write_text(state.read_text().replace('"approvals": {}', '"approvals": {"plan": {}}'))
        r = gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")})  # shell-forged state
        self.assertEqual(r.returncode, 2)
        self.assertIn("changed outside sdlc.py", r.stderr)
        self.assertEqual(gate(self.repo, "Edit", {"file_path": str(d / "plan.md")}).returncode, 0)

    def test_lint_accepts_valid_mermaid(self):  # finding 6
        import importlib.util
        spec = importlib.util.spec_from_file_location("sdlc", CLI)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        ok = {
            "comma classDef": "flowchart LR\n  A:::a --> B:::b\n  classDef a,b fill:#eee",
            "class with ;": "flowchart LR\n  A --> B\n  class A,B foo;\n  classDef foo fill:#eee",
            "box": "sequenceDiagram\n  box Gray Team\n  participant A\n  end\n  A->>A: hi",
            "front matter": "---\ntitle: Flow\n---\nflowchart LR\n  A --> B",
            "xychart": "xychart-beta\n  x-axis [a, b]\n  bar [1, 2]",
        }
        for name, block in ok.items():
            self.assertEqual(m.lint_mermaid(block), [], name)

    def test_new_twice_same_day_does_not_crash_or_strand_a_branch(self):  # finding 7
        cli(self.repo, "new", "Fix login")
        first = self.feature_dir()
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "wip")
        sh(self.repo, "git", "checkout", "-q", "main")
        r = cli(self.repo, "new", "Fix login", check=False)
        self.assertIn("already exists", r.stderr)
        self.assertEqual(sh(self.repo, "git", "branch", "--show-current").stdout.strip(), "main")
        out = json.loads(cli(self.repo, "new", "Fix login again").stdout)
        self.assertNotEqual(out["dir"], str(first.relative_to(self.repo)))

    def test_same_slug_dir_gets_a_suffix(self):  # finding 7 (dir collision on a fresh branch)
        (self.repo / "docs" / "sdlc").mkdir(parents=True)
        import datetime as dt
        (self.repo / "docs" / "sdlc" / f"{dt.date.today().isoformat()}-dup").mkdir()
        out = json.loads(cli(self.repo, "new", "Dup").stdout)
        self.assertTrue(out["dir"].endswith("-dup-2"))

    def test_lean_ignores_c_pointer_writes(self):  # finding 9
        new = "void f(int *out, char *buf) {\n*out = len;\n*buf = 0;\n}\n"
        self.assertEqual(lean("Edit", {"file_path": "/x/f.c", "old_string": "", "new_string": new}), "")

    def test_new_pulls_the_base_before_branching(self):  # finding 10
        other = Path(self.tmp.name) / "other"
        sh(Path(self.tmp.name), "git", "clone", "-q", str(self.remote), str(other))
        (other / "merged.py").write_text("y = 1\n")
        sh(other, "git", "add", ".")
        sh(other, "git", "commit", "-qm", "merged elsewhere")
        sh(other, "git", "push", "-q", "origin", "main")
        cli(self.repo, "new", "After merge")
        self.assertTrue((self.repo / "merged.py").exists())


class TestNoPublishAndEvidence(Repo):
    def test_never_pushes_opens_or_merges_prs(self):
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        for cmd in ("git push -u origin HEAD", "git -C . push", "gh pr create --fill"):
            r = gate(self.repo, "Bash", {"command": cmd})
            self.assertEqual(r.returncode, 0, cmd)
            out = json.loads(r.stdout)["hookSpecificOutput"]
            self.assertEqual((out["hookEventName"], out["permissionDecision"]), ("PreToolUse", "ask"))
            self.assertTrue(out["permissionDecisionReason"])
        for cmd in ("gh pr merge 6 --squash", "git push --force", "git push -f origin HEAD",
                    "git push --force-with-lease", "git push origin +HEAD", "git push origin HEAD:main",
                    "git push origin main", "git push --delete origin x", "git push origin :x",
                    "git push --mirror", "cd . && git push", "cd . && git push && git push --force"):
            r = gate(self.repo, "Bash", {"command": cmd})
            self.assertEqual(r.returncode, 2, cmd)
            self.assertIn("never", r.stderr)
        sh(self.repo, "git", "checkout", "-q", "main")
        self.assertEqual(gate(self.repo, "Bash", {"command": "git push"}).returncode, 2)
        sh(self.repo, "git", "checkout", "-q", "feature/x")
        self.assertEqual(gate(self.repo, "Bash", {"command": "git merge --no-ff lane-a"}).returncode, 0)
        sh(self.repo, "git", "checkout", "-q", "main")  # merging into the base: refused by git itself
        (self.repo / "m.py").write_text("m = 1\n")
        sh(self.repo, "git", "checkout", "-q", "feature/x")
        sh(self.repo, "git", "add", ".")
        sh(self.repo, "git", "commit", "-qm", "x work")
        sh(self.repo, "git", "checkout", "-q", "main")
        r = run(self.repo, "git", "merge", "--no-ff", "-q", "-m", "m", "feature/x", env=claude_env())
        self.assertNotEqual(r.returncode, 0)

    def test_approval_needs_evidence_no_open_questions_and_user_words(self):
        cli(self.repo, "new", "Evidence")
        d = self.feature_dir()
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG.replace("None\n", "- which currency?\n"))
        self.assertIn("open question", cli(self.repo, "approve", "plan", "--note", "ok", check=False).stderr)
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG.replace("app.py:1 sets x = 1", "it probably works"))
        self.assertIn("must cite", cli(self.repo, "approve", "plan", "--note", "ok", check=False).stderr)
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG)
        self.assertIn("--note is required", cli(self.repo, "approve", "plan", check=False).stderr)
        cli(self.repo, "approve", "plan", "--note", "user: approved as written")


def load_module(path, name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class TestSecondReview(Repo):
    """Regression tests for the second code review of PR #6."""

    def test_push_is_blocked_whatever_wraps_it(self):  # findings 1 + 2
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        for cmd in ("timeout 30 git push", "nice -n 5 git push", "sudo -u me git push",
                    "sleep 0 & git push", 'echo "$(git push)"', "bash -c 'git push origin HEAD'",
                    "gh  pr  merge 2", 'sh -c "gh pr merge 1"'):
            self.assertEqual(gate(self.repo, "Bash", {"command": cmd}).returncode, 2, cmd)
        for cmd in ("git stash push -m wip", "git log --oneline", "echo pushing"):
            self.assertEqual(gate(self.repo, "Bash", {"command": cmd}).returncode, 0, cmd)
        msg = "git commit -F - <<'EOF'\nnever git push from the SDLC\nEOF"
        self.assertEqual(gate(self.repo, "Bash", {"command": msg}).returncode, 0)

    def test_wrapped_commit_on_main_is_still_checked(self):  # findings 1 + 2
        for cmd in ("timeout 30 git commit -m x", "sleep 0 & git commit -m x"):
            self.assertEqual(gate(self.repo, "Bash", {"command": cmd}).returncode, 2, cmd)

    def test_reapproving_changed_spec_reopens_later_gates(self):  # finding 3
        cli(self.repo, "new", "Reopen", "--track", "full")
        d = self.feature_dir()
        (d / "spec.md").write_text(GOOD_SPEC)
        cli(self.repo, "approve", "spec", "--note", "yes")
        (d / "plan.md").write_text(GOOD_PLAN)
        cli(self.repo, "approve", "plan", "--note", "yes")
        cli(self.repo, "approve", "build", "--evidence", "ok")
        (d / "spec.md").write_text(GOOD_SPEC.replace("AC1: given x, then y", "AC1: given x, then z"))
        st = json.loads(cli(self.repo, "approve", "spec", "--note", "yes, new AC").stdout)
        self.assertEqual(st["phase"], "plan")
        self.assertEqual((st["gates"]["plan"], st["gates"]["build"]), ("open", "open"))

    def test_dropping_to_lite_needs_user_and_reopens_plan(self):  # finding 4
        cli(self.repo, "new", "Downgrade", "--track", "full")
        d = self.feature_dir()
        (d / "spec.md").write_text(GOOD_SPEC)
        cli(self.repo, "approve", "spec", "--note", "yes")
        (d / "plan.md").write_text(GOOD_PLAN)
        cli(self.repo, "approve", "plan", "--note", "yes")
        self.assertIn("--note", cli(self.repo, "track", "lite", check=False).stderr)
        st = json.loads(cli(self.repo, "track", "lite", "--note", "user: lite is fine").stdout)
        self.assertEqual(st["phase"], "plan")
        self.assertEqual(gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")}).returncode, 2)

    def test_old_merged_pr_on_a_recreated_branch_is_ignored(self):  # finding 5
        m = load_module(CLI, "sdlc_mod")
        prs = [{"number": 7, "state": "MERGED", "mergedAt": "2026-01-01T00:00:00Z"}]
        created_after = dt.datetime(2026, 2, 1, tzinfo=dt.timezone.utc).timestamp()
        created_before = dt.datetime(2025, 12, 1, tzinfo=dt.timezone.utc).timestamp()
        self.assertIsNone(m.pick_merged(prs, created_after))
        self.assertEqual(m.pick_merged(prs, created_before), 7)
        self.assertIsNone(m.pick_merged(prs + [{"number": 9, "state": "OPEN"}], created_before))
        sh(self.repo, "git", "checkout", "-qb", "feature/stamp")
        self.assertIsNotNone(m._branch_created(self.repo, "feature/stamp"))

    def test_quoted_arrows_are_not_writes(self):  # finding 6
        cli(self.repo, "new", "Arrows")
        for cmd in ('git commit -m "spec -> plan"', 'echo "a > b"', "echo 'x >> y'"):
            self.assertEqual(gate(self.repo, "Bash", {"command": cmd}).returncode, 0, cmd)


    def test_new_honours_base_from_main(self):  # finding 7
        sh(self.repo, "git", "checkout", "-qb", "develop")
        (self.repo / "dev_only.py").write_text("d = 1\n")
        sh(self.repo, "git", "add", ".")
        sh(self.repo, "git", "commit", "-qm", "develop work")
        sh(self.repo, "git", "push", "-qu", "origin", "develop")
        sh(self.repo, "git", "checkout", "-q", "main")
        out = json.loads(cli(self.repo, "new", "On develop", "--base", "develop").stdout)
        self.assertEqual(out["base"], "develop")
        self.assertTrue((self.repo / "dev_only.py").exists())
        upstream = sh(self.repo, "git", "rev-parse", "--abbrev-ref", "@{u}", check=False)
        self.assertNotEqual(upstream.returncode, 0)  # not tracking origin/develop

    def test_merge_on_github_detected_without_manual_fetch(self):  # finding 8
        sh(self.repo, "git", "checkout", "-qb", "feature/m")
        (self.repo / "app.py").write_text("x = 9\n")
        sh(self.repo, "git", "commit", "-qam", "change")
        sh(self.repo, "git", "push", "-qu", "origin", "feature/m")
        other = Path(self.tmp.name) / "gh-side"
        sh(Path(self.tmp.name), "git", "clone", "-q", str(self.remote), str(other))
        sh(other, "git", "merge", "-q", "--ff-only", "origin/feature/m")
        sh(other, "git", "push", "-q", "origin", "main", ":feature/m")
        r = gate(self.repo, "Bash", {"command": "git commit -m more"})
        self.assertEqual(r.returncode, 2)
        self.assertIn("merged", r.stderr)

    def test_review_template_is_not_a_pass(self):  # finding 9
        tpl = (PLUGIN / "skills" / "sdlc-review" / "SKILL.md").read_text()
        cli(self.repo, "new", "Tpl")
        d = self.feature_dir()
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG)
        cli(self.repo, "approve", "plan", "--note", "yes")
        cli(self.repo, "approve", "build", "--evidence", "ok")
        (d / "review.md").write_text(tpl.split("~~~markdown")[-1] if "~~~markdown" in tpl
                                     else tpl.split("```markdown")[-1])
        self.assertIn("Verdict: PASS", cli(self.repo, "approve", "review", check=False).stderr)

    def test_router_ignores_noun_forms(self):  # finding 10
        for p in ("List the developer settings in this repo", "Summarize the implementation notes",
                  "who refactored this last year?"):
            self.assertEqual(route(self.repo, p).stdout, "", p)
        for p in ("Implement CSV export", "please refactor the parser", "can you develop a widget"):
            self.assertIn("sdlc skill", route(self.repo, p).stdout, p)


class TestThirdReview(Repo):
    """Regression tests for the third code review of PR #6 (reviewer's own repros)."""

    def blocked(self, cmd, cwd=None):
        return gate(cwd or self.repo, "Bash", {"command": cmd}).returncode == 2

    def test_pushes_the_regex_missed(self):  # finding 1
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        for cmd in ('git -c user.name="A B" push origin feat',
                    "gh -R o/r pr create", "gh --repo o/r pr merge 3"):
            self.assertTrue(self.blocked(cmd), cmd)

    def test_absolute_path_git(self):  # finding 2
        self.assertTrue(self.blocked("/usr/bin/git commit -m x"))  # on main
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        self.assertTrue(self.blocked("/opt/homebrew/bin/git push origin feat"))

    def test_here_strings_and_shifts_do_not_hide_lines(self):  # finding 3
        self.assertTrue(self.blocked("cat <<< hi\ngit commit -m x"))
        self.assertTrue(self.blocked("echo $((a<<b))\ngit commit -m x"))
        self.assertTrue(self.blocked("cat <<EOF\nno terminator\ngit commit -m x"))

    def test_bsd_sed_on_plan_docs_is_allowed(self):  # finding 7
        cli(self.repo, "new", "Sed")
        d = self.status()["dir"]
        self.assertFalse(self.blocked(f"sed -i '' 's/a/b/' {d}/plan.md"))
        self.assertFalse(self.blocked(f"sed -i.bak -e 's/a/b/' -e 's/c/d/' {d}/plan.md"))

    def test_gate_hook_blocks_on_timeout_and_has_budget(self):  # finding 8
        cfg = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())
        h = cfg["hooks"]["PreToolUse"][0]["hooks"][0]
        self.assertEqual(h["onFailure"], "block")
        self.assertGreaterEqual(h["timeout"], 30)
        src = CLI.read_text()
        self.assertIn('timeout=4', src.split("def _merged_pr")[1].split("def ")[0])
        self.assertIn('"--prune", "-q", "origin", timeout=4', src)

    def test_failed_fetch_is_throttled(self):  # finding 8
        m = load_module(CLI, "sdlc_fetch")
        sh(self.repo, "git", "remote", "set-url", "origin", "/nonexistent/remote.git")
        m.refresh_remote(self.repo)
        stamp = self.repo / ".git" / "sdlc-fetch-stamp"
        self.assertTrue(stamp.exists())
        before = stamp.stat().st_mtime
        m.refresh_remote(self.repo)
        self.assertEqual(stamp.stat().st_mtime, before)

    def test_lint_header_semicolon(self):  # finding 9
        m = load_module(CLI, "sdlc_lint")
        self.assertEqual(m.lint_mermaid("graph TD;\n  A-->B"), [])
        self.assertEqual(m.lint_mermaid("flowchart LR;\n  A-->B"), [])

    def test_evidence_and_none_are_strict(self):  # finding 10
        cli(self.repo, "new", "Strict")
        d = self.feature_dir()
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG.replace("app.py:1 sets x = 1", "I checked, e.g. the loader"))
        self.assertIn("must cite", cli(self.repo, "approve", "plan", "--note", "ok", check=False).stderr)
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG.replace("None\n", "None of these are decided: should we cache?\n"))
        self.assertIn("open question", cli(self.repo, "approve", "plan", "--note", "ok", check=False).stderr)
        for ok in ("- src/loader/io.py:12 opens the file", "- `uv run pytest -q` -> 3 failed", "- nothing existing"):
            (d / "plan.md").write_text(GOOD_PLAN_NODIAG.replace("- app.py:1 sets x = 1", ok))
            r = cli(self.repo, "approve", "plan", "--note", "ok", check=False)
            self.assertEqual(r.returncode, 0, (ok, r.stderr))
            cli(self.repo, "reopen", "plan")


GITHOOKS = PLUGIN / "githooks"
SESSION = PLUGIN / "hooks" / "session.py"
DRIFT = PLUGIN / "hooks" / "drift.py"


def claude_env(**extra):
    """Environment of a Claude Code Bash command with the session hooks installed."""
    env = {**ENV, "CLAUDECODE": "1", "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.hooksPath",
           "GIT_CONFIG_VALUE_0": str(GITHOOKS), "SDLC_NO_FETCH": "1"}
    env.pop("SDLC_ALLOW_PUSH", None)
    env.update(extra)
    return env


def run(cwd, *args, env):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)


class TestGitHooks(Repo):
    """Git-level enforcement: holds however the command is spelled."""

    def test_push_refused_in_claude_sessions_only(self):
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        env = claude_env()
        for args in (["git", "push", "-q", "origin", "HEAD"],
                     ["/usr/bin/git", "push", "-q", "origin", "HEAD"],
                     ["git", "-c", "alias.p=push", "p", "-q", "origin", "HEAD"],
                     ["sh", "-c", "timeout_free=1 git push -q origin HEAD"]):
            r = run(self.repo, *args, env=env)
            self.assertNotEqual(r.returncode, 0, args)
            self.assertIn("push not confirmed", r.stderr, args)
        self.assertEqual(run(self.repo, "git", "push", "-q", "origin", "HEAD",
                             env=claude_env(SDLC_ALLOW_PUSH="1")).returncode, 0)
        user_env = {k: v for k, v in env.items() if k != "CLAUDECODE"}
        sh(self.repo, "git", "push", "-q", "origin", "--delete", "feature/x")
        self.assertEqual(run(self.repo, "git", "push", "-q", "origin", "HEAD", env=user_env).returncode, 0)

    def test_pre_commit_checks_branch_and_plan(self):
        env = claude_env()
        (self.repo / "app.py").write_text("x = 2\n")
        r = run(self.repo, "git", "commit", "-qam", "on main", env=env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("main", r.stderr)
        sh(self.repo, "git", "checkout", "-q", "app.py")
        cli(self.repo, "new", "Hooked")
        d = self.feature_dir()
        run(self.repo, "git", "add", "-A", env=env)
        self.assertEqual(run(self.repo, "git", "commit", "-qm", "docs only", env=env).returncode, 0)
        (self.repo / "app.py").write_text("x = 3\n")
        r = run(self.repo, "git", "commit", "-qam", "code", env=env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no approved plan", r.stderr)
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG)
        cli(self.repo, "approve", "plan", "--note", "user: yes")
        run(self.repo, "git", "add", "-A", env=env)
        self.assertEqual(run(self.repo, "git", "commit", "-qm", "code", env=env).returncode, 0)

    def test_chains_to_the_repos_own_hooks(self):
        env = claude_env()
        sh(self.repo, "git", "checkout", "-qb", "feature/chain")
        own = self.repo / ".git" / "hooks"
        (own / "pre-commit").write_text("#!/bin/sh\ntouch \"$(git rev-parse --show-toplevel)/.ran-pre-commit\"\n")
        (own / "commit-msg").write_text("#!/bin/sh\ngrep -q ticket \"$1\" || { echo needs ticket >&2; exit 1; }\n")
        for h in own.iterdir():
            h.chmod(0o755)
        (self.repo / "b.py").write_text("b = 1\n")
        run(self.repo, "git", "add", "b.py", env=env)
        r = run(self.repo, "git", "commit", "-qm", "no id", env=env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("needs ticket", r.stderr)
        self.assertEqual(run(self.repo, "git", "commit", "-qm", "ticket 1", env=env).returncode, 0)
        self.assertTrue((self.repo / ".ran-pre-commit").exists())
        custom = Path(self.tmp.name) / "custom-hooks"
        custom.mkdir()
        (custom / "post-commit").write_text("#!/bin/sh\ntouch \"$(git rev-parse --show-toplevel)/.ran-custom\"\n")
        (custom / "post-commit").chmod(0o755)
        sh(self.repo, "git", "config", "--local", "core.hooksPath", str(custom))
        (self.repo / "c.py").write_text("c = 1\n")
        run(self.repo, "git", "add", "c.py", env=env)
        self.assertEqual(run(self.repo, "git", "commit", "-qm", "ticket 2", env=env).returncode, 0)
        self.assertTrue((self.repo / ".ran-custom").exists())


class TestLinkedWorktreeHooks(Repo):
    """Git hands a linked worktree's hooks GIT_DIR, unlike the main checkout's."""

    def lane(self, approve):
        cli(self.repo, "new", "Earlier")
        d = self.feature_dir()
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG)
        cli(self.repo, "approve", "plan", "--note", "user: yes")
        cli(self.repo, "approve", "build", "--evidence", "ok")
        (d / "review.md").write_text("# Review\n\n## Verdict: PASS\n")
        cli(self.repo, "approve", "review")
        (d / "pr.md").write_text("Earlier.\n")
        cli(self.repo, "approve", "ship")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "docs: earlier")
        sh(self.repo, "git", "checkout", "-q", "main")
        sh(self.repo, "git", "merge", "-q", "--ff-only", "feature/earlier")
        sh(self.repo, "git", "push", "-q", "origin", "main")
        cli(self.repo, "new", "Current")
        if approve:
            (self.feature_dir() / "plan.md").write_text(GOOD_PLAN_NODIAG)
            cli(self.repo, "approve", "plan", "--note", "user: yes")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "docs: current")
        rel = self.status()["dir"]
        wt = Path(self.tmp.name).resolve() / "wt"
        sh(self.repo, "git", "worktree", "add", "-q", "-b", "lane-a", str(wt))
        (wt / "a.py").write_text("a = 1\n")
        sh(wt, "git", "add", "a.py")
        return wt, wt / rel / "state.json"

    def commit(self, wt):
        return run(wt, "git", "commit", "-qm", "code", env=claude_env())

    def test_approved_code_commits(self):
        wt, _ = self.lane(approve=True)
        r = self.commit(wt)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_unapproved_code_is_refused_by_name(self):
        wt, _ = self.lane(approve=False)
        r = self.commit(wt)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("'Current' has no approved plan", r.stderr)

    def test_tampered_state_is_refused(self):
        wt, state = self.lane(approve=True)
        state.write_text(state.read_text().replace('"Current"', '"Forged"'))
        r = self.commit(wt)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("unreadable", r.stderr)
        sh(wt, "git", "add", str(state))
        r = self.commit(wt)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("edited outside sdlc.py", r.stderr)


class TestSessionInstaller(Repo):
    def test_env_file_routes_git_through_plugin_hooks(self):
        envf = Path(self.tmp.name) / "env.sh"
        r = subprocess.run([sys.executable, str(SESSION)], env={**ENV, "CLAUDE_ENV_FILE": str(envf)},
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        base_env = {k: v for k, v in ENV.items() if not k.startswith(("GIT_CONFIG", "SDLC_GITHOOKS"))}
        probe = f". {envf}; . {envf}; echo $GIT_CONFIG_COUNT; git config --get core.hooksPath"
        out = subprocess.run(["sh", "-c", probe], cwd=self.repo, env=base_env,
                             capture_output=True, text=True).stdout.split()
        self.assertEqual(out, ["1", str(GITHOOKS)])  # sourced twice, installed once
        out = subprocess.run(["sh", "-c", f". {envf}; echo $GIT_CONFIG_COUNT"], cwd=self.repo,
                             env={**base_env, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "user.name",
                                  "GIT_CONFIG_VALUE_0": "x"}, capture_output=True, text=True).stdout.split()
        self.assertEqual(out, ["2"])  # appends after existing command-scope config
        off = subprocess.run(["sh", "-c", f". {envf}; echo ${{GIT_CONFIG_COUNT:-none}}"], cwd=self.repo,
                             env={**base_env, "SDLC_GATES": "off"}, capture_output=True, text=True).stdout.split()
        self.assertEqual(off, ["none"])
        self.assertTrue(all(os.access(f, os.X_OK) for f in GITHOOKS.iterdir()))


class TestDriftAndState(Repo):
    def drift_msg(self):
        ev = {"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": str(self.repo)}
        r = subprocess.run([sys.executable, str(DRIFT)], input=json.dumps(ev), env=ENV,
                           capture_output=True, text=True)
        return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""

    def test_unapproved_code_changes_are_reported_but_old_dirt_is_not(self):
        (self.repo / "scratch.txt").write_text("pre-existing\n")  # dirty before the feature
        cli(self.repo, "new", "Drift")
        self.assertEqual(self.drift_msg(), "")
        (self.repo / "src").mkdir()
        (self.repo / "src" / "sneaky.py").write_text("x = 1\n")  # e.g. python -c wrote it
        (self.repo / "app.py").write_text("x = 99\n")
        msg = self.drift_msg()
        self.assertIn("src/sneaky.py", msg)
        self.assertIn("app.py", msg)
        self.assertNotIn("scratch.txt", msg)
        (self.feature_dir() / "plan.md").write_text(GOOD_PLAN_NODIAG)
        cli(self.repo, "approve", "plan", "--note", "user: yes")
        self.assertEqual(self.drift_msg(), "")

    def test_corrupt_state_blocks_instead_of_disabling(self):
        cli(self.repo, "new", "Corrupt")
        state = self.feature_dir() / "state.json"
        for bad in ('<<<<<<< HEAD\n{"title": "a"}\n=======\n', '{"title": "x", "branch": "b", "approvals": null}'):
            state.write_text(bad)
            r = gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")})
            self.assertEqual(r.returncode, 2, bad)
            self.assertIn("unreadable", cli(self.repo, "status", check=False).stderr)

    def test_deleted_feature_folder_still_gates(self):
        cli(self.repo, "new", "Vanish")
        d = self.feature_dir()
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "docs")
        import shutil
        shutil.rmtree(d)  # e.g. done by a command the text gate didn't understand
        r = gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")})
        self.assertEqual(r.returncode, 2)
        self.assertIn("deleted", cli(self.repo, "status", check=False).stderr)

    def test_conformance_md_is_not_editable(self):
        cli(self.repo, "new", "Conf")
        d = self.status()["dir"]
        for tool in ("Write", "Edit"):
            for name in ("conformance.md", "Conformance.MD"):
                r = gate(self.repo, tool, {"file_path": str(self.repo / d / name)})
                self.assertEqual(r.returncode, 2, (tool, name))


class TestFourthReview(Repo):
    def blocked(self, cmd):
        return gate(self.repo, "Bash", {"command": cmd}).returncode == 2

    def test_shell_fed_heredoc_push_is_seen(self):  # finding 3
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        self.assertTrue(self.blocked("bash <<'EOF'\ngit push origin HEAD\nEOF"))
        self.assertFalse(self.blocked("git commit -F - <<'EOF'\nmention git push here\nEOF"))

    def test_aliases_gh_api_and_hook_evasion(self):  # finding 5
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        sh(self.repo, "git", "config", "alias.p", "push")
        sh(self.repo, "git", "config", "alias.sync", "!git fetch && git push")
        for cmd in ("gh api repos/o/r/pulls -f title=x",
                    "gh api -X PUT repos/o/r/pulls/3/merge", "git commit --no-verify -m x",
                    "git -c core.hooksPath=/dev/null commit -m x", "GIT_CONFIG_COUNT=0 git commit -m x",
                    "unset GIT_CONFIG_COUNT; git commit -m x"):
            self.assertTrue(self.blocked(cmd), cmd)
        self.assertFalse(self.blocked("gh api repos/o/r/pulls -X GET"))
        self.assertFalse(self.blocked("git st"))

    def test_internal_error_on_git_command_fails_closed(self):  # finding 7
        ev = {"tool_name": "Bash", "tool_input": {"command": "git commit -m x"}, "cwd": 123}
        r = subprocess.run([sys.executable, str(GATE)], input=json.dumps(ev), env=ENV,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        ev["tool_input"]["command"] = "ls"
        r = subprocess.run([sys.executable, str(GATE)], input=json.dumps(ev), env=ENV,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)

    def test_router_with_leading_newline(self):  # nit
        self.assertIn("sdlc skill", route(self.repo, "\nimplement caching").stdout)


class TestFifthReview(Repo):
    def blocked(self, cmd):
        return gate(self.repo, "Bash", {"command": cmd}).returncode == 2

    def approved(self, title="Approved"):
        cli(self.repo, "new", title)
        d = self.feature_dir()
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG)
        cli(self.repo, "approve", "plan", "--note", "user: yes")
        return d

    def test_tree_commands_work_once_plan_is_approved(self):  # finding 1
        self.approved()
        for cmd in ("git merge --no-ff --no-edit lane-a", "git merge --abort", "git pull",
                    "git apply p.diff", "git stash pop", "git reset --hard HEAD", "git checkout -- ."):
            self.assertFalse(self.blocked(cmd), cmd)

    def test_case_variants_of_state_json(self):  # finding 2
        cli(self.repo, "new", "Case")
        d = self.status()["dir"]
        for name in ("State.json", "STATE.JSON"):
            self.assertEqual(gate(self.repo, "Write", {"file_path": str(self.repo / d / name)}).returncode, 2)

    def test_inline_env_cannot_switch_gates_off(self):  # finding 3
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        for cmd in ("CLAUDECODE= git commit -am wip", "SDLC_GATES=off git commit -am wip",
                    "SDLC_ALLOW_PUSH=1 git push", "env -i git commit -m x", "env -u CLAUDECODE git push",
                    "export SDLC_GATES=off", "unset CLAUDECODE", "bash -c 'SDLC_GATES=off git commit -m x'"):
            self.assertTrue(self.blocked(cmd), cmd)
        self.assertFalse(self.blocked('SDLC="python3 sdlc.py"; $SDLC status'))

    def test_reopened_plan_keeps_approved_work(self):  # finding 4
        d = self.approved()
        drift_ev = {"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": str(self.repo)}
        run_drift = lambda: subprocess.run([sys.executable, str(DRIFT)], input=json.dumps(drift_ev),
                                           env=ENV, capture_output=True, text=True).stdout
        (self.repo / "app.py").write_text("x = 'built under approval'\n")
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG.replace("do it", "do it better"))  # gate re-opens
        self.assertEqual(run_drift(), "")  # build work is not reported
        (self.repo / "new_after_reopen.py").write_text("y = 1\n")
        self.assertIn("new_after_reopen.py", run_drift())
        self.assertNotIn("app.py", run_drift())

    def test_quoted_mentions_are_data(self):  # finding 5 (nit)
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        for cmd in ('grep -rn "git push" .', 'git commit -m "docs: never git push"', "rg 'gh pr create'"):
            self.assertFalse(self.blocked(cmd), cmd)
        for cmd in ('echo "$(git push)"', "bash -c 'git push'", "eval 'git push'"):
            self.assertTrue(self.blocked(cmd), cmd)

    def test_base_branch_ref_cannot_be_moved(self):  # finding 6 (nit)
        env = claude_env()
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        (self.repo / "w.py").write_text("w = 1\n")
        sh(self.repo, "git", "add", ".")
        sh(self.repo, "git", "commit", "-qm", "work")
        for args in (["git", "branch", "-f", "main", "HEAD"], ["git", "update-ref", "refs/heads/main", "HEAD"]):
            r = run(self.repo, *args, env=env)
            self.assertNotEqual(r.returncode, 0, args)
        self.assertNotEqual(sh(self.repo, "git", "rev-parse", "main").stdout,
                            sh(self.repo, "git", "rev-parse", "HEAD").stdout)
        other = Path(self.tmp.name) / "upstream"  # fast-forward to origin/main stays allowed
        sh(Path(self.tmp.name), "git", "clone", "-q", str(self.remote), str(other))
        (other / "u.py").write_text("u = 1\n")
        sh(other, "git", "add", ".")
        sh(other, "git", "commit", "-qm", "upstream")
        sh(other, "git", "push", "-q", "origin", "main")
        sh(self.repo, "git", "checkout", "-q", "main")
        self.assertEqual(run(self.repo, "git", "pull", "-q", "--ff-only", env=env).returncode, 0)

    def test_rename_entries_parse_cleanly(self):  # finding 7 (nit)
        m = load_module(CLI, "sdlc_ren")
        cli(self.repo, "new", "Rename")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "docs")
        sh(self.repo, "git", "mv", "app.py", "renamed.py")
        dirty = m.dirty_code(self.repo)
        self.assertEqual(sorted(dirty), ["app.py", "renamed.py"])
        self.assertEqual(dirty["app.py"], "")  # renamed away = deleted at its old path


class TestSixthReview(Repo):
    def blocked(self, cmd, cwd=None):
        return gate(cwd or self.repo, "Bash", {"command": cmd}).returncode == 2

    def test_drift_revert_path_works_and_is_scoped(self):  # finding 1
        (self.repo / "keep.txt").write_text("user's pre-existing edit\n")
        cli(self.repo, "new", "Revert")
        (self.repo / "app.py").write_text("x = 'unapproved'\n")
        (self.repo / "new.py").write_text("n = 1\n")
        (self.repo / "keep.txt").write_text("changed after baseline\n")
        self.assertIn("revert-drift", subprocess.run(
            [sys.executable, str(DRIFT)], input=json.dumps({"tool_name": "Bash", "cwd": str(self.repo)}),
            env=ENV, capture_output=True, text=True).stdout)
        self.assertIn("isn't in the drift list", cli(self.repo, "revert-drift", "README.md", check=False).stderr)
        cli(self.repo, "revert-drift", "app.py", "new.py", "keep.txt")
        self.assertEqual((self.repo / "app.py").read_text(), "x = 1\n")
        self.assertFalse((self.repo / "new.py").exists())
        self.assertEqual((self.repo / "keep.txt").read_text(), "user's pre-existing edit\n")
        self.assertFalse(self.blocked(f"python3 {CLI} revert-drift app.py"))

    def test_deleted_uncommitted_feature_fails_closed(self):  # finding 2
        cli(self.repo, "new", "Untracked")
        import shutil
        shutil.rmtree(self.feature_dir())  # however it happened
        r = gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")})
        self.assertEqual(r.returncode, 2)
        self.assertIn("--note", cli(self.repo, "abandon", check=False).stderr)
        cli(self.repo, "abandon", "--note", "user: drop it")
        self.assertEqual(gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")}).returncode, 0)

    def test_alias_cannot_carry_hook_overrides(self):  # finding 4
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        sh(self.repo, "git", "config", "alias.ci", "commit")
        self.assertTrue(self.blocked("git -c core.hooksPath=/dev/null ci -m x"))
        self.assertTrue(self.blocked("git -c core.hooksPath=/dev/null status"))

    def test_quoted_env_names_are_data(self):  # finding 5
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        for cmd in ('grep -n "SDLC_GATES=off" README.md', 'git commit -m "document SDLC_ALLOW_PUSH=1"',
                    "rg 'CLAUDECODE=1' docs"):
            self.assertFalse(self.blocked(cmd), cmd)
        for cmd in ("SDLC_GATES=off git commit -m x", "bash -c 'SDLC_GATES=off git commit -m x'",
                    "export GIT_CONFIG_COUNT=0", "env --unset=CLAUDECODE git push"):
            self.assertTrue(self.blocked(cmd), cmd)

    def test_fork_upstream_fast_forward_is_allowed(self):  # finding 6
        up = Path(self.tmp.name) / "upstream.git"
        sh(Path(self.tmp.name), "git", "clone", "-q", "--bare", str(self.remote), str(up))
        sh(self.repo, "git", "remote", "add", "upstream", str(up))
        other = Path(self.tmp.name) / "up-work"
        sh(Path(self.tmp.name), "git", "clone", "-q", str(up), str(other))
        (other / "f.py").write_text("f = 1\n")
        sh(other, "git", "add", ".")
        sh(other, "git", "commit", "-qm", "upstream change")
        sh(other, "git", "push", "-q", "origin", "main")
        env = claude_env()
        self.assertEqual(run(self.repo, "git", "pull", "-q", "--ff-only", "upstream", "main", env=env).returncode, 0)

    def test_handoff_push_is_allowed_for_the_user(self):  # finding 10
        sh(self.repo, "git", "checkout", "-qb", "feature/handoff")
        r = run(self.repo, "git", "push", "-q", "-u", "origin", "feature/handoff",
                env=claude_env(SDLC_ALLOW_PUSH="1"))  # what `! SDLC_ALLOW_PUSH=1 git push` does
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("SDLC_ALLOW_PUSH=1", (PLUGIN / "skills" / "sdlc-ship" / "SKILL.md").read_text())


class TestSeventhReview(Repo):
    def blocked(self, cmd):
        return gate(self.repo, "Bash", {"command": cmd}).returncode == 2

    def test_pull_is_allowed_for_recovery(self):  # finding 1
        self.assertFalse(self.blocked("git checkout main && git pull"))
        self.assertFalse(self.blocked("git pull --ff-only"))

    def test_plumbing_is_not_commit_or_merge(self):  # finding 2
        for cmd in ("git merge-base main HEAD", "git merge-tree a b", "git commit-tree HEAD^{tree} -m x",
                    "git commit-graph write"):
            self.assertFalse(self.blocked(cmd), cmd)  # on main
        self.assertTrue(self.blocked("git commit -m x"))

    def test_done_feature_with_deleted_folder_does_not_block(self):  # finding 3
        cli(self.repo, "new", "Shipped")
        d = self.feature_dir()
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG)
        cli(self.repo, "approve", "plan", "--note", "yes")
        cli(self.repo, "approve", "build", "--evidence", "ok")
        (d / "review.md").write_text("# Review\n## Verdict: PASS\n")
        cli(self.repo, "approve", "review")
        (d / "pr.md").write_text("PR\n")
        cli(self.repo, "approve", "ship")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "shipped")
        import shutil
        shutil.rmtree(d)
        self.assertEqual(gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")}).returncode, 0)

    def test_quoted_hook_words_are_data(self):  # finding 5
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        for cmd in ('git commit -m "mention core.hooksPath fix"', "git log --grep=--no-verify",
                    "git log --grep='GIT_CONFIG_COUNT'"):
            self.assertFalse(self.blocked(cmd), cmd)
        for cmd in ('git -c "core.hooksPath=/dev/null" commit -m x', 'git commit "--no-verify" -m x'):
            self.assertTrue(self.blocked(cmd), cmd)

    def test_abandon_reports_truthfully(self):  # finding 6
        cli(self.repo, "new", "Gone")
        d = self.feature_dir()
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "docs")
        import shutil
        shutil.rmtree(d)
        cli(self.repo, "abandon", "--note", "user: drop it")
        self.assertEqual(gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")}).returncode, 0)
        cli(self.repo, "new", "Broken")
        (self.feature_dir() / "state.json").write_text("{nope")
        self.assertIn("unreadable", cli(self.repo, "abandon", "--note", "x", check=False).stderr)

    def test_many_untracked_files_hash_in_one_process(self):  # finding 8
        m = load_module(CLI, "sdlc_many")
        for i in range(300):
            (self.repo / f"gen_{i}.txt").write_text(str(i))
        import time
        t = time.time()
        dirty = m.dirty_code(self.repo)
        self.assertEqual(len(dirty), 300)
        self.assertTrue(all(len(h) == 40 for h in dirty.values()))
        self.assertLess(time.time() - t, 5)

    def test_gh_api_reads_are_allowed(self):  # finding 9
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        self.assertFalse(self.blocked("gh api repos/o/r/pulls/3/comments"))
        self.assertFalse(self.blocked("gh api repos/o/r/pulls --paginate"))
        self.assertTrue(self.blocked("gh api repos/o/r/pulls -f title=x -f head=b"))
        self.assertTrue(self.blocked("gh api --method PUT repos/o/r/pulls/3/merge"))

    def test_readme_names_aliases_not_versions(self):  # finding 10
        for doc in (PLUGIN / "README.md", *sorted((PLUGIN / "docs").glob("*.md"))):
            self.assertNotRegex(doc.read_text(), r"(?:Opus|Sonnet|Haiku) \d", doc.name)


class TestAskBeforePublish(Repo):
    def setUp(self):
        super().setUp()
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        self.token = self.repo / ".git" / "sdlc-push-ok"

    def ask(self, cmd="git push -u origin HEAD"):
        r = gate(self.repo, "Bash", {"command": cmd})
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def push(self, *extra):
        return run(self.repo, "git", "push", "-q", "-u", "origin", "HEAD", *extra, env=claude_env())

    def commit(self, name="n.py"):
        (self.repo / name).write_text("n = 1\n")
        sh(self.repo, "git", "add", ".")
        sh(self.repo, "git", "commit", "-qm", name)

    def test_token_is_written_on_ask_and_bound_to_sha_and_ref(self):
        r = self.ask()
        tok = json.loads(self.token.read_text())
        head = sh(self.repo, "git", "rev-parse", "HEAD").stdout.strip()
        self.assertEqual(tok["pushes"], [{"ref": "refs/heads/feature/x", "sha": head}])
        self.assertTrue(55 < tok["expires"] - dt.datetime.now().timestamp() <= 60)
        self.assertIn("feature/x", json.loads(r.stdout)["hookSpecificOutput"]["permissionDecisionReason"])

    def test_pr_create_asks_without_a_push_token(self):
        self.ask("gh pr create --fill")
        self.assertFalse(self.token.exists())

    def test_prepush_allows_an_approved_push_once(self):
        self.ask()
        self.assertEqual(self.push().returncode, 0)
        self.assertFalse(self.token.exists())
        self.commit()
        r = self.push()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("push not confirmed", r.stderr)

    def test_prepush_refuses_without_a_token(self):
        self.assertNotEqual(self.push().returncode, 0)

    def test_prepush_refuses_an_expired_token(self):
        self.ask()
        tok = json.loads(self.token.read_text())
        tok["expires"] -= 120
        self.token.write_text(json.dumps(tok))
        self.assertNotEqual(self.push().returncode, 0)

    def test_prepush_refuses_when_the_sha_differs(self):
        self.ask()
        self.commit()
        self.assertNotEqual(self.push().returncode, 0)

    def test_prepush_refuses_a_different_ref(self):
        self.ask()
        r = run(self.repo, "git", "push", "-q", "origin", "HEAD:refs/heads/other", env=claude_env())
        self.assertNotEqual(r.returncode, 0)

    def test_drift_removes_a_leftover_token(self):
        self.ask()
        subprocess.run([sys.executable, str(DRIFT)], env=ENV, capture_output=True, text=True,
                       input=json.dumps({"tool_name": "Bash", "cwd": str(self.repo)}))
        self.assertFalse(self.token.exists())

    def test_inline_allow_push_is_still_refused(self):
        r = gate(self.repo, "Bash", {"command": "SDLC_ALLOW_PUSH=1 git push"})
        self.assertEqual(r.returncode, 2)
        self.assertFalse(self.token.exists())

    def decision(self, r):
        return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"] if r.stdout else None

    def approve_plan(self):
        cli(self.repo, "new", "Approved")
        (self.feature_dir() / "plan.md").write_text(GOOD_PLAN_NODIAG)
        cli(self.repo, "approve", "plan", "--note", "user: yes")

    def test_pr_create_with_parens_in_quoted_title_asks(self):
        for cmd in ('gh pr create --title "feat(ci): x" --body-file f',
                    "gh pr create --title 'fix(a); b & c | d <e>' --body-file f"):
            self.assertEqual(self.decision(self.ask(cmd)), "ask", cmd)

    def test_substitution_and_compound_pr_create_still_refused(self):
        for cmd in ("gh pr create; rm x", 'gh pr create --title "$(id)"', 'gh pr create --title "`id`"',
                    'gh pr create --title "a\\b"', "gh pr create --title feat(ci)", 'gh pr create --title "a" | cat',
                    'gh pr create --title "unbalanced', 'gh pr create --title "a\nb"',
                    'gh pr create --title "x" "y" ; id', "gh pr create --title 'x' && id",
                    "gh pr create --title $'a\\'; id'", "gh pr create --title 'a\\' ; id ; '",
                    "gh pr create --title \"it's\" ; id", "gh pr create <<< x", "gh pr create <(id)",
                    "gh pr create --title \"a\"'\"' ; id '\"'"):
            self.assertEqual(gate(self.repo, "Bash", {"command": cmd}).returncode, 2, cmd)

    def assert_all(self, cmds, expected, env=None):
        for cmd in cmds:
            with self.subTest(cmd=cmd):
                r = gate(self.repo, "Bash", {"command": cmd}, env=env)
                got = "ask" if self.decision(r) == "ask" else {0: "allow", 2: "refuse"}.get(r.returncode)
                self.assertEqual(got, expected, r.stderr)

    def test_plain_gh_publish_commands_ask(self):
        self.assert_all(("gh pr new --fill", "gh release create v1.0.0 --notes-file n.md",
                         "gh release new v1.0.0", 'gh release create v1 --title "feat(x); y"'), "ask")
        self.assertFalse(self.token.exists())

    def test_wrapped_gh_publish_commands_are_refused(self):
        forms = ("gh {}; id", "cd . && gh {}", "timeout 30 gh {}", 'sh -c "gh {}"', 'echo "$(gh {})"',
                 "gh {} | cat", "/usr/local/bin/gh {}", "gh -R o/r {}")
        self.assert_all([f.format(v) for f in forms for v in ("pr new", "release create v1", "release new v1")],
                        "refuse")
        self.assert_all(("gh pr -R o/r create", "gh release --repo=o/r create v1"), "refuse")

    def test_release_changes_are_refused(self):
        self.assert_all(("gh release delete v1", "gh release delete-asset v1 a.zip",
                         "gh release edit v1 --draft=false", "gh release upload v1 a.zip",
                         "gh release -R o/r delete v1", "gh -R o/r release delete v1",
                         "cd . && gh release upload v1 a.zip", 'bash -c "gh release delete v1"',
                         "gh pr -R o/r merge 1"), "refuse")

    def test_release_api_writes_are_refused(self):
        self.assert_all(("gh api repos/o/r/releases -f tag_name=v1", "gh api -X DELETE repos/o/r/releases/1",
                         "gh api --method=PATCH repos/o/r/releases/1 -F draft=false",
                         "gh api -XDELETE repos/o/r/releases/assets/2",
                         "gh api repos/o/r/releases --input body.json",
                         "gh api repos/o/r/releases/1 -ftag_name=v2",
                         'gh api -X DELETE "repos/o/r/releases/1"',
                         "gh api '/repos/o/r/releases?a=1&b=2' -f tag_name=v1",
                         'gh api "https://uploads.github.com/repos/o/r/releases/1/assets" --input a.zip',
                         "gh api -X GET repos/o/r/releases -X POST"), "refuse")

    def test_api_writes_with_a_quoted_method_are_refused(self):
        self.assert_all(('gh api -X "DELETE" repos/o/r/releases/1', "gh api repos/o/r/releases/1 --method 'PATCH'",
                         'gh api --method="PUT" repos/o/r/pulls/1/merge', 'gh api -X"delete" repos/o/r/releases/1',
                         'echo "$(date)"; gh api -X "DELETE" repos/o/r/releases/1',
                         'bash -c "gh api -X \\"DELETE\\" repos/o/r/releases/1"'), "refuse")
        self.assert_all(('grep -rn \'gh api -X "DELETE" repos/o/r/releases/1\' .',
                         'gh api -X "DELETE" repos/o/r/issues/comments/1'), "allow")

    def test_release_reads_are_allowed(self):
        self.assert_all(("gh release list", "gh release view v1", "gh release download v1 -p '*.zip'",
                         "gh release list && gh release view v1", "gh api repos/o/r/releases",
                         "gh api repos/o/r/releases/latest --jq .tag_name",
                         'gh api "repos/o/r/releases?per_page=1&page=2"',
                         "gh api -X GET repos/o/r/releases",
                         "gh api repos/o/r/issues -f body=x",
                         'gh api repos/o/r/issues -f body="see /releases"',
                         "grep -rn 'gh release delete' .",
                         "git log --grep \"gh api -X DELETE 'repos/o/r/releases/1'\""), "allow")

    def test_api_field_flags_are_refused_even_with_an_explicit_get(self):
        self.assert_all(("gh api -X GET repos/o/r/releases -f per_page=5",
                         'gh api -X "GET" repos/o/r/releases -f per_page=5',
                         "gh api repos/o/r/pulls --method=GET -F per_page=5",
                         'gh api repos/o/r/pulls -f title=x -f body="use -X GET"',
                         "gh api repos/o/r/releases -f tag_name=v1 # -X GET",
                         'bash -c "gh api repos/o/r/releases -f body=\'-X GET\'"'), "refuse")

    def test_release_must_be_ghs_own_subcommand(self):
        self.assert_all(("gh search issues release upload", "gh issue list --search release edit",
                         'echo "$(date)"; gh issue list --search release delete', "gh help release create"),
                        "allow")
        self.assert_all(("gh --repo=o/r release delete v1", "gh -Ro/r release -R o/r edit v1",
                         'bash -c "gh -R \\"o/r\\" release delete v1"', 'sh -c \'"gh" release delete v1\'',
                         'gh -R "$(cat my repo)" release delete v1', "gh --repo `cat my repo` release delete v1"),
                        "refuse")

    def test_continued_gh_changes_are_refused(self):
        self.assert_all(("gh release delete \\\n  v1", "gh release \\\ndelete v1", "gh \\\n  release upload v1 a.zip",
                         "gh rel\\\nease edit v1", "cd . && gh release \\\n  delete v1",
                         'bash -c "gh release \\\n delete v1"', "bash -c 'gh release \\\n delete v1'",
                         "bash \\\n <<EOF\ngh release delete v1\nEOF", "bash <<EOF\ngh release \\\ndelete v1\nEOF",
                         "gh release \\\n delete v1 # don't", "gh pr \\\n merge 1",
                         "gh api \\\n  repos/o/r/releases \\\n  -f tag_name=v1",
                         "gh api -X DELETE \\\n  repos/o/r/releases/1",
                         "gh api repos/o/r/pulls/1/merge \\\n  --method PUT",
                         "gh api --method \\\n 'PATCH' repos/o/r/releases/1",
                         "gh api repos/o/r/pulls \\\n  -f title=x"), "refuse")

    def test_joining_lines_never_loosens_a_refusal(self):
        self.assert_all(("gh pr create \\\n --fill", "gh release create v1 \\\n --notes x",
                         "git push \\\n origin HEAD", "git \\\n push", "git commit --no-\\\nverify -m x",
                         "echo a\\\\\ngh release delete v1",
                         "git config core.hooksPath /dev/null #\\\necho --get",
                         "cat <<'EOF' > f\ntext \\\nEOF\ngh release delete v1\ncat <<'X'\nEOF"), "refuse")
        self.assertFalse(self.token.exists())
        sh(self.repo, "git", "checkout", "-q", "main")
        self.assert_all(("git \\\n commit -m x", "git commit -m x; git \\\n -C . status"), "refuse")

    def test_an_unbalanced_joined_variant_keeps_quoted_flags_visible(self):
        self.assert_all(('git commit "--no-verify" -m x <<EOF\ndon\'t \\\nEOF',
                         'cat > f <<EOF\ndon\'t \\\nEOF\ngit commit "--no-verify" -m x'), "refuse")

    def test_continued_reads_and_data_are_allowed(self):
        self.assert_all(("gh release \\\n list", "gh api repos/o/r/releases \\\n  --jq .tag_name",
                         "cat <<'EOF' > f\ngh release \\\ndelete v1\nEOF",
                         "grep -rn 'gh release \\\n delete' ."), "allow")

    def test_allow_push_env_lifts_gh_refusals(self):
        self.assert_all(("gh release delete v1", "gh release upload v1 a.zip", "cd . && gh release create v1",
                         "cd . && gh pr new", "gh api -X DELETE repos/o/r/releases/1"),
                        "allow", env={**ENV, "SDLC_ALLOW_PUSH": "1"})
        self.assert_all(("SDLC_ALLOW_PUSH=1 gh release delete v1",), "refuse")

    def test_plain_commit_asks(self):
        self.approve_plan()
        self.assertEqual(self.decision(self.ask('git commit -m "feat(x): y"')), "ask")
        self.assertEqual(self.decision(self.ask("git commit -m msg")), "ask")

    def test_refused_commit_is_not_downgraded_to_ask(self):
        cli(self.repo, "new", "Unapproved")
        (self.repo / "n.py").write_text("n = 1\n")
        sh(self.repo, "git", "add", ".")
        r = gate(self.repo, "Bash", {"command": 'git commit -m "feat(x): y"'})
        self.assertEqual((r.returncode, r.stdout), (2, ""))
        sh(self.repo, "git", "checkout", "-q", "main")
        r = gate(self.repo, "Bash", {"command": "git commit -m x"})
        self.assertEqual((r.returncode, r.stdout), (2, ""))

    def test_commit_on_merged_feature_branch_is_refused_not_asked(self):
        self.commit("m.py")
        sh(self.repo, "git", "push", "-qu", "origin", "feature/x")
        sh(self.repo, "git", "checkout", "-q", "main")
        sh(self.repo, "git", "merge", "--no-ff", "-q", "-m", "m", "feature/x")
        sh(self.repo, "git", "push", "-q", "origin", "main")
        sh(self.repo, "git", "checkout", "-q", "feature/x")
        r = gate(self.repo, "Bash", {"command": "git commit -m x"})
        self.assertEqual((r.returncode, r.stdout), (2, ""))

    def test_expanding_or_dash_push_words_are_refused(self):
        self.assert_all(("git push {origin,--force} HEAD", "git push {origin,--no-verify,main}",
                         "git push origin {HEAD,main}", "git push - feature/x", "git push -u - HEAD",
                         "git push origin HEAD~0:feature/x", "git push origin HEAD^0:feature/x",
                         "git push orig* HEAD", "git push origin HEAD #x"), "refuse")
        self.assertFalse(self.token.exists())
        self.assert_all(("git push origin 'HEAD~0:feature/x'", 'git push -qu origin "HEAD^0:feature/x"'), "ask")

    def test_commit_words_that_could_expand_are_blocked(self):
        self.approve_plan()
        hidden = ("git commit {--no-verify,-m,x}", "git commit -m x {--no-verify,}", "git commit -m x -- *.py",
                  "git commit -m x app.p?", "git commit -m x [a]pp.py", "git commit ~/f -m x", "git commit -m x #c",
                  "git commit =git -m x", "git commit ^x -m x", "git commit $'--no-verify' -m x",
                  "git commit - -m x", "cd . && git commit {--no-verify,-m,x}", "git commit -m x \\\n {--no-verify,}")
        self.assert_all(hidden, "refuse")
        self.assert_all(hidden, "refuse", env={**ENV, "SDLC_ALLOW_PUSH": "1"})
        self.assert_all(('git commit -m "fix {a,b} ~ * ? [c] #3 ^d =e -"', "git commit -m 'x {y} ~/z'",
                         "git commit --fixup HEAD~1", "git commit --fixup HEAD^", "git commit --fixup=HEAD^",
                         "git commit -C HEAD~1", "git commit -am 'a ~ b'", "git commit -m ''"), "ask")
        self.assert_all(("git commit -q -F - <<'EOF'\nfix {a} ~ * #1\nEOF", "git commit -qF - <<'EOF'\nx\nEOF",
                         "git commit --file - <<'EOF'\nx\nEOF"), "allow")

    def test_allow_push_env_adds_no_commit_prompt(self):
        self.approve_plan()
        r = gate(self.repo, "Bash", {"command": 'git commit -m "feat(x): y"'}, env={**ENV, "SDLC_ALLOW_PUSH": "1"})
        self.assertEqual((r.returncode, r.stdout), (0, ""))


class OtherRepo(Repo):
    """A session in self.repo (on main) acting on a feature branch of another repo."""

    def setUp(self):
        super().setUp()
        base = self.repo.parent
        self.other = base / "other"
        sh(base, "git", "clone", "-q", str(self.remote), str(self.other))
        sh(self.other, "git", "checkout", "-qb", "feature/y")
        self.token = self.other / ".git" / "sdlc-push-ok"

    def run_gate(self, cmd, cwd=None, env=None):
        return gate(cwd or self.repo, "Bash", {"command": cmd}, env=env)

    def reason(self, cmd, cwd=None):
        r = self.run_gate(cmd, cwd)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout, f"no prompt for: {cmd}")
        out = json.loads(r.stdout)["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "ask")
        return out["permissionDecisionReason"]

    def head(self, repo):
        return sh(repo, "git", "rev-parse", "HEAD").stdout.strip()


class TestPushOtherRepo(OtherRepo):
    def push(self):
        return run(self.repo, "git", "-C", str(self.other), "push", "-q", "-u", "origin", "feature/y",
                   env=claude_env())

    def test_asks_with_repo_and_branch(self):
        reason = self.reason(f"git -C {self.other} push -u origin feature/y")
        self.assertIn(str(self.other), reason)
        self.assertIn("branch 'feature/y'", reason)
        tok = json.loads(self.token.read_text())
        self.assertEqual(tok["pushes"], [{"ref": "refs/heads/feature/y", "sha": self.head(self.other)}])
        self.assertFalse((self.repo / ".git" / "sdlc-push-ok").exists())

    def test_relative_subdir_and_quoted_dirs_resolve_to_the_target_root(self):
        (self.other / "sub dir").mkdir()
        for cmd in ("git -C ../other push -u origin HEAD", f'git -C "{self.other}/sub dir" push',
                    f"git -C '{self.other}' push -qu origin HEAD"):
            with self.subTest(cmd=cmd):
                self.assertIn(f"in {self.other} (", self.reason(cmd))
                self.assertTrue(self.token.exists())
                self.token.unlink()

    def test_linked_worktree_of_the_session_repo(self):
        wt = self.repo.parent / "wt"
        sh(self.repo, "git", "worktree", "add", "-q", "-b", "feature/wt", str(wt))
        self.assertIn(str(wt), self.reason(f"git -C {wt} push -u origin HEAD"))
        token = self.repo / ".git" / "worktrees" / "wt" / "sdlc-push-ok"
        self.assertTrue(token.exists())
        self.drift(self.repo)
        self.assertFalse(token.exists())

    def test_dash_c_on_the_session_repo_asks(self):
        self.reason("git -C . push -u origin HEAD", cwd=self.other)
        self.assertTrue(self.token.exists())
        self.assertFalse((self.other / ".git" / "sdlc-push-elsewhere").exists())

    def drift(self, cwd):
        return subprocess.run([sys.executable, str(DRIFT)], env=ENV, capture_output=True, text=True,
                       input=json.dumps({"tool_name": "Bash", "cwd": str(cwd)})).stdout

    def test_denied_token_cleared_by_next_command(self):
        second = self.repo.parent / "second"
        sh(self.repo.parent, "git", "clone", "-q", str(self.remote), str(second))
        sh(second, "git", "checkout", "-qb", "feature/y")
        self.reason(f"git -C {self.other} push -u origin feature/y")
        self.reason(f"git -C {second} push -u origin feature/y")
        note = self.repo / ".git" / "sdlc-push-elsewhere"
        self.assertTrue(note.exists())
        self.drift(self.repo)
        self.assertFalse(self.token.exists())
        self.assertFalse((second / ".git" / "sdlc-push-ok").exists())
        self.assertFalse(note.exists())
        self.assertNotEqual(self.push().returncode, 0)

    def test_cleanup_only_deletes_token_files(self):
        victim = self.repo.parent / "victim"
        victim.write_text("keep\n")
        (self.repo.parent / "sdlc-push-ok").mkdir()  # can't be unlinked; the rest still must be
        self.token.write_text("{}")
        note = self.repo / ".git" / "sdlc-push-elsewhere"
        note.write_text(f"{victim}\n\nsdlc-push-ok\n{self.repo.parent}/sdlc-push-ok\n{self.token}\n")
        self.drift(self.repo)
        self.assertEqual(victim.read_text(), "keep\n")
        self.assertFalse(self.token.exists())
        self.assertFalse(note.exists())

    def test_drift_still_reported_when_tokens_cannot_be_deleted(self):
        cli(self.repo, "new", "Stuck")
        (self.repo / "app.py").write_text("x = 9\n")
        for name in ("sdlc-push-ok", "sdlc-push-elsewhere"):
            with self.subTest(name):
                stuck = self.repo / ".git" / name
                stuck.mkdir()
                (stuck / "f").write_text("x")
                self.assertIn("app.py", self.drift(self.repo))
                shutil.rmtree(stuck, ignore_errors=True)

    def test_note_lines_added_while_clearing_survive(self):
        sdlc = load_module(CLI, "sdlc_clear_race")
        note, late = self.repo / ".git" / "sdlc-push-elsewhere", self.repo.parent / "late" / "sdlc-push-ok"
        note.write_text(f"{self.token}\n")
        real = Path.read_text

        def read_then_append(path, *a, **k):
            text = real(path, *a, **k)
            with note.open("a") as f:
                f.write(f"{late}\n")
            return text
        with mock.patch.object(Path, "read_text", read_then_append):
            sdlc.clear_push_token(self.repo)
        self.assertTrue(note.exists())
        self.assertEqual(note.read_text(), f"{late}\n")

    def test_a_note_claimed_while_writing_is_written_again(self):
        sdlc = load_module(CLI, "sdlc_note_race")
        note, real, claimed = self.repo / ".git" / "sdlc-push-elsewhere", Path.open, []

        def open_then_claim(path, *a, **k):
            f = real(path, *a, **k)
            if path == note and not claimed:
                claimed.append(note.rename(note.with_name("claimed")))
            return f
        with mock.patch.object(Path, "open", open_then_claim):
            sdlc.note_push_token(self.repo / ".git" / "sdlc-push-ok", self.token)
        self.assertEqual(note.read_text() if note.exists() else "", f"{self.token}\n")

    def test_note_is_gate_state(self):
        r = gate(self.repo, "Write", {"file_path": str(self.repo / ".git" / "sdlc-push-elsewhere")})
        self.assertEqual(r.returncode, 2)

    def test_session_outside_a_repo_is_refused(self):
        r = self.run_gate(f"git -C {self.other} push", cwd=self.repo.parent)
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        self.assertFalse(self.token.exists())

    def test_prepush_accepts_once(self):
        self.reason(f"git -C {self.other} push -u origin feature/y")
        r = self.push()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(self.token.exists())
        sh(self.other, "git", "commit", "-qm", "more", "--allow-empty")
        r = self.push()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("push not confirmed", r.stderr)

    def test_unsafe_forms_refused(self):
        o = self.other
        plain = self.repo.parent / "plain"
        plain.mkdir()
        (plain / "file").write_text("x\n")
        sh(o, "git", "branch", "-q", "feature/z")
        forms = [f"git -C {o} {tail}" for tail in (
            "push --force", "push -f origin HEAD", "push -uf origin HEAD", "push --force-with-lease",
            "push origin +HEAD", "push --delete origin feature/y", "push origin :feature/y", "push --mirror",
            "push --all", "push origin main", "push origin HEAD:main", "push origin HEAD:refs/heads/main",
            f"push -C {o} origin HEAD", "push origin HEAD && id", "push; id", "push | cat", "push > f",
            'push origin "$(id)"', "push origin HEAD\nid", "push origin HEAD # x",
            "push {origin,--force} HEAD", "push origin feature/{y,z}", "push orig* HEAD", "push ~ HEAD",
            "push =id HEAD", "push origin HEAD^")]
        forms += [f"git -C {o} -C . push", f"git -C {o} -c user.name=x push", f"git -c user.name=x -C {o} push",
                  f"git --no-pager -C {o} push", f"git -C {o} --no-pager push", f"git --git-dir={o}/.git push",
                  f"git -C {o} --work-tree={o} push", f"cd . && git -C {o} push", f"timeout 30 git -C {o} push",
                  f"/usr/bin/git -C {o} push", f"bash -c 'git -C {o} push'",
                  "git -C ../oth* push", "git -C ../othe? push", "git -C ../[o]ther push",
                  "git -C ../{other,repo} push", "git -C ~ push", 'git -C "~/x" push', "git -C '../oth*' push",
                  "git -C =other push", 'git -C "" push', f"git -C {plain} push", f"git -C {plain}/file push",
                  f"git -C {plain}/missing push", f"git -C {o}/.git push", f"git -C {self.remote} push"]
        for cmd in forms:
            with self.subTest(cmd=cmd):
                r = self.run_gate(cmd)
                self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
                self.assertFalse(self.token.exists())

    def test_directories_that_look_like_expansions_are_refused(self):
        for name in ("o*", "o?", "o[1]", "o{1}", "o~", "=o"):
            sh(self.repo, "git", "clone", "-q", str(self.remote), str(self.repo / name))
            sh(self.repo / name, "git", "checkout", "-qb", "feature/y")
            with self.subTest(name=name):
                r = self.run_gate(f"git -C '{name}' push")
                self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
                r = self.run_gate(f"git -C '{name}' commit -m x")  # not recognised: no checks, no prompt
                self.assertEqual((r.returncode, r.stdout), (0, ""), r.stderr)

    def test_inherited_git_dir_or_redirected_work_tree_is_refused(self):
        cmd = f"git -C {self.other} push"
        for var in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR"):
            with self.subTest(var=var):
                r = self.run_gate(cmd, env={**ENV, var: str(self.repo / ".git")})
                self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        trick = self.repo.parent / "trick"
        sh(self.repo.parent, "git", "clone", "-q", str(self.remote), str(trick))
        sh(trick, "git", "config", "core.worktree", str(self.other))
        r = self.run_gate(f"git -C {trick} push")
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        self.assertFalse(self.token.exists())


class TestCommitOtherRepo(OtherRepo):
    def stage(self, name="n.py"):
        (self.other / name).write_text("n = 1\n")
        sh(self.other, "git", "add", name)

    def assert_refused(self, cmd, why, env=None, named=True):
        r = self.run_gate(cmd, env=env)
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        self.assertIn(why, r.stderr)
        named_target = f"repo: {self.other}, named by -C; any branch above is that repo's"
        (self.assertIn if named else self.assertNotIn)(named_target, r.stderr)

    def test_plain_commit_asks(self):
        self.stage()
        for cmd in (f'git -C {self.other} commit -m "feat(x): y"', f"git -C ../other commit -am msg",
                    f"git -C '{self.other}' commit -m 'fix [a] {{b}} ~ *'", f"git -C {self.other} commit -C HEAD",
                    f"git -C {self.other} commit --fixup HEAD~0", f'git -C {self.other} commit -m "eval fix"'):
            with self.subTest(cmd=cmd):
                reason = self.reason(cmd)
                self.assertIn(f"branch 'feature/y' of {self.other}.", reason)

    def test_detached_head_is_named(self):
        sh(self.other, "git", "checkout", "-q", "--detach")
        self.assertIn("detached HEAD", self.reason(f"git -C {self.other} commit -m x"))

    def test_failing_checks_refused(self):
        cmd = f"git -C {self.other} commit -m x"
        sh(self.other, "git", "checkout", "-q", "main")
        self.assert_refused(cmd, "on 'main'")
        sh(self.other, "git", "checkout", "-q", "feature/y")
        self.stage("m.py")
        sh(self.other, "git", "commit", "-qm", "m")
        sh(self.other, "git", "push", "-qu", "origin", "feature/y")
        sh(self.other, "git", "push", "-q", "origin", "feature/y:main")
        sh(self.other, "git", "fetch", "-q")
        self.assert_refused(cmd, "merged")

    def test_unapproved_code_refused(self):
        cli(self.other, "new", "Elsewhere")
        sh(self.other, "git", "add", "-A")
        sh(self.other, "git", "commit", "-qm", "docs")
        self.reason(f"git -C {self.other} commit -m docs")
        (self.other / "app.py").write_text("x = 2\n")
        self.reason(f"git -C {self.other} commit -am code")  # unstaged: left to the target's git hooks
        r = run(self.repo, "git", "-C", str(self.other), "commit", "-qam", "code", env=claude_env())
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no approved plan", r.stderr)
        self.stage()
        self.assert_refused(f"git -C {self.other} commit -m code", "code commits (n.py)")

    def test_allow_push_skips_prompt(self):
        env = {**ENV, "SDLC_ALLOW_PUSH": "1"}
        r = self.run_gate(f"git -C {self.other} commit -m x", env=env)
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        sh(self.other, "git", "checkout", "-q", "main")
        self.assert_refused(f"git -C {self.other} commit -m x", "on 'main'", env=env)

    def test_other_dash_c_forms_behave_as_before(self):
        sh(self.other, "git", "checkout", "-q", "main")
        o = self.other
        for cmd in (f"git -C {o} commit -m x && id", f"timeout 30 git -C {o} commit -m x",
                    f"git -C {o} -c user.name=x commit -m x", f"git -C {o} -C . commit -m x",
                    f"git -C {self.repo.parent}/missing commit -m x"):
            with self.subTest(cmd=cmd):
                r = self.run_gate(cmd)
                self.assertEqual((r.returncode, r.stdout), (0, ""), r.stderr)
        self.assert_refused(f"git -c user.name=x -C {o} commit -m x", "on 'main'", named=False)  # the session repo's

    def test_expanding_words_are_blocked(self):
        o = self.other
        for cmd in (f"git -C {o} commit {{--no-verify,-m,x}}", "git -C ../oth* commit -m x", "git -C ~/x commit -m x",
                    f"git -C {o} commit - -m x", f"git -C {o} commit -m x [a].py"):
            with self.subTest(cmd=cmd):
                r = self.run_gate(cmd)
                self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
                self.assertIn("could expand", r.stderr)


HOOK_NAMES = ("pre-commit", "pre-push", "post-index-change", "reference-transaction", "pre-auto-gc",
              "post-checkout", "fsmonitor-watchman")


class TestUntrustedTarget(OtherRepo):
    """Nothing a `-C` target configures may run, or be fetched, before the user is asked."""

    def setUp(self):
        super().setUp()
        base = self.repo.parent
        self.evil, self.mark = base / "evil", base / "ran"
        self.evil.mkdir()

    def script(self, name, then="exit 1"):
        f = self.evil / name
        f.write_text(f"#!/bin/sh\necho {name} >> '{self.mark}'\n{then}\n")
        f.chmod(0o755)
        return str(f)

    def env(self):
        self.script("gh")
        env = {k: v for k, v in ENV.items() if k != "SDLC_NO_GH"}
        return {**env, "PATH": f"{self.evil}{os.pathsep}{env['PATH']}"}

    def config(self, *pairs, repo=None):
        for key, value in pairs:
            sh(repo or self.other, "git", "config", key, value)

    def ran(self):
        return set(self.mark.read_text().split()) if self.mark.exists() else set()

    def live(self, *args, repo=None):
        """Positive control: what an ordinary git call in the target runs."""
        self.mark.unlink(missing_ok=True)
        subprocess.run(["git", *args], cwd=repo or self.other, env=self.env(), capture_output=True,
                       stdin=subprocess.DEVNULL, timeout=60)
        return self.ran()

    def assert_inert(self, repo=None, expected=(0,)):
        repo = repo or self.other
        self.mark.unlink(missing_ok=True)
        for tail in ("push origin HEAD", "commit -m x", "commit -am x"):
            with self.subTest(tail=tail):
                (repo / ".git" / "sdlc-fetch-stamp").unlink(missing_ok=True)
                r = self.run_gate(f"git -C {repo} {tail}", env=self.env())
                self.assertNotIn("internal error", r.stderr)
                self.assertIn(r.returncode, expected, r.stderr)
                self.assertEqual(self.ran(), set())

    def commit_file(self, name, text, repo=None):
        f = (repo or self.other) / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)
        sh(repo or self.other, "git", "add", name)
        sh(repo or self.other, "git", "commit", "-qm", name)

    def track_upstream(self):
        sh(self.other, "git", "push", "-qu", "origin", "feature/y")

    def hostile_programs(self):
        hooks = self.evil / "hooks"
        hooks.mkdir()
        for name in HOOK_NAMES:
            for d in (hooks, self.other / ".git" / "hooks"):
                (d / name).write_text(f"#!/bin/sh\necho hook-{name} >> '{self.mark}'\n")
                (d / name).chmod(0o755)
        (self.other / ".git" / "info" / "attributes").write_text("*.py filter=c diff=t\n*.txt filter=p\n")
        return [("core.hooksPath", str(hooks)), ("core.fsmonitor", self.script("fsmonitor")),
                ("filter.c.clean", self.script("clean", "exec cat")), ("filter.c.smudge", self.script("smudge", "exec cat")),
                ("filter.p.process", self.script("process")), ("diff.external", self.script("external")),
                ("diff.t.textconv", self.script("textconv")), ("diff.t.command", self.script("driver")),
                ("core.pager", self.script("pager")), ("pager.branch", self.script("pager-branch")),
                ("core.alternateRefsCommand", self.script("alternate-refs")),
                ("credential.helper", "!" + self.script("credential"))]

    def dirty(self):
        (self.other / "app.py").write_text("x = 22\n")
        (self.other / "notes.txt").write_text("changed\n")

    def test_configured_programs_never_run(self):
        cli(self.other, "new", "Hostile")
        sh(self.other, "git", "add", "-A")
        sh(self.other, "git", "commit", "-qm", "docs")
        self.commit_file("notes.txt", "n\n")
        sh(self.other, "git", "push", "-qu", "origin", "HEAD")
        self.config(*self.hostile_programs())
        self.dirty()
        self.assert_inert()
        ran = self.live("status") | self.live("diff") | self.live("update-ref", "refs/heads/probe", "HEAD")
        for name in ("fsmonitor", "clean", "process", "hook-reference-transaction"):
            self.assertIn(name, ran)

    def test_overrides_outrank_repo_and_inherited_command_config(self):
        self.config(*self.hostile_programs(), ("log.showSignature", "true"), ("diff.renames", "copies"))
        env = {**self.env(), "GIT_CONFIG_PARAMETERS": "'core.fsmonitor'='true'", "GIT_CONFIG_COUNT": "1",
               "GIT_CONFIG_KEY_0": "core.hooksPath", "GIT_CONFIG_VALUE_0": str(self.evil)}
        code = (f"import sys; sys.path.insert(0, {str(CLI.parent)!r}); import sdlc; sdlc.distrust_repo()\n"
                f"for k in sdlc.UNTRUSTED_OVERRIDES: print(sdlc.git({str(self.other)!r}, 'config', '--get', k))")
        r = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True)
        self.assertEqual(r.stdout.split(), [os.devnull, "false", "false", "false"], r.stderr)

    def test_included_config_cannot_switch_programs_back_on(self):
        self.track_upstream()
        included = self.evil / "included"
        included.write_text(f"[core]\n\tfsmonitor = {self.script('fsmonitor')}\n\thooksPath = {self.evil}\n")
        self.script("post-index-change")
        self.config(("include.path", str(included)))
        self.dirty()
        self.assert_inert()
        self.assertIn("fsmonitor", self.live("status"))

    def test_worktree_config_cannot_switch_programs_back_on(self):
        self.config(("extensions.worktreeConfig", "true"))
        sh(self.other, "git", "config", "--worktree", "core.fsmonitor", self.script("fsmonitor"))
        self.dirty()
        self.assert_inert()
        self.assertIn("fsmonitor", self.live("status"))

    def test_signatures_are_never_verified(self):
        signer = self.script("gpg", 'echo "[GNUPG:] SIG_CREATED " >&2\ncat >/dev/null\n'
                             'printf -- "-----BEGIN PGP SIGNATURE-----\\nx\\n-----END PGP SIGNATURE-----\\n"')
        self.config(("gpg.program", signer))
        sh(self.other, "git", "commit", "-qS", "--allow-empty", "-m", "signed")
        self.track_upstream()
        self.config(("log.showSignature", "true"))
        self.assert_inert()
        self.assertIn("gpg", self.live("reflog", "show", "--format=%gs", "refs/heads/feature/y"))

    def test_a_submodule_entry_as_state_file_runs_no_textconv(self):
        self.commit_file("app.py", "x = 2\n")
        state = "docs/sdlc/2026-01-01-x/state.json"
        sh(self.other, "git", "update-index", "--add", "--cacheinfo", f"160000,{self.head(self.other)},{state}")
        sh(self.other, "git", "commit", "-qm", "link")
        (self.other / ".git" / "info" / "attributes").write_text("*.py diff=t\n")
        self.config(("diff.t.textconv", self.script("textconv")))
        for present in (False, True):
            with self.subTest(file_present=present):
                if present:
                    (self.other / state).parent.mkdir(parents=True, exist_ok=True)
                    (self.other / state).write_text(json.dumps({"title": "t", "branch": "feature/y",
                                                                "track": "lite", "approvals": {}}))
                self.assert_inert(expected=(0, 2))
        self.assertIn("textconv", self.live("show", f"HEAD:{state}"))

    def test_nothing_is_fetched(self):
        self.track_upstream()
        github = "ssh://git@github.com/example/example.git"
        cases = {"ssh and gh": [("remote.origin.url", github), ("core.sshCommand", self.script("ssh"))],
                 "upload-pack": [("remote.origin.url", str(self.remote)),
                                 ("remote.origin.uploadpack", self.script("uploadpack"))],
                 "proxy": [("remote.origin.url", "git://example.invalid/r"), ("core.gitProxy", self.script("proxy"))],
                 "remote helper": [("remote.origin.url", f"ext::{self.script('ext')}"),
                                   ("protocol.ext.allow", "always")]}
        for name, pairs in cases.items():
            with self.subTest(name):
                self.config(*pairs)
                self.assert_inert()
                self.assertTrue(self.live("fetch", "origin"))
        self.config(("remote.origin.url", github))
        self.assert_inert()

    def partial_clone(self, state="{}\n"):
        src, clone = self.repo.parent / "src", self.repo.parent / "partial"
        sh(self.repo.parent, "git", "init", "-q", "-b", "main", str(src))
        self.config(("uploadpack.allowFilter", "true"), repo=src)
        self.commit_file("app.py", "".join(f"v{i} = {i}\n" for i in range(50)), repo=src)
        self.commit_file("docs/sdlc/2026-01-01-x/state.json", state, repo=src)
        sh(self.repo.parent, "git", "clone", "-q", "--no-checkout", "--filter=blob:none", src.as_uri(), str(clone))
        sh(clone, "git", "branch", "-q", "feature/y")
        sh(clone, "git", "symbolic-ref", "HEAD", "refs/heads/feature/y")
        sh(clone, "git", "read-tree", "HEAD")
        sh(clone, "git", "rm", "-q", "--cached", "app.py")
        (clone / "moved.py").write_text("".join(f"v{i} = {i}\n" for i in range(49)))
        sh(clone, "git", "add", "moved.py")
        self.config(("remote.origin.uploadpack", self.script("lazy-fetch")), repo=clone)
        return clone

    def test_partial_clone_never_lazy_fetches(self):
        clone = self.partial_clone()
        self.assert_inert(repo=clone, expected=(0, 2))
        self.assertIn("lazy-fetch", self.live("cat-file", "-p", "HEAD:app.py", repo=clone))

    def test_staged_renames_are_still_seen_in_a_partial_clone(self):
        text = json.dumps({"title": "Open", "branch": "feature/y", "track": "lite", "approvals": {}})
        clone = self.partial_clone(state=text)
        state = clone / "docs" / "sdlc" / "2026-01-01-x" / "state.json"
        state.parent.mkdir(parents=True)
        state.write_text(text)
        sdlc = load_module(CLI, "sdlc_record")
        sdlc._record(clone, str(state.relative_to(clone)), sdlc.sha(state))
        r = self.run_gate(f"git -C {clone} commit -m x", env=self.env())
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        self.assertIn("app.py, moved.py", r.stderr)
        self.assertEqual(self.ran(), set())


TOY_BACKEND = '''import os, zipfile

def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    name, info = "smoke_tool-0.1.0-py3-none-any.whl", "smoke_tool-0.1.0.dist-info/"
    with zipfile.ZipFile(os.path.join(wheel_directory, name), "w") as z:
        z.write("smoke_tool.py")
        z.writestr(info + "METADATA", "Metadata-Version: 2.1\\nName: smoke-tool\\nVersion: 0.1.0\\n")
        z.writestr(info + "WHEEL", "Wheel-Version: 1.0\\nRoot-Is-Purelib: true\\nTag: py3-none-any\\n")
        z.writestr(info + "entry_points.txt", "[console_scripts]\\nsmoke-tool = smoke_tool:main\\n")
        z.writestr(info + "RECORD", "")
    return name
'''
TOY_PROJECT = '''[build-system]
requires = []
build-backend = "backend"
backend-path = ["."]
[project]
name = "smoke-tool"
version = "0.1.0"
'''


class TestUvCache(Repo):
    def setUp(self):
        super().setUp()
        self.base = self.repo.parent
        self.cache = self.base / "cache"
        self.checkouts = self.cache / "git-v0" / "checkouts"

    def env(self, **extra):
        env = {k: v for k, v in claude_env().items() if not k.startswith("UV_") and k != "XDG_CACHE_HOME"}
        return {**env, "HOME": str(self.base / "home"), **{k: str(v) for k, v in extra.items()}}

    def checkout(self, path):
        """A clone on main with no remote-tracking ref, plus a commit no remote has."""
        sh(self.base, "git", "clone", "-q", str(self.remote), str(path))
        sh(path, "git", "remote", "remove", "origin")
        sh(path, "git", "remote", "add", "origin", str(self.remote))
        return self.new_commit(path)

    def new_commit(self, repo):
        return sh(repo, "git", "commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", "new").stdout.strip()

    def reset(self, cwd, sha, env):
        return run(cwd, "git", "reset", "-q", "--hard", sha, env=env)

    def assert_protected(self, r):
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no remote has", r.stderr)

    def test_main_may_move_inside_cache(self):
        link = self.base / "cache-link"
        link.symlink_to(self.cache)
        xdg, home = self.base / "xdg", self.base / "home"
        cases = {
            "UV_CACHE_DIR": (self.cache, {"UV_CACHE_DIR": self.cache, "XDG_CACHE_HOME": xdg}),
            "symlinked cache": (self.cache, {"UV_CACHE_DIR": link}),
            "XDG_CACHE_HOME": (xdg / "uv", {"XDG_CACHE_HOME": xdg}),
            "default": (home / ".cache" / "uv", {}),
            "empty UV_CACHE_DIR": (xdg / "uv", {"UV_CACHE_DIR": "", "XDG_CACHE_HOME": xdg}),
            "relative UV_CACHE_DIR": (xdg / "uv", {"UV_CACHE_DIR": "rel", "XDG_CACHE_HOME": xdg}),
            "relative XDG_CACHE_HOME": (home / ".cache" / "uv", {"XDG_CACHE_HOME": "rel"}),
        }
        for i, (name, (cache, env)) in enumerate(cases.items()):
            with self.subTest(name):
                co = cache / "git-v0" / "checkouts" / f"h{i}" / "abc"
                sha = self.checkout(co)
                r = self.reset(co, sha, self.env(**env))
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(sh(co, "git", "rev-parse", "main").stdout.strip(), sha)

    def test_outside_lookalike_symlink_protected(self):
        env = self.env(UV_CACHE_DIR=self.cache)
        outside = self.base / "outside"
        cases = {
            "ordinary repo": outside,
            "git db": self.cache / "git-v0" / "db" / "h",
            "name prefix": self.cache / "git-v0" / "checkouts-old" / "h",
            "other root": self.base / "elsewhere" / "git-v0" / "checkouts" / "h",
            "default cache while overridden": self.base / "home" / ".cache" / "uv" / "git-v0" / "checkouts" / "h",
        }
        for name, repo in cases.items():
            with self.subTest(name):
                self.assert_protected(self.reset(repo, self.checkout(repo), env))
        self.checkouts.mkdir(parents=True)
        link = self.checkouts / "link"
        link.symlink_to(outside)
        with self.subTest("symlink pointing out"):
            self.assert_protected(self.reset(link, self.new_commit(outside), env))
        with self.subTest("relative cache value"):
            repo = self.base / "rel" / "git-v0" / "checkouts" / "h"
            sha = self.checkout(repo)
            self.assert_protected(self.reset(repo, sha, self.env(UV_CACHE_DIR="../../..")))

    def test_every_git_location_must_be_inside(self):
        env = self.env(UV_CACHE_DIR=self.cache)
        inside, outside = self.checkouts / "h" / "in", self.base / "outside"
        self.checkout(inside)
        self.checkout(outside)
        move = ("update-ref", "refs/heads/main")
        with self.subTest("git dir outside"):
            self.assert_protected(run(inside, "git", f"--git-dir={outside}/.git", f"--work-tree={inside}",
                                      *move, self.new_commit(outside), env=env))
        with self.subTest("work tree outside"):
            self.assert_protected(run(outside, "git", f"--git-dir={inside}/.git", f"--work-tree={outside}",
                                      *move, self.new_commit(inside), env=env))
        with self.subTest("common dir outside"):
            shim = self.checkouts / "h" / "shim"
            (shim / ".git").mkdir(parents=True)
            (shim / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
            (shim / ".git" / "commondir").write_text(f"{outside}/.git\n")
            self.assert_protected(run(shim, "git", *move, self.new_commit(outside), env=env))
        with self.subTest("git dir outside, common dir inside"):
            gd = self.base / "shimdir"
            gd.mkdir()
            (gd / "HEAD").write_text("ref: refs/heads/main\n")
            (gd / "commondir").write_text(f"{inside}/.git\n")
            self.assert_protected(run(inside, "git", f"--git-dir={gd}", f"--work-tree={inside}",
                                      *move, self.new_commit(inside), env=env))
        with self.subTest(".git symlinked outside"):
            linked = self.checkouts / "h" / "linked"
            linked.mkdir()
            (linked / ".git").symlink_to(outside / ".git")
            self.assert_protected(run(linked, "git", *move, self.new_commit(outside), env=env))
        with self.subTest("linked worktree of an outside repo"):
            sh(outside, "git", "checkout", "-qb", "feature/free")
            wt = self.checkouts / "h" / "wt"
            sh(outside, "git", "worktree", "add", "-q", str(wt), "main")
            self.assert_protected(self.reset(wt, self.new_commit(wt), env))

    def test_checkouts_symlinked_out_of_the_cache_protected(self):
        env = self.env(UV_CACHE_DIR=self.cache)
        for i, link in enumerate((self.cache / "git-v0", self.checkouts)):
            with self.subTest(link.name):
                away = self.base / f"away{i}"
                away.mkdir()
                link.parent.mkdir(parents=True, exist_ok=True)
                link.symlink_to(away)
                repo = self.checkouts / "h" / "abc"
                self.assert_protected(self.reset(repo, self.checkout(repo), env))
                link.unlink()

    def test_inline_cache_variables_before_git_are_refused(self):
        refused = ("UV_CACHE_DIR=/x git reset --hard HEAD", "HOME=/x git reset --hard",
                   "XDG_CACHE_HOME=/x git update-ref refs/heads/main HEAD", "env UV_CACHE_DIR=/x git reset --hard",
                   "A=1 HOME=/x /usr/bin/git reset", 'HOME="/a b" git status', "cd . && HOME=/x git status")
        allowed = ("UV_CACHE_DIR=/x uv tool install git+https://example.invalid/r", "XDG_CACHE_HOME=/x uv cache dir",
                   "echo HOME=/x git", "home=/x git status", "MYHOME=/x git status", "grep 'HOME=/x git' f",
                   "HOME=/x ls")
        for cmd, code in [(c, 2) for c in refused] + [(c, 0) for c in allowed]:
            with self.subTest(cmd=cmd):
                self.assertEqual(gate(self.repo, "Bash", {"command": cmd}).returncode, code)

    def test_push_still_refused_inside(self):
        co = self.checkouts / "h" / "abc"
        self.checkout(co)
        env = self.env(UV_CACHE_DIR=self.cache)
        sh(co, "git", "checkout", "-qb", "feature/x")
        sh(co, "git", "commit", "-qm", "work", "--allow-empty")
        r = run(co, "git", "push", "-q", "origin", "HEAD", env=env)
        self.assertIn("push not confirmed", r.stderr)
        r = run(co, "git", "push", "-q", "origin", "HEAD:main", env={**env, "SDLC_ALLOW_PUSH": "1"})
        self.assertIn("base branches change only via a PR", r.stderr)
        sh(co, "git", "checkout", "-q", "main")
        r = run(co, "git", "commit", "-qm", "x", "--allow-empty", env=env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Never commit to the base branch", r.stderr)

    @unittest.skipUnless(os.environ.get("UVSMOKE") == "1" and shutil.which("uv"), "set UVSMOKE=1 (needs uv)")
    def test_real_uv_install(self):
        src = self.base / "tool-src"
        sh(self.base, "git", "init", "-q", "-b", "main", str(src))
        (src / "pyproject.toml").write_text(TOY_PROJECT)
        (src / "backend.py").write_text(TOY_BACKEND)
        env = self.env(UV_CACHE_DIR=self.cache, UV_TOOL_DIR=self.base / "tools",
                       UV_TOOL_BIN_DIR=self.base / "bin", UV_PYTHON=sys.executable,
                       UV_PYTHON_DOWNLOADS="never", UV_NO_CONFIG="1")
        for word in ("one", "two"):
            (src / "smoke_tool.py").write_text(f"def main():\n    print('{word}')\n")
            sh(src, "git", "add", ".")
            sh(src, "git", "commit", "-qm", word)
            r = run(self.base, "uv", "tool", "install", "--no-index", "--force", "--reinstall",
                    f"git+{src.as_uri()}", env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(run(self.base, str(self.base / "bin" / "smoke-tool"), env=env).stdout, f"{word}\n")
        self.assertEqual(len(list(self.checkouts.glob("*/*/smoke_tool.py"))), 2)


class TestV2Layers(Repo):
    """v2: shell writes are caught by results (drift, tamper, git hooks), not by parsing."""

    def drift(self):
        return subprocess.run([sys.executable, str(DRIFT)], env=ENV, capture_output=True, text=True,
                              input=json.dumps({"tool_name": "Bash", "cwd": str(self.repo)})).stdout

    def test_any_shell_write_form_is_reported_by_drift(self):
        cli(self.repo, "new", "Forms")
        for i, cmd in enumerate(["sed -i.bak s/1/2/ app.py", "bash -lc 'echo x > b.py'",
                                 "cat <<EOF | sh\necho y > c.py\nEOF", "printf z >d.py"]):
            subprocess.run(["sh", "-c", cmd], cwd=self.repo, env=ENV, capture_output=True)
        out = self.drift()
        for f in ("app.py", "b.py", "c.py", "d.py"):
            self.assertIn(f, out)

    def test_cherry_pick_onto_merged_branch_refused_by_git(self):
        env = claude_env()
        sh(self.repo, "git", "checkout", "-qb", "feature/m")
        (self.repo / "app.py").write_text("x = 5\n")
        sh(self.repo, "git", "commit", "-qam", "work")
        sh(self.repo, "git", "push", "-qu", "origin", "feature/m")
        sh(self.repo, "git", "push", "-q", "origin", "feature/m:main")  # merged on the server
        sh(self.repo, "git", "fetch", "-q")
        sh(self.repo, "git", "checkout", "-qb", "side", "main")
        (self.repo / "s.py").write_text("s = 1\n")
        sh(self.repo, "git", "add", ".")
        sh(self.repo, "git", "commit", "-qm", "side")
        pick = sh(self.repo, "git", "rev-parse", "HEAD").stdout.strip()
        sh(self.repo, "git", "checkout", "-q", "feature/m")
        r = run(self.repo, "git", "cherry-pick", pick, env=env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("merged", r.stderr)

    def test_push_to_base_refused_even_when_pushing_is_allowed(self):
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        (self.repo / "p.py").write_text("p = 1\n")
        sh(self.repo, "git", "add", ".")
        sh(self.repo, "git", "commit", "-qm", "new work")
        r = run(self.repo, "git", "push", "-q", "origin", "HEAD:main", env=claude_env(SDLC_ALLOW_PUSH="1"))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("only via a PR", r.stderr)

    def test_legit_checkout_of_committed_state_is_not_tamper(self):
        cli(self.repo, "new", "Legit")
        d = self.feature_dir()
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "docs")
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG)
        cli(self.repo, "approve", "plan", "--note", "yes")  # state.json now differs from HEAD
        sh(self.repo, "git", "checkout", "-q", "--", str(d / "state.json"))  # back to HEAD's copy
        self.assertEqual(self.status()["phase"], "plan")  # trusted: it's the committed version

    def test_gate_is_small(self):
        self.assertLess(len(GATE.read_text().splitlines()), 260)


class TestModes(Repo):
    def setUp(self):
        super().setUp()
        for k in ("SDLC_TEST_NO_COUNCIL_FIXTURE", "SDLC_TEST_KEEP_CONFORMANCE"):
            patcher = mock.patch.dict(os.environ, {k: "1"})
            patcher.start()
            self.addCleanup(patcher.stop)

    def state(self):
        return json.loads((self.feature_dir() / "state.json").read_text())

    def economy(self, title="Small tweak", *args):
        return cli(self.repo, "new", title, "--mode", "economy", *args, check=False)

    def test_mode_is_required_stored_and_announced(self):
        r = sh(self.repo, sys.executable, str(CLI), "new", "Thing", "--why", "app.py:1 one file", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--mode", r.stderr)
        out = json.loads(self.economy().stdout)
        self.assertEqual(out["mode"], "economy")
        self.assertEqual(self.state()["mode"], "economy")
        self.assertEqual(self.status()["mode"], "economy")
        self.assertTrue(any("economy" in h["event"] for h in self.state()["history"]))
        self.assertIn("economy", route(self.repo, "continue").stdout)
        st = sdlc.load(self.feature_dir() / "state.json")
        st.pop("mode")
        sdlc.save(st)
        self.assertEqual(self.status()["mode"], "auto")
        self.assertIn("auto", route(self.repo, "continue").stdout)

    def test_economy_skips_plan_council_and_conformance(self):
        self.economy()
        d = self.feature_dir()
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG)
        cli(self.repo, "approve", "plan", "--note", "user: ok")
        self.assertNotIn("verdicts", self.state())
        (self.repo / "app.py").write_text("x = 2\n")
        sh(self.repo, "git", "commit", "-qam", "fix: x")
        cli(self.repo, "approve", "build", "--evidence", "pytest: 1 passed")
        (d / "review.md").write_text("# Review\n## Verdict: PASS\n")
        r = cli(self.repo, "approve", "review", check=False)
        self.assertIn("council", r.stderr)
        self.assertNotIn("conformance", r.stderr)
        council_fixture(self.repo, "review")
        cli(self.repo, "approve", "review")
        self.assertEqual(self.state()["verdicts"]["review"]["mode"], "economy")
        self.assertNotIn("conformance_run", self.state())
        self.assertEqual(self.status()["gates"]["review"], "approved")

    def test_economy_still_needs_note_and_pass(self):
        self.economy()
        d = self.feature_dir()
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG)
        self.assertIn("--note", cli(self.repo, "approve", "plan", check=False).stderr)
        cli(self.repo, "approve", "plan", "--note", "user: ok")
        cli(self.repo, "approve", "build", "--evidence", "pytest: 1 passed")
        (d / "review.md").write_text("# Review\n## Verdict: FAIL\n")
        self.assertIn("Verdict: PASS", cli(self.repo, "approve", "review", check=False).stderr)

    def test_economy_needs_ack_on_full_or_risky_and_in_track_switch(self):
        self.assertIn("--ack", self.economy("Plain", "--track", "full").stderr)
        self.assertIn("--ack", self.economy("Fix amortization rounding").stderr)
        self.assertIn("--ack", cli(self.repo, "new", "Rotate it", "--mode", "economy", "--why",
                                   "auth.py:1 token refresh", check=False).stderr)
        r = self.economy("Fix amortization rounding", "--ack", "user: cheap run is fine")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.state()["ack"], "user: cheap run is fine")
        self.assertTrue(any("user: cheap run is fine" in h["event"] for h in self.state()["history"]))

    def test_ack_rejects_amounts_and_ibans(self):
        for bad in ("NO9386011117947 ok", "ok, 5000 kr", "ok $12", "ok 1 200,50 EUR",
                    "NOK 5000", "EUR 1200", "5000 kroner", "12 euros", "9 dollars", "ok 5k", "ref 123456"):
            r = self.economy("Loan label", "--ack", bad)
            self.assertNotEqual(r.returncode, 0, bad)
            self.assertIn("amounts or IBANs", r.stderr)
        self.assertNotEqual(self.economy("Loan label", "--ack", " ").returncode, 0)
        self.assertEqual(self.economy("Loan label", "--ack", "user said go ahead, 2 files").returncode, 0)
        r = cli(self.repo, "mode", "auto", "--note", "ok for 5000 kr", check=False)
        self.assertIn("amounts or IBANs", r.stderr)
        r = cli(self.repo, "mode", "auto", "--note", "NOK 5000", check=False)
        self.assertIn("amounts or IBANs", r.stderr)

    def test_track_switch_to_full_needs_ack_and_checks_before_changing_state(self):
        self.economy()
        d = self.feature_dir()
        (d / "plan.md").write_text(GOOD_PLAN_NODIAG)
        cli(self.repo, "approve", "plan", "--note", "user: ok")
        r = cli(self.repo, "track", "full", check=False)
        self.assertIn("--ack", r.stderr)
        self.assertEqual((self.state()["track"], self.status()["gates"]["plan"]), ("lite", "approved"))
        cli(self.repo, "track", "full", "--ack", "user: stay economy")
        self.assertEqual(self.state()["track"], "full")
        self.assertEqual(self.state()["ack"], "user: stay economy")

    def test_mode_switch_rules_and_verdict_is_mode_bound(self):
        cli(self.repo, "new", "Thing", "--mode", "auto")
        self.assertIn("--note", cli(self.repo, "mode", "economy", check=False).stderr)
        self.assertIn("already", cli(self.repo, "mode", "auto", "--note", "x", check=False).stderr)
        cli(self.repo, "mode", "economy", "--note", "user: go cheap")
        self.assertEqual(self.state()["mode"], "economy")
        (self.feature_dir() / "plan.md").write_text(GOOD_PLAN_NODIAG)
        cli(self.repo, "approve", "plan", "--note", "user: ok")
        (self.repo / "app.py").write_text("x = 2\n")
        sh(self.repo, "git", "commit", "-qam", "fix: x")
        cli(self.repo, "approve", "build", "--evidence", "pytest: 1 passed")
        (self.feature_dir() / "review.md").write_text("# Review\n## Verdict: PASS\n")
        council_fixture(self.repo, "review")
        self.assertEqual(self.state()["verdicts"]["review"]["mode"], "economy")
        cli(self.repo, "mode", "auto", "--note", "user: full review after all")
        self.assertEqual(self.state()["mode"], "auto")
        self.assertIn("council", cli(self.repo, "approve", "review", check=False).stderr)
        r = cli(self.repo, "mode", "economy", "--note", "back", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("plan is approved", r.stderr)

    def test_council_gate_rejects_other_mode_and_reads_missing_mode_as_auto(self):
        d = Path(self.tmp.name) / "feat"
        d.mkdir()
        (d / "plan.md").write_text("plan\n")
        v = {"verdict": "APPROVE", "track": "lite", "sha256": sdlc.sha(d / "plan.md")}
        st = {"track": "lite", "mode": "auto", "_dir": d, "verdicts": {"plan": dict(v)}}
        self.assertIsNone(sdlc.council_gate(self.repo, st, "plan"))
        st["verdicts"]["plan"]["mode"] = "economy"
        self.assertIn("economy", sdlc.council_gate(self.repo, st, "plan"))

    def test_route_follows_mode(self):
        self.economy()
        role = lambda *a: json.loads(cli(self.repo, "route", *a).stdout)
        seat = role("seat")
        self.assertEqual((seat["model"], seat["effort"], seat["lenses"]), ("sonnet", "low", ["correctness"]))
        b = role("builder")
        self.assertEqual((b["model"], b["effort"]), ("sonnet", "low"))
        self.assertEqual(role("scout"), sdlc.ROUTES["scout"]["lite"])
        self.assertEqual(role("judge"), sdlc.ROUTES["judge"]["lite"])
        self.assertEqual(role("seat", "--mode", "auto", "--track", "lite"), sdlc.ROUTES["seat"]["lite"])
        self.assertEqual(role("seat", "--mode", "economy", "--track", "full")["lenses"], ["correctness"])


class TestFinalReview(Repo):
    """One-pass final review (v2), batch-fixed."""

    def blocked(self, cmd):
        return gate(self.repo, "Bash", {"command": cmd}).returncode == 2

    def test_commits_that_skip_pre_commit_are_checked_by_git(self):  # 1
        env = claude_env()
        cli(self.repo, "new", "Unapproved")
        sh(self.repo, "git", "add", "-A")
        run(self.repo, "git", "commit", "-qm", "docs", env=env)
        sh(self.repo, "git", "checkout", "-qb", "donor")  # descends from the feature tip
        (self.repo / "donor.py").write_text("d = 1\n")
        sh(self.repo, "git", "add", ".")
        sh(self.repo, "git", "commit", "-qm", "donor")
        pick = sh(self.repo, "git", "rev-parse", "HEAD").stdout.strip()
        sh(self.repo, "git", "checkout", "-q", "feature/unapproved")
        for args in (["git", "cherry-pick", pick], ["git", "merge", "--ff-only", "donor"]):
            r = run(self.repo, *args, env=env)
            self.assertNotEqual(r.returncode, 0, args)
            self.assertIn("no approved plan", r.stderr, args)
            run(self.repo, "git", "cherry-pick", "--abort", env=env)
        (self.repo / "app.py").write_text("x = 7\n")
        r = run(self.repo, "git", "commit", "-qam", "skip hooks", "-n", env=env)
        self.assertNotEqual(r.returncode, 0)

    def test_clean_refused_while_feature_docs_are_uncommitted(self):  # 2
        cli(self.repo, "new", "Docs")
        for cmd in ("git clean -fd", "git stash -u", "git stash push --include-untracked"):
            self.assertTrue(self.blocked(cmd), cmd)
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "docs")
        self.assertFalse(self.blocked("git clean -fd"))

    def test_unrelated_branch_does_not_inherit_a_feature(self):  # 3, 4
        cli(self.repo, "new", "A")  # feature/a at main's tip, no commits yet
        sh(self.repo, "git", "checkout", "-q", "main")
        sh(self.repo, "git", "checkout", "-qb", "fix/typo")
        self.assertEqual(gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")}).returncode, 0)
        out = json.loads(cli(self.repo, "new", "Typo").stdout)
        self.assertEqual(out["branch"], "fix/typo")

    def test_detached_head_inside_a_feature_cannot_change_it(self):  # 4
        cli(self.repo, "new", "Det")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "docs")
        sh(self.repo, "git", "checkout", "-q", "--detach")
        self.assertEqual(gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")}).returncode, 2)
        self.assertIn("check it out", cli(self.repo, "abandon", "--note", "x", check=False).stderr)

    def test_branch_from_merged_remote_branch_is_stale(self):  # 6
        sh(self.repo, "git", "checkout", "-qb", "feature/r")
        (self.repo / "app.py").write_text("x = 3\n")
        sh(self.repo, "git", "commit", "-qam", "r")
        sh(self.repo, "git", "push", "-qu", "origin", "feature/r")
        sh(self.repo, "git", "push", "-q", "origin", "feature/r:main")  # merged, branch kept
        sh(self.repo, "git", "checkout", "-q", "main")
        sh(self.repo, "git", "branch", "-qD", "feature/r")
        sh(self.repo, "git", "fetch", "-q")
        sh(self.repo, "git", "checkout", "-qb", "feature/r", "origin/feature/r")  # "second machine"
        self.assertTrue(self.blocked("git commit -m more"))

    def test_untracked_state_without_record_is_not_trusted(self):  # 7
        cli(self.repo, "new", "Rec")
        d = self.feature_dir()
        gd = self.repo / ".git"
        (gd / "sdlc-state-hashes.json").unlink()  # e.g. lost record
        r = gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")})
        self.assertIn("changed outside sdlc.py", r.stderr)
        for f in ("sdlc-registry.json", "sdlc-state-hashes.json"):
            self.assertEqual(gate(self.repo, "Write", {"file_path": str(gd / f)}).returncode, 2, f)

    def test_missing_baseline_reports_nothing(self):  # 8
        (self.repo / "notes.txt").write_text("user's file\n")
        cli(self.repo, "new", "NoBase")
        for f in (self.repo / ".git").glob("sdlc-baseline-*.json"):
            f.unlink()
        out = subprocess.run([sys.executable, str(DRIFT)], env=ENV, capture_output=True, text=True,
                             input=json.dumps({"tool_name": "Bash", "cwd": str(self.repo)})).stdout
        self.assertEqual(out, "")

    def test_block_message_names_the_right_artifact(self):  # 14
        cli(self.repo, "new", "Full", "--track", "full")
        r = gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")})
        self.assertIn("spec.md", r.stderr)

    def test_router_matches_everyday_requests(self):  # eval finding
        for p in ("Add a `divide(a, b)` function to calc.py", "Fix the typo in the subtract docstring",
                  "Plan (do not implement yet) adding a power function", "please rename foo to bar",
                  "can you update the README badge"):
            self.assertIn("sdlc skill", route(self.repo, p).stdout, p)
        for p in ("what does this function do?", "thanks", "explain the gate", "List the developer settings"):
            self.assertEqual(route(self.repo, p).stdout, "", p)


class TestConfirmationReview(Repo):
    """Second (last) fix round."""

    def test_feature_branch_moved_onto_code_from_detached_commit(self):  # 1
        env = claude_env()
        cli(self.repo, "new", "Det2")
        sh(self.repo, "git", "add", "-A")
        run(self.repo, "git", "commit", "-qm", "docs", env=env)
        sh(self.repo, "git", "checkout", "-q", "--detach")
        (self.repo / "app.py").write_text("x = 8\n")
        sh(self.repo, "git", "commit", "-qam", "code while detached")  # plain git, as if hooks were skipped
        r = run(self.repo, "git", "branch", "-f", "feature/det2", "HEAD", env=env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no approved plan", r.stderr)

    def test_renamed_or_branched_feature_keeps_its_gate(self):  # 2
        cli(self.repo, "new", "Keep")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "docs")
        sh(self.repo, "git", "checkout", "-qb", "wip")
        self.assertEqual(gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")}).returncode, 2)
        sh(self.repo, "git", "checkout", "-q", "feature/keep")
        sh(self.repo, "git", "branch", "-qD", "wip")
        sh(self.repo, "git", "branch", "-m", "feature/keep", "feature/renamed")
        self.assertEqual(gate(self.repo, "Edit", {"file_path": str(self.repo / "app.py")}).returncode, 2)

    def test_reopen_while_unapproved_keeps_drift(self):  # 3
        cli(self.repo, "new", "KeepDrift", "--track", "full")
        (self.repo / "app.py").write_text("x = 'hacked'\n")
        m = load_module(CLI, "sdlc_kd")
        self.assertIn("app.py", m.drift(self.repo, m.active_feature(self.repo)))
        cli(self.repo, "reopen", "spec")
        self.assertIn("app.py", m.drift(self.repo, m.active_feature(self.repo)))

    def test_develop_base_fresh_branch_is_not_stale(self):  # 4
        sh(self.repo, "git", "checkout", "-qb", "develop")
        sh(self.repo, "git", "push", "-qu", "origin", "develop")
        sh(self.repo, "git", "remote", "set-head", "origin", "develop")
        sh(self.repo, "git", "checkout", "-qb", "feature/d", "origin/develop")
        self.assertFalse(gate(self.repo, "Bash", {"command": "git commit -m x"}).returncode == 2)

    def test_forged_state_cannot_be_committed(self):  # 5
        env = claude_env()
        cli(self.repo, "new", "Forge2")
        state = self.feature_dir() / "state.json"
        state.write_text(state.read_text().replace('"approvals": {}', '"approvals": {"plan": {"sha256": "x"}}'))
        run(self.repo, "git", "add", "-A", env=env)
        r = run(self.repo, "git", "commit", "-qm", "docs", env=env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("edited outside sdlc.py", r.stderr)

    def test_syncing_from_base_is_allowed_before_approval(self):  # 9
        env = claude_env()
        cli(self.repo, "new", "Sync")
        sh(self.repo, "git", "add", "-A")
        run(self.repo, "git", "commit", "-qm", "docs", env=env)
        other = Path(self.tmp.name) / "upstream-sync"
        sh(Path(self.tmp.name), "git", "clone", "-q", str(self.remote), str(other))
        (other / "base.py").write_text("b = 1\n")
        sh(other, "git", "add", ".")
        sh(other, "git", "commit", "-qm", "base moved")
        sh(other, "git", "push", "-q", "origin", "main")
        sh(self.repo, "git", "fetch", "-q")
        r = run(self.repo, "git", "merge", "-q", "--no-edit", "origin/main", env=env)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_no_verify_in_a_message_is_data(self):  # 10
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        self.assertFalse(gate(self.repo, "Bash", {"command": 'git commit -m "gate: refuse --no-verify"'}).returncode == 2)
        self.assertTrue(gate(self.repo, "Bash", {"command": "git commit --no-verify -m x"}).returncode == 2)


class TestBranchGate(Repo):
    def commit(self, cmd="git commit -m wip"):
        return gate(self.repo, "Bash", {"command": cmd})

    def test_blocks_commit_on_main(self):
        r = self.commit()
        self.assertEqual(r.returncode, 2)
        self.assertIn("on 'main'", r.stderr)

    def test_allows_fresh_branch_and_unrelated_commands(self):
        self.assertEqual(gate(self.repo, "Bash", {"command": "ls -la"}).returncode, 0)
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        self.assertEqual(self.commit().returncode, 0)

    def test_blocks_branch_whose_work_already_merged(self):
        sh(self.repo, "git", "checkout", "-qb", "feature/x")
        (self.repo / "app.py").write_text("x = 2\n")
        sh(self.repo, "git", "commit", "-qam", "change")
        sh(self.repo, "git", "push", "-qu", "origin", "feature/x")
        self.assertEqual(self.commit().returncode, 0)
        # merge on the "server": fast-forward main to the branch
        sh(self.repo, "git", "push", "-q", "origin", "feature/x:main")
        sh(self.repo, "git", "fetch", "-q")
        r = self.commit()
        self.assertEqual(r.returncode, 2)
        self.assertIn("merged", r.stderr)

    def test_blocks_branch_with_deleted_upstream(self):
        sh(self.repo, "git", "checkout", "-qb", "feature/y")
        (self.repo / "app.py").write_text("x = 3\n")
        sh(self.repo, "git", "commit", "-qam", "change")
        sh(self.repo, "git", "push", "-qu", "origin", "feature/y")
        sh(self.repo, "git", "push", "-q", "origin", "--delete", "feature/y")
        sh(self.repo, "git", "fetch", "-q", "--prune")
        r = self.commit()
        self.assertEqual(r.returncode, 2)
        self.assertIn("deleted", r.stderr)

    def test_bypass(self):
        r = gate(self.repo, "Bash", {"command": "git commit -m x"}, env={**ENV, "SDLC_GATES": "off"})
        self.assertEqual(r.returncode, 0)


class TestPlanGate(Repo):
    def edit(self, rel):
        return gate(self.repo, "Edit", {"file_path": str(self.repo / rel)})

    def test_code_edits_wait_for_plan_approval(self):
        sh(self.repo, "git", "checkout", "-qb", "feature/plain")
        self.assertEqual(self.edit("app.py").returncode, 0)  # no SDLC feature: allowed

        sh(self.repo, "git", "checkout", "-q", "main")
        cli(self.repo, "new", "Gated", "--track", "full")
        d = self.status()["dir"]
        r = self.edit("app.py")
        self.assertEqual(r.returncode, 2)
        self.assertIn("spec phase", r.stderr)
        self.assertEqual(self.edit(f"{d}/spec.md").returncode, 0)  # artifacts always editable
        self.assertEqual(self.edit("src/new_module.py").returncode, 2)  # new files too

        (self.repo / d / "spec.md").write_text(GOOD_SPEC)
        cli(self.repo, "approve", "spec", "--note", "user: yes")
        (self.repo / d / "plan.md").write_text(GOOD_PLAN)
        self.assertEqual(self.edit("app.py").returncode, 2)
        cli(self.repo, "approve", "plan", "--note", "user: yes")
        self.assertEqual(self.edit("app.py").returncode, 0)

        (self.repo / d / "plan.md").write_text(GOOD_PLAN.replace("do it", "do more"))
        r = self.edit("app.py")
        self.assertEqual(r.returncode, 2)
        self.assertIn("re-approve", r.stderr)

    def test_files_outside_repo_are_never_gated(self):
        cli(self.repo, "new", "Gated")
        r = gate(self.repo, "Write", {"file_path": str(Path(self.tmp.name) / "notes.md")})
        self.assertEqual(r.returncode, 0)

    def test_garbage_input_allows(self):
        r = subprocess.run([sys.executable, str(GATE)], input="not json", env=ENV,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)


class EvidenceRefTest(unittest.TestCase):
    def test_evidence_ref_accepts(self):
        for ln in ("app.py:1", "a/b.py", "a/b.jsonl", "a/review-input.diff", "x/y.csv", "dir/name:3",
                   "and/or:3", "`cmd`", "nothing existing", "yes/no, see app.py"):
            self.assertTrue(sdlc.EVIDENCE_REF.search(ln), ln)

    def test_evidence_ref_rejects(self):
        for ln in ("and/or", "yes/no", "scripts/", "a/b/Dockerfile", "plain words here"):
            self.assertFalse(sdlc.EVIDENCE_REF.search(ln), ln)


if __name__ == "__main__":
    unittest.main()
