import asyncio
import os
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass
class CheckResult:
    message: str
    output: str = ""
    passed: bool | None = None  # None means there is no pass or fail result yet.


class Teacher:
    """Watch the learner's files and run the current exercise's test."""

    def __init__(
        self, directory: Path, command: list[str], update: Callable[[CheckResult], None]
    ) -> None:
        self.directory = directory
        self.command = command
        self.update = update
        self.passed = False
        self.checked_snapshot = None
        self.process: asyncio.subprocess.Process | None = None

    def current_test_passed(self) -> bool:
        return self.passed and self.snapshot() == self.checked_snapshot

    def snapshot(self) -> dict[str, tuple[int, int, int, int]]:
        """Record file metadata so we can detect edits without reading file contents."""
        source = self.directory / "src"
        if not self.directory.is_dir():
            raise NotADirectoryError(f"Not a directory: {self.directory}")
        if not source.exists() and not source.is_symlink():
            return {}
        self._validate_source(source)
        files = self._scan_source(source)
        self._validate_source(source)
        return files

    @staticmethod
    def _validate_source(source: Path) -> None:
        if source.is_symlink() or not source.is_dir():
            raise NotADirectoryError(f"Invalid source directory: {source}")

    @staticmethod
    def _scan_source(source: Path) -> dict[str, tuple[int, int, int, int]]:
        files = {}

        def fail(error: OSError) -> None:
            raise error

        # shortcut: polling can miss changes between scans; use native events if needed.
        for root, dirs, names in os.walk(source, onerror=fail):
            for name in dirs + names:
                path = Path(root) / name
                try:
                    stat = path.lstat()
                except FileNotFoundError:
                    continue
                files[str(path)] = (
                    stat.st_mode,
                    stat.st_mtime_ns,
                    stat.st_ctime_ns,
                    stat.st_size,
                )
        return files

    async def check(self) -> None:
        """Run the test once and send its output to the terminal."""
        self.passed = False
        if not self.command or not self.command[0]:
            self.update(CheckResult("No test configured for this exercise."))
            return
        self.update(CheckResult(f"Running test for {self.directory.name}..."))
        try:
            self.process = await asyncio.create_subprocess_exec(
                *self.command,
                cwd=self.directory,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            output, _ = await self.process.communicate()
            self._report_result(output, await self.process.wait())
        except OSError as error:
            self.update(
                CheckResult(f"Could not run test for {self.directory.name}: {error}")
            )
        finally:
            await self._stop_process()

    def _report_result(self, output: bytes, returncode: int) -> None:
        self.passed = returncode == 0
        status = "passed." if self.passed else f"failed: exit status {returncode}"
        text = output.decode(errors="replace").rstrip()
        self.update(
            CheckResult(f"Test for {self.directory.name} {status}", text, self.passed)
        )

    async def _stop_process(self) -> None:
        if self.process is not None and self.process.returncode is None:
            try:
                self.process.kill()
            except ProcessLookupError:
                pass
            await self.process.wait()
        self.process = None

    @staticmethod
    async def _cancel_check(task: asyncio.Task | None) -> None:
        if task is not None:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def run(self) -> None:
        """Poll src/ and restart the test whenever its files change."""
        check_task = None
        try:
            while True:
                if check_task is not None and check_task.done():
                    check_task.result()
                try:
                    current_files = self.snapshot()
                except OSError as error:
                    self.passed = False
                    self.checked_snapshot = None
                    await self._cancel_check(check_task)
                    check_task = None
                    self.update(
                        CheckResult(f"Could not watch {self.directory}: {error}")
                    )
                else:
                    if current_files != self.checked_snapshot:
                        self.passed = False
                        await self._cancel_check(check_task)
                        self.checked_snapshot = current_files
                        check_task = asyncio.create_task(self.check())
                await asyncio.sleep(0.5)
        finally:
            await self._cancel_check(check_task)
