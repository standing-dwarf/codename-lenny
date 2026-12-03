---
name: lenny-course
description: Create a Lenny course with many small, incremental exercises. Use when someone wants to understand existing code or learn a new topic by building it.
---

# Lenny Course

Guide the learner through rebuilding existing code or building something new. Preserve their source files and existing courses; do not install dependencies or change project configuration.

## Plan

1. Inspect the requested code and nearby tests, or choose a concrete project for a new topic. Use tools the learner has. Ask a focused question if the goal, prerequisites, or starting level are unclear.
2. Create a fresh `.lenny/<slug>/` with an empty `.progress`. Use a descriptive lowercase, hyphen-separated slug; if taken, append `-2`, `-3`, etc. Never reuse, replace, or append to an existing course.
3. Order exercises as follows:
   - **Introduction:** Explain the course and what the learner will build; say there is no coding task. Use an immediately passing check.
   - **Steps:** Use as many as needed; do not combine steps to shorten the course. Each coding exercise introduces one idea, requests one concrete change, and checks one observable result. Start with the smallest useful behavior and finish with the requested outcome. Independently give each intermediate exercise a 1/10 chance of being a stupid skit about the current topic instead of a coding task; say there is no coding task and use an immediately passing check.
   - **Final:** Instructions contain only a short congratulations message. Use an immediately passing check.

## Author

- **Layout:** Create `course.toml`, `.progress`, and shared learner files under `src/`. All exercises build on the same files; do not use per-exercise directories, `dir`, or `depends_on`. Advancing and resetting preserve source files. Put TODO comments where learners should work.
- **Manifest:** Each `[[exercises]]` entry has `instructions`, a `resources` array of useful references, and a `test` array containing an executable and literal arguments. Instructions and resources are visible by default. For coding exercises, explain the concept, why it matters, the file and change, expected behavior, and actionable hints without giving away the solution. Specify parameter and result names and types, relevant formats, constraints, and examples so learners need not infer the interface from tests.
- **Checks:** Every exercise needs a passing test to advance. Prefer native language tools over cross-language wrappers; place tests alongside learner code or elsewhere in the course. Run only the current exercise's checks, and verify selectors actually match (for example, `go test -run` can pass with no matches). Checks must be deterministic, focused, offline, and non-interactive.
- **Runtime:** Tests run from the course directory on entry and when `src/` changes, without an implicit shell. Changes outside `src/` neither trigger checks nor invalidate a pass, so all learner-editable files belong in `src/`. Checks must not create or modify files there; put artifacts elsewhere and use `-B` or equivalent to prevent Python bytecode. Do not use absolute paths, parent traversal, or symlinks.

Example manifest (adapt test paths and commands to the language):

```toml
[[exercises]]
instructions = "Introduction: Build a path utility while learning about paths. There is no coding task."
resources = ["https://docs.python.org/3/library/pathlib.html"]
test = ["python3", "-c", "pass"]

[[exercises]]
instructions = "Path parts: In src/paths.py, implement split_path(path), taking a str and returning a list[str] of path components. For example, 'a/b' produces ['a', 'b']. Use pathlib to handle the path; do not include a root as a component."
resources = ["https://docs.python.org/3/library/pathlib.html"]
test = ["python3", "-B", "tests/exercise-02.py"]

[[exercises]]
instructions = "Congratulations!"
resources = []
test = ["python3", "-c", "pass"]
```

## Verify and report

1. If the runtime is available, walk the course in a temporary copy using the same `src/` throughout. Each coding step must fail for the intended reason before completion and pass afterward; introduction, skits, and final must pass immediately. Confirm the final source still passes earlier checks. Leave authored learner files untouched.
2. Confirm only the new course was authored; it has `src/`, `course.toml`, and an empty `.progress`; every check actually runs; instructions teach and reference the concepts; and no solutions or test artifacts leaked. Report any verification not performed.
3. Report the course path, outcome, `lenny learn <slug>` command, and runtime prerequisites. Note that instructions, hints, and references are visible by default, and remind the learner to review the local, unsandboxed test commands before opening the course.
