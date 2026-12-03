import curses
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from codename_lenny.learn.exercise import Exercise
from codename_lenny.learn.lesson import Lesson
from codename_lenny.learn.whiteboard import Whiteboard


class WhiteboardTests(unittest.TestCase):
    def setUp(self):
        colors = patch(
            "codename_lenny.learn.whiteboard.curses.has_colors", return_value=False
        )
        pairs = patch(
            "codename_lenny.learn.whiteboard.curses.color_pair", return_value=0
        )
        colors.start()
        pairs.start()
        self.addCleanup(colors.stop)
        self.addCleanup(pairs.stop)
        self.screen = Mock()
        self.screen.getmaxyx.return_value = (30, 80)
        self.whiteboard = Whiteboard(self.screen)
        course = Mock(
            directory=Path("course"),
            progress=0,
            exercises=[Exercise(instructions="Write code", resources=["reference"])],
        )
        self.lesson = Lesson(course, message="Running")

    def written(self):
        return [entry.args[2] for entry in self.screen.addnstr.call_args_list]

    def test_draws_task_resources_and_test_feedback(self):
        self.whiteboard.draw(self.lesson)
        self.assertIn("Write code", self.written())
        self.assertIn("- reference", self.written())
        self.assertIn("│ Running", self.written())
        self.assertTrue(any("course · Exercise 0/1" in line for line in self.written()))

        self.screen.addnstr.reset_mock()
        self.lesson.passed = True
        self.whiteboard.draw(self.lesson)
        self.assertIn("│ ✓ Test passed", self.written())

        self.screen.addnstr.reset_mock()
        self.lesson.passed = False
        self.lesson.message = "exit status 1"
        self.lesson.output = "ValueError: first\nRuntimeError: last\nraw\x1b output"
        self.lesson.notice = "Pass first"
        self.whiteboard.toggle_tests()
        self.whiteboard.draw(self.lesson)
        self.assertIn("Pass first", self.written())
        self.assertIn("│ ✗ Test failed", self.written())
        self.assertIn("│ RuntimeError: last", self.written())
        self.assertIn("│ raw� output", self.written())
        self.assertFalse(any("\x1b" in line for line in self.written()))

        self.screen.addnstr.reset_mock()
        self.lesson.notice = ""
        self.whiteboard.draw(self.lesson)
        self.assertNotIn("Pass first", self.written())

    def test_exercise_number_tracks_zero_indexed_progress(self):
        self.lesson.course.exercises.append(Exercise(instructions="Second exercise"))
        self.lesson.course.progress = 1

        self.whiteboard.draw(self.lesson)

        self.assertIn("Second exercise", self.written())
        self.assertTrue(any("course · Exercise 1/2" in line for line in self.written()))

    def test_scroll_and_reset(self):
        self.screen.getmaxyx.return_value = (10, 40)
        self.lesson.output = "\n".join(f"line {number}" for number in range(20))
        self.whiteboard.toggle_tests()
        self.whiteboard.scroll_key(curses.KEY_NPAGE)
        self.whiteboard.draw(self.lesson)
        self.assertGreater(self.whiteboard.scroll, 0)
        self.assertTrue(any("↑" in line for line in self.written()))
        self.whiteboard.scroll = 999
        self.whiteboard.draw(self.lesson)
        self.assertLess(self.whiteboard.scroll, 999)
        self.whiteboard.reset()
        self.assertEqual(self.whiteboard.scroll, 0)
        self.assertFalse(self.whiteboard.tests_expanded)

    def test_wraps_output_and_sanitizes_controls(self):
        self.screen.getmaxyx.return_value = (30, 20)
        self.lesson.output = "a" * 30 + "\x1b"
        self.whiteboard.toggle_tests()
        self.whiteboard.draw(self.lesson)
        self.assertIn("│ " + "a" * 14, self.written())
        self.assertIn("│ aa�", self.written())
        self.assertEqual(
            list(Whiteboard._wrap_text("a\t!\n\n\x1b", 20)), ["a       !", "", "�"]
        )

    def test_parse_key_ignores_idle_and_mouse_events(self):
        self.screen.getch.side_effect = [-1, curses.KEY_MOUSE, curses.KEY_DOWN]
        with patch("codename_lenny.learn.whiteboard.curses.getmouse") as getmouse:
            self.assertIsNone(self.whiteboard.parse_key())
            self.assertIsNone(self.whiteboard.parse_key())
            self.assertEqual(self.whiteboard.parse_key(), curses.KEY_DOWN)
        getmouse.assert_called_once_with()

    def test_parse_key_ignores_mouse_event_without_data(self):
        self.screen.getch.side_effect = [curses.KEY_MOUSE, curses.KEY_DOWN]
        with patch(
            "codename_lenny.learn.whiteboard.curses.getmouse",
            side_effect=curses.error("getmouse() returned ERR"),
        ) as getmouse:
            self.assertIsNone(self.whiteboard.parse_key())
            self.assertEqual(self.whiteboard.parse_key(), curses.KEY_DOWN)
        getmouse.assert_called_once_with()

    def test_tiny_screen_and_rejected_writes_are_safe(self):
        self.screen.getmaxyx.return_value = (3, 10)
        self.whiteboard.scroll = 5
        self.whiteboard.draw(self.lesson)
        self.assertEqual(self.whiteboard.scroll, 5)
        self.screen.addnstr.assert_not_called()
        self.screen.refresh.assert_called_once_with()

        self.screen.reset_mock()
        self.screen.getmaxyx.return_value = (30, 80)
        self.screen.addnstr.side_effect = curses.error("write failed")
        self.whiteboard.draw(self.lesson)
        self.assertGreater(self.screen.addnstr.call_count, 1)
        self.screen.refresh.assert_called_once_with()
