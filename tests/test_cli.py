import unittest
from pathlib import Path
from unittest.mock import patch

from typer.testing import CliRunner

from codename_lenny import app

runner = CliRunner()


class CliTests(unittest.TestCase):
    def test_init_runs_in_cwd(self):
        with patch("codename_lenny.init") as init:
            result = runner.invoke(app, ["init"])
        self.assertEqual(result.exit_code, 0)
        init.assert_called_once_with(Path.cwd())

    def test_init_reports_errors(self):
        with patch("codename_lenny.init", side_effect=OSError("boom")):
            result = runner.invoke(app, ["init"])
        self.assertEqual(result.exit_code, 1)
        self.assertIn("lenny: boom", result.output)

    def test_new_scaffolds_course(self):
        expected = Path("/tmp/.lenny/example")
        with patch("codename_lenny.new", return_value=expected) as new:
            result = runner.invoke(app, ["new", "example"])
        self.assertEqual(result.exit_code, 0)
        new.assert_called_once_with("example", Path.cwd())
        self.assertIn(str(expected), result.output)

    def test_new_reports_errors(self):
        with patch("codename_lenny.new", side_effect=ValueError("already exists")):
            result = runner.invoke(app, ["new", "example"])
        self.assertEqual(result.exit_code, 1)
        self.assertIn("lenny: already exists", result.output)

    def test_learn_runs_course(self):
        with patch("codename_lenny.learn", return_value=0) as learn:
            result = runner.invoke(app, ["learn", "example"])
        self.assertEqual(result.exit_code, 0)
        learn.assert_called_once_with("example")

    def test_learn_reports_validation_errors(self):
        with patch(
            "codename_lenny.learn",
            side_effect=ValueError("Invalid course slug: '../bad'"),
        ):
            result = runner.invoke(app, ["learn", "../bad"])
        self.assertEqual(result.exit_code, 1)
        self.assertIn("lenny: Invalid course slug", result.output)
