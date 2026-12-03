import curses
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from codename_lenny.learn.learn import _interact, learn
from codename_lenny.learn.teacher import Teacher


class LearnTests(unittest.TestCase):
    def test_learn_requires_a_terminal_and_passes_slug_to_interaction(self):
        for stdin_tty, stdout_tty in ((False, True), (True, False)):
            with (
                self.subTest(stdin_tty=stdin_tty, stdout_tty=stdout_tty),
                patch(
                    "codename_lenny.learn.learn.sys.stdin.isatty",
                    return_value=stdin_tty,
                ),
                patch(
                    "codename_lenny.learn.learn.sys.stdout.isatty",
                    return_value=stdout_tty,
                ),
                patch("codename_lenny.learn.learn.curses.wrapper") as wrapper,
                self.assertRaisesRegex(OSError, "requires an interactive terminal"),
            ):
                learn("example")
            wrapper.assert_not_called()

        with (
            patch("codename_lenny.learn.learn.sys.stdin.isatty", return_value=True),
            patch("codename_lenny.learn.learn.sys.stdout.isatty", return_value=True),
            patch(
                "codename_lenny.learn.learn.curses.wrapper", return_value=0
            ) as wrapper,
        ):
            self.assertEqual(learn("example"), 0)
        wrapper.assert_called_once_with(_interact, "example")

    def test_interaction_advances_resets_and_quits(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            course = root / ".lenny" / "example"
            course.mkdir(parents=True)
            (course / "course.toml").write_text(
                '[[exercises]]\ninstructions = "First"\n'
                '[[exercises]]\ninstructions = "Second"\n',
                encoding="utf-8",
            )
            with patch("codename_lenny.learn.course.Path.cwd", return_value=root):
                teacher = Teacher("example")

            def pass_test():
                teacher.checked_snapshot = teacher.snapshot()
                teacher.lesson.passed = True

            lessons = []
            with (
                patch("codename_lenny.learn.learn.Teacher", return_value=teacher),
                patch("codename_lenny.learn.learn.Whiteboard") as whiteboard,
                patch.object(teacher, "poll", side_effect=pass_test),
            ):
                display = whiteboard.return_value
                display.parse_key.side_effect = [
                    curses.KEY_DOWN,
                    ord("t"),
                    ord("n"),
                    ord("x"),
                    ord("q"),
                ]
                display.draw.side_effect = lambda lesson: lessons.append(
                    lesson.exercise.instructions
                )
                self.assertEqual(_interact(Mock(), "example"), 0)

            self.assertEqual(lessons, ["First", "First", "First", "Second", "First"])
            display.scroll_key.assert_called_once_with(curses.KEY_DOWN)
            display.toggle_tests.assert_called_once_with()
            self.assertEqual(display.reset.call_count, 2)
            self.assertEqual((course / ".progress").read_text(), "0\n")

    def test_next_on_final_exercise_requires_a_pass_then_quits(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            course = root / ".lenny" / "example"
            course.mkdir(parents=True)
            (course / "course.toml").write_text(
                '[[exercises]]\ninstructions = "Congratulations"\n',
                encoding="utf-8",
            )
            with patch("codename_lenny.learn.course.Path.cwd", return_value=root):
                teacher = Teacher("example")

            def poll():
                if teacher.lesson.notice:
                    teacher.checked_snapshot = teacher.snapshot()
                    teacher.lesson.passed = True

            with (
                patch("codename_lenny.learn.learn.Teacher", return_value=teacher),
                patch("codename_lenny.learn.learn.Whiteboard") as whiteboard,
                patch.object(teacher, "poll", side_effect=poll),
                patch.object(teacher, "stop", wraps=teacher.stop) as stop,
            ):
                display = whiteboard.return_value
                display.parse_key.side_effect = [ord("n"), ord("n")]
                self.assertEqual(_interact(Mock(), "example"), 0)

            self.assertEqual(display.draw.call_count, 2)
            display.reset.assert_not_called()
            stop.assert_called_once_with()
            self.assertEqual(teacher.course.progress, 0)
            self.assertFalse((course / ".progress").exists())

    def test_interaction_stops_teacher_on_failure(self):
        for failure in ("setup", "poll", "draw", "parse_key"):
            with (
                self.subTest(failure=failure),
                patch("codename_lenny.learn.learn.Teacher") as teacher,
                patch("codename_lenny.learn.learn.Whiteboard") as whiteboard,
            ):
                if failure == "setup":
                    whiteboard.side_effect = OSError("failed")
                elif failure == "poll":
                    teacher.return_value.poll.side_effect = OSError("failed")
                else:
                    getattr(whiteboard.return_value, failure).side_effect = OSError(
                        "failed"
                    )
                with self.assertRaisesRegex(OSError, "failed"):
                    _interact(Mock(), "example")
                teacher.return_value.stop.assert_called_once_with()
