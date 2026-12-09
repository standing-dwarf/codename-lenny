from pathlib import Path

from codename_lenny.internal.course import course_directory

INTRO_TEMPLATE = """\
---
resources: []
test: [python3, -c, pass]
---

## Introduction

Explain what the learner will build. There is no coding task.
"""

STEP_TEMPLATE = """\
---
resources: []
test: [python3, -B, tests/exercise-02.py]
---

## First step

Describe the file to edit in `src/`, expected behavior, and hints.
"""

FINAL_TEMPLATE = """\
---
resources: []
test: [python3, -c, pass]
---

## Congratulations!

You completed the course.
"""


def new(slug: str, root: Path | None = None) -> Path:
    target = course_directory(slug, root)
    if target.exists():
        raise ValueError(f"Course already exists: {target}")

    (target / "src").mkdir(parents=True)
    exercises = target / "exercises"
    exercises.mkdir()
    (exercises / "01-intro.md").write_text(INTRO_TEMPLATE, encoding="utf-8")
    (exercises / "02-first-step.md").write_text(STEP_TEMPLATE, encoding="utf-8")
    (exercises / "03-final.md").write_text(FINAL_TEMPLATE, encoding="utf-8")
    return target
