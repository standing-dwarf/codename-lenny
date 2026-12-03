import os
import subprocess
import tempfile
import time
from contextlib import suppress
from pathlib import Path

from codename_lenny.learn.course import Course
from codename_lenny.learn.lesson import Lesson


class Teacher:
    """Manage course progress and run the current exercise's test."""

    def __init__(self, slug: str) -> None:
        self.course = Course(slug)
        self.lesson = Lesson(self.course)
        self.checked_snapshot = None
        self.process: subprocess.Popen | None = None
        self.output = None
        self.next_scan = 0.0

    def snapshot(self) -> dict[str, tuple[int, int, int, int]]:
        """Record file metadata so we can detect edits without reading file contents."""
        files = {}
        for root, dirs, names in os.walk(self.course.directory / "src"):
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
        return self.lesson.passed is True and self.snapshot() == self.checked_snapshot

    def stop(self) -> None:
        if self.process is not None:
            with suppress(ProcessLookupError):
                self.process.kill()
            self.process.wait()
            self.process = None
        if self.output is not None:
            self.output.close()
            self.output = None

    def _reset_test(self) -> None:
        self.stop()
        self.lesson = Lesson(self.course)
        self.checked_snapshot = None
        self.next_scan = 0.0

    def next_exercise(self) -> bool:
        position = self.course.progress + 1
        if position >= len(self.course.exercises):
            self.lesson.notice = "Already at the last exercise."
            return False
        if not self.current_test_passed():
            self.lesson.notice = "Pass the current exercise test before continuing."
            return False
        self.course.save_progress(position)
        self._reset_test()
        return True

    def reset_exercise(self) -> None:
        self.course.save_progress(0)
        self._reset_test()

    def start(self) -> None:
        """Start the current test without blocking the interface."""
        self.stop()
        self.lesson.message = f"Running test for {self.course.directory.name}..."
        self.lesson.output = ""
        self.lesson.passed = None
        try:
            self.output = tempfile.TemporaryFile()
            self.process = subprocess.Popen(
                self.lesson.exercise.test,
                cwd=self.course.directory,
                stdin=subprocess.DEVNULL,
                stdout=self.output,
                stderr=subprocess.STDOUT,
            )
        except (OSError, ValueError, IndexError) as error:
            self.stop()
            self.lesson.message = (
                f"Could not run test for {self.course.directory.name}: {error}"
            )

    def poll(self) -> None:
        """Restart the test after edits and collect its result when ready."""
        now = time.monotonic()
        if now >= self.next_scan:
            self.next_scan = now + 0.5
            current_files = self.snapshot()
            if current_files != self.checked_snapshot:
                self.checked_snapshot = current_files
                self.start()
                self.lesson.notice = ""

        if self.process is not None and self.process.poll() is not None:
            self._collect_result()

    def _collect_result(self) -> None:
        assert self.process is not None
        assert self.output is not None
        returncode = self.process.returncode
        self.output.seek(0)
        self.lesson.output = self.output.read().decode(errors="replace").rstrip()
        self.lesson.passed = returncode == 0
        status = (
            "passed." if self.lesson.passed else f"failed: exit status {returncode}"
        )
        self.lesson.message = f"Test for {self.course.directory.name} {status}"
        self.lesson.notice = ""
        self.stop()
