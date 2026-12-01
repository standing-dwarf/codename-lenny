import curses
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from codename_lenny.learn.exercise import Exercise
from codename_lenny.learn.terminal import Terminal


class TerminalTests(unittest.TestCase):
    def test_configure_catppuccin_and_basic_fallback(self):
        terminal = Terminal(Mock(), Mock())
        with (
            patch("codename_lenny.learn.terminal.curses.has_colors", return_value=True),
            patch("codename_lenny.learn.terminal.curses.curs_set"),
            patch("codename_lenny.learn.terminal.curses.start_color"),
            patch("codename_lenny.learn.terminal.curses.use_default_colors"),
            patch("codename_lenny.learn.terminal.curses.init_pair") as init_pair,
            patch("codename_lenny.learn.terminal.curses.COLORS", 256, create=True),
        ):
            terminal.configure()
            self.assertEqual(
                [call.args[1] for call in init_pair.call_args_list],
                [111, 60, 216, 210, 150],
            )
            init_pair.reset_mock()
            with patch("codename_lenny.learn.terminal.curses.COLORS", 8):
                terminal.configure()
            self.assertEqual(
                [call.args[1] for call in init_pair.call_args_list],
                [
                    curses.COLOR_CYAN,
                    curses.COLOR_WHITE,
                    curses.COLOR_YELLOW,
                    curses.COLOR_RED,
                    curses.COLOR_GREEN,
                ],
            )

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
            scroll = terminal.draw("one\ntwo\nthree\nfour\nfive", 99)
        self.assertEqual(scroll, 5)
        writes = screen.addnstr.call_args_list
        self.assertEqual(writes[0].args[2], " lenny · course · Exercise 1/2 ")
        self.assertEqual(writes[0].args[1], 40 - 2 - len(writes[0].args[2]))
        self.assertEqual(
            [entry.args[2] for entry in writes[1:5]], ["two", "three", "four", "five"]
        )
        self.assertTrue(
            writes[5].args[2].startswith(Terminal._progress_label(1, 2, 40))
        )
        self.assertIn("↑", writes[5].args[2])
        self.assertIn("q:quit", writes[6].args[2])
        screen.refresh.assert_called_once_with()
        screen.addnstr.reset_mock()
        course.progress = 1
        with patch("codename_lenny.learn.terminal.curses.color_pair", return_value=0):
            terminal.draw("", 0)
        written = [entry.args[2] for entry in screen.addnstr.call_args_list]
        self.assertIn("Next", written)
        self.assertTrue(
            any(line.startswith(Terminal._progress_label(2, 2, 40)) for line in written)
        )
        self.assertTrue(any("↓" in line for line in written))

    def test_body_colors_headings_and_results(self):
        screen = Mock()
        screen.getmaxyx.return_value = (10, 80)
        terminal = Terminal(screen, Mock())
        with patch(
            "codename_lenny.learn.terminal.curses.color_pair",
            side_effect=lambda n: n << 8,
        ):
            terminal._draw_body(
                [
                    "INSTRUCTIONS",
                    "Test for course failed: exit status 1",
                    "Test for course passed.",
                    "details",
                ],
                80,
            )
        styles = [call.args[4] for call in screen.addnstr.call_args_list]
        self.assertEqual(styles, [(3 << 8) | curses.A_BOLD, 4 << 8, 5 << 8, 0])

    def test_draw_tiny_screen_preserves_scroll(self):
        screen = Mock()
        screen.getmaxyx.return_value = (3, 10)
        scroll = Terminal(screen, Mock()).draw("", 5)
        self.assertEqual(scroll, 5)
        screen.addnstr.assert_not_called()
        screen.refresh.assert_called_once_with()

    def test_body_wraps_and_sanitizes_output_and_shows_instructions(self):
        exercise = Exercise(instructions="Learn", resources=["link"])
        lines = Terminal._body_lines("ok\x1b!", exercise, 12)
        self.assertIn("ok�!", lines)
        self.assertIn("INSTRUCTIONS", lines)
        self.assertIn("Learn", lines)
        self.assertIn("- link", lines)
        self.assertLess(lines.index("Learn"), lines.index("ok�!"))
        output = "a" * 50 + " END"
        wrapped = Terminal._body_lines(output, exercise, 12)
        self.assertEqual("".join(wrapped[wrapped.index("CHECK") + 1 :]), output)
        self.assertEqual(Terminal._progress_label(1, 2, 28), "Progress: [##--] 1/2")
