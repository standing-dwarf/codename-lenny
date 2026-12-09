import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from codename_lenny.internal.course import Course, Exercise


class CourseRunnerTests(unittest.TestCase):
    def make_course(self, directory, command):
        root = Path(directory)
        exercises = root / ".lenny" / "example" / "exercises"
        exercises.mkdir(parents=True)
        (exercises / "01-intro.md").write_text("", encoding="utf-8")
        with patch("codename_lenny.internal.course.Path.cwd", return_value=root):
            runner = Course("example")
        runner.exercise.test = command
        return runner

    def wait_for_result(self, runner):
        deadline = time.monotonic() + 5
        while runner.process is not None and time.monotonic() < deadline:
            runner.poll()
            time.sleep(0.01)
        self.assertIsNone(runner.process, "test command did not finish")

    def test_exercise_transitions_require_a_current_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = self.make_course(directory, ["first"])
            runner.exercises.append(Exercise(test=["second"]))
            self.assertFalse(runner.next_exercise())
            self.assertIn("Pass the current exercise", runner.notice)

            runner.checked_snapshot = runner.snapshot()
            runner.passed = True
            self.assertTrue(runner.next_exercise())
            self.assertEqual(runner.exercise.test, ["second"])
            self.assertEqual(runner.exercise_number, 2)
            self.assertFalse((runner.directory / ".progress").exists())
            self.assertIsNone(runner.passed)
            self.assertFalse(runner.next_exercise())
            self.assertIn("Pass the current exercise", runner.notice)
            runner.checked_snapshot = runner.snapshot()
            runner.passed = True
            self.assertTrue(runner.next_exercise())
            self.assertEqual(runner.index, 1)
            self.assertFalse((runner.directory / ".progress").exists())

    def test_real_commands_pass_and_fail_in_course_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = self.make_course(
                directory, [sys.executable, "-c", "import os; print(os.getcwd())"]
            )
            self.addCleanup(runner.stop)
            runner.poll()
            self.wait_for_result(runner)
            self.assertTrue(runner.passed)
            self.assertEqual(
                Path(runner.output).resolve(),
                runner.directory.resolve(),
            )

            runner.exercise.test = [sys.executable, "-c", "raise SystemExit(3)"]
            runner.start()
            self.wait_for_result(runner)
            self.assertFalse(runner.passed)
            self.assertIn("exit status 3", runner.message)

    def test_edit_invalidates_pass_and_restarts_running_test(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = self.make_course(
                directory, [sys.executable, "-c", "import time; time.sleep(60)"]
            )
            self.addCleanup(runner.stop)
            source = runner.directory / "src"
            source.mkdir()
            runner.poll()
            process = runner.process
            self.assertIsNotNone(process)
            runner.passed = True
            self.assertTrue(runner.current_test_passed())

            (source / "solution.py").touch()
            self.assertFalse(runner.current_test_passed())
            runner.next_scan = 0
            runner.poll()
            self.assertIsNotNone(process.returncode)
            self.assertIsNot(runner.process, process)
            replacement = runner.process
            self.assertIsNotNone(replacement)
            runner.stop()
            self.assertIsNotNone(replacement.returncode)
            self.assertIsNone(runner.process)
            self.assertIsNone(runner._test_output)

    def test_missing_and_empty_commands_report_errors(self):
        for command in ([], ["missing-lenny-test-command"]):
            with (
                self.subTest(command=command),
                tempfile.TemporaryDirectory() as directory,
            ):
                runner = self.make_course(directory, command)
                runner.poll()
                self.assertIn("Could not run test", runner.message)
                self.assertIs(runner.passed, False)
                self.assertFalse(runner.current_test_passed())
                self.assertIsNone(runner._test_output)

    def test_large_output_does_not_block_test(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = self.make_course(
                directory, [sys.executable, "-c", "print('x' * 1000000)"]
            )
            self.addCleanup(runner.stop)
            runner.poll()
            self.wait_for_result(runner)
            self.assertTrue(runner.passed)
            self.assertEqual(len(runner.output), 1000000)
