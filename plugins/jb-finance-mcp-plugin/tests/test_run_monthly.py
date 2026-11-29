import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/finance-report/scripts/run_monthly.sh"

STUB_UV = """#!/bin/sh
case "$3" in
  *notify_email.py) printf '%s\\n' "$@" > "$HOME/notify.args" ;;
  *) printf '%s\\n' "$@" > "$HOME/report.args"
     echo "Wrote report: $HOME/report.html"
     exit "$STUB_REPORT_EXIT" ;;
esac
"""


@unittest.skipUnless(sys.platform == "darwin", "run_monthly.sh uses BSD date")
class TestRunMonthlyAddresses(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.uv = self.home / "uv"
        self.uv.write_text(STUB_UV)
        self.uv.chmod(0o755)

    def write_env_file(self, text):
        path = self.home / ".jb_gateway_mcp" / "finance-report.env"
        path.parent.mkdir()
        path.write_text(text)

    def run_script(self, report_exit=0, **env):
        return subprocess.run(
            ["/bin/zsh", str(SCRIPT)],
            env={
                "HOME": str(self.home),
                "PATH": "/usr/bin:/bin",
                "UV_BIN": str(self.uv),
                "STUB_REPORT_EXIT": str(report_exit),
                **env,
            },
            capture_output=True,
            text=True,
            timeout=30,
        ).returncode

    def args(self, name):
        path = self.home / f"{name}.args"
        return path.read_text().splitlines() if path.exists() else None

    def addresses(self):
        args = self.args("notify")
        self.assertIsNotNone(args, "email was not sent")
        return tuple(args[args.index(flag) + 1] for flag in ("--from-account", "--to-address"))

    def log(self):
        (log,) = (self.home / "Documents/MyFinance/logs").glob("*-run-*.log")
        return log.read_text()

    def assert_email_skipped(self):
        self.assertTrue(self.args("notify") is None, "email was sent")
        self.assertIn("email skipped", self.log())

    def test_env_file_supplies_both_addresses(self):
        self.write_env_file("FROM_ACCOUNT=from@example.com\nTO_ADDRESS=to@example.com")
        self.assertEqual(self.run_script(), 0)
        self.assertEqual(self.addresses(), ("from@example.com", "to@example.com"))

    def test_env_file_values_may_be_quoted(self):
        self.write_env_file("FROM_ACCOUNT=\"from@example.com\"\nTO_ADDRESS='to@example.com'\n")
        self.run_script()
        self.assertEqual(self.addresses(), ("from@example.com", "to@example.com"))

    def test_environment_wins_over_env_file_for_each_address(self):
        self.write_env_file("FROM_ACCOUNT=file-from@example.com\nTO_ADDRESS=file-to@example.com\n")
        self.run_script(TO_ADDRESS="env-to@example.com")
        self.assertEqual(self.addresses(), ("file-from@example.com", "env-to@example.com"))
        self.run_script(FROM_ACCOUNT="env-from@example.com")
        self.assertEqual(self.addresses(), ("env-from@example.com", "file-to@example.com"))

    def test_no_addresses_skips_email_and_exits_zero(self):
        self.assertEqual(self.run_script(), 0)
        self.assert_email_skipped()

    def test_no_addresses_skips_email_and_keeps_report_failure_code(self):
        self.assertEqual(self.run_script(report_exit=3), 3)
        self.assert_email_skipped()

    def test_one_missing_address_skips_email(self):
        self.write_env_file("TO_ADDRESS=to@example.com\n")
        self.assertEqual(self.run_script(), 0)
        self.assert_email_skipped()

    def test_failed_report_still_emails_and_keeps_its_code(self):
        self.write_env_file("FROM_ACCOUNT=from@example.com\nTO_ADDRESS=to@example.com\n")
        self.assertEqual(self.run_script(report_exit=3), 3)
        self.assertEqual(self.addresses(), ("from@example.com", "to@example.com"))
        self.assertIn("failure", self.args("notify"))

    def test_env_file_is_parsed_not_executed(self):
        self.write_env_file(
            'touch "$HOME/ran-line"\n'
            "CURRENCY=XXX\n"
            "FROM_ACCOUNT=$(touch $HOME/ran-substitution)\n"
            "TO_ADDRESS=`touch $HOME/ran-backtick`\n"
        )
        self.run_script()
        self.assertEqual(list(self.home.glob("ran-*")), [])
        self.assertEqual(
            self.addresses(),
            ("$(touch $HOME/ran-substitution)", "`touch $HOME/ran-backtick`"),
        )
        self.assertNotIn("XXX", self.args("report"))


if __name__ == "__main__":
    unittest.main()
