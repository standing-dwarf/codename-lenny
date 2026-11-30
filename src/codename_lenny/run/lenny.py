import asyncio
import curses
import sys
import textwrap

from codename_lenny.run.course import Course, CourseError
from codename_lenny.run.observer import Observer


class Lenny:
    def __init__(self, course: Course):
        self.course = course
        self.message = ""
        self.instructions = False
        self.scroll = 0
        self.observer: asyncio.Task | None = None
        self.watcher: Observer | None = None
        self.screen = None

    def run(self) -> int:
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            raise OSError("lenny run requires an interactive terminal")
        try:
            return curses.wrapper(lambda screen: asyncio.run(self.interact(screen)))
        except curses.error as error:
            raise OSError(f"terminal error: {error}") from error

    def watch(self) -> None:
        self.watcher = None
        exercise = self.course.exercises[self.course.progress]
        self.message = ""
        self.watcher = Observer(self.course.directory, exercise.test, self.update)
        self.observer = asyncio.create_task(self.watcher.run())

    def update(self, message: str) -> None:
        self.message = message
        self.draw()

    def draw(self) -> None:
        if self.screen is None:
            return
        screen = self.screen
        height, width = screen.getmaxyx()
        if height < 4 or width < 4:
            screen.erase()
            screen.refresh()
            return
        exercise = self.course.exercises[self.course.progress]
        body = self.message
        if self.instructions:
            body += "\n\nInstructions\n" + exercise.instructions
            if exercise.resources:
                body += "\n\nResources\n" + "\n".join(f"- {item}" for item in exercise.resources)
        body = "".join(character if character in "\n\t" or character.isprintable() else "�" for character in body)
        lines = []
        for line in body.split("\n"):
            lines.extend(textwrap.wrap(line.expandtabs(), width - 2, replace_whitespace=False, drop_whitespace=False) or [""])
        available = max(0, height - 6)
        self.scroll = max(0, min(self.scroll, max(0, len(lines) - available)))
        screen.erase()
        color = curses.color_pair(1)
        screen.attron(color)
        screen.border()
        screen.attroff(color)

        def put(y: int, x: int, text: str, limit: int, attr: int = 0) -> None:
            if 0 <= y < height and limit > 0:
                try:
                    screen.addnstr(y, x, text, limit, attr)
                except curses.error:
                    pass

        put(0, 2, f" lenny {self.course.directory} ", width - 4, color | curses.A_BOLD)
        for y, line in enumerate(lines[self.scroll:self.scroll + available], 1):
            put(y, 1, line, width - 2)
        total = len(self.course.exercises)
        progress = self.course.progress + 1
        bar_width = max(0, min(30, width - 24))
        filled = bar_width * progress // total
        put(height - 5, 1, f"Progress: [{'#' * filled}{'-' * (bar_width - filled)}] {progress}/{total}", width - 2)
        put(height - 4, 1, f"Source: {self.course.directory / 'src'}", width - 2)
        put(height - 2, 1, "n:next / i:instructions / x:reset / q:quit", width - 2, curses.A_BOLD)
        screen.refresh()

    async def interact(self, screen) -> int:
        self.screen = screen
        screen.nodelay(True)
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        if curses.has_colors():
            try:
                curses.start_color()
                curses.use_default_colors()
                curses.init_pair(1, curses.COLOR_GREEN, -1)
            except curses.error:
                pass
        self.watch()
        self.draw()
        try:
            while True:
                key = screen.getch()
                if key == ord("q"):
                    return 0
                if key == ord("i"):
                    self.instructions = not self.instructions
                    self.scroll = 0
                elif key in (curses.KEY_UP, curses.KEY_DOWN, curses.KEY_PPAGE, curses.KEY_NPAGE):
                    step = max(1, screen.getmaxyx()[0] - 6) if key in (curses.KEY_PPAGE, curses.KEY_NPAGE) else 1
                    self.scroll += -step if key in (curses.KEY_UP, curses.KEY_PPAGE) else step
                elif key in (ord("n"), ord("x")):
                    progress = 0 if key == ord("x") else self.course.progress + 1
                    if progress >= len(self.course.exercises):
                        self.message = "Already at the last exercise."
                    else:
                        try:
                            if key == ord("n"):
                                if self.watcher is None or not self.watcher.passed or self.watcher.snapshot() != self.watcher.checked_snapshot:
                                    raise CourseError("Pass the current exercise test before continuing.")
                            self.course.save_progress(progress)
                        except (OSError, CourseError) as error:
                            self.message = str(error)
                        else:
                            if self.observer is not None:
                                self.observer.cancel()
                                await asyncio.gather(self.observer, return_exceptions=True)
                                self.observer = None
                            self.scroll = 0
                            self.watch()
                if key != -1:
                    self.draw()
                await asyncio.sleep(0.05)
        finally:
            if self.observer is not None:
                self.observer.cancel()
                await asyncio.gather(self.observer, return_exceptions=True)
            self.screen = None
