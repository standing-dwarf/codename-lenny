import tempfile
import unittest
from pathlib import Path

from codename_lenny.run.observer import Observer


class ObserverTests(unittest.TestCase):
    def test_edit_invalidates_passing_result_before_next_poll(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "src"
            source.mkdir()
            observer = Observer(root, [], lambda message: None)
            observer.checked_snapshot = observer.snapshot()
            self.assertFalse(observer.current_test_passed())
            observer.passed = True
            self.assertTrue(observer.current_test_passed())
            (source / "solution.py").touch()
            self.assertFalse(observer.current_test_passed())
