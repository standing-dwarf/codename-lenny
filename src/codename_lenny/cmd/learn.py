import sys

from codename_dolly.app import require_tty

from codename_lenny.internal.course import Course
from codename_lenny.internal.whiteboard import Whiteboard


def learn(slug: str) -> int:
    require_tty("lenny learn", stdin=sys.stdin, stdout=sys.stdout)
    course = Course(slug)
    try:
        Whiteboard(course).run()
    finally:
        course.stop()
    return 0
