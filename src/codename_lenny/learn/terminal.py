import curses
import re
import textwrap
from collections.abc import Iterator
from contextlib import suppress
from enum import IntEnum

from codename_lenny.learn.course import Course
from codename_lenny.learn.exercise import Exercise
from codename_lenny.learn.teacher import CheckResult

_RESERVED_ROWS = 5
Line = tuple[str, int]


class Color(IntEnum):
    TITLE = 1
    BORDER = 2
    HEADING = 3
    ERROR = 4
    SUCCESS = 5

    @property
    def style(self) -> int:
        return curses.color_pair(self.value)


PALETTE = {
    Color.TITLE: (253, curses.COLOR_CYAN),
    Color.BORDER: (240, curses.COLOR_WHITE),
    Color.HEADING: (248, curses.COLOR_YELLOW),
    Color.ERROR: (174, curses.COLOR_RED),
    Color.SUCCESS: (108, curses.COLOR_GREEN),
}


class Terminal:
    """Draw the course and handle terminal presentation."""

    FOOTER = "↑↓:scroll / t:tests / n:next / x:reset / q:quit"

    def __init__(self, screen: curses.window, course: Course) -> None:
        self.screen = screen
        self.course = course
        self.tests_expanded = False

    @property
    def title(self) -> str:
        course = self.course
        return (
            f" lenny · {course.directory.name} · "
            f"Exercise {course.progress + 1}/{len(course.exercises)} "
        )

    @staticmethod
    def _exercise_text(exercise: Exercise) -> tuple[str, str]:
        title, separator, instructions = exercise.instructions.strip().partition("\n")
        if not separator:
            return "", title
        return title, instructions.strip()

    @staticmethod
    def _wrap_text(text: str, width: int) -> Iterator[str]:
        # Do not let test output send control characters to the terminal.
        text = "".join(
            char if char in "\n\t" or char.isprintable() else "�" for char in text
        )
        wrapper = textwrap.TextWrapper(
            max(1, width),
            replace_whitespace=False,
            drop_whitespace=False,
        )

        for line in text.split("\n"):
            yield from wrapper.wrap(line.expandtabs()) or [""]

    @staticmethod
    def _test_summary(result: CheckResult) -> tuple[str, str, Color]:
        if result.passed is None:
            return result.message, "", Color.HEADING
        if result.passed:
            return "✓ Test passed", "All checks passed.", Color.SUCCESS

        for line in reversed(result.output.splitlines()):
            line = line.strip()
            if re.match(r"^[\w.]+(?:Error|Exception|Failure):", line):
                return "✗ Test failed", line, Color.ERROR
        return "✗ Test failed", result.message, Color.ERROR

    def _styled_lines(
        self, text: str, width: int, style: int = 0, prefix: str = ""
    ) -> Iterator[Line]:
        for line in self._wrap_text(text, width - len(prefix)):
            yield prefix + line, style

    def _body_lines(
        self,
        result: CheckResult,
        exercise: Exercise,
        width: int,
        notice: str = "",
    ) -> Iterator[Line]:
        title, instructions = self._exercise_text(exercise)
        heading = Color.HEADING.style | curses.A_BOLD

        def text(value: str = "", style: int = 0) -> Iterator[Line]:
            return self._styled_lines(value, width, style)

        if title:
            yield from text(
                title, Color.TITLE.style | curses.A_BOLD | curses.A_UNDERLINE
            )
            yield from text()
        yield from text("YOUR TASK", heading)
        yield from text()
        yield from text(instructions)
        yield from text()
        yield from text()

        if exercise.resources:
            yield from text("RESOURCES", heading)
            yield from text()
            for resource in exercise.resources:
                yield from text(f"- {resource}")

        yield from text()
        yield from text()
        if notice:
            yield from text(notice, heading)
            yield from text()
        yield from self._test_lines(result, width)

    def _test_lines(self, result: CheckResult, width: int) -> Iterator[Line]:
        status, summary, color = self._test_summary(result)
        accent = color.style

        def callout(text: str, style: int = 0) -> Iterator[Line]:
            return self._styled_lines(text, width, style, "│ ")

        yield from callout(status, accent | curses.A_BOLD)
        if summary:
            yield from callout(summary, accent)
        if self.tests_expanded:
            yield from callout("")
            yield from callout(result.message)
            if result.output:
                yield from callout("")
                yield from callout(result.output)

    def configure(self) -> None:
        self.screen.nodelay(True)

        with suppress(curses.error):
            curses.curs_set(0)

        # Capture mouse events so terminal wheel scrolling cannot emulate arrow keys.
        with suppress(curses.error):
            curses.mousemask(curses.ALL_MOUSE_EVENTS)

        if curses.has_colors():
            with suppress(curses.error):
                curses.start_color()
                curses.use_default_colors()

                for pair, (custom, basic) in PALETTE.items():
                    color = custom if curses.COLORS >= 256 else basic
                    curses.init_pair(pair, color, -1)

    def toggle_tests(self) -> None:
        self.tests_expanded = not self.tests_expanded

    def scroll_delta(self, key: int) -> int:
        """Return how many lines to scroll."""
        height, _ = self.screen.getmaxyx()
        page = max(1, height - _RESERVED_ROWS)
        return {
            curses.KEY_UP: -1,
            curses.KEY_DOWN: 1,
            curses.KEY_PPAGE: -page,
            curses.KEY_NPAGE: page,
        }.get(key, 0)

    def _write(
        self,
        row: int,
        column: int,
        text: str,
        width: int,
        style: int = 0,
    ) -> None:
        height, screen_width = self.screen.getmaxyx()

        if 0 <= row < height and 0 <= column < screen_width and width > 0:
            with suppress(curses.error):
                self.screen.addnstr(
                    row,
                    column,
                    text,
                    min(width, screen_width - column),
                    style,
                )

    def draw(self, result: CheckResult, scroll: int, notice: str = "") -> int:
        """Draw one frame and return the clamped scroll offset."""
        height, width = self.screen.getmaxyx()
        self.screen.erase()

        if height < 6 or width < 8:
            self.screen.refresh()
            return scroll

        exercise = self.course.exercises[self.course.progress]
        lines = list(self._body_lines(result, exercise, width - 4, notice))

        available = height - _RESERVED_ROWS
        scroll = max(0, min(scroll, len(lines) - available))

        self.screen.attron(Color.BORDER.style)
        self.screen.border()
        self.screen.attroff(Color.BORDER.style)
        title = self.title
        self._write(
            0,
            max(2, width - 2 - len(title)),
            title,
            width - 4,
            Color.TITLE.style | curses.A_BOLD,
        )
        for row, (line, style) in enumerate(lines[scroll : scroll + available], 2):
            self._write(row, 2, line, width - 4, style)
        indicator = (
            f"{'↑' if scroll else ''}{'↓' if scroll + available < len(lines) else ''}"
        )
        if indicator:
            self._write(height - 3, 2, indicator, width - 4, curses.A_DIM)
        self._write(height - 2, 2, self.FOOTER, width - 4, curses.A_BOLD)

        self.screen.refresh()
        return scroll
