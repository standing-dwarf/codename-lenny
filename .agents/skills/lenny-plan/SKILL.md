---
name: lenny-plan
description: Review existing code or plan new code, refactoring, or simplification around essential functionality and a clear object-oriented domain model. Use when asked to review a design, plan code generation, rethink a design, or simplify code in the style of Lenny.
---

# Lenny Plan

Produce a short, actionable review or implementation plan; do not implement it or change files unless the user separately asks. Apply this manifesto to the task, whether reviewing existing code or planning code to generate, not as a checklist of features to add.

## Manifesto

- **Simple code.** Prefer the smallest complete solution. Delete before adding. Reuse existing code and platform features before adding dependencies or abstractions.
- **Skeuomorphism.** Model the concepts and actions people already understand. A teacher runs a lesson; a whiteboard displays it. Use the user's language; do not force a metaphor.
- **Readable flow.** The main path should tell the story without making the reader trace through machinery or library-specific details.
- **Understandable without comments.** Aim for code so clear that a five-year-old could follow its story. Use simple words, small steps, and obvious names; make the code explain itself rather than relying on comments. Preserve comments when they communicate necessary context the code cannot express, such as a non-obvious constraint or rationale.
- **Developer experience.** Make the code easy to discover, understand, use, and change. Keep related definitions together, use names that reveal their meaning, and contain platform or library mechanics. Prefer a little explicit code over a shorter design that forces readers to connect distant pieces; consider the tradeoff between convenience and additional indirection.
- **Object-oriented domain model.** Favor cohesive objects that represent real domain concepts and own their data and behavior. Use straightforward functions or existing language conventions when a class would add ceremony without clarifying ownership; do not introduce inheritance or patterns for their own sake.
- **Clear ownership.** Give data one source of truth. Put behavior with its owner; derive values instead of keeping copies synchronized.
- **Names and modules.** Name classes for the concepts they represent and organize modules around cohesive responsibilities. Suggest class renames, moves, splits, or merges when they make the domain and code easier to understand; avoid churn that adds no clarity.
- **Honest boundaries.** Give a component the information it needs, not a controller or service it must interrogate. Group data when the group represents a real concept, not merely to shorten a parameter list.
- **Explicit over clever.** Use direct names, conditions, and calls instead of indirection or compact tricks.
- **Essential functionality only.** Identify the core job and implement it directly. Remove unnecessary features, exceptions, defensive handling, abstractions, and compatibility code. Keep what the core job and explicit requirements need, including validation at trust boundaries, security, and safeguards against data loss.

## Reference: Lenny

Lenny is installed locally. Find its package without importing it in the current Python environment, which might belong to the project being planned:

```sh
command -v lenny
head -n 1 "$(command -v lenny)"
```

If the first line names a Python interpreter, use that interpreter to locate the package without executing `codename_lenny/__init__.py`:

```sh
/path/from/shebang -c 'import importlib.machinery as m; print(m.PathFinder.find_spec("codename_lenny").submodule_search_locations[0])'
```

Otherwise, locate the installed package or its checkout using the environment's tool manager. Read only the relevant source files beneath that package:

- **Readable flow and essential functionality:** `learn/learn.py` orchestrates the learning interaction and cleans up the teacher. Consider how the flow could be made direct, rather than copying all its current machinery.
- **Skeuomorphism and ownership:** `learn/course.py`, `learn/exercise.py`, and `learn/teacher.py` represent the course, exercises, and teacher. The course owns its progress and directory; the teacher manages checks and transitions.
- **Domain data and boundaries:** when available, `learn/lesson.py` represents the current lesson and derives course position from course progress; `learn/whiteboard.py` draws the lesson without receiving a teacher. Older versions may instead have `learn/terminal.py` and no lesson model.
- **Required safeguards:** `learn/course.py` saves progress with a temporary file and atomic replacement; `learn/learn.py` arranges cleanup of test activity.

These are concrete points to inspect, not a template or proof that the installed version is ideal. Versions differ: verify each example against the actual source, and do not claim absent files or behavior exist. If Lenny cannot be located, say so and plan from the target code; do not invent examples.

## Plan the work

1. Read the request and relevant existing code: entry points, callers, models, tests, configuration, and persistence or external boundaries. For new code, inspect the surrounding project and conventions rather than assuming an implementation exists. Identify the core job, the flow, and what users actually need.
2. When reviewing existing code, identify unnecessary behavior, duplicated state, confusing ownership, and accidental complexity. Look for code that needs comments to explain what it does, and plan to make it self-explanatory instead. Consider the developer experience of reading and changing the code: what must a developer find, understand, and keep in sync to make a common change? Ask focused questions only when a missing decision affects the core job or removing behavior; otherwise state reasonable assumptions.
3. Choose the simplest model and flow that fit the user's domain, favoring cohesive objects. Explain ownership and key actions in plain language. Evaluate class names and module boundaries: recommend specific renames or module moves, splits, or merges where useful, with reasons and affected references. For subjective or consequential choices, present the recommended option and tradeoff rather than assuming consent.
4. Identify what can be deleted or simplified and what must remain: explicit requirements, trust-boundary validation, security, data integrity, and cleanup. Flag any user-visible or data-destructive changes for approval. For new code, distinguish required behavior from unnecessary speculative features.
5. Cover every affected caller, test, fixture, configuration, and interface. For code generation, give enough detail about proposed files, classes, responsibilities, interfaces, and integration points for implementation without inventing requirements. Specify focused checks for the core flow, meaningful transitions, failure paths, and cleanup. Do not prescribe tests or architecture unrelated to the change.

## Output

Give concise pointers, not code changes. For a review, ground findings in the existing code and prioritize actionable recommendations. For code generation, describe the intended design and implementation steps without implying the code already exists.

- **Core job:** one sentence describing the essential outcome.
- **Model and flow:** the concepts, proposed classes and ownership, and a short sequence of actions; include a tiny sketch only if it clarifies.
- **Plan:** ordered, concrete changes with target file paths, including useful class renames and module refactorings, what to remove, and affected callers. For new code, identify files to create, key interfaces, and integration points.
- **Verify:** focused tests and commands, plus any behavior changes or risks needing approval.
- **Open questions:** only decisions that genuinely block the plan; otherwise omit.
