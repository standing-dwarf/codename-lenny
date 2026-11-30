import curses
import textwrap
from contextlib import suppress

from codename_lenny.run.course import Course
from codename_lenny.run.exercise import Exercise

_RESERVED_ROWS = 6  # Title and footer rows outside the scrolling body.


def configure(screen: curses.window) -> None:
    screen.nodelay(True)
    with suppress(curses.error):
        curses.curs_set(0)
    if curses.has_colors():
        with suppress(curses.error):
            curses.start_color()
            curses.use_default_colors()
            curses.init_pair(1, curses.COLOR_GREEN, -1)
            curses.init_pair(2, 244 if curses.COLORS >= 256 else curses.COLOR_WHITE, -1)


def scroll_delta(screen: curses.window, key: int) -> int:
    if key in (curses.KEY_PPAGE, curses.KEY_NPAGE):
        page = max(1, screen.getmaxyx()[0] - _RESERVED_ROWS)
        return -page if key == curses.KEY_PPAGE else page
    if key == curses.KEY_UP:
        return -1
    return 1 if key == curses.KEY_DOWN else 0


def _body_lines(message: str, exercise: Exercise, instructions: bool, width: int) -> list[str]:
    sections = [message]
    if instructions:
        sections.append(f"Instructions\n{exercise.instructions}")
        if exercise.resources:
            resources = "\n".join(f"- {item}" for item in exercise.resources)
            sections.append(f"Resources\n{resources}")

    body = "\n\n".join(sections)
    body = "".join(c if c in "\n\t" or c.isprintable() else "�" for c in body)
    wrapper = textwrap.TextWrapper(width, replace_whitespace=False, drop_whitespace=False)
    lines = []
    for line in body.split("\n"):
        lines.extend(wrapper.wrap(line.expandtabs()) or [""])
    return lines


def _progress_label(current: int, total: int, width: int) -> str:
    bar_width = max(0, min(30, width - 24))
    filled = bar_width * current // total
    bar = "#" * filled + "-" * (bar_width - filled)
    return f"Progress: [{bar}] {current}/{total}"


def draw(screen: curses.window, course: Course, message: str, instructions: bool, scroll: int) -> int:
    """Draw one frame and return the scroll offset that fits the viewport."""
    height, width = screen.getmaxyx()
    screen.erase()
    if height < 4 or width < 4:
        screen.refresh()
        return scroll

    exercise = course.exercises[course.progress]
    lines = _body_lines(message, exercise, instructions, width - 2)
    available = max(0, height - _RESERVED_ROWS)
    scroll = max(0, min(scroll, len(lines) - available))

    border_color = curses.color_pair(2)
    screen.attron(border_color)
    screen.border()
    screen.attroff(border_color)
    color = curses.color_pair(1)

    def put(y: int, x: int, text: str, limit: int, attr: int = 0) -> None:
        if 0 <= y < height and limit > 0:
            with suppress(curses.error):
                screen.addnstr(y, x, text, limit, attr)

    put(0, 2, f" lenny {course.directory} ", width - 4, color | curses.A_BOLD)
    for y, line in enumerate(lines[scroll:scroll + available], 1):
        put(y, 1, line, width - 2)
    progress = _progress_label(course.progress + 1, len(course.exercises), width)
    put(height - 5, 1, progress, width - 2)
    put(height - 4, 1, f"Source: {course.directory / 'src'}", width - 2)
    put(height - 2, 1, "n:next / i:instructions / x:reset / q:quit", width - 2, curses.A_BOLD)
    screen.refresh()
    return scroll
