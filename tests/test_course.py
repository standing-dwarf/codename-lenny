import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from codename_lenny.internal.course import Course


class CourseTests(unittest.TestCase):
    def make_course(self, root, exercises=None):
        course_dir = Path(root) / ".lenny" / "example"
        exercises_dir = course_dir / "exercises"
        exercises_dir.mkdir(parents=True, exist_ok=True)
        if exercises is None:
            exercises = {"01-first.md": "", "02-second.md": ""}
        for name, contents in exercises.items():
            (exercises_dir / name).write_text(contents, encoding="utf-8")
        with patch("codename_lenny.internal.course.Path.cwd", return_value=Path(root)):
            return Course("example")

    def test_loads_markdown_exercises_in_sorted_order(self):
        with tempfile.TemporaryDirectory() as directory:
            course = self.make_course(
                directory,
                {
                    "02-defaults.md": "Plain instructions\n",
                    "01-first.md": (
                        "---\n"
                        "resources:\n"
                        "  - reference\n"
                        "test: [check]\n"
                        "extra: ignored\n"
                        "---\n\n"
                        "Task\n"
                    ),
                },
            )
            exercise, defaults = course.exercises
            self.assertEqual(exercise.instructions, "Task")
            self.assertEqual(exercise.resources, ["reference"])
            self.assertEqual(exercise.test, ["check"])
            self.assertEqual(defaults.instructions, "Plain instructions")
            self.assertEqual(defaults.resources, [])
            self.assertEqual(defaults.test, [])
            self.assertEqual(course.index, 0)
            self.assertEqual(course.exercise_number, 1)

    def test_rejects_malformed_slugs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            lenny_dir = root / ".lenny" / "exercises"
            lenny_dir.mkdir(parents=True)
            (lenny_dir / "01.md").write_text("", encoding="utf-8")
            outside = root / "other" / "exercises"
            outside.mkdir(parents=True)
            (outside / "01.md").write_text("", encoding="utf-8")
            for slug in (
                "",
                "   ",
                ".",
                "..",
                "../other",
                "a/b",
                "a\\b",
                str(root / "other"),
                "bad\x00slug",
            ):
                with (
                    self.subTest(slug=slug),
                    patch("codename_lenny.internal.course.Path.cwd", return_value=root),
                    self.assertRaises(ValueError),
                ):
                    Course(slug)

    def test_rejects_missing_or_empty_exercises(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".lenny" / "example").mkdir(parents=True)
            with (
                patch("codename_lenny.internal.course.Path.cwd", return_value=root),
                self.assertRaises(ValueError),
            ):
                Course("example")

        with (
            tempfile.TemporaryDirectory() as directory,
            self.assertRaises(ValueError),
        ):
            self.make_course(directory, {})

    def test_rejects_malformed_frontmatter_and_invalid_schema(self):
        invalid_contents = (
            "---\nresources: [unterminated\n",
            "---\nresources: [a, b\n---\n",
            "---\n- not-a-mapping\n---\n",
            "---\nresources: not-a-list\n---\n",
            "---\nresources: [123]\n---\n",
            "---\ntest: not-a-list\n---\n",
            "---\ntest: [123]\n---\n",
        )
        for contents in invalid_contents:
            with (
                self.subTest(contents=contents),
                tempfile.TemporaryDirectory() as directory,
                self.assertRaises(ValueError),
            ):
                self.make_course(directory, {"01-bad.md": contents})
