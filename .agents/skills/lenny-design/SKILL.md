---
name: lenny-design
description: Review and rethink software design in the style of Lenny. Focus on human comprehension, radical simplicity, natural domain concepts, meaningful names, and code that tells a story.
---

# Lenny Design

Design software that feels obvious to read.

The goal is not technically cleaner code. The goal is code that a human can understand almost immediately, whose structure feels natural, and whose implementation does not obscure its purpose.

Produce a design review or implementation proposal. Do not change files unless separately asked.

## Read the code as a human

Read the directory structure, entry points, major concepts, public interfaces, and main execution flow before examining implementation details.

Experience the code as a developer encountering it for the first time.

Notice where you have to stop and think:

- What is this thing?
- Why does it exist?
- What is actually happening?
- Where does this behavior belong?
- Why do I need to know about this?
- Why is something simple expressed through so many concepts?

Identify the underlying design decisions responsible for this friction.

Unnecessary cognitive effort is the primary design defect. Do not confuse code that is technically correct, consistent, or well-organized with code that is easy to understand.

## Think from the outside in

Review the design in this order:

1. Mental model and vocabulary.
2. Modules, classes, and their relationships.
3. Main execution flow.
4. Ownership and public interfaces.
5. Local implementation.

Higher-level problems take precedence.

If a class should not exist, do not review its methods. If a module has the wrong responsibility, do not improve its internals. If the conceptual model is wrong, do not polish the implementation.

Do not descend into details merely to produce findings.

## Rediscover the domain

Forget the existing implementation and its vocabulary.

Describe what the software does in ordinary language, without using its existing module, class, or method names.

Imagine the activity happening without software. What things exist? Who does what? What does each thing know? What happens naturally, and in what order?

Find a vocabulary and structure that express this activity directly.

A teacher teaches a lesson. A course contains exercises and owns progress. A whiteboard displays the lesson.

Prefer concepts that a person familiar with the activity would recognize without an explanation.

Do not force a metaphor. Ordinary functions, data, and platform concepts are appropriate when they express the job more naturally.

## Challenge the entire structure

The existing directory structure, modules, classes, interfaces, names, and responsibilities are all design decisions under review.

None deserves to survive merely because it already exists.

Imagine the simplest complete implementation you would write today. Develop its vocabulary and structure independently before comparing it with the existing design.

Ask what can disappear entirely, what can become one thing, what belongs somewhere else, and what should be called something different.

Names are fundamental design decisions. A good name reveals what a thing is, why it exists, and what belongs inside it.

Do not preserve misleading names for convenience. Do not merely rename machinery using domain vocabulary. Change the model when the model is wrong.

Preserve required behavior, not incidental implementation decisions. Inspect requirements, callers, and tests. Preserve security, trust-boundary validation, data integrity, and necessary cleanup.

## Make the code tell a story

The main flow should read like an ordinary description of the activity.

Use direct, meaningful actions in their natural order. Hide necessary technical mechanics behind concepts that naturally own them.

Prefer explicit code, direct calls, ordinary conditions, and simple words.

Give each concept a cohesive responsibility. Give data one source of truth. Derive values rather than synchronizing copies. Pass things the information they need rather than something they must interrogate.

Use the smallest complete implementation. Delete before adding. Reuse existing code and platform features where appropriate.

The reader should not have to reconstruct the domain from implementation machinery.

## Demonstrate the design

Do not merely describe how the code could be improved. Show what the ideal code would feel like to read.

For architectural reviews, sketch:

- The proposed module structure.
- The major concepts and their natural responsibilities.
- The main execution flow.
- Important public interfaces.

Use small, readable pseudocode sketches, not full implementations.

Read the proposed design again as a human. If it still requires substantial explanation, reconsider it.

## Reference example

A learning application originally coordinates exercise selection, asynchronous teacher tasks, result callbacks, notices, scroll state, and terminal redraws in its main loop.

The problem is not that the loop is long. The problem is that the reader must understand the machinery of running a lesson before understanding the lesson itself.

A more natural design models the activity directly:

```python
teacher = Teacher(slug)

try:
    whiteboard = Whiteboard(screen)

    while True:
        teacher.poll()
        whiteboard.draw(teacher.lesson)
        key = whiteboard.parse_key()

        if key == ord("q"):
            return 0
        elif key == ord("n"):
            teacher.next_exercise()
        elif key == ord("x"):
            teacher.reset_exercise()
finally:
    teacher.stop()
```

This is an illustrative sketch, not the complete implementation.

The teacher owns teaching. The lesson represents what is being taught. The course owns progress. The whiteboard owns presentation.

The module structure reflects these concepts:

```text
learn/
    learn.py
    teacher.py
    lesson.py
    course.py
    whiteboard.py
```

The important improvement is the mental model. The removal of callbacks, external presentation state, and per-exercise task coordination follows from that model.

Do not reproduce these particular concepts in unrelated domains. Reproduce the quality of the transformation.

## Output

Be concise, specific, and opinionated.

**What feels wrong:** Explain the most significant friction a human experiences reading the code. Ground it in specific names, structures, relationships, and flows.

**A better mental model:** Describe the activity and the natural concepts that should represent it.

**The design:** Show the proposed structure, vocabulary, ownership, and main flow. Make the improvement visible in the code itself.

**Changes:** Give a short, ordered plan with concrete files, removals, renames, responsibility changes, affected callers, and focused verification.

Mention behavioral changes or risks requiring approval.

Prefer one fundamental design insight over a dozen technically valid observations. Recommend one coherent design.

Omit marginal findings, generic best practices, and improvements that do not materially change the experience of understanding the code.

If the existing design is already natural and clear, say so. Do not manufacture a redesign.