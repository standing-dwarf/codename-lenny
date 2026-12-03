import curses
import sys
import time

from codename_lenny.learn.teacher import Teacher
from codename_lenny.learn.whiteboard import Whiteboard


def learn(slug: str) -> int:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise OSError("lenny learn requires an interactive terminal")
    return curses.wrapper(_interact, slug)


def _interact(screen: curses.window, slug: str) -> int:
    teacher = Teacher(slug)
    try:
        whiteboard = Whiteboard(screen)
        while True:
            teacher.poll()
            whiteboard.draw(teacher.lesson)
            key = whiteboard.parse_key()
            if key is None:
                time.sleep(0.05)
                continue
            if key == ord("q"):
                return 0
            elif key == ord("t"):
                whiteboard.toggle_tests()
            elif key == ord("n"):
                last_exercise = (
                    teacher.lesson.exercise_number == teacher.lesson.exercise_count
                )
                if teacher.next_exercise():
                    if last_exercise:
                        return 0
                    whiteboard.reset()
            elif key == ord("x"):
                teacher.reset_exercise()
                whiteboard.reset()
            else:
                whiteboard.scroll_key(key)
    finally:
        teacher.stop()
