from dataclasses import dataclass

from codename_lenny.learn.course import Course
from codename_lenny.learn.exercise import Exercise


@dataclass
class Lesson:
    """The current exercise and its feedback, backed by course progress."""

    course: Course
    message: str = "Waiting for check..."
    output: str = ""
    passed: bool | None = None
    notice: str = ""

    @property
    def course_name(self) -> str:
        return self.course.directory.name

    @property
    def exercise_number(self) -> int:
        return self.course.progress + 1

    @property
    def exercise_count(self) -> int:
        return len(self.course.exercises)

    @property
    def exercise(self) -> Exercise:
        return self.course.exercises[self.course.progress]
