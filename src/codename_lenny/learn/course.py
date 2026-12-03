import os
import tempfile
import tomllib
from pathlib import Path

from codename_lenny.learn.exercise import Exercise


class Course:
    def __init__(self, slug: str) -> None:
        self.directory = Path.cwd() / ".lenny" / slug
        self.exercises = self._load_exercises(self.directory / "course.toml")
        self.progress = self._load_progress(self.directory / ".progress")

    @staticmethod
    def _load_exercises(path: Path) -> list[Exercise]:
        with path.open("rb") as file:
            entries = tomllib.load(file)["exercises"]
        return [
            Exercise(
                **{
                    key: entry[key]
                    for key in ("instructions", "resources", "test")
                    if key in entry
                }
            )
            for entry in entries
        ]

    @staticmethod
    def _load_progress(path: Path) -> int:
        try:
            text = path.read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            return 0
        return int(text or "0")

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
            os.replace(temporary, self.directory / ".progress")
            self.progress = progress
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
