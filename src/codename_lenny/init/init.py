import shutil
from pathlib import Path

SKILL = """\
---
name: lenny-create
description: Create a Lenny course with many small, incremental exercises. Use when someone wants to understand existing code or learn a new topic by building it.
---

# Create a Lenny course

Guide the learner through rebuilding a piece of existing code or building something new. Preserve their source files and existing courses.

## Plan the course

1. Inspect the requested code and nearby tests, or pick a concrete project for a new topic. Use tools the learner has. If the goal, prerequisites, or starting level are unclear, ask a focused question. Don't install dependencies or change project configuration.
2. Create a new `.lenny/<slug>/` for every invocation, with an empty `progress` file inside it. Use a descriptive lowercase single-hyphen slug like `companion-python`. If that path exists, try `companion-python-2`, then `-3`, and so on. Create the directory without reusing an existing path. Never replace or append to another course.
3. Plan as many small ordered steps as the topic needs. Don't cap the count or combine steps to shorten the course. Each coding exercise should introduce one idea, ask for one concrete change, and verify one observable result. Start with the smallest useful behavior; finish with the requested prototype or learning outcome.

## Write the exercises

Create the course with shared learner files in `src/`, a `course.toml`, and an empty `progress` file. All exercises build on the same `src/`; do not create per-exercise directories or use `dir` or `depends_on`. Choose test locations and tools appropriate to the language: tests may live alongside learner code or elsewhere in the course. Prefer the language's native test tools over wrappers in another language, without adding dependencies or changing project configuration. Select only the current exercise's checks; future exercises must not block earlier ones. Verify the selector actually runs those checks: some runners, including `go test -run`, can succeed when nothing matches. In each `[[exercises]]` entry set `instructions` to a short lesson and actionable hints, `resources` to an array of useful references, and `test` to an array containing the executable and literal arguments for that exercise's check command. Instructions and resources are visible by default. Explain the concept, why it matters, and the observable behavior without giving away the solution. Put TODO comments in starter files where the learner should work.

Example manifest (the test layout and command depend on the language):

```toml
[[exercises]]
instructions = "Split a path into parts."
resources = ["https://docs.python.org/3/library/pathlib.html"]
test = ["python3", "-B", "tests/exercise-00.py"]

[[exercises]]
instructions = "Build on the previous step."
test = ["python3", "-B", "tests/exercise-01.py"]
```

Tests run with the course folder as their working directory on entry and whenever anything inside `src/` changes; no shell runs implicitly. Changes outside `src/` do not trigger checks or invalidate a pass, so all learner-editable files must be inside `src/`. A passing test is required to advance, so every exercise needs a test. Make checks deterministic, focused, offline, and non-interactive. Checks must not modify or create files in `src/`, or they can trigger repeatedly; put build artifacts elsewhere. For Python checks use `-B` or otherwise prevent bytecode there. Advancing and resetting preserve shared source files; nothing is copied or reset. Do not use absolute paths, parent traversal, or symlinks.

## Verify and report

1. Walk the course in a temporary copy if the required runtime is available, building each step in the same `src/`. Check that each step fails for the intended reason before it is completed, then passes; ensure the final source still satisfies earlier checks. Leave the authored learner files untouched.
2. Confirm only the new course directory was authored, it contains `src/`, `course.toml` and an empty `progress` file, every exercise has a check that actually runs, instructions teach their concepts and point to relevant references, and no solutions or test artifacts leaked. Report any verification you couldn't do.
3. Give the course path, what the learner will build, how to run `lenny learn <slug>`, and that instructions, hints, and references are visible by default. Mention any runtime prerequisites and remind them to review the local, unsandboxed test commands before opening the course.
"""


def init(directory: Path) -> None:

    lenny = directory / ".lenny"
    lenny.mkdir(exist_ok=True)

    skills = directory / ".agents" / "skills"
    skills.mkdir(parents=True, exist_ok=True)

    lenny_create = skills / "lenny-create"
    if lenny_create.is_symlink() or lenny_create.is_file():
        lenny_create.unlink()
    elif lenny_create.exists():
        shutil.rmtree(lenny_create)
    lenny_create.mkdir()

    skill = lenny_create / "SKILL.md"
    skill.write_text(SKILL, encoding="utf-8")
