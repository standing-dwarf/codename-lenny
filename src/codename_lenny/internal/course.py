import os
import subprocess
import tempfile
import time
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path

import yaml


def course_directory(slug: str, root: Path | None = None) -> Path:
    if (
        not slug.strip()
        or slug in {".", ".."}
        or "/" in slug
        or "\\" in slug
        or "\x00" in slug
        or Path(slug).parts != (slug,)
    ):
        raise ValueError(f"Invalid course slug: {slug!r}")
    base = Path.cwd() if root is None else root
    return base / ".lenny" / slug


@dataclass
class Exercise:
    instructions: str = ""
    resources: list[str] = field(default_factory=list)
    test: list[str] = field(default_factory=list)


class Course:
    """Load a course, manage progress, and check the current exercise."""

    def __init__(self, slug: str) -> None:
        self.directory = course_directory(slug)
        self.exercises = self._load_exercises(self.directory / "exercises")
        self.index = 0
        self.message = "Waiting for check..."
        self.output = ""
        self.passed: bool | None = None
        self.notice = ""
        self.checked_snapshot: dict[str, tuple[int, int, int, int]] | None = None
        self.process: subprocess.Popen | None = None
        self._test_output = None
        self.next_scan = 0.0

    @property
    def name(self) -> str:
        return self.directory.name

    @property
    def exercise_number(self) -> int:
        return self.index + 1

    @property
    def exercise_count(self) -> int:
        return len(self.exercises)

    @property
    def is_last_exercise(self) -> bool:
        return self.index == len(self.exercises) - 1

    @property
    def exercise(self) -> Exercise:
        return self.exercises[self.index]

    @staticmethod
    def _string_list(value: object, label: str) -> list[str]:
        if not isinstance(value, list) or not all(
            isinstance(item, str) for item in value
        ):
            raise ValueError(f"{label} must be a list of strings")
        return [item for item in value if isinstance(item, str)]

    @staticmethod
    def _parse_exercise(path: Path) -> Exercise:
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines(keepends=True)
        metadata: dict[str, object] = {}
        body = text

        if lines and lines[0].rstrip("\r\n") == "---":
            closing = next(
                (i for i in range(1, len(lines)) if lines[i].rstrip("\r\n") == "---"),
                None,
            )
            if closing is None:
                raise ValueError(f"{path}: unterminated YAML frontmatter")
            raw_frontmatter = "".join(lines[1:closing])
            try:
                loaded = yaml.safe_load(raw_frontmatter)
            except yaml.YAMLError as error:
                raise ValueError(f"{path}: invalid YAML frontmatter: {error}") from None
            if loaded is None:
                metadata = {}
            elif isinstance(loaded, dict):
                metadata = loaded
            else:
                raise ValueError(f"{path}: frontmatter must be a mapping")
            body = "".join(lines[closing + 1 :])

        raw_resources = metadata.get("resources", [])
        if raw_resources is None:
            raw_resources = []
        resources = Course._string_list(raw_resources, f"{path}: 'resources'")

        raw_test = metadata.get("test", [])
        if raw_test is None:
            raw_test = []
        test = Course._string_list(raw_test, f"{path}: 'test'")

        return Exercise(instructions=body.strip(), resources=resources, test=test)

    @staticmethod
    def _load_exercises(directory: Path) -> list[Exercise]:
        if not directory.is_dir():
            raise ValueError(f"{directory}: missing 'exercises' directory")
        paths = sorted(path for path in directory.glob("*.md") if path.is_file())
        if not paths:
            raise ValueError(
                f"{directory}: 'exercises' must contain at least one exercise"
            )
        return [Course._parse_exercise(path) for path in paths]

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
        position = self.index + 1
        if position < len(self.exercises):
            self.index = position
            self._reset_test()
        return True

    def start(self) -> None:
        """Start the current test without blocking the interface."""
        self.stop()
        self.message = f"Running test for {self.name}..."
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
            self.passed = False
            self.message = f"Could not run test for {self.name}: {error}"

    def poll(self) -> bool:
        """Restart the test after edits and collect its result when ready."""
        changed = False
        now = time.monotonic()
        if now >= self.next_scan:
            self.next_scan = now + 0.5
            current_files = self.snapshot()
            if current_files != self.checked_snapshot:
                self.checked_snapshot = current_files
                self.start()
                self.notice = ""
                changed = True

        if self.process is not None and self.process.poll() is not None:
            self._collect_result()
            changed = True

        return changed

    def _collect_result(self) -> None:
        assert self.process is not None
        assert self._test_output is not None
        returncode = self.process.returncode
        self._test_output.seek(0)
        self.output = self._test_output.read().decode(errors="replace").rstrip()
        self.passed = returncode == 0
        status = "passed." if self.passed else f"failed: exit status {returncode}"
        self.message = f"Test for {self.name} {status}"
        self.notice = ""
        self.stop()
