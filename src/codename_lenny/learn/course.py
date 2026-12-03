import os
import subprocess
import tempfile
import time
import tomllib
from contextlib import suppress
from pathlib import Path

from codename_lenny.learn.exercise import Exercise


class Course:
    """Load a course, manage progress, and check the current exercise."""

    def __init__(self, slug: str) -> None:
        self.directory = Path.cwd() / ".lenny" / slug
        self.exercises = self._load_exercises(self.directory / "course.toml")
        self.progress = self._load_progress(self.directory / ".progress")
        self.message = "Waiting for check..."
        self.output = ""
        self.passed: bool | None = None
        self.notice = ""
        self.checked_snapshot: dict[str, tuple[int, int, int, int]] | None = None
        self.process: subprocess.Popen | None = None
        self._test_output = None
        self.next_scan = 0.0

    @property
    def course_name(self) -> str:
        return self.directory.name

    @property
    def exercise_number(self) -> int:
        return self.progress + 1

    @property
    def exercise_count(self) -> int:
        return len(self.exercises)

    @property
    def exercise(self) -> Exercise:
        return self.exercises[self.progress]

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

    def snapshot(self) -> dict[str, tuple[int, int, int, int]]:
        """Record file metadata so we can detect edits without reading contents."""
        files = {}
        for root, dirs, names in os.walk(self.directory / "src"):
            for name in dirs + names:
                path = Path(root) / name
                try:
                    stat = path.stat()
                except FileNotFoundError:
                    continue
                files[str(path)] = (
                    stat.st_mode,
                    stat.st_mtime_ns,
                    stat.st_ctime_ns,
                    stat.st_size,
                )
        return files

    def current_test_passed(self) -> bool:
        return self.passed is True and self.snapshot() == self.checked_snapshot

    def stop(self) -> None:
        if self.process is not None:
            with suppress(ProcessLookupError):
                self.process.kill()
            self.process.wait()
            self.process = None
        if self._test_output is not None:
            self._test_output.close()
            self._test_output = None

    def _reset_test(self) -> None:
        self.stop()
        self.message = "Waiting for check..."
        self.output = ""
        self.passed = None
        self.notice = ""
        self.checked_snapshot = None
        self.next_scan = 0.0

    def next_exercise(self) -> bool:
        if not self.current_test_passed():
            self.notice = "Pass the current exercise test before continuing."
            return False
        position = self.progress + 1
        if position < len(self.exercises):
            self.save_progress(position)
            self._reset_test()
        return True

    def reset_exercise(self) -> None:
        self.save_progress(0)
        self._reset_test()

    def start(self) -> None:
        """Start the current test without blocking the interface."""
        self.stop()
        self.message = f"Running test for {self.course_name}..."
        self.output = ""
        self.passed = None
        try:
            self._test_output = tempfile.TemporaryFile()
            self.process = subprocess.Popen(
                self.exercise.test,
                cwd=self.directory,
                stdin=subprocess.DEVNULL,
                stdout=self._test_output,
                stderr=subprocess.STDOUT,
            )
        except (OSError, ValueError, IndexError) as error:
            self.stop()
            self.message = f"Could not run test for {self.course_name}: {error}"

    def poll(self) -> None:
        """Restart the test after edits and collect its result when ready."""
        now = time.monotonic()
        if now >= self.next_scan:
            self.next_scan = now + 0.5
            current_files = self.snapshot()
            if current_files != self.checked_snapshot:
                self.checked_snapshot = current_files
                self.start()
                self.notice = ""

        if self.process is not None and self.process.poll() is not None:
            self._collect_result()

    def _collect_result(self) -> None:
        assert self.process is not None
        assert self._test_output is not None
        returncode = self.process.returncode
        self._test_output.seek(0)
        self.output = self._test_output.read().decode(errors="replace").rstrip()
        self.passed = returncode == 0
        status = "passed." if self.passed else f"failed: exit status {returncode}"
        self.message = f"Test for {self.course_name} {status}"
        self.notice = ""
        self.stop()
