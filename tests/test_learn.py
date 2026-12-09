import unittest
from unittest.mock import patch

from codename_lenny.cmd.learn import learn


class LearnTests(unittest.TestCase):
    def test_learn_requires_an_interactive_terminal(self):
        for stdin_tty, stdout_tty in ((False, True), (True, False)):
            with (
                self.subTest(stdin_tty=stdin_tty, stdout_tty=stdout_tty),
                patch(
                    "codename_lenny.cmd.learn.sys.stdin.isatty", return_value=stdin_tty
                ),
                patch(
                    "codename_lenny.cmd.learn.sys.stdout.isatty",
                    return_value=stdout_tty,
                ),
                patch("codename_lenny.cmd.learn.Course") as course_cls,
                patch("codename_lenny.cmd.learn.Whiteboard") as whiteboard_cls,
                self.assertRaisesRegex(OSError, "requires an interactive terminal"),
            ):
                learn("example")
            course_cls.assert_not_called()
            whiteboard_cls.assert_not_called()

    def test_learn_runs_whiteboard_and_stops_course(self):
        with (
            patch("codename_lenny.cmd.learn.sys.stdin.isatty", return_value=True),
            patch("codename_lenny.cmd.learn.sys.stdout.isatty", return_value=True),
            patch("codename_lenny.cmd.learn.Course") as course_cls,
            patch("codename_lenny.cmd.learn.Whiteboard") as whiteboard_cls,
        ):
            self.assertEqual(learn("example"), 0)

        course_cls.assert_called_once_with("example")
        whiteboard_cls.assert_called_once_with(course_cls.return_value)
        whiteboard_cls.return_value.run.assert_called_once_with()
        course_cls.return_value.stop.assert_called_once_with()

    def test_learn_stops_course_on_whiteboard_failure(self):
        with (
            patch("codename_lenny.cmd.learn.sys.stdin.isatty", return_value=True),
            patch("codename_lenny.cmd.learn.sys.stdout.isatty", return_value=True),
            patch("codename_lenny.cmd.learn.Course") as course_cls,
            patch("codename_lenny.cmd.learn.Whiteboard") as whiteboard_cls,
        ):
            whiteboard_cls.return_value.run.side_effect = OSError("failed")
            with self.assertRaisesRegex(OSError, "failed"):
                learn("example")

        course_cls.return_value.stop.assert_called_once_with()
