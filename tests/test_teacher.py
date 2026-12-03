import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from codename_lenny.learn.exercise import Exercise
from codename_lenny.learn.teacher import Teacher


class TeacherTests(unittest.TestCase):
    def make_teacher(self, directory, command):
        root = Path(directory)
        course = root / ".lenny" / "example"
        course.mkdir(parents=True)
        (course / "course.toml").write_text("[[exercises]]\n", encoding="utf-8")
        with patch("codename_lenny.learn.course.Path.cwd", return_value=root):
            teacher = Teacher("example")
        teacher.lesson.exercise.test = command
        return teacher

    def wait_for_result(self, teacher):
        deadline = time.monotonic() + 5
        while teacher.process is not None and time.monotonic() < deadline:
            teacher.poll()
            time.sleep(0.01)
        self.assertIsNone(teacher.process, "test command did not finish")

    def test_exercise_transitions_require_a_current_pass_and_save_progress(self):
        with tempfile.TemporaryDirectory() as directory:
            teacher = self.make_teacher(directory, ["first"])
            teacher.course.exercises.append(Exercise(test=["second"]))
            self.assertFalse(teacher.next_exercise())
            self.assertIn("Pass the current exercise", teacher.lesson.notice)

            teacher.checked_snapshot = teacher.snapshot()
            teacher.lesson.passed = True
            self.assertTrue(teacher.next_exercise())
            self.assertEqual(teacher.lesson.exercise.test, ["second"])
            self.assertEqual(teacher.lesson.exercise_number, 2)
            self.assertEqual(
                (teacher.course.directory / ".progress").read_text(), "1\n"
            )
            self.assertIsNone(teacher.lesson.passed)
            self.assertFalse(teacher.next_exercise())
            self.assertIn("Pass the current exercise", teacher.lesson.notice)
            teacher.checked_snapshot = teacher.snapshot()
            teacher.lesson.passed = True
            self.assertTrue(teacher.next_exercise())
            self.assertEqual(teacher.course.progress, 1)
            self.assertEqual(
                (teacher.course.directory / ".progress").read_text(), "1\n"
            )

            teacher.reset_exercise()
            self.assertEqual(teacher.lesson.exercise.test, ["first"])
            self.assertEqual(
                (teacher.course.directory / ".progress").read_text(), "0\n"
            )

    def test_failed_progress_save_keeps_current_test(self):
        with tempfile.TemporaryDirectory() as directory:
            teacher = self.make_teacher(directory, ["first"])
            teacher.course.exercises.append(Exercise(test=["second"]))
            teacher.checked_snapshot = teacher.snapshot()
            teacher.lesson.passed = True
            lesson = teacher.lesson
            with (
                patch.object(
                    teacher.course, "save_progress", side_effect=OSError("disk")
                ),
                patch.object(teacher, "stop") as stop,
                self.assertRaisesRegex(OSError, "disk"),
            ):
                teacher.next_exercise()
            self.assertEqual(teacher.course.progress, 0)
            self.assertIs(teacher.lesson, lesson)
            stop.assert_not_called()

    def test_real_commands_pass_and_fail_in_course_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            teacher = self.make_teacher(
                directory, [sys.executable, "-c", "import os; print(os.getcwd())"]
            )
            self.addCleanup(teacher.stop)
            teacher.poll()
            self.wait_for_result(teacher)
            self.assertTrue(teacher.lesson.passed)
            self.assertEqual(
                Path(teacher.lesson.output).resolve(),
                teacher.course.directory.resolve(),
            )

            teacher.lesson.exercise.test = [sys.executable, "-c", "raise SystemExit(3)"]
            teacher.start()
            self.wait_for_result(teacher)
            self.assertFalse(teacher.lesson.passed)
            self.assertIn("exit status 3", teacher.lesson.message)

    def test_edit_invalidates_pass_and_restarts_running_test(self):
        with tempfile.TemporaryDirectory() as directory:
            teacher = self.make_teacher(
                directory, [sys.executable, "-c", "import time; time.sleep(60)"]
            )
            self.addCleanup(teacher.stop)
            source = teacher.course.directory / "src"
            source.mkdir()
            teacher.poll()
            process = teacher.process
            self.assertIsNotNone(process)
            teacher.lesson.passed = True
            self.assertTrue(teacher.current_test_passed())

            (source / "solution.py").touch()
            self.assertFalse(teacher.current_test_passed())
            teacher.next_scan = 0
            teacher.poll()
            self.assertIsNotNone(process.returncode)
            self.assertIsNot(teacher.process, process)
            replacement = teacher.process
            self.assertIsNotNone(replacement)
            teacher.reset_exercise()
            self.assertIsNotNone(replacement.returncode)
            self.assertIsNone(teacher.process)
            self.assertIsNone(teacher.output)
            self.assertIsNone(teacher.checked_snapshot)

    def test_missing_and_empty_commands_report_errors(self):
        for command in ([], ["missing-lenny-test-command"]):
            with (
                self.subTest(command=command),
                tempfile.TemporaryDirectory() as directory,
            ):
                teacher = self.make_teacher(directory, command)
                teacher.poll()
                self.assertIn("Could not run test", teacher.lesson.message)
                self.assertFalse(teacher.current_test_passed())
                self.assertIsNone(teacher.output)

    def test_large_output_does_not_block_test(self):
        with tempfile.TemporaryDirectory() as directory:
            teacher = self.make_teacher(
                directory, [sys.executable, "-c", "print('x' * 1000000)"]
            )
            self.addCleanup(teacher.stop)
            teacher.poll()
            self.wait_for_result(teacher)
            self.assertTrue(teacher.lesson.passed)
            self.assertEqual(len(teacher.lesson.output), 1000000)

    def test_snapshot_follows_symlinked_source(self):
        with tempfile.TemporaryDirectory() as directory:
            teacher = self.make_teacher(directory, [])
            course = teacher.course.directory
            (course / "source").mkdir()
            (course / "source" / "solution.py").touch()
            (course / "src").symlink_to(course / "source", target_is_directory=True)
            self.assertIn(str(course / "src" / "solution.py"), teacher.snapshot())
