import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from codename_lenny.cmd.new import new
from codename_lenny.internal.course import Course


class NewTests(unittest.TestCase):
    def test_scaffolds_loadable_course(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            created = new("example", root)
            self.assertEqual(created, root / ".lenny" / "example")
            self.assertTrue((created / "src").is_dir())
            self.assertTrue((created / "exercises" / "01-intro.md").is_file())
            self.assertTrue((created / "exercises" / "02-first-step.md").is_file())
            self.assertTrue((created / "exercises" / "03-final.md").is_file())

            with patch("codename_lenny.internal.course.Path.cwd", return_value=root):
                course = Course("example")
            self.assertEqual(course.exercise_count, 3)

    def test_rejects_existing_course_and_invalid_slug(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            new("example", root)
            with self.assertRaises(ValueError):
                new("example", root)
            with self.assertRaises(ValueError):
                new("../bad", root)
