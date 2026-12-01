import unittest
from unittest.mock import patch

from codename_lenny import main


class CliTests(unittest.TestCase):
    def test_learn_runs_course(self):
        with patch("codename_lenny.learn_course", return_value=0) as learn:
            self.assertEqual(main(["learn", "example"]), 0)
        learn.assert_called_once_with("example")
