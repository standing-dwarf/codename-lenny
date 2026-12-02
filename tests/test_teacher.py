import asyncio
import sys
import tempfile
import unittest
from pathlib import Path

from codename_lenny.learn.teacher import Teacher


class TeacherTests(unittest.IsolatedAsyncioTestCase):
    def test_edit_invalidates_passing_result_before_next_poll(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "src").mkdir()
            teacher = Teacher(root, [], lambda message: None)
            teacher.checked_snapshot = teacher.snapshot()
            self.assertFalse(teacher.current_test_passed())
            teacher.passed = True
            self.assertTrue(teacher.current_test_passed())
            (root / "src" / "solution.py").touch()
            self.assertFalse(teacher.current_test_passed())

    def test_snapshot_rejects_symlinked_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "src").symlink_to(root, target_is_directory=True)
            teacher = Teacher(root, [], lambda _: None)
            with self.assertRaises(NotADirectoryError):
                teacher.snapshot()

    async def test_real_commands_pass_and_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            messages = []
            teacher = Teacher(
                Path(directory), [sys.executable, "-c", "print('ok')"], messages.append
            )
            await teacher.check()
            self.assertTrue(teacher.passed)
            self.assertTrue(messages[-1].passed)
            self.assertEqual(messages[-1].output, "ok")
            self.assertTrue(
                messages[-1].message.startswith(
                    f"Test for {teacher.directory.name} passed."
                )
            )
            teacher.command = [sys.executable, "-c", "raise SystemExit(3)"]
            await teacher.check()
            self.assertFalse(teacher.passed)
            self.assertFalse(messages[-1].passed)
            self.assertIn("exit status 3", messages[-1].message)
            self.assertTrue(
                messages[-1].message.startswith(
                    f"Test for {teacher.directory.name} failed:"
                )
            )

    async def test_cancellation_stops_running_command(self):
        with tempfile.TemporaryDirectory() as directory:
            teacher = Teacher(
                Path(directory),
                [sys.executable, "-c", "import time; time.sleep(60)"],
                lambda _: None,
            )
            task = asyncio.create_task(teacher.check())
            while teacher.process is None:
                await asyncio.sleep(0.01)
            process = teacher.process
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            self.assertIsNotNone(process.returncode)

    async def test_check_callback_failure_reaches_teacher_task(self):
        with tempfile.TemporaryDirectory() as directory:

            def fail(_):
                raise RuntimeError("display failed")

            teacher = Teacher(Path(directory), [], fail)
            with self.assertRaisesRegex(RuntimeError, "display failed"):
                await teacher.run()
