import asyncio
import curses
import sys

from codename_lenny.run import ui
from codename_lenny.run.course import Course, CourseError
from codename_lenny.run.observer import Observer


def run(slug: str) -> int:
    course = Course(slug)
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise OSError("lenny run requires an interactive terminal")
    try:
        return curses.wrapper(lambda screen: asyncio.run(_interact(screen, course)))
    except curses.error as error:
        raise OSError(f"terminal error: {error}") from error


def _change_exercise(course: Course, watcher: Observer, *, reset: bool) -> str | None:
    """Save the new position, or return a message explaining why it didn't change."""
    progress = 0 if reset else course.progress + 1
    if progress >= len(course.exercises):
        return "Already at the last exercise."
    try:
        if not reset and not watcher.current_test_passed():
            return "Pass the current exercise test before continuing."
        course.save_progress(progress)
    except (OSError, CourseError) as error:
        return str(error)
    return None


async def _interact(screen: curses.window, course: Course) -> int:
    ui.configure(screen)
    show_instructions = False

    def redraw() -> None:
        nonlocal scroll
        scroll = ui.draw(screen, course, message, show_instructions, scroll)

    def show_message(text: str) -> None:
        nonlocal message
        message = text
        redraw()

    while True:
        scroll = 0
        message = ""
        exercise = course.exercises[course.progress]
        watcher = Observer(course.directory, exercise.test, show_message)
        task = asyncio.create_task(watcher.run())
        try:
            redraw()
            while True:
                key = screen.getch()
                if key == ord("q"):
                    return 0
                if key == ord("i"):
                    show_instructions = not show_instructions
                    scroll = 0
                elif key in (ord("n"), ord("x")):
                    error = _change_exercise(course, watcher, reset=key == ord("x"))
                    if error is None:
                        break
                    message = error
                else:
                    scroll += ui.scroll_delta(screen, key)
                if key != -1:
                    redraw()
                await asyncio.sleep(0.05)
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
