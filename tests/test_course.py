import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from codename_lenny.learn.course import Course, CourseError


class CourseTests(unittest.TestCase):
    def test_invalid_manifest_and_progress(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            manifest = path / "course.toml"
            manifest.write_text('[[exercises]]\ntest = "not a list"\n')
            with self.assertRaises(CourseError):
                Course._load_exercises(manifest)
            progress = path / "progress"
            progress.write_text("2")
            with self.assertRaises(CourseError):
                Course._load_progress(progress, 2)

    def test_progress_saved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            course_dir = root / ".lenny" / "example"
            course_dir.mkdir(parents=True)
            (course_dir / "course.toml").write_text("[[exercises]]\n[[exercises]]\n")
            with patch("codename_lenny.learn.course.Path.cwd", return_value=root):
                course = Course("example")
            course.save_progress(1)
            self.assertEqual(course.progress, 1)
            self.assertEqual((course_dir / "progress").read_text(), "1\n")
