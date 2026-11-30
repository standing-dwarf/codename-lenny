from codename_lenny.run.course import Course
from codename_lenny.run.lenny import Lenny


def run(slug: str) -> int:
    course = Course(slug)
    return Lenny(course).run() or 0

