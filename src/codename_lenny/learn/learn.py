import asyncio
import curses
import sys
from contextlib import suppress

from codename_lenny.learn.course import Course, CourseError
from codename_lenny.learn.teacher import CheckResult, Teacher
from codename_lenny.learn.terminal import Terminal


def learn(slug: str) -> int:
    course = Course(slug)
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise OSError("lenny learn requires an interactive terminal")
    try:
        return curses.wrapper(lambda screen: asyncio.run(_interact(screen, course)))
    except curses.error as error:
        raise OSError(f"terminal error: {error}") from error


async def _interact(screen: curses.window, course: Course) -> int:
    terminal = Terminal(screen, course)
    terminal.configure()
    while await _play_exercise(screen, terminal, course):
        pass
    return 0


def _change_exercise(key: int, course: Course, teacher: Teacher) -> str:
    """Save the new position, or return a message explaining why we couldn't."""
    position = course.progress + 1 if key == ord("n") else 0
    if key == ord("n"):
        if position >= len(course.exercises):
            return "Already at the last exercise."
        if not teacher.current_test_passed():
            return "Pass the current exercise test before continuing."
    try:
        course.save_progress(position)
    except (OSError, CourseError) as error:
        return str(error)
    return ""


async def _stop_teacher(task: asyncio.Task) -> None:
    task.cancel()
    try:
        with suppress(asyncio.CancelledError):
            await task
    except Exception as error:
        raise OSError(f"exercise watcher failed: {error}") from error


async def _play_exercise(
    screen: curses.window, terminal: Terminal, course: Course
) -> bool:
    """Return True to open another exercise, or False to quit."""
    result = CheckResult("Waiting for check...")
    scroll = 0
    notice = ""
    terminal.tests_expanded = False

    def redraw() -> None:
        nonlocal scroll
        scroll = terminal.draw(result=result, scroll=scroll, notice=notice)

    def show_result(new_result: CheckResult) -> None:
        nonlocal result, notice
        result = new_result
        notice = ""
        redraw()

    exercise = course.exercises[course.progress]
    teacher = Teacher(course.directory, exercise.test, show_result)
    task = asyncio.create_task(teacher.run())
    try:
        redraw()
        while not task.done():
            # Give the watcher time to run while we wait for a key.
            await asyncio.sleep(0.05)
            if task.done():
                break
            key = screen.getch()
            if key == -1:
                continue
            if key == curses.KEY_MOUSE:
                with suppress(curses.error):
                    curses.getmouse()
                continue
            if key == ord("q"):
                return False
            if key == ord("t"):
                terminal.toggle_tests()
            elif key in (ord("n"), ord("x")):
                notice = _change_exercise(key, course, teacher)
                if not notice:
                    return True
            else:
                scroll += terminal.scroll_delta(key)
            redraw()
    finally:
        await _stop_teacher(task)
    raise OSError("exercise watcher stopped unexpectedly")
