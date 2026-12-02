import curses
import re
import textwrap
from contextlib import suppress

from codename_lenny.learn.course import Course
from codename_lenny.learn.exercise import Exercise
from codename_lenny.learn.teacher import CheckResult

_RESERVED_ROWS = 5
CUSTOM = (253, 240, 248, 174, 108)
BASIC = (
    curses.COLOR_CYAN,
    curses.COLOR_WHITE,
    curses.COLOR_YELLOW,
    curses.COLOR_RED,
    curses.COLOR_GREEN,
)


class Terminal:
    """Draw the course and handle terminal presentation."""

    def __init__(self, screen: curses.window, course: Course) -> None:
        self.screen = screen
        self.course = course
        self.tests_expanded = False

    @staticmethod
    def _exercise_text(exercise: Exercise) -> tuple[str, str]:
        title, _, instructions = exercise.instructions.strip().partition("\n")
        return title, instructions.strip()

    @staticmethod
    def _wrap_text(text: str, width: int) -> list[str]:
        # Do not let test output send control characters to the terminal.
        text = "".join(
            char if char in "\n\t" or char.isprintable() else "�" for char in text
        )
        wrapper = textwrap.TextWrapper(
            max(1, width),
            replace_whitespace=False,
            drop_whitespace=False,
        )

        lines = []
        for line in text.split("\n"):
            lines.extend(wrapper.wrap(line.expandtabs()) or [""])

        return lines

    @staticmethod
    def _test_summary(result: CheckResult) -> tuple[str, str, int]:
        if result.passed is None:
            return result.message, "", 3
        if result.passed:
            return "✓ Test passed", "All checks passed.", 5

        for line in reversed(result.output.splitlines()):
            line = line.strip()
            if re.match(r"^[\w.]+(?:Error|Exception|Failure):", line):
                return "✗ Test failed", line, 4
        return "✗ Test failed", result.message, 4

    def _body_lines(
        self,
        result: CheckResult,
        exercise: Exercise,
        width: int,
        notice: str = "",
    ) -> list[tuple[str, int]]:
        lines: list[tuple[str, int]] = []

        def append(text: str, style: int = 0) -> None:
            for line in self._wrap_text(text, width):
                lines.append((line, style))

        title, instructions = self._exercise_text(exercise)
        heading = curses.color_pair(3) | curses.A_BOLD

        append(title, curses.color_pair(1) | curses.A_BOLD | curses.A_UNDERLINE)
        append("")

        append("YOUR TASK", heading)
        append("")
        append(instructions)

        if exercise.resources:
            append("")
            append("RESOURCES", heading)
            append("")
            for resource in exercise.resources:
                append(f"- {resource}")

        append("")

        if notice:
            append(notice, heading)
            append("")

        lines.extend(self._test_lines(result, width))
        return lines

    def _test_lines(self, result: CheckResult, width: int) -> list[tuple[str, int]]:
        lines = []
        status, summary, pair = self._test_summary(result)
        accent = curses.color_pair(pair)

        def callout(text: str, style: int = 0) -> None:
            for line in self._wrap_text(text, width - 2):
                lines.append((f"│ {line}", style))

        callout(status, accent | curses.A_BOLD)

        if summary:
            callout(summary, accent)

        if self.tests_expanded:
            callout("")
            callout(result.message)
            if result.output:
                callout("")
                callout(result.output)

        return lines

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

                colors = CUSTOM if curses.COLORS >= 256 else BASIC
                for pair, color in enumerate(colors, 1):
                    curses.init_pair(pair, color, -1)

    def toggle_tests(self) -> None:
        self.tests_expanded = not self.tests_expanded

    def scroll_delta(self, key: int) -> int:
        """Return how many lines to scroll."""
        if key == curses.KEY_UP:
            return -1

        if key == curses.KEY_DOWN:
            return 1

        if key in (curses.KEY_PPAGE, curses.KEY_NPAGE):
            height, _ = self.screen.getmaxyx()
            visible_lines = max(1, height - _RESERVED_ROWS)

            if key == curses.KEY_PPAGE:
                return -visible_lines

            return visible_lines

        return 0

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

    def _draw_border(self) -> None:
        color = curses.color_pair(2)
        self.screen.attron(color)
        self.screen.border()
        self.screen.attroff(color)

    def _draw_title(self, width: int) -> None:
        style = curses.color_pair(1) | curses.A_BOLD

        title = (
            f" lenny · {self.course.directory.name} · "
            f"Exercise {self.course.progress + 1}/"
            f"{len(self.course.exercises)} "
        )

        self._write(
            0,
            max(2, width - 2 - len(title)),
            title,
            width - 4,
            style,
        )

    def _draw_body(
        self,
        lines: list[tuple[str, int]],
        width: int,
    ) -> None:
        for row, (line, style) in enumerate(lines, 2):
            self._write(row, 2, line, width - 4, style)

    def _draw_footer(
        self,
        height: int,
        width: int,
        scroll: int,
        more: bool,
    ) -> None:
        indicator = f"{'↑' if scroll else ''}{'↓' if more else ''}"

        if indicator:
            self._write(
                height - 3,
                2,
                indicator,
                width - 4,
                curses.A_DIM,
            )

        self._write(
            height - 2,
            2,
            "↑↓:scroll / t:tests / n:next / x:reset / q:quit",
            width - 4,
            curses.A_BOLD,
        )

    def draw(self, result: CheckResult, scroll: int, notice: str = "") -> int:
        """Draw one frame and return the clamped scroll offset."""
        height, width = self.screen.getmaxyx()
        self.screen.erase()

        if height < 6 or width < 8:
            self.screen.refresh()
            return scroll

        exercise = self.course.exercises[self.course.progress]
        lines = self._body_lines(result, exercise, width - 4, notice)

        available = max(0, height - _RESERVED_ROWS)
        scroll = max(0, min(scroll, len(lines) - available))

        self._draw_border()
        self._draw_title(width)
        self._draw_body(lines[scroll : scroll + available], width)
        self._draw_footer(
            height,
            width,
            scroll,
            scroll + available < len(lines),
        )

        self.screen.refresh()
        return scroll
