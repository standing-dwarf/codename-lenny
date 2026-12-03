import curses
import re
import textwrap
from collections.abc import Iterator
from contextlib import suppress

from codename_lenny.learn.color import (
    DEFAULT,
    ERROR,
    MUTED,
    PALETTE,
    PRIMARY,
    SECONDARY,
    SUCCESS,
    Color,
)
from codename_lenny.learn.course import Course

# Border, top padding, scroll indicator, footer, and bottom border.
_RESERVED_ROWS = 5
Line = tuple[str, int]


class Whiteboard:
    """Draw the course and handle terminal presentation."""

    FOOTER = "↑↓:scroll / t:tests / n:next / x:reset / q:quit"

    def __init__(self, screen: curses.window) -> None:
        self.screen = screen
        self.reset()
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

                for color in PALETTE:
                    color.configure()

    def draw(self, course: Course) -> None:
        """Draw one frame of the current course."""
        height, width = self.screen.getmaxyx()
        self.screen.erase()

        if height < 6 or width < 8:
            self.screen.refresh()
            return

        body_width = width - 4
        visible_rows = height - _RESERVED_ROWS
        lines = list(self._body_lines(course, body_width))
        self.scroll = max(0, min(self.scroll, len(lines) - visible_rows))

        self._draw_border(course, width)
        for row, (line, style) in enumerate(
            lines[self.scroll : self.scroll + visible_rows], 2
        ):
            self._write(row, 2, line, body_width, style)
        self._draw_footer(height, width, len(lines), visible_rows)
        self.screen.refresh()

    def _body_lines(self, course: Course, width: int) -> Iterator[Line]:
        heading = SECONDARY.style | curses.A_BOLD

        yield from self._styled_lines("YOUR TASK", width, heading)
        yield "", DEFAULT
        yield from self._styled_lines(course.exercise.instructions.strip(), width)
        yield "", DEFAULT
        yield "", DEFAULT

        if course.exercise.resources:
            yield from self._styled_lines("RESOURCES", width, heading)
            yield "", DEFAULT
            for resource in course.exercise.resources:
                yield from self._styled_lines(f"- {resource}", width)

        yield "", DEFAULT
        yield "", DEFAULT
        if course.notice:
            yield from self._styled_lines(course.notice, width, heading)
            yield "", DEFAULT
        yield from self._test_lines(course, width)

    def _test_lines(self, course: Course, width: int) -> Iterator[Line]:
        status, summary, color = self._test_summary(course)
        accent = color.style
        prefix = "│ "

        yield from self._styled_lines(status, width, accent | curses.A_BOLD, prefix)
        if summary:
            yield from self._styled_lines(summary, width, accent, prefix)
        if self.tests_expanded:
            yield from self._styled_lines("", width, prefix=prefix)
            yield from self._styled_lines(course.message, width, prefix=prefix)
            if course.output:
                yield from self._styled_lines("", width, prefix=prefix)
                yield from self._styled_lines(course.output, width, prefix=prefix)

    @staticmethod
    def _test_summary(course: Course) -> tuple[str, str, Color]:
        if course.passed is None:
            return course.message, "", SECONDARY
        if course.passed:
            return "✓ Test passed", "All checks passed.", SUCCESS

        for line in reversed(course.output.splitlines()):
            line = line.strip()
            if re.match(r"^[\w.]+(?:Error|Exception|Failure):", line):
                return "✗ Test failed", line, ERROR
        return "✗ Test failed", course.message, ERROR

    def _draw_border(self, course: Course, width: int) -> None:
        self.screen.attron(MUTED.style)
        self.screen.border()
        self.screen.attroff(MUTED.style)
        title = (
            f" lenny · {course.course_name} · "
            f"Exercise {course.exercise_number}/{course.exercise_count} "
        )
        self._write(
            0,
            max(2, width - 2 - len(title)),
            title,
            width - 4,
            PRIMARY.style | curses.A_BOLD,
        )

    def _draw_footer(
        self, height: int, width: int, line_count: int, available: int
    ) -> None:
        indicator = (
            f"{'↑' if self.scroll else ''}"
            f"{'↓' if self.scroll + available < line_count else ''}"
        )
        if indicator:
            self._write(height - 3, 2, indicator, width - 4, curses.A_DIM)
        self._write(height - 2, 2, self.FOOTER, width - 4, curses.A_BOLD)

    def _styled_lines(
        self, text: str, width: int, style: int = DEFAULT, prefix: str = ""
    ) -> Iterator[Line]:
        for line in self._wrap_text(text, width - len(prefix)):
            yield prefix + line, style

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

    def _write(
        self,
        row: int,
        column: int,
        text: str,
        width: int,
        style: int = DEFAULT,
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

    def parse_key(self) -> int | None:
        key = self.screen.getch()
        if key == curses.KEY_MOUSE:
            with suppress(curses.error):
                curses.getmouse()
            return None
        return None if key == -1 else key

    def reset(self) -> None:
        self.scroll = 0
        self.tests_expanded = False

    def toggle_tests(self) -> None:
        self.tests_expanded = not self.tests_expanded

    def scroll_key(self, key: int) -> None:
        height, _ = self.screen.getmaxyx()
        page = max(1, height - _RESERVED_ROWS)
        self.scroll += {
            curses.KEY_UP: -1,
            curses.KEY_DOWN: 1,
            curses.KEY_PPAGE: -page,
            curses.KEY_NPAGE: page,
        }.get(key, 0)
