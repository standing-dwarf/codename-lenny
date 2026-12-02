import asyncio
import curses
import tempfile
import unittest
from pathlib import Path
from typing import cast
from unittest.mock import Mock, patch

from codename_lenny.learn.course import Course
from codename_lenny.learn.exercise import Exercise
from codename_lenny.learn.learn import _interact
from codename_lenny.learn.teacher import CheckResult, Teacher


class LearnTests(unittest.IsolatedAsyncioTestCase):
    async def test_interaction_advances_and_resets(self):
        class Screen:
            keys = iter((-1, ord("n"), ord("x"), ord("q")))

            def getch(self):
                return next(self.keys)

        class Terminal:
            def __init__(self, screen, course):
                pass

            def configure(self):
                pass

            def draw(self, **kwargs):
                return 0

            def scroll_delta(self, key):
                return 0

        started = []

        async def watch(teacher):
            started.append(teacher.command)
            teacher.checked_snapshot = teacher.snapshot()
            teacher.passed = True
            await asyncio.Event().wait()

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            course_dir = root / ".lenny" / "example"
            course_dir.mkdir(parents=True)
            (course_dir / "course.toml").write_text(
                '[[exercises]]\ntest = ["first"]\n[[exercises]]\ntest = ["second"]\n'
            )
            with patch("codename_lenny.learn.course.Path.cwd", return_value=root):
                course = Course("example")
            with (
                patch("codename_lenny.learn.learn.Terminal", Terminal),
                patch.object(Teacher, "run", watch),
            ):
                self.assertEqual(
                    await _interact(cast(curses.window, Screen()), course), 0
                )
            self.assertEqual(started, [["first"], ["second"], ["first"]])
            self.assertEqual(course.progress, 0)
            self.assertEqual((course_dir / "progress").read_text(), "0\n")

    async def test_next_keeps_failed_test_output_available(self):
        screen = Mock()
        screen.getch.side_effect = [ord("n"), ord("t"), ord("q")]
        course = Mock(
            directory=Path("course"), progress=0, exercises=[Exercise(), Exercise()]
        )
        failure = CheckResult("Test failed", "Expected 4, got 5", passed=False)

        async def watch(teacher):
            teacher.update(failure)
            await asyncio.Event().wait()

        with (
            patch("codename_lenny.learn.learn.Terminal") as terminal,
            patch.object(Teacher, "run", watch),
        ):
            display = terminal.return_value
            display.draw.return_value = 0
            await _interact(screen, course)

        display.toggle_tests.assert_called_once()
        display.draw.assert_called_with(
            result=failure,
            scroll=0,
            notice="Pass the current exercise test before continuing.",
        )
        course.save_progress.assert_not_called()

    async def test_mouse_events_are_ignored_but_keyboard_scrolls(self):
        class Screen:
            keys = iter((curses.KEY_MOUSE, curses.KEY_DOWN, ord("q")))

            def getch(self):
                return next(self.keys)

        draws = []
        keys = []

        class Terminal:
            def __init__(self, screen, course):
                pass

            def configure(self):
                pass

            def draw(self, **kwargs):
                draws.append(kwargs["scroll"])
                return kwargs["scroll"]

            def scroll_delta(self, key):
                keys.append(key)
                return 1

        async def watch(teacher):
            await asyncio.Event().wait()

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            course_dir = root / ".lenny" / "example"
            course_dir.mkdir(parents=True)
            (course_dir / "course.toml").write_text("[[exercises]]\n")
            with patch("codename_lenny.learn.course.Path.cwd", return_value=root):
                course = Course("example")
            with (
                patch("codename_lenny.learn.learn.Terminal", Terminal),
                patch("codename_lenny.learn.learn.curses.getmouse") as getmouse,
                patch.object(Teacher, "run", watch),
            ):
                self.assertEqual(
                    await _interact(cast(curses.window, Screen()), course), 0
                )
        getmouse.assert_called_once_with()
        self.assertEqual(keys, [curses.KEY_DOWN])
        self.assertEqual(draws, [0, 1])

    async def test_interaction_reports_watcher_failure(self):
        class Screen:
            def getch(self):
                return -1

        class Terminal:
            def __init__(self, screen, course):
                pass

            def configure(self):
                pass

            def draw(self, **kwargs):
                return 0

            def scroll_delta(self, key):
                return 0

        async def fail(_):
            raise RuntimeError("watch failed")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            course_dir = root / ".lenny" / "example"
            course_dir.mkdir(parents=True)
            (course_dir / "course.toml").write_text("[[exercises]]\n")
            with patch("codename_lenny.learn.course.Path.cwd", return_value=root):
                course = Course("example")
            with (
                patch("codename_lenny.learn.learn.Terminal", Terminal),
                patch.object(Teacher, "run", fail),
            ):
                with self.assertRaisesRegex(OSError, "watch failed"):
                    await _interact(cast(curses.window, Screen()), course)
