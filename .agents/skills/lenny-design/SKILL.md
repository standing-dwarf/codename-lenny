---
name: lenny-design
description: Design radically simple software around natural domain concepts, meaningful vocabulary, clear ownership, and minimal conceptual entropy.
---

# Design

Design software that feels obvious to read.

Minimize conceptual entropy: the knowledge a developer must acquire beyond their existing knowledge of the domain to understand, navigate, and change the software.

Simplicity, skeuomorphism, naming, cohesion, and ownership are means of achieving this objective, not independent goals.

Work from the supplied problem description. When redesigning existing software, do not inspect the existing implementation.

## Principles

### Extreme simplicity

Find the smallest complete solution.

Question whether each concept, responsibility, and mechanism needs to exist at all.

Eliminate problems rather than introducing machinery to manage them. Prefer deletion, directness, and reuse of language and platform capabilities.

Do not introduce flexibility, configuration, abstractions, or functionality without a concrete requirement.

Preserve essential behavior, security, trust-boundary validation, data integrity, and necessary cleanup.

### Skeuomorphism

Imagine the activity happening without software.

What things exist? Who does what? What does each thing know? What happens naturally, and in what order?

Discover the vocabulary and structure that express this activity directly.

A learner works through a course of exercises. The course tracks progress and checks the current exercise. A whiteboard displays the exercise and feedback.

Reuse knowledge the reader already possesses instead of requiring them to learn an invented software world.

Do not force metaphors or object-oriented designs. Ordinary functions, data, and platform concepts are appropriate when they express the job more naturally.

### Code tells a story

The main execution flow should read like a straightforward description of the activity.

Prefer direct calls, meaningful actions, ordinary conditions, explicit code, and simple words.

Contain necessary technical mechanics within their natural owners.

The reader should understand what happens without first understanding how the implementation works.

### Cohesion and ownership

Give information and behavior their natural home.

Favor objects that represent cohesive domain concepts. Use functions when classes add ceremony.

Maintain one source of truth. Derive values rather than synchronizing copies.

Pass components the information they need rather than an object they must interrogate.

Group information because it represents a meaningful concept, not merely to shorten parameter lists.

### Discoverability

A developer who understands the domain should be able to predict where behavior belongs.

Module names, class names, and public interfaces should reveal the mental model without requiring explanation.

Keep related definitions together. Organize around cohesive responsibilities rather than arbitrary technical categories.

Names are fundamental design decisions, not cosmetic choices.

## Design process

Start with the activity, not the software.

Discover the natural conceptual model before deciding how to implement it.

Explore fundamentally different models before choosing one. Do not settle for the first technically reasonable solution.

For every major concept, ask:

- Why does this thing exist?
- Would someone familiar with the domain recognize it?
- Can its responsibilities be predicted from its name?
- Could it disappear entirely?
- Could its responsibility belong naturally somewhere else?
- Does it reduce or increase what the reader must understand?

Design the vocabulary, module structure, ownership, public interfaces, and main execution flows together.

Read the proposed code as an unfamiliar developer. Notice where you must stop, investigate, remember relationships, or decipher machinery.

Reconsider the design until these interruptions are minimized.

Do not confuse fewer lines, files, or classes with lower conceptual entropy.

## Reference example

A learning application can express the activity of working through exercises without inventing a separate teacher or lesson to coordinate it. One possible structure is:

    learn/
        learn.py
        course.py
        exercise.py
        whiteboard.py
        color.py

The main flow can read:

```python
course = Course(slug)
try:
    whiteboard = Whiteboard(screen)
    while True:
        course.poll()
        whiteboard.draw(course)
        key = whiteboard.parse_key()

        if key is None:
            time.sleep(0.05)
        elif key == ord("q"):
            return 0
        elif key == ord("t"):
            whiteboard.toggle_tests()
        elif key == ord("n"):
            last_exercise = course.exercise_number == course.exercise_count
            if course.next_exercise():
                if last_exercise:
                    return 0
                whiteboard.reset()
        elif key == ord("x"):
            course.reset_exercise()
            whiteboard.reset()
        else:
            whiteboard.scroll_key(key)
finally:
    course.stop()
```

The course contains exercises, owns progress and current test feedback, and manages checking the learner's work. The whiteboard handles presentation and input. `next_exercise()` requires a current passing test, and stopping the course cleans up any running test.

This is an illustrative sketch, not a complete implementation or a template for every problem. Reproduce the quality of the design, not its specific concepts.

## Output

Recommend one coherent design.

Express the design primarily through code, not prose.

Show the proposed software as if it already existed:

- **Mental model:** Explain the architecture in at most three ordinary-language sentences.
- **Structure:** Show the complete proposed module structure.
- **Code:** Show major classes, functions, data, ownership, public interfaces, and concrete main execution flows.
- **Domain behavior:** Show representative implementations of the most important actions.
- **Conceptual cost:** Identify what the developer must learn beyond their existing domain knowledge and why it is necessary.

Use the target programming language rather than abstract pseudocode when possible.

Include enough code to experience what reading and working with the proposed design would feel like.

Omit routine implementation details that do not affect the design, but do not hide unresolved complexity behind invented methods or abstractions.

The reader should be able to understand the architecture by reading the proposed code without needing an accompanying architectural explanation.

Explain only decisions that are not evident from the code itself.

Do not write files or produce a complete working implementation.
