import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from codename_lenny.learn.course import Course


class CourseTests(unittest.TestCase):
    def make_course(self, root, contents="[[exercises]]\n[[exercises]]\n"):
        course_dir = Path(root) / ".lenny" / "example"
        course_dir.mkdir(parents=True, exist_ok=True)
        (course_dir / "course.toml").write_text(contents, encoding="utf-8")
        with patch("codename_lenny.learn.course.Path.cwd", return_value=Path(root)):
            return Course("example")

    def test_loads_supported_fields_and_ignores_legacy_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            course = self.make_course(
                directory,
                '[[exercises]]\ninstructions = "Task"\n'
                'resources = ["reference"]\ntest = ["check"]\n'
                'dir = "old"\ndepends_on = ["previous"]\n'
                "[[exercises]]\n",
            )
            exercise, defaults = course.exercises
            self.assertEqual(exercise.instructions, "Task")
            self.assertEqual(exercise.resources, ["reference"])
            self.assertEqual(exercise.test, ["check"])
            self.assertEqual(defaults.instructions, "")
            self.assertEqual(defaults.resources, [])
            self.assertEqual(defaults.test, [])

    def test_progress_saved(self):
        with tempfile.TemporaryDirectory() as directory:
            course = self.make_course(directory)
            self.assertEqual(course.progress, 0)
            course.save_progress(1)
            self.assertEqual(course.progress, 1)
            self.assertEqual((course.directory / ".progress").read_text(), "1\n")
            with patch(
                "codename_lenny.learn.course.Path.cwd", return_value=Path(directory)
            ):
                self.assertEqual(Course("example").progress, 1)

    def test_empty_progress_starts_at_zero_and_malformed_progress_raises(self):
        with tempfile.TemporaryDirectory() as directory:
            course = self.make_course(directory)
            progress = course.directory / ".progress"
            progress.write_text("\n", encoding="utf-8")
            with patch(
                "codename_lenny.learn.course.Path.cwd", return_value=Path(directory)
            ):
                self.assertEqual(Course("example").progress, 0)
                progress.write_text("invalid", encoding="utf-8")
                with self.assertRaises(ValueError):
                    Course("example")

    def test_failed_replace_preserves_progress_and_removes_temporary_file(self):
        with tempfile.TemporaryDirectory() as directory:
            course = self.make_course(directory)
            course.save_progress(1)
            with (
                patch(
                    "codename_lenny.learn.course.os.replace",
                    side_effect=OSError("disk"),
                ),
                self.assertRaisesRegex(OSError, "disk"),
            ):
                course.save_progress(0)
            self.assertEqual(course.progress, 1)
            self.assertEqual((course.directory / ".progress").read_text(), "1\n")
            self.assertEqual(list(course.directory.glob(".progress-*")), [])

    def test_failed_write_preserves_progress_and_removes_temporary_file(self):
        with tempfile.TemporaryDirectory() as directory:
            course = self.make_course(directory)
            course.save_progress(1)
            original = tempfile.NamedTemporaryFile

            def failing_file(*args, **kwargs):
                file = original(*args, **kwargs)
                file.write = Mock(side_effect=OSError("disk"))
                return file

            with (
                patch(
                    "codename_lenny.learn.course.tempfile.NamedTemporaryFile",
                    side_effect=failing_file,
                ),
                self.assertRaisesRegex(OSError, "disk"),
            ):
                course.save_progress(0)
            self.assertEqual(course.progress, 1)
            self.assertEqual((course.directory / ".progress").read_text(), "1\n")
            self.assertEqual(list(course.directory.glob(".progress-*")), [])
