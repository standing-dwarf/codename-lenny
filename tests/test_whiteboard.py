import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from codename_dolly.widgets.markdown import Markdown
from textual.widgets import Static

from codename_lenny.internal.course import Course
from codename_lenny.internal.whiteboard import Whiteboard, _failure_summary


def _make_course(
    *exercises: str,
) -> tuple[tempfile.TemporaryDirectory[str], Course]:
    directory = tempfile.TemporaryDirectory()
    exercises_dir = Path(directory.name) / ".lenny" / "course" / "exercises"
    exercises_dir.mkdir(parents=True)
    for index, contents in enumerate(exercises, start=1):
        (exercises_dir / f"{index:02d}.md").write_text(contents, encoding="utf-8")
    with patch(
        "codename_lenny.internal.course.Path.cwd", return_value=Path(directory.name)
    ):
        course = Course("course")
    return directory, course


def _widget_text(app: Whiteboard, selector: str) -> str:
    widget = app.query_one(selector)
    if isinstance(widget, Markdown):
        return widget.source
    assert isinstance(widget, Static)
    return str(widget.render())


class WhiteboardTests(unittest.IsolatedAsyncioTestCase):
    async def test_renders_task_resources_markup_and_sanitizes_controls(self):
        directory, course = _make_course(
            "---\nresources: [reference]\n---\n\nWrite [bold]code[/bold]\n"
        )
        self.addCleanup(directory.cleanup)
        course.message = "Running"
        course.output = "ValueError: first\nRuntimeError: last\nraw\x1b output"
        course.passed = False
        course.notice = "Pass first"

        with patch.object(course, "poll", return_value=False):
            app = Whiteboard(course)
            async with app.run_test(size=(80, 24)) as pilot:
                self.assertEqual(
                    app.screen.border_title, "lenny · course · Exercise 1/1"
                )
                self.assertEqual(
                    _widget_text(app, "#instructions"), "Write [bold]code[/bold]"
                )
                self.assertEqual(_widget_text(app, "#resources"), "- reference")
                self.assertEqual(_widget_text(app, "#notice"), "Pass first")
                panel = _widget_text(app, "#test-panel")
                self.assertIn("✗ Test failed", panel)
                self.assertIn("RuntimeError: last", panel)

                await pilot.press("e")
                expanded_panel = _widget_text(app, "#test-panel")
                self.assertIn("raw output", expanded_panel)
                self.assertNotIn("\x1b", expanded_panel)

    async def test_next_requires_pass_advances_and_exits_on_last(self):
        directory, course = _make_course("First\n", "Second\n")
        self.addCleanup(directory.cleanup)

        with patch.object(course, "poll", return_value=False):
            app = Whiteboard(course)
            async with app.run_test(size=(80, 24)) as pilot:
                await pilot.press("n")
                self.assertEqual(course.index, 0)
                self.assertIn("Pass the current exercise", _widget_text(app, "#notice"))

                course.checked_snapshot = course.snapshot()
                course.passed = True
                await pilot.press("n")
                self.assertEqual(course.index, 1)
                self.assertEqual(_widget_text(app, "#instructions"), "Second")
                self.assertEqual(
                    app.screen.border_title, "lenny · course · Exercise 2/2"
                )

                course.checked_snapshot = course.snapshot()
                course.passed = True
                await pilot.press("n")
                self.assertFalse(app.is_running)

    async def test_jump_skips_passing_exercises_and_stops_on_first_failure(self):
        directory, course = _make_course("First\n", "Second\n", "Third\n")
        self.addCleanup(directory.cleanup)

        def poll() -> bool:
            course.checked_snapshot = course.snapshot()
            course.passed = course.index < 2
            return True

        with patch.object(course, "poll", side_effect=poll):
            app = Whiteboard(course)
            async with app.run_test(size=(80, 24)) as pilot:
                await pilot.press("j")
                await pilot.pause(0.25)
                self.assertEqual(course.index, 2)
                self.assertTrue(app.is_running)
                await pilot.press("q")
                self.assertFalse(app.is_running)

    async def test_jump_exits_when_all_exercises_pass(self):
        directory, course = _make_course("First\n", "Second\n")
        self.addCleanup(directory.cleanup)

        def poll() -> bool:
            course.checked_snapshot = course.snapshot()
            course.passed = True
            return True

        with patch.object(course, "poll", side_effect=poll):
            app = Whiteboard(course)
            async with app.run_test(size=(80, 24)) as pilot:
                await pilot.press("j")
                await pilot.pause(0.25)
                self.assertFalse(app.is_running)

    async def test_small_viewport_renders_without_crashing(self):
        directory, course = _make_course("Task\n")
        self.addCleanup(directory.cleanup)

        with patch.object(course, "poll", return_value=False):
            app = Whiteboard(course)
            async with app.run_test(size=(10, 5)) as pilot:
                await pilot.press("q")
                self.assertFalse(app.is_running)

    def test_failure_summary_handles_multiple_languages(self):
        directory, course = _make_course("")
        self.addCleanup(directory.cleanup)
        course.passed = False
        course.message = "exit status 1"
        cases = [
            ("ValueError: first\nRuntimeError: last\nraw", "RuntimeError: last"),
            (
                "error[E0308]: mismatched types\nnote: expected u8",
                "error[E0308]: mismatched types",
            ),
            ("main.c:10:5: error: expected ';'", "main.c:10:5: error: expected ';'"),
            ("thread 'main' panicked at 'boom'", "thread 'main' panicked at 'boom'"),
            ("=== RUN   TestAdd\n--- FAIL: TestAdd (0.00s)\nFAIL", "FAIL"),
            ("expected 42, got 0", "expected 42, got 0"),
            ("", "exit status 1"),
        ]
        for output, expected in cases:
            with self.subTest(output=output):
                course.output = output
                self.assertEqual(_failure_summary(course), expected)
