import asyncio
import os
import subprocess
from pathlib import Path
from typing import Callable


class Observer:
    def __init__(self, directory: Path, command: list[str], update: Callable[[str], None]):
        self.directory = directory
        self.command = command
        self.update = update
        self.passed = False
        self.checked_snapshot = None
        self.process: asyncio.subprocess.Process | None = None

    def snapshot(self) -> dict[str, tuple[int, int, int, int]]:
        files = {}
        source = self.directory / "src"
        if not self.directory.is_dir():
            raise NotADirectoryError(f"Not a directory: {self.directory}")
        if not source.exists() and not source.is_symlink():
            return files
        if source.is_symlink() or not source.is_dir():
            raise NotADirectoryError(f"Invalid source directory: {source}")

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
                files[str(path)] = (stat.st_mode, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size)
        if source.is_symlink() or not source.is_dir():
            raise NotADirectoryError(f"Invalid source directory: {source}")
        return files

    async def check(self) -> None:
        self.passed = False
        if not self.command or not self.command[0]:
            self.update("No test configured for this exercise.")
            return
        self.update(f"Running test for {self.directory.name}...")
        try:
            self.process = await asyncio.create_subprocess_exec(
                *self.command, cwd=self.directory, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            )
            output, _ = await self.process.communicate()
            result = output.decode(errors="replace").rstrip()
            status = "passed." if self.process.returncode == 0 else f"failed: exit status {self.process.returncode}"
            self.passed = self.process.returncode == 0
            self.update(f"{result}\nTest for {self.directory.name} {status}".lstrip("\n"))
        except OSError as error:
            self.update(f"Could not run test for {self.directory.name}: {error}")
        finally:
            if self.process is not None and self.process.returncode is None:
                try:
                    self.process.kill()
                except ProcessLookupError:
                    pass
                await self.process.wait()
            self.process = None

    async def run(self) -> None:
        previous = None
        task = None
        try:
            while True:
                try:
                    current = self.snapshot()
                except OSError as error:
                    self.passed = False
                    self.checked_snapshot = None
                    if task is not None:
                        task.cancel()
                        await asyncio.gather(task, return_exceptions=True)
                        task = None
                    previous = None
                    self.update(f"Could not watch {self.directory}: {error}")
                else:
                    if current != previous:
                        self.passed = False
                        self.checked_snapshot = None
                        previous = current
                        if task is not None:
                            task.cancel()
                            await asyncio.gather(task, return_exceptions=True)
                        self.checked_snapshot = current
                        task = asyncio.create_task(self.check())
                await asyncio.sleep(0.5)
        finally:
            if task is not None:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
