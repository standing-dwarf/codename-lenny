import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from codename_lenny.init.init import init


class InitTests(unittest.TestCase):
    def test_installs_all_skills_and_replaces_previous_copies(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            sources = root / "source"
            project = root / "project"
            project.mkdir()
            skills = project / ".agents" / "skills"
            for name in ("lenny-course", "lenny-design", "lenny-understand"):
                source = sources / name
                (source / "references").mkdir(parents=True)
                (source / "SKILL.md").write_text(name, encoding="utf-8")
                (source / "references" / "guide.md").write_text(
                    "guide", encoding="utf-8"
                )
                destination = skills / name
                destination.mkdir(parents=True)
                (destination / "old.txt").write_text("old", encoding="utf-8")
            other_skill = skills / "other"
            other_skill.mkdir()

            with patch("codename_lenny.init.init.SKILLS", sources):
                init(project)

            self.assertTrue((project / ".lenny").is_dir())
            for name in ("lenny-course", "lenny-design", "lenny-understand"):
                destination = skills / name
                self.assertEqual((destination / "SKILL.md").read_text(), name)
                self.assertEqual(
                    (destination / "references" / "guide.md").read_text(), "guide"
                )
                self.assertFalse((destination / "old.txt").exists())
            self.assertTrue(other_skill.is_dir())

    def test_init_in_source_project_preserves_skills(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary)
            sources = project / ".agents" / "skills"
            for name in ("lenny-course", "lenny-design", "lenny-understand"):
                source = sources / name
                source.mkdir(parents=True)
                (source / "SKILL.md").write_text(name, encoding="utf-8")
            with patch("codename_lenny.init.init.SKILLS", sources):
                init(project)
            for name in ("lenny-course", "lenny-design", "lenny-understand"):
                self.assertEqual((sources / name / "SKILL.md").read_text(), name)
