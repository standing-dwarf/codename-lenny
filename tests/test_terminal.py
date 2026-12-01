import curses
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from codename_lenny.learn.exercise import Exercise
from codename_lenny.learn.terminal import Terminal


class TerminalTests(unittest.TestCase):
    def test_scroll_keys_move_by_line_or_visible_page(self):
        screen = Mock()
        screen.getmaxyx.return_value = (10, 40)
        terminal = Terminal(screen, Mock())
        self.assertEqual(terminal.scroll_delta(curses.KEY_UP), -1)
        self.assertEqual(terminal.scroll_delta(curses.KEY_DOWN), 1)
        self.assertEqual(terminal.scroll_delta(curses.KEY_PPAGE), -4)
        self.assertEqual(terminal.scroll_delta(curses.KEY_NPAGE), 4)
        self.assertEqual(terminal.scroll_delta(ord("x")), 0)
        screen.getmaxyx.return_value = (3, 10)
        self.assertEqual(terminal.scroll_delta(curses.KEY_NPAGE), 1)

    def test_draw_title_scrolled_body_and_footer(self):
        screen = Mock()
        screen.getmaxyx.return_value = (10, 40)
        course = Mock(
            directory=Path("course"),
            exercises=[Exercise(), Exercise(instructions="Next")],
            progress=0,
        )
        terminal = Terminal(screen, course)
        with patch("codename_lenny.learn.terminal.curses.color_pair", return_value=0):
            scroll = terminal.draw("one\ntwo\nthree\nfour\nfive", False, 99)
        self.assertEqual(scroll, 1)
        writes = screen.addnstr.call_args_list
        self.assertEqual(writes[0].args[2], " lenny course ")
        self.assertEqual(
            [entry.args[2] for entry in writes[1:5]], ["two", "three", "four", "five"]
        )
        self.assertEqual(writes[5].args[2], Terminal._progress_label(1, 2, 40))
        self.assertEqual(writes[6].args[2], "Source: course/src")
        self.assertIn("q:quit", writes[7].args[2])
        screen.refresh.assert_called_once_with()
        screen.addnstr.reset_mock()
        course.progress = 1
        with patch("codename_lenny.learn.terminal.curses.color_pair", return_value=0):
            terminal.draw("", True, 0)
        written = [entry.args[2] for entry in screen.addnstr.call_args_list]
        self.assertIn("Next", written)
        self.assertIn(Terminal._progress_label(2, 2, 40), written)

    def test_draw_tiny_screen_preserves_scroll(self):
        screen = Mock()
        screen.getmaxyx.return_value = (3, 10)
        scroll = Terminal(screen, Mock()).draw("", False, 5)
        self.assertEqual(scroll, 5)
        screen.addnstr.assert_not_called()
        screen.refresh.assert_called_once_with()

    def test_body_wraps_and_sanitizes_output_and_shows_instructions(self):
        exercise = Exercise(instructions="Learn", resources=["link"])
        lines = Terminal._body_lines("ok\x1b!", exercise, True, 12)
        self.assertIn("ok�!", lines)
        self.assertIn("Instructions", lines)
        self.assertIn("Learn", lines)
        self.assertIn("- link", lines)
        self.assertNotIn("Learn", Terminal._body_lines("ok", exercise, False, 12))
        self.assertEqual(Terminal._progress_label(1, 2, 28), "Progress: [##--] 1/2")
