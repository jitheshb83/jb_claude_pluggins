"""Conformance, generated PR body and merge marker (AI-DLC part C1)."""
import json
import os
import unittest
from unittest import mock

from test_sdlc import Repo, cli


class KeepFlag(Repo):
    def setUp(self):
        super().setUp()
        patcher = mock.patch.dict(os.environ, {"SDLC_TEST_KEEP_CONFORMANCE": "1"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def state(self):
        return json.loads((self.feature_dir() / "state.json").read_text())


class GenerateTest(KeepFlag):
    def test_cmd_new_sets_flag(self):
        cli(self.repo, "new", "Thing", "--track", "full")
        self.assertIs(self.state()["conformance"], True)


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
