import curses
import textwrap
from contextlib import suppress

from codename_lenny.learn.color import BASIC, CUSTOM
from codename_lenny.learn.course import Course
from codename_lenny.learn.exercise import Exercise

_RESERVED_ROWS = 6  # Title and footer rows outside the scrolling body.


class Terminal:
    """Draw the course and translate scrolling keys into line offsets."""

    def __init__(self, screen: curses.window, course: Course) -> None:
        self.screen = screen
        self.course = course

    @staticmethod
    def _body_lines(message: str, exercise: Exercise, width: int) -> list[str]:
        sections = [f"INSTRUCTIONS\n{exercise.instructions}"]
        if exercise.resources:
            resources = "\n".join(f"- {item}" for item in exercise.resources)
            sections.append(f"RESOURCES\n{resources}")
        sections.append(f"CHECK\n{message or 'Waiting for check...'}")
        return Terminal._wrap_text("\n\n".join(sections), width)

    @staticmethod
    def _wrap_text(text: str, width: int) -> list[str]:
        # Do not let test output send control characters to the terminal.
        text = "".join(
            char if char in "\n\t" or char.isprintable() else "�" for char in text
        )
        wrapper = textwrap.TextWrapper(
            width, replace_whitespace=False, drop_whitespace=False
        )
        lines = []
        for line in text.split("\n"):
            lines.extend(wrapper.wrap(line.expandtabs()) or [""])
        return lines

    @staticmethod
    def _progress_label(current: int, total: int, width: int) -> str:
        bar_width = max(0, min(30, width - 24))
        filled = bar_width * current // total
        bar = "#" * filled + "-" * (bar_width - filled)
        return f"Progress: [{bar}] {current}/{total}"

    def configure(self) -> None:
        self.screen.nodelay(True)
        with suppress(curses.error):
            curses.curs_set(0)
        if curses.has_colors():
            with suppress(curses.error):
                curses.start_color()
                curses.use_default_colors()
                colors = CUSTOM if curses.COLORS >= 256 else BASIC
                for pair, color in enumerate(colors, 1):
                    curses.init_pair(pair, color, -1)

    def scroll_delta(self, key: int) -> int:
        """Return how many lines to scroll: negative is up, positive is down."""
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
        self, row: int, column: int, text: str, width: int, style: int = 0
    ) -> None:
        height, _ = self.screen.getmaxyx()
        if 0 <= row < height and width > 0:
            with suppress(curses.error):
                self.screen.addnstr(row, column, text, width, style)

    def _draw_border(self) -> None:
        color = curses.color_pair(2)
        self.screen.attron(color)
        self.screen.border()
        self.screen.attroff(color)

    def _draw_title(self, width: int) -> None:
        style = curses.color_pair(1) | curses.A_BOLD
        title = f" lenny · {self.course.directory.name} · Exercise {self.course.progress + 1}/{len(self.course.exercises)} "
        self._write(0, max(2, width - 2 - len(title)), title, width - 4, style)

    def _draw_body(self, lines: list[str], width: int) -> None:
        for row, line in enumerate(lines, 1):
            style = 0
            if line in {"INSTRUCTIONS", "RESOURCES", "CHECK"}:
                style = curses.color_pair(3) | curses.A_BOLD
            elif line.startswith("Test for ") and " failed:" in line:
                style = curses.color_pair(4)
            elif line.startswith("Test for ") and line.endswith(" passed."):
                style = curses.color_pair(5)
            self._write(row, 1, line, width - 2, style)

    def _draw_footer(self, height: int, width: int, scroll: int, more: bool) -> None:
        progress = self._progress_label(
            self.course.progress + 1, len(self.course.exercises), width
        )
        indicator = f"  {'↑' if scroll else ''}{'↓' if more else ''}"
        self._write(height - 4, 1, progress + indicator, width - 2)
        self._write(
            height - 2,
            1,
            "↑↓:scroll / n:next / x:reset / q:quit",
            width - 2,
            curses.A_BOLD,
        )

    def draw(
        self,
        message: str,
        scroll: int,
    ) -> int:
        """Draw one frame and return the scroll offset that fits the viewport."""
        height, width = self.screen.getmaxyx()
        self.screen.erase()
        if height < 4 or width < 4:
            self.screen.refresh()
            return scroll

        exercise = self.course.exercises[self.course.progress]
        lines = self._body_lines(message, exercise, width - 2)
        available = max(0, height - _RESERVED_ROWS)
        scroll = max(0, min(scroll, len(lines) - available))

        self._draw_border()
        self._draw_title(width)
        self._draw_body(lines[scroll : scroll + available], width)
        self._draw_footer(height, width, scroll, scroll + available < len(lines))
        self.screen.refresh()
        return scroll
