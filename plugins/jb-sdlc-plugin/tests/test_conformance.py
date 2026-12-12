"""Conformance, generated PR body and merge marker (AI-DLC part C1)."""
import argparse
import ast
import contextlib
import io
import json
import os
import shutil
import sys
import unittest
from unittest import mock

from test_sdlc import CLI, PLUGIN, Repo, cli, sdlc, sh

RETIRED = "sdlc-" + "reviewer"

SPEC = "# Spec\n## Acceptance criteria\n- AC1: given a, then b\n- AC2: given c, then d\n## Decisions\n- none\n"
PLAN = ("# Plan\n## Changes\n| File | Change |\n|---|---|\n| `app.py` | tweak x |\n"
        "## Test plan\n| AC | Test | Kind |\n|---|---|---|\n| AC1 | `tests/test_app.py::test_y` | unit |\n"
        "| AC2 | tests/test_app.py::test_z | unit |\n")


class KeepFlag(Repo):
    def setUp(self):
        super().setUp()
        patcher = mock.patch.dict(os.environ, {"SDLC_TEST_KEEP_CONFORMANCE": "1"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def state(self):
        return json.loads((self.feature_dir() / "state.json").read_text())


class Feature(KeepFlag):
    def setUp(self):
        super().setUp()
        cli(self.repo, "new", "Thing", "--track", "full")
        self.d = self.feature_dir()
        (self.d / "spec.md").write_text(SPEC)
        (self.d / "plan.md").write_text(PLAN)

    def commit(self, **files):
        for name, body in files.items():
            (self.repo / name).write_text(body)
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "work")

    def run_conformance(self, *args, check=True):
        return cli(self.repo, "conformance", *args, check=check)

    def run_state(self):
        return json.loads((self.d / "state.json").read_text())

    def md(self):
        return (self.d / "conformance.md").read_text()

    def set_approvals(self, *phases):
        s = sdlc.load(self.d / "state.json")
        at = sdlc.now()
        shas = {"spec": "spec.md", "plan": "plan.md", "review": "review.md"}
        s["approvals"] = {ph: {"at": at, "note": "u", **({"sha256": sdlc.sha(self.d / shas[ph])} if ph in shas
                                                         else {"evidence": "tests ok"})} for ph in phases}
        sdlc.save(s)

    def set_state(self, **keys):
        s = sdlc.load(self.d / "state.json")
        s.update(keys)
        sdlc.save(s)

    def analyze(self):
        return sdlc.analyze_conformance(self.repo, sdlc.load(self.d / "state.json"))


class ParseTest(unittest.TestCase):
    def test_ac_ids_from_spec_and_lite_plan(self):
        self.assertEqual(sdlc.parse_acs(SPEC), ["AC1", "AC2"])
        lite = "# Plan\n## Acceptance criteria\n- **AC1**: a\n* AC3: c\nnot a bullet AC9\n## Steps\n- AC7: no\n"
        self.assertEqual(sdlc.parse_acs(lite), ["AC1", "AC3"])
        numbered = "# Plan\n## Acceptance criteria\n1. AC2: a\n2) **AC3**: b\n10. AC4: c\nplain 5. AC9\n"
        self.assertEqual(sdlc.parse_acs(numbered), ["AC2", "AC3", "AC4"])

    def test_ac1_does_not_match_ac10(self):
        tests = sdlc.parse_test_plan("## Test plan\n| AC10 | tests/a.py::t |\n")
        self.assertEqual(list(tests), ["AC10"])

    def test_ranges_and_lists_expand(self):
        plan = ("## Test plan\n| AC2\u2013AC4 | tests/a.py::t |\n| AC6-AC7 | tests/b.py::t |\n"
                "| `AC9`, AC11 | tests/c.py::t |\n")
        self.assertEqual(sorted(sdlc.parse_test_plan(plan)),
                         ["AC11", "AC2", "AC3", "AC4", "AC6", "AC7", "AC9"])

    def test_dash_range_needs_an_ac_prefixed_second_bound(self):
        plan = "## Test plan\n| AC2 - 3 cases | tests/a.py::t |\n| AC5 - AC6 | tests/b.py::t |\n"
        self.assertEqual(sorted(sdlc.parse_test_plan(plan)), ["AC2", "AC5", "AC6"])

    def test_two_and_three_column_test_plan(self):
        plan = "## Test plan\n| AC | Test | Kind |\n|---|---|---|\n| AC1 | tests/a.py::t | unit |\n| AC2 | tests/b.py::t |\n"
        self.assertEqual(sdlc.parse_test_plan(plan), {"AC1": "tests/a.py::t", "AC2": "tests/b.py::t"})

    def test_placeholder_cells_are_not_tests(self):
        rows = "".join(f"| AC{i} | {c} |\n" for i, c in enumerate(["TBD", "todo", "n/a", "none", "-", "later"], 1))
        self.assertEqual(sdlc.parse_test_plan("## Test plan\n" + rows), {})

    def test_backticked_class_only_test_cell_is_mapped(self):
        self.assertEqual(sdlc.parse_test_plan("## Test plan\n| AC1 | `ParseTest` |\n"), {"AC1": "`ParseTest`"})

    def test_first_mapped_row_wins(self):
        plan = "## Test plan\n| AC1 | TBD |\n| AC1 | tests/a.py::first |\n| AC1 | tests/b.py::second |\n"
        self.assertEqual(sdlc.parse_test_plan(plan), {"AC1": "tests/a.py::first"})

    def test_changes_backticks_and_new_suffix(self):
        plan = ("## Changes\n| File | Change |\n|---|---|\n| `a/b.py`, `c.py` | x |\n"
                "| tests/test_new.py (new) | y |\n| ./d.py | z |\n")
        self.assertEqual(sdlc.parse_changes(plan), ["a/b.py", "c.py", "tests/test_new.py", "d.py"])

    def test_prefix_needs_two_segments_and_no_globs(self):
        match = sdlc.plan_row_for
        self.assertEqual(match("plugins/x/y.py", ["plugins/x/"]), "plugins/x/")
        self.assertIsNone(match("plugins/x/y.py", ["plugins/"]))
        self.assertIsNone(match("plugins/x/y.py", ["plugins/x"]))
        self.assertIsNone(match("plugins/x/y.py", ["plugins/*", "*"]))
        self.assertEqual(match("a.py", ["a.py"]), "a.py")

    def test_missing_changes_makes_all_unplanned(self):
        tokens = sdlc.parse_changes("## Steps\n1. go\n")
        self.assertEqual(tokens, [])
        self.assertIsNone(sdlc.plan_row_for("app.py", tokens))

    def test_zero_acs_is_a_gap(self):
        self.assertEqual(sdlc.parse_acs("# Spec\n## Acceptance criteria\nprose only\n"), [])


class GenerateTest(Feature):
    def test_cmd_new_sets_flag(self):
        self.assertIs(self.run_state()["conformance"], True)

    def test_writes_tables_and_stores_head_and_gaps(self):
        self.commit(**{"app.py": "x = 2\n", "other.py": "y = 1\n"})
        out = self.run_conformance().stdout
        head = sh(self.repo, "git", "rev-parse", "HEAD").stdout.strip()
        md = self.md()
        self.assertIn("| AC1 | `tests/test_app.py::test_y` |", md)
        self.assertIn("| app.py | app.py |", md)
        self.assertIn("| other.py | none |", md)
        self.assertIn("- unplanned: other.py", md.split("## Gaps")[1])
        self.assertIn(head[:8], md)
        self.assertEqual(self.run_state()["conformance_run"], {"head": head, "gaps": ["unplanned: other.py"]})
        self.assertIn("unplanned: other.py", out)

    def test_clean_run_says_none(self):
        self.commit(**{"app.py": "x = 2\n"})
        self.run_conformance()
        self.assertEqual(self.md().split("## Gaps")[1].strip(), "None")
        self.assertEqual(self.run_state()["conformance_run"]["gaps"], [])

    def test_unmapped_ac_is_a_gap(self):
        (self.d / "plan.md").write_text(PLAN.replace("| AC2 | tests/test_app.py::test_z | unit |\n", ""))
        self.commit(**{"app.py": "x = 2\n"})
        self.run_conformance()
        self.assertIn("- AC2: no mapped test", self.md())

    def test_deleted_and_renamed_files_listed(self):
        sh(self.repo, "git", "mv", "app.py", "renamed.py")
        sh(self.repo, "git", "commit", "-qm", "rename")
        self.run_conformance()
        md = self.md()
        self.assertIn("| app.py | app.py |", md)
        self.assertIn("| renamed.py | none |", md)

    def test_no_base_ref_refuses(self):
        state = sdlc.load(self.d / "state.json")
        state["base"] = "nope"
        sdlc.save(state)
        r = self.run_conformance(check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("base", r.stderr)
        self.assertFalse((self.d / "conformance.md").exists())

    def test_leading_space_file_listed(self):
        self.commit(**{" x.py": "1\n"})
        self.assertIn(" x.py", [f for f, _ in self.analyze()["files"]])

    def test_symlinked_conformance_refused(self):
        self.commit(**{"app.py": "x = 2\n", "other.py": "y = 1\n"})
        target = self.repo / "elsewhere.md"
        target.write_text("keep\n")
        (self.d / "conformance.md").symlink_to(target)
        before = self.run_state()
        r = self.run_conformance("--accept", "fine", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(target.read_text(), "keep\n")
        self.assertEqual(self.run_state(), before)
        self.assertNotIn("conformance_run", self.run_state())

    def test_failed_diff_refuses(self):
        real = sdlc.git
        with mock.patch.object(sdlc, "git", lambda r, *a, **k: None if "diff" in a else real(r, *a, **k)):
            with self.assertRaises(sdlc.ConformanceError):
                self.analyze()


class AcceptTest(Feature):
    def setUp(self):
        super().setUp()
        self.commit(**{"app.py": "x = 2\n", "a.py": "1\n", "b.py": "1\n"})

    def test_empty_words_refused(self):
        for words in ("", "   "):
            r = self.run_conformance("--accept", words, check=False)
            self.assertNotEqual(r.returncode, 0, words)
        self.assertNotIn("deviations", self.run_state())

    def test_covers_only_current_unplanned_and_prints_them(self):
        r = self.run_conformance("--accept", "ok by me")
        self.assertIn("a.py", r.stdout)
        self.assertIn("b.py", r.stdout)
        self.assertEqual(self.run_state()["deviations"], [{"files": ["a.py", "b.py"], "note": "ok by me"}])
        self.commit(**{"c.py": "1\n"})
        self.run_conformance()
        self.assertEqual(self.run_state()["conformance_run"]["gaps"], ["unplanned: c.py"])

    def test_words_never_reach_markdown_or_history(self):
        sentinel = "SENTINEL-words-9f3a"
        self.run_conformance("--accept", sentinel)
        state = self.run_state()
        self.assertIn(sentinel, json.dumps(state["deviations"]))
        self.assertEqual(state["history"][-1]["event"], "accepted 2 files")
        self.assertNotIn(sentinel, json.dumps(state["history"]))
        self.assertNotIn(sentinel, self.md())
        self.assertNotIn(str(self.repo), self.md())
        self.assertIn("accepted by user", self.md())
        body = cli(self.repo, "pr-body").stdout
        self.assertNotIn(sentinel, body)
        self.assertIn("a.py, b.py", body)

    def test_unmapped_ac_cannot_be_accepted(self):
        (self.d / "plan.md").write_text(PLAN.replace("| AC2 | tests/test_app.py::test_z | unit |\n", ""))
        self.run_conformance("--accept", "fine")
        self.assertEqual(self.run_state()["conformance_run"]["gaps"], ["AC2: no mapped test"])

    def test_regenerates_file(self):
        self.run_conformance()
        self.assertIn("- unplanned: a.py", self.md())
        self.run_conformance("--accept", "fine")
        self.assertEqual(self.md().split("## Gaps")[1].strip(), "None")
        self.assertIn("| a.py | accepted by user |", self.md())

    def test_nothing_to_accept(self):
        self.run_conformance("--accept", "fine")
        r = self.run_conformance("--accept", "again", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("nothing to accept", r.stderr)


class GateTest(Feature):
    def setUp(self):
        super().setUp()
        self.commit(**{"app.py": "x = 2\n"})

    def approve_through_build(self):
        self.set_approvals("spec", "plan", "build")
        (self.d / "review.md").write_text("# Review\n## Verdict: PASS\n")

    def approve_review(self, *args):
        self.approve_through_build()
        return cli(self.repo, "approve", "review", *args, check=False)

    def test_missing_file_refused(self):
        r = self.approve_review()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("sdlc.py conformance", r.stderr)

    def test_clean_run_is_approved(self):
        self.run_conformance()
        r = self.approve_review()
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_deleted_file_refused(self):
        self.run_conformance()
        (self.d / "conformance.md").unlink()
        self.assertIn("conformance.md", self.approve_review().stderr)

    def test_code_commit_after_generation_refused(self):
        self.run_conformance()
        self.commit(**{"app.py": "x = 3\n"})
        r = self.approve_review()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("regenerate", r.stderr)
        self.run_conformance()
        self.assertEqual(self.approve_review().returncode, 0)

    def test_uncommitted_code_after_generation_refused(self):
        s = sdlc.load(self.d / "state.json")
        s.pop("council", None)
        sdlc.save(s)
        self.run_conformance()
        (self.repo / "app.py").write_text("x = 9\n")
        r = self.approve_review()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("regenerate", r.stderr)

    def test_plan_edit_without_code_commit_refused(self):
        for old, gap in (("| `app.py` | tweak x |\n", "unplanned: app.py"),
                         ("| AC2 | tests/test_app.py::test_z | unit |\n", "AC2: no mapped test")):
            with self.subTest(gap=gap):
                (self.d / "plan.md").write_text(PLAN)
                self.run_conformance()
                self.assertEqual(self.approve_review().returncode, 0)
                (self.d / "plan.md").write_text(PLAN.replace(old, ""))
                self.set_approvals("spec", "plan", "build")
                r = cli(self.repo, "approve", "review", check=False)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("conformance has gaps", r.stderr)
                self.assertIn(gap, r.stderr)

    def test_unavailable_base_refused_after_clean_run(self):
        self.run_conformance()
        s = sdlc.load(self.d / "state.json")
        s["base"] = "nope"
        sdlc.save(s)
        r = self.approve_review()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("conformance can't be checked", r.stderr)

    def test_docs_only_commit_keeps_binding(self):
        self.run_conformance()
        self.commit(**{"docs/sdlc/note.md": "n\n"})
        r = self.approve_review()
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_unplanned_file_refused_with_the_fixes(self):
        self.commit(**{"other.py": "1\n"})
        self.run_conformance()
        r = self.approve_review()
        self.assertNotEqual(r.returncode, 0)
        for needle in ("unplanned: other.py", "--accept", "re-plan"):
            self.assertIn(needle, r.stderr)
        self.run_conformance("--accept", "fine")
        self.assertEqual(self.approve_review().returncode, 0)

    def test_stored_gaps_refuse_even_after_plan_fix(self):
        self.commit(**{"other.py": "1\n"})
        self.run_conformance()
        (self.d / "plan.md").write_text(PLAN.replace("`app.py` | tweak x |", "`app.py`, `other.py` | tweak x |"))
        r = self.approve_review()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("regenerate", r.stderr)
        self.run_conformance()
        self.assertEqual(self.approve_review().returncode, 0)

    def test_malicious_head_in_state_refused(self):
        self.run_conformance()
        s = sdlc.load(self.d / "state.json")
        s["conformance_run"]["head"] = "--output=pwned.txt"
        sdlc.save(s)
        r = self.approve_review()
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((self.repo / "pwned.txt").exists())

    def test_legacy_feature_unaffected(self):
        s = sdlc.load(self.d / "state.json")
        del s["conformance"]
        sdlc.save(s)
        self.assertEqual(self.approve_review().returncode, 0)

    def test_council_note_error_comes_first(self):
        self.approve_through_build()
        s = sdlc.load(self.d / "state.json")
        head = sh(self.repo, "git", "rev-parse", "HEAD").stdout.strip()
        s["verdicts"] = {"review": {"round": 3, "verdict": "ESCALATED", "track": "full", "head": head, "at": sdlc.now()}}
        sdlc.save(s)
        r = sh(self.repo, "python3", str(CLI), "approve", "review", check=False)
        self.assertIn("--note", r.stderr)
        self.assertNotIn("conformance", r.stderr)


VERDICTS = {"plan": {"round": 2, "verdict": "APPROVE", "track": "full", "at": "t", "sha256": "ab12cd34" * 8,
                     "note": "PRIVATE-note-1"},
            "review": {"round": 1, "verdict": "OVERRIDDEN", "track": "full", "at": "t", "head": "ef56ab78" * 5,
                       "note": "PRIVATE-note-2"}}


class PrBodyTest(Feature):
    def setUp(self):
        super().setUp()
        self.commit(**{"app.py": "x = 2\n"})
        self.run_conformance()
        self.set_state(verdicts=VERDICTS)

    def body(self, *args):
        return cli(self.repo, "pr-body", *args).stdout

    def test_council_and_conformance_lines(self):
        out = self.body()
        self.assertTrue(out.startswith("## Council and cost\n"))
        self.assertIn("- review council: OVERRIDDEN, round 1, full track, head ef56ab78", out)
        self.assertIn("- conformance: no gaps at head " + self.run_state()["conformance_run"]["head"][:8], out)

    def test_plan_line_uses_short_sha256(self):
        self.assertIn("- plan council: APPROVE, round 2, full track, plan sha256 ab12cd34\n", self.body())

    def test_cost_is_null_where_no_figure(self):
        s = sdlc.load(self.d / "state.json")
        for rec in ({"kind": "agent", "phase": "plan", "input_tokens": 100, "output_tokens": 50},
                    {"kind": "agent", "phase": "build", "input_tokens": 10, "cost_usd": "0.5"}):
            sdlc.append_activity(self.repo, s, rec)
        out = self.body()
        self.assertIn("| plan | 150 | null |", out)
        self.assertIn("| build | 10 | 0.5 |", out)
        self.assertIn("| review | null | null |", out)
        self.assertIn("| total | 160 | 0.5 |", out)

    def test_cost_table_is_null_without_a_ledger(self):
        self.assertIn("| total | null | null |", self.body())

    def test_conformance_not_run_line_without_stored_run(self):
        s = sdlc.load(self.d / "state.json")
        del s["conformance_run"]
        sdlc.save(s)
        self.assertIn("- conformance: not run\n", self.body())

    def test_gaps_and_accepted_files_are_named(self):
        self.commit(**{"a.py": "1\n", "b.py": "1\n"})
        self.run_conformance("--accept", "SENTINEL-pr")
        self.commit(**{"c.py": "1\n"})
        self.run_conformance()
        out = self.body()
        self.assertIn("- accepted by user, not in the plan: a.py, b.py", out)
        self.assertIn("1 gap(s): unplanned: c.py", out)
        self.assertNotIn("SENTINEL-pr", out)

    def test_sentinel_text_absent(self):
        out = self.body()
        self.assertNotIn("PRIVATE-note", out)

    def test_no_absolute_paths_or_agent_keys(self):
        self.commit(**{"a.py": "1\n"})
        self.run_conformance("--accept", "ok")
        sdlc.append_activity(self.repo, sdlc.load(self.d / "state.json"),
                             {"kind": "agent", "phase": "plan", "agent": "jb-sdlc-plugin:sdlc-seat",
                              "input_tokens": 1})
        out = self.body()
        for bad in (str(self.repo), "/Users", "sdlc-seat", "feature/", "by_agent"):
            self.assertNotIn(bad, out)

    def test_write_refuses_missing_or_blank_pr_md(self):
        pr = self.d / "pr.md"
        for blank in (None, "", "  \n\n"):
            with self.subTest(blank=blank):
                if blank is None:
                    pr.unlink(missing_ok=True)
                else:
                    pr.write_text(blank)
                r = cli(self.repo, "pr-body", "--write", check=False)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("write the PR description first", r.stderr)
                self.assertEqual(pr.read_text() if pr.exists() else None, blank)

    def test_write_replaces_and_appends(self):
        pr = self.d / "pr.md"
        pr.write_text("## Summary\nDid it.\n")
        self.body("--write")
        text = pr.read_text()
        self.assertTrue(text.startswith("## Summary\nDid it.\n\n## Council and cost\n"))
        pr.write_text("## Summary\nDid it.\n\n## Council and cost\nold\n\n## Test plan\nran\n")
        self.body("--write")
        text = pr.read_text()
        self.assertEqual(text.count("## Council and cost"), 1)
        self.assertNotIn("old", text)
        self.assertTrue(text.endswith("## Test plan\nran\n"))
        self.assertIn("\n\n## Test plan", text)

    def test_write_refuses_symlink(self):
        target = self.repo / "elsewhere.md"
        target.write_text("keep\n")
        (self.d / "pr.md").symlink_to(target)
        r = cli(self.repo, "pr-body", "--write", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(target.read_text(), "keep\n")


class ShipGateTest(Feature):
    def setUp(self):
        super().setUp()
        self.commit(**{"app.py": "x = 2\n", "a.py": "1\n"})
        self.run_conformance("--accept", "fine")
        self.set_state(verdicts=VERDICTS)
        (self.d / "review.md").write_text("# Review\n## Verdict: PASS\n")
        self.set_approvals("spec", "plan", "build", "review")
        self.pr = self.d / "pr.md"
        self.pr.write_text("## Summary\nDid it.\n")
        cli(self.repo, "pr-body", "--write")

    def ship(self):
        return cli(self.repo, "approve", "ship", check=False)

    def test_current_pr_md_is_approved(self):
        r = self.ship()
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_heading_only_refused(self):
        self.pr.write_text("## Council and cost\n")
        r = self.ship()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("pr-body --write", r.stderr)

    def test_ship_refuses_skeleton_pr_md(self):
        self.pr.write_text("## Summary\n")
        cli(self.repo, "pr-body", "--write")
        r = self.ship()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("pr.md has no description text outside '## Council and cost'", r.stderr)

    def test_ship_accepts_bullet_after_skeleton_rule(self):
        self.pr.write_text("## Summary\n- did it\n")
        cli(self.repo, "pr-body", "--write")
        self.assertEqual(self.ship().returncode, 0)

    def test_ship_accepts_text_under_later_heading_skeleton_rule(self):
        self.pr.write_text("## Summary\n\n## Notes\nsome text\n")
        cli(self.repo, "pr-body", "--write")
        self.assertEqual(self.ship().returncode, 0)

    def test_no_heading_refused(self):
        self.pr.write_text("Just words\n")
        self.assertIn("## Council and cost", self.ship().stderr)

    def test_stale_council_line_refused(self):
        self.set_state(verdicts={**VERDICTS, "plan": {**VERDICTS["plan"], "round": 3}})
        r = self.ship()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("round 3", r.stderr)

    def test_missing_conformance_line_refused(self):
        self.pr.write_text("\n".join(ln for ln in self.pr.read_text().splitlines()
                                      if not ln.startswith("- conformance")) + "\n")
        self.assertIn("- conformance:", self.ship().stderr)

    def test_missing_accepted_deviation_line_refused(self):
        self.pr.write_text("\n".join(ln for ln in self.pr.read_text().splitlines()
                                      if not ln.startswith("- accepted by user")) + "\n")
        self.assertIn("accepted by user", self.ship().stderr)

    def test_cost_change_after_write_still_passes(self):
        sdlc.append_activity(self.repo, sdlc.load(self.d / "state.json"),
                             {"kind": "agent", "phase": "review", "input_tokens": 999})
        r = self.ship()
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_legacy_unaffected(self):
        s = sdlc.load(self.d / "state.json")
        del s["conformance"]
        sdlc.save(s)
        self.pr.write_text("Just words\n")
        r = self.ship()
        self.assertEqual(r.returncode, 0, r.stderr)


MERGED = [{"number": 12, "state": "MERGED", "mergedAt": "2999-01-01T00:00:00Z"}]


class MergeTest(Feature):
    def setUp(self):
        super().setUp()
        (self.d / "review.md").write_text("# Review\n## Verdict: PASS\n")
        self.set_approvals("spec", "plan", "build", "review", "ship")
        self.branch = "feature/thing"

    def merge_state(self):
        return sdlc.merge_state(self.repo, sdlc.load(self.d / "state.json"))

    def merge_into_main(self, delete_branch=False):
        sh(self.repo, "git", "checkout", "-q", "main")
        sh(self.repo, "git", "merge", "-q", "--no-edit", self.branch)
        sh(self.repo, "git", "push", "-q", "origin", "main")
        if delete_branch:
            sh(self.repo, "git", "branch", "-D", "-q", self.branch)
        else:
            sh(self.repo, "git", "checkout", "-q", self.branch)

    def lookup(self, **kw):
        patcher = mock.patch.object(sdlc, "_gh_pr_lookup", **kw)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def test_pr_number_via_lookup(self):
        self.commit(**{"app.py": "x = 2\n"})
        self.lookup(return_value=MERGED)
        self.assertEqual(self.merge_state(), "merged #12")

    def test_contained_with_own_commits_is_merged(self):
        self.commit(**{"app.py": "x = 2\n"})
        self.merge_into_main()
        self.lookup(side_effect=AssertionError("gh must not be called"))
        self.assertEqual(self.merge_state(), "merged")

    def test_branch_without_own_commits_is_not_merged(self):
        log = sh(self.repo, "git", "reflog", "show", "--format=%gs", f"refs/heads/{self.branch}").stdout
        self.assertEqual(log.strip(), "branch: Created from HEAD")
        mocked = self.lookup(return_value=[])
        self.assertEqual(self.merge_state(), "awaiting")
        mocked.assert_called_once()

    def test_awaiting(self):
        self.commit(**{"app.py": "x = 2\n"})
        self.lookup(return_value=[{"number": 3, "state": "OPEN"}])
        self.assertEqual(self.merge_state(), "awaiting")

    def test_unknown_on_lookup_failure(self):
        self.commit(**{"app.py": "x = 2\n"})
        self.lookup(return_value=None)
        self.assertEqual(self.merge_state(), "unknown")

    def test_unknown_without_gh(self):
        self.commit(**{"app.py": "x = 2\n"})
        with mock.patch.dict(os.environ, {"SDLC_NO_GH": "1"}):
            self.assertEqual(self.merge_state(), "unknown")

    def test_deleted_branch_ref_uses_lookup(self):
        self.commit(**{"app.py": "x = 2\n"})
        self.merge_into_main(delete_branch=True)
        self.lookup(return_value=MERGED)
        self.assertEqual(self.merge_state(), "merged #12")

    def test_abandoned_has_no_merge(self):
        self.commit(**{"app.py": "x = 2\n"})
        self.set_state(abandoned={"at": "t", "note": "n"})
        self.lookup(side_effect=AssertionError("gh must not be called"))
        self.assertIsNone(self.merge_state())

    def test_unshipped_has_no_merge(self):
        s = sdlc.load(self.d / "state.json")
        del s["approvals"]["ship"]
        sdlc.save(s)
        self.lookup(side_effect=AssertionError("gh must not be called"))
        self.assertIsNone(self.merge_state())

    def in_repo(self, fn, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), mock.patch.object(sdlc.Path, "cwd", return_value=self.repo):
            fn(argparse.Namespace(**dict(zip(("phase", "note", "evidence", "pr"), args))))
        return json.loads(out.getvalue())

    def test_approve_output_has_no_merge_and_no_gh_call(self):
        s = sdlc.load(self.d / "state.json")
        del s["approvals"]["ship"]
        sdlc.save(s)
        self.run_conformance()
        (self.d / "pr.md").write_text("## Summary\nDid it.\n")
        cli(self.repo, "pr-body", "--write")
        self.lookup(side_effect=AssertionError("gh must not be called"))
        out = self.in_repo(sdlc.cmd_approve, "ship", "", None, None)
        self.assertNotIn("merge", out)
        self.assertEqual(out["gates"]["ship"], "approved")

    def test_status_queries_only_done_features(self):
        self.commit(**{"app.py": "x = 2\n"})
        s = sdlc.load(self.d / "state.json")
        del s["approvals"]["ship"]
        sdlc.save(s)
        mocked = self.lookup(return_value=[])
        out = self.in_repo(sdlc.cmd_status)
        self.assertNotIn("merge", out)
        mocked.assert_not_called()
        self.set_approvals("spec", "plan", "build", "review", "ship")
        feats = self.in_repo(sdlc.cmd_status)["features"]
        self.assertEqual([f["merge"] for f in feats], ["awaiting"])
        mocked.assert_called_once()

    def cache_file(self):
        return self.repo / ".git" / "sdlc-merge-cache.json"

    def clock(self, now):
        patcher = mock.patch.object(sdlc, "_merge_clock", return_value=now)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def test_merge_cache_second_status_makes_no_gh_call(self):
        self.commit(**{"app.py": "x = 2\n"})
        before = (self.d / "state.json").read_text()
        mocked = self.lookup(return_value=[])
        for _ in range(2):
            self.assertEqual([f["merge"] for f in self.in_repo(sdlc.cmd_status)["features"]], ["awaiting"])
        mocked.assert_called_once()
        self.assertEqual((self.d / "state.json").read_text(), before)

    def test_merge_cache_merged_persists(self):
        self.commit(**{"app.py": "x = 2\n"})
        clock = self.clock(1000.0)
        mocked = self.lookup(return_value=MERGED)
        self.assertEqual(self.merge_state(), "merged #12")
        clock.return_value = 1000.0 + 10 ** 7
        self.assertEqual(self.merge_state(), "merged #12")
        mocked.assert_called_once()

    def test_merge_cache_awaiting_expires_after_ttl(self):
        self.commit(**{"app.py": "x = 2\n"})
        clock = self.clock(1000.0)
        mocked = self.lookup(return_value=[{"number": 3, "state": "OPEN"}])
        self.assertEqual(self.merge_state(), "awaiting")
        clock.return_value = 1000.0 + sdlc.MERGE_TTL - 1
        self.assertEqual(self.merge_state(), "awaiting")
        self.assertEqual(mocked.call_count, 1)
        clock.return_value = 1000.0 + sdlc.MERGE_TTL + 1
        self.assertEqual(self.merge_state(), "awaiting")
        self.assertEqual(mocked.call_count, 2)
        clock.return_value = 500.0
        self.assertEqual(self.merge_state(), "awaiting")
        self.assertEqual(mocked.call_count, 3)
        clock.return_value = 500.0 + 1
        mocked.side_effect = AssertionError("gh must not be called")
        self.merge_into_main()
        self.assertEqual(self.merge_state(), "merged")

    def test_merge_cache_unknown_not_cached(self):
        self.commit(**{"app.py": "x = 2\n"})
        mocked = self.lookup(return_value=None)
        self.assertEqual(self.merge_state(), "unknown")
        mocked.return_value = []
        self.assertEqual(self.merge_state(), "awaiting")
        self.assertEqual(mocked.call_count, 2)

    def test_merge_cache_no_gh_env_skips_cache(self):
        self.commit(**{"app.py": "x = 2\n"})
        mocked = self.lookup(return_value=MERGED)
        self.assertEqual(self.merge_state(), "merged #12")
        mocked.return_value = None
        with mock.patch.dict(os.environ, {"SDLC_NO_GH": "1"}):
            self.assertEqual(self.merge_state(), "unknown")
            self.merge_into_main()
            self.assertEqual(self.merge_state(), "merged")

    def test_merge_cache_key_misses(self):
        self.commit(**{"app.py": "x = 2\n"})
        mocked = self.lookup(return_value=[])
        created = mock.patch.object(sdlc, "_branch_created", return_value=100.0)
        self.addCleanup(created.stop)
        created = created.start()
        self.assertEqual(self.merge_state(), "awaiting")
        self.assertEqual(self.merge_state(), "awaiting")
        self.assertEqual(mocked.call_count, 1)
        created.return_value = 200.0
        self.merge_state()
        self.assertEqual(mocked.call_count, 2)
        created.return_value = None
        self.merge_state()
        self.merge_state()
        self.assertEqual(mocked.call_count, 4)
        created.return_value = 200.0
        other = self.d.with_name("other-feature")
        shutil.copytree(self.d, other)
        s = {**sdlc.load(self.d / "state.json"), "_dir": other}
        sdlc.merge_state(self.repo, s)
        self.assertEqual(mocked.call_count, 5)
        sdlc.merge_state(self.repo, s)
        self.assertEqual(mocked.call_count, 5)

    def test_merge_cache_corrupt_file_is_a_miss(self):
        self.commit(**{"app.py": "x = 2\n"})
        mocked = self.lookup(return_value=[])
        self.merge_state()
        key, entry = next(iter(json.loads(self.cache_file().read_text()).items()))
        junk = ["{not json", "[]", json.dumps({key: 1}), json.dumps({key: {"state": 5, "at": 1e12}}),
                json.dumps({key: {"state": "awaiting", "at": "x"}}), json.dumps({key: {"state": "awaiting"}}),
                json.dumps({key: {"state": "awaiting", "at": float("nan")}}),
                json.dumps({key: {"state": "merged #1", "at": float("inf")}}),
                json.dumps({key: {"state": "unknown", "at": entry["at"]}})]
        for n, text in enumerate(junk, 2):
            self.cache_file().write_text(text)
            self.assertEqual(self.merge_state(), "awaiting", text)
            self.assertEqual(mocked.call_count, n, text)

    def test_merge_cache_write_failure_is_not_fatal(self):
        self.commit(**{"app.py": "x = 2\n"})
        self.lookup(return_value=[])
        with mock.patch.object(sdlc.os, "replace", side_effect=OSError("disk full")):
            self.assertEqual(self.merge_state(), "awaiting")
        self.assertEqual(list((self.repo / ".git").glob("sdlc-merge-cache*")), [])

    def test_cli_status_shows_unknown_with_gh_disabled(self):
        self.commit(**{"app.py": "x = 2\n"})
        self.assertEqual(json.loads(cli(self.repo, "status").stdout)["features"][-1]["merge"], "unknown")


class RetireTest(Repo):
    def test_roles_and_agent_removed(self):
        for role in ("reviewer", "conformance"):
            self.assertNotIn(role, sdlc.ROUTES)
            r = cli(self.repo, "route", role, check=False)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("invalid choice", r.stderr)
        self.assertFalse((PLUGIN / "agents" / f"{RETIRED}.md").exists())

    def test_no_references_left(self):
        hits = [str(f.relative_to(PLUGIN)) for f in PLUGIN.rglob("*")
                if f.is_file() and "__pycache__" not in f.parts and RETIRED in f.read_text(errors="ignore")]
        self.assertEqual(hits, [])

    def test_stdlib_only(self):
        local = {f.stem for d in ("scripts", "hooks", "githooks") for f in (PLUGIN / d).glob("*.py")}
        for d in ("scripts", "hooks", "githooks"):
            for f in (PLUGIN / d).glob("*.py"):
                for node in ast.walk(ast.parse(f.read_text())):
                    names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                             else [node.module] if isinstance(node, ast.ImportFrom) and not node.level else [])
                    for name in names:
                        top = name.split(".")[0]
                        self.assertTrue(top in sys.stdlib_module_names or top in local, (f.name, name))


class DocsTest(unittest.TestCase):
    def test_skills_and_readme_describe_commands(self):
        def read(*parts):
            return PLUGIN.joinpath(*parts).read_text()
        doc = read("docs", "conformance-and-pr.md")
        for needle in ("sdlc.py conformance", "--accept", "pr-body --write", "## Council and cost", "merged #",
                       "awaiting", "unknown"):
            self.assertIn(needle, doc)
        self.assertIn("conformance.md", read("docs", "components.md").split("## Files it writes")[1].split("\n## ")[0])
        review = read("skills", "sdlc-review", "SKILL.md")
        self.assertIn("sdlc.py\" conformance", review)
        self.assertIn("--accept", review)
        self.assertIn("pr-body --write", read("skills", "sdlc-ship", "SKILL.md"))
        self.assertIn("one repo-root-relative path", read("skills", "sdlc-plan", "SKILL.md"))
        sdlc_skill = read("skills", "sdlc", "SKILL.md")
        self.assertIn("route <scout|builder|seat|judge>", sdlc_skill)
        for needle in ("conformance", "pr-body"):
            self.assertIn(needle, sdlc_skill)


    def test_c2_docs_needles(self):
        def read(*parts):
            return " ".join(PLUGIN.joinpath(*parts).read_text().split())
        doc = read("docs", "conformance-and-pr.md")
        self.assertNotIn("`approve review` refuses gaps", read("skills", "sdlc", "SKILL.md"))
        accept = next(p for p in PLUGIN.joinpath("docs", "conformance-and-pr.md").read_text().split("\n\n")
                      if p.startswith("`approve review` refuses when"))
        self.assertIn("Your words are stored in the committed `state.json`, so never put private data in them.",
                      " ".join(accept.split()))
        conf = doc.split("## Conformance and the PR body")[1]
        self.assertNotIn("one row per file changed outside `docs/sdlc/`", conf)
        self.assertNotIn("cost figures only: the AC-to-test", conf)
        self.assertIn("It holds file names, AC ids, verdicts and cost figures only; its own headings give "
                      "the AC-to-test table, the file-to-plan table and `## Gaps`.", conf)
        privacy = read("docs", "vault-and-ledger.md").split("- **Privacy.**")[1].split("\n## ")[0]
        self.assertIn("The one exception is the seat input files", privacy)


LITE_PLAN = ("# Plan (lite): Thing\n## Goal\n- fix x\n## Evidence\n- app.py:1 sets x = 1\n"
             "## Acceptance criteria\n- AC1: given x, then y\n## Changes\n| File | Change |\n|---|---|\n"
             "| `app.py` | set x |\n## Steps\n1. do it\n## Test plan\n| AC | Test (file::name) | Kind |\n"
             "|---|---|---|\n| AC1 | tests/test_app.py::test_y | unit |\n## Open questions\nNone\n")


class FlowTest(KeepFlag):
    def test_full_happy_path_with_flag_kept(self):
        cli(self.repo, "new", "Thing")
        d = self.feature_dir()
        (d / "plan.md").write_text(LITE_PLAN)
        cli(self.repo, "approve", "plan", "--note", "user: go")
        (self.repo / "app.py").write_text("x = 2\n")
        sh(self.repo, "git", "commit", "-qam", "fix: x")
        cli(self.repo, "approve", "build", "--evidence", "pytest: 1 passed")
        (d / "review.md").write_text("# Review\n## Verdict: PASS\n")
        self.assertIn("sdlc.py conformance", cli(self.repo, "approve", "review", check=False).stderr)
        self.assertIn("Gaps: None", cli(self.repo, "conformance").stdout)
        cli(self.repo, "approve", "review")
        self.assertIn("pr.md", cli(self.repo, "approve", "ship", check=False).stderr)
        (d / "pr.md").write_text("Fixes x.\n")
        self.assertIn("pr-body --write", cli(self.repo, "approve", "ship", check=False).stderr)
        cli(self.repo, "pr-body", "--write")
        cli(self.repo, "approve", "ship")
        shipped = json.loads(cli(self.repo, "status").stdout)["features"][-1]
        self.assertEqual((shipped["phase"], shipped["merge"]), ("done", "unknown"))


class EconomyShipTest(KeepFlag):
    def test_ship_check_and_pr_body_in_economy(self):
        cli(self.repo, "new", "Thing", "--mode", "economy", "--ack", "user: cheap is fine")
        d = self.feature_dir()
        (d / "plan.md").write_text(LITE_PLAN)
        cli(self.repo, "approve", "plan", "--note", "user: go")
        (self.repo / "app.py").write_text("x = 2\n")
        sh(self.repo, "git", "commit", "-qam", "fix: x")
        cli(self.repo, "approve", "build", "--evidence", "pytest: 1 passed")
        (d / "review.md").write_text("# Review\n## Verdict: PASS\n")
        cli(self.repo, "approve", "review")
        (d / "pr.md").write_text("Fixes x.\n")
        self.assertIn("pr-body --write", cli(self.repo, "approve", "ship", check=False).stderr)
        body = cli(self.repo, "pr-body", "--write").stdout
        self.assertIn("mode: economy", body)
        self.assertIn("user: cheap is fine", body)
        self.assertIn("conformance: skipped", body)
        self.assertIn("mode: economy", (d / "pr.md").read_text())
        cli(self.repo, "approve", "ship")


class FixtureTest(Repo):
    def test_cli_new_clears_flag_unless_kept(self):
        cli(self.repo, "new", "Thing")
        self.assertNotIn("conformance", json.loads((self.feature_dir() / "state.json").read_text()))
        self.assertEqual(self.status()["phase"], "plan")

    def test_failed_new_is_tolerated(self):
        r = cli(self.repo, "new", "Thing", "--why", "no evidence here", check=False)
        self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
