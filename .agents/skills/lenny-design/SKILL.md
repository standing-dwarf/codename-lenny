---
name: lenny-design
description: Review existing code or design new code around essential functionality, clear ownership, and a simple domain model. Use when asked to improve an existing design or plan new implementation in the style of Lenny.
---

# Lenny Design

Produce a short, actionable review or implementation plan. Do not implement it or change files unless separately asked. The principles below include examples from Lenny's own source code; apply them to the task, not as a checklist of features to add.

## Principles

- **Extreme simplicity:** Solve the core job with the smallest complete solution. Delete before adding; reuse existing code and platform features. Remove unnecessary features, exceptions, defensive handling, abstractions, and compatibility code, while preserving requirements, trust-boundary validation, security, data integrity, and cleanup.
  - *Example:* `Course.save_progress` uses `tempfile` and `os.replace` to save progress atomically and cleans up the temporary file (`learn/course.py`).
- **Code tells a story:** The main flow should read like a sequence of meaningful domain actions, without tracing machinery or library details. Use simple words, small steps, and direct names, conditions, and calls; prefer explicit code over cleverness or indirection.
  - *Example:* `_interact` polls the teacher, draws the lesson, and handles the learner's input in a loop, then stops the teacher in `finally` (`learn/learn.py`). Consider how to make the flow more direct rather than copying all its machinery.
- **Skeumorphism:** Model concepts and actions people already understand, using their language. A teacher runs a lesson; a whiteboard displays it. Do not force a metaphor.
  - *Example:* `Teacher` manages exercise checks and transitions, while `Whiteboard` draws the lesson (`learn/teacher.py`, `learn/whiteboard.py`).
- **Cohesion and ownership:** Favor objects that own the data and behavior of real domain concepts. Give data one source of truth and derive values rather than synchronizing copies. Give components the information they need, not a controller or service to interrogate; group data for a real concept, not merely to shorten a parameter list. Use functions or language conventions when classes add ceremony; avoid patterns or inheritance for their own sake.
  - *Example:* `Course` owns progress, `Lesson.exercise_number` derives its value from that progress, and `Whiteboard.draw` receives the lesson rather than the teacher (`learn/course.py`, `learn/lesson.py`, `learn/whiteboard.py`).
- **Developer experience:** Make code easy to discover, understand, use, and change. Keep related definitions together, contain platform mechanics, and organize names and modules around cohesive responsibilities. Rename, move, split, or merge only when it improves clarity; weigh convenience against indirection.
  - *Example:* `Whiteboard` keeps terminal drawing, input parsing, and scrolling together, separate from the teacher's test-running logic (`learn/whiteboard.py`, `learn/teacher.py`).

## Output

Give concise pointers, not code changes. Ground reviews in existing code and prioritize actionable findings; describe new designs as proposals, not existing implementations.

- **Core job:** One sentence.
- **Model and flow:** Concepts, ownership, and actions; add a tiny sketch only if useful.
- **Plan:** Ordered changes with file paths, removals, affected callers, and useful renames or module refactorings. For new code, include files, key interfaces, and integration points.
- **Verify:** Focused tests and commands; behavior changes or risks needing approval.
- **Open questions:** Only genuine blockers; otherwise omit.
