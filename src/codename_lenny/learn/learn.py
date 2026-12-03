import curses
import sys
import time

from codename_lenny.learn.course import Course
from codename_lenny.learn.whiteboard import Whiteboard


def learn(slug: str) -> int:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise OSError("lenny learn requires an interactive terminal")
    return curses.wrapper(_interact, slug)


def _interact(screen: curses.window, slug: str) -> int:
    course = Course(slug)
    try:
        whiteboard = Whiteboard(screen)
        while True:
            course.poll()
            whiteboard.draw(course)
            key = whiteboard.parse_key()
            if key is None:
                time.sleep(0.05)
                continue
            if key == ord("q"):
                return 0
            elif key == ord("t"):
                whiteboard.toggle_tests()
            elif key == ord("n"):
                last_exercise = course.exercise_number == course.exercise_count
                if course.next_exercise():
                    if last_exercise:
                        return 0
                    whiteboard.reset()
            elif key == ord("x"):
                course.reset_exercise()
                whiteboard.reset()
            else:
                whiteboard.scroll_key(key)
    finally:
        course.stop()
