import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from codename_lenny.learn.course import Course
from codename_lenny.learn.exercise import Exercise


class CourseRunnerTests(unittest.TestCase):
    def make_course(self, directory, command):
        root = Path(directory)
        course = root / ".lenny" / "example"
        course.mkdir(parents=True)
        (course / "course.toml").write_text("[[exercises]]\n", encoding="utf-8")
        with patch("codename_lenny.learn.course.Path.cwd", return_value=root):
            runner = Course("example")
        runner.exercise.test = command
        return runner

    def wait_for_result(self, runner):
        deadline = time.monotonic() + 5
        while runner.process is not None and time.monotonic() < deadline:
            runner.poll()
            time.sleep(0.01)
        self.assertIsNone(runner.process, "test command did not finish")

    def test_exercise_transitions_require_a_current_pass_and_save_progress(self):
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
            self.assertEqual((runner.directory / ".progress").read_text(), "1\n")
            self.assertIsNone(runner.passed)
            self.assertFalse(runner.next_exercise())
            self.assertIn("Pass the current exercise", runner.notice)
            runner.checked_snapshot = runner.snapshot()
            runner.passed = True
            self.assertTrue(runner.next_exercise())
            self.assertEqual(runner.progress, 1)
            self.assertEqual((runner.directory / ".progress").read_text(), "1\n")

            runner.reset_exercise()
            self.assertEqual(runner.exercise.test, ["first"])
            self.assertEqual((runner.directory / ".progress").read_text(), "0\n")

    def test_failed_progress_save_keeps_current_test(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = self.make_course(directory, ["first"])
            runner.exercises.append(Exercise(test=["second"]))
            runner.checked_snapshot = runner.snapshot()
            runner.passed = True
            message = runner.message
            with (
                patch.object(runner, "save_progress", side_effect=OSError("disk")),
                patch.object(runner, "stop") as stop,
                self.assertRaisesRegex(OSError, "disk"),
            ):
                runner.next_exercise()
            self.assertEqual(runner.progress, 0)
            self.assertEqual(runner.message, message)
            stop.assert_not_called()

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
            runner.reset_exercise()
            self.assertIsNotNone(replacement.returncode)
            self.assertIsNone(runner.process)
            self.assertIsNone(runner._test_output)
            self.assertIsNone(runner.checked_snapshot)

    def test_missing_and_empty_commands_report_errors(self):
        for command in ([], ["missing-lenny-test-command"]):
            with (
                self.subTest(command=command),
                tempfile.TemporaryDirectory() as directory,
            ):
                runner = self.make_course(directory, command)
                runner.poll()
                self.assertIn("Could not run test", runner.message)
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

    def test_snapshot_follows_symlinked_source(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = self.make_course(directory, [])
            course = runner.directory
            (course / "source").mkdir()
            (course / "source" / "solution.py").touch()
            (course / "src").symlink_to(course / "source", target_is_directory=True)
            self.assertIn(str(course / "src" / "solution.py"), runner.snapshot())
