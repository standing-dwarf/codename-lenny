import asyncio
import curses
import sys

from codename_lenny.learn.course import Course, CourseError
from codename_lenny.learn.teacher import Teacher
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
    show_instructions = False
    scroll = 0
    message = ""

    def redraw() -> None:
        nonlocal scroll
        scroll = terminal.draw(
            message=message,
            instructions=show_instructions,
            scroll=scroll,
        )

    def show_message(text: str) -> None:
        nonlocal message
        message = text
        redraw()

    teacher = Teacher(
        course.directory, course.exercises[course.progress].test, show_message
    )
    task = asyncio.create_task(teacher.run())

    async def stop_teacher() -> None:
        task.cancel()
        (result,) = await asyncio.gather(task, return_exceptions=True)
        if isinstance(result, Exception):
            raise OSError(f"exercise watcher failed: {result}") from result

    try:
        redraw()
        while True:
            if task.done():
                error = task.exception()
                if error is not None:
                    raise OSError(f"exercise watcher failed: {error}") from error
                raise OSError("exercise watcher stopped unexpectedly")
            key = screen.getch()
            if key == ord("q"):
                return 0
            if key == ord("i"):
                show_instructions = not show_instructions
                scroll = 0
            elif key in (ord("n"), ord("x")):
                progress = 0 if key == ord("x") else course.progress + 1
                try:
                    if progress >= len(course.exercises):
                        message = "Already at the last exercise."
                    elif key == ord("n") and not teacher.current_test_passed():
                        message = "Pass the current exercise test before continuing."
                    else:
                        course.save_progress(progress)
                        await stop_teacher()
                        teacher = Teacher(
                            course.directory,
                            course.exercises[progress].test,
                            show_message,
                        )
                        task = asyncio.create_task(teacher.run())
                        scroll = 0
                        message = ""
                except (OSError, CourseError) as error:
                    message = str(error)
            else:
                scroll += terminal.scroll_delta(key)
            if key != -1:
                redraw()
            await asyncio.sleep(0.05)
    finally:
        await stop_teacher()
