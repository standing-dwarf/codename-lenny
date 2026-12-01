import os
import tempfile
import tomllib
from pathlib import Path

from codename_lenny.learn.exercise import Exercise


class CourseError(ValueError):
    pass


class Course:
    def __init__(self, slug: str) -> None:
        if slug in ("", ".", "..") or "/" in slug or "\\" in slug:
            raise CourseError("slug must be a single directory name")
        self.directory = Path.cwd() / ".lenny" / slug
        self.exercises = self._load_exercises(self.directory / "course.toml")
        self.progress = self._load_progress(
            self.directory / "progress", len(self.exercises)
        )

    @staticmethod
    def _parse_exercise(entry: object) -> Exercise:
        if not isinstance(entry, dict):
            raise CourseError("exercise must be a TOML table")
        fields = {}
        for key, value in entry.items():
            if key in ("dir", "depends_on"):
                raise CourseError(
                    "legacy exercise folders are no longer supported; migrate the course to shared src/ and tests/"
                )
            if key == "instructions":
                if not isinstance(value, str):
                    raise CourseError(f"exercise {key} must be a string")
            elif key in ("resources", "test"):
                if not isinstance(value, list) or not all(
                    isinstance(item, str) for item in value
                ):
                    raise CourseError(f"exercise {key} must be a list of strings")
            else:
                continue
            fields[key] = value
        return Exercise(**fields)

    @staticmethod
    def _load_exercises(path: Path) -> list[Exercise]:
        with path.open("rb") as file:
            try:
                entries = tomllib.load(file).get("exercises")
            except tomllib.TOMLDecodeError as error:
                raise CourseError(str(error)) from error
        if not isinstance(entries, list) or not entries:
            raise CourseError("course has no exercises")
        return [Course._parse_exercise(entry) for entry in entries]

    @staticmethod
    def _load_progress(path: Path, exercise_count: int) -> int:
        try:
            text = path.read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            return 0
        try:
            progress = int(text or "0")
        except ValueError:
            raise CourseError(f"invalid course progress: {text!r}") from None
        if not 0 <= progress < exercise_count:
            raise CourseError(f"invalid course progress: {text!r}")
        return progress

    def save_progress(self, progress: int) -> None:
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.directory,
                prefix=".progress-",
                delete=False,
            ) as file:
                temporary = Path(file.name)
                file.write(f"{progress}\n")
            os.replace(temporary, self.directory / "progress")
            self.progress = progress
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
