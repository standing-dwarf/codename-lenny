import curses
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from codename_lenny.learn.exercise import Exercise
from codename_lenny.learn.teacher import CheckResult
from codename_lenny.learn.terminal import Color, Terminal


class TerminalTests(unittest.TestCase):
    def test_configure_custom_and_basic_fallback(self):
        terminal = Terminal(Mock(), Mock())
        with (
            patch("codename_lenny.learn.terminal.curses.has_colors", return_value=True),
            patch("codename_lenny.learn.terminal.curses.curs_set"),
            patch("codename_lenny.learn.terminal.curses.mousemask") as mousemask,
            patch("codename_lenny.learn.terminal.curses.start_color"),
            patch("codename_lenny.learn.terminal.curses.use_default_colors"),
            patch("codename_lenny.learn.terminal.curses.init_pair") as init_pair,
            patch("codename_lenny.learn.terminal.curses.COLORS", 256, create=True),
        ):
            terminal.configure()
            mousemask.assert_called_once_with(curses.ALL_MOUSE_EVENTS)
            self.assertEqual(
                [call.args[1] for call in init_pair.call_args_list],
                [253, 240, 248, 174, 108],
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
        self.assertEqual(terminal.scroll_delta(curses.KEY_PPAGE), -5)
        self.assertEqual(terminal.scroll_delta(curses.KEY_NPAGE), 5)
        self.assertEqual(terminal.scroll_delta(ord("x")), 0)
        screen.getmaxyx.return_value = (3, 10)
        self.assertEqual(terminal.scroll_delta(curses.KEY_NPAGE), 1)

    def test_draw_title_scrolled_body_and_footer(self):
        screen = Mock()
        screen.getmaxyx.return_value = (10, 40)
        course = Mock(
            directory=Path("course"),
            exercises=[
                Exercise(instructions="Title\nTask"),
                Exercise(instructions="Next\nDo the next task"),
            ],
            progress=0,
        )
        terminal = Terminal(screen, course)
        terminal.toggle_tests()
        with patch("codename_lenny.learn.terminal.curses.color_pair", return_value=0):
            scroll = terminal.draw(
                CheckResult("done", "one\ntwo\nthree\nfour\nfive"), 99
            )
        self.assertGreater(scroll, 0)
        writes = screen.addnstr.call_args_list
        self.assertEqual(writes[0].args[2], " lenny · course · Exercise 1/2 ")
        self.assertEqual(writes[0].args[1], 40 - 2 - len(writes[0].args[2]))
        written = [entry.args[2] for entry in writes]
        self.assertIn("│ five", written)
        self.assertIn("↑", written)
        self.assertTrue(any("t:tests" in line and "q:quit" in line for line in written))
        screen.refresh.assert_called_once_with()
        screen.addnstr.reset_mock()
        course.progress = 1
        with patch("codename_lenny.learn.terminal.curses.color_pair", return_value=0):
            terminal.draw(CheckResult("waiting"), 0)
        written = [entry.args[2] for entry in screen.addnstr.call_args_list]
        self.assertIn("Next", written)
        self.assertTrue(any("Exercise 2/2" in line for line in written))
        self.assertIn("↓", written)

    def test_body_colors_headings_and_results(self):
        screen = Mock()
        screen.getmaxyx.return_value = (10, 80)
        terminal = Terminal(screen, Mock())
        exercise = Exercise(instructions="Title\nTask", resources=["link"])
        with patch(
            "codename_lenny.learn.terminal.curses.color_pair",
            side_effect=lambda n: n << 8,
        ):
            failed = list(
                terminal._body_lines(
                    CheckResult("Test for course failed: exit status 1", passed=False),
                    exercise,
                    76,
                )
            )
            passed = list(
                terminal._body_lines(
                    CheckResult("Test for demo failed: once passed.", passed=True),
                    exercise,
                    76,
                )
            )
        self.assertIn(("Title", (1 << 8) | curses.A_BOLD | curses.A_UNDERLINE), failed)
        self.assertIn(("YOUR TASK", (3 << 8) | curses.A_BOLD), failed)
        self.assertIn(("RESOURCES", (3 << 8) | curses.A_BOLD), failed)
        self.assertIn(("│ ✗ Test failed", (4 << 8) | curses.A_BOLD), failed)
        self.assertIn(("│ ✓ Test passed", (5 << 8) | curses.A_BOLD), passed)

    def test_single_line_instructions_appear_under_task_heading(self):
        terminal = Terminal(Mock(), Mock())
        instructions = "Create the listening endpoint. Implement and test it."
        with patch("codename_lenny.learn.terminal.curses.color_pair", return_value=0):
            lines = list(
                terminal._body_lines(CheckResult("waiting"), Exercise(instructions), 80)
            )
        self.assertEqual(
            lines[:3], [("YOUR TASK", curses.A_BOLD), ("", 0), (instructions, 0)]
        )

    def test_wrap_preserves_blank_lines_tabs_and_sanitizes_controls(self):
        self.assertEqual(
            list(Terminal._wrap_text("a\t!\n\n\x1b", 20)),
            ["a       !", "", "�"],
        )

    def test_test_summary_uses_last_error_or_message(self):
        result = CheckResult(
            "failed", "ValueError: first\nnoise\n  RuntimeError: last  ", passed=False
        )
        self.assertEqual(
            Terminal._test_summary(result),
            ("✗ Test failed", "RuntimeError: last", Color.ERROR),
        )
        self.assertEqual(
            Terminal._test_summary(CheckResult("failed", "noise", passed=False)),
            ("✗ Test failed", "failed", Color.ERROR),
        )

    def test_draw_tiny_screen_preserves_scroll(self):
        screen = Mock()
        screen.getmaxyx.return_value = (3, 10)
        scroll = Terminal(screen, Mock()).draw(CheckResult("waiting"), 5)
        self.assertEqual(scroll, 5)
        screen.addnstr.assert_not_called()
        screen.refresh.assert_called_once_with()

    def test_body_wraps_and_sanitizes_output_and_shows_instructions(self):
        exercise = Exercise(instructions="Learn\nDo it", resources=["link"])
        terminal = Terminal(Mock(), Mock())
        with patch("codename_lenny.learn.terminal.curses.color_pair", return_value=0):
            result = CheckResult("done", "ok\x1b!")
            collapsed = [line for line, _ in terminal._body_lines(result, exercise, 12)]
            terminal.toggle_tests()
            expanded = [
                line
                for line, _ in terminal._body_lines(result, exercise, 12, "Pass first")
            ]
            output = "a" * 50 + " END"
            wrapped = [
                line
                for line, _ in terminal._body_lines(
                    CheckResult("done", output), exercise, 12
                )
            ]
        self.assertEqual(
            collapsed[:8], ["Learn", "", "YOUR TASK", "", "Do it", "", "RESOURCES", ""]
        )
        self.assertIn("- link", collapsed)
        self.assertFalse(any("test output" in line for line in collapsed + expanded))
        self.assertIn("Pass first", expanded)
        self.assertIn("│ ok�!", expanded)
        self.assertEqual("".join(line[2:] for line in wrapped[-6:]), output)
