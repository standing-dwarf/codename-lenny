---
name: lenny-understand
description: Discover the essential functionality and constraints of new or existing software, independently of implementation decisions.
---

# Understand

Discover what the software must do, not how it should do it.

Produce the smallest complete problem description from which another developer could independently design the software.

## Understand the problem

For existing software, inspect the directory structure, entry points, callers, tests, and requirements. Understand the whole activity before examining individual implementation details.

For new software, start from the user's needs. Distinguish the problem they want to solve from their suggested implementation.

Describe the activity as if explaining it to someone who will implement the software from scratch.

## Principles

- Use ordinary domain language.
- Identify the essential job and the activities necessary to accomplish it.
- Distinguish required behavior from incidental implementation behavior.
- Distinguish genuine constraints from existing or suggested design decisions.
- Question functionality that does not contribute to the essential job.
- Do not invent requirements, speculative features, or unnecessary flexibility.
- Preserve external contracts, security, data integrity, and necessary failure handling.
- Resolve meaningful uncertainties with the user rather than silently making assumptions.

## Information boundary

Do not inherit or transmit the existing implementation's mental model.

Do not expose internal module names, class names, method names, directory structures, design patterns, or implementation mechanisms unless they constitute genuine external constraints.

Include the target programming language, platform, and relevant technical constraints when established.

The next developer should receive the problem, not the existing solution.

## Output

Produce a concise, self-contained problem description:

- **Purpose:** What the software accomplishes.
- **Activities:** What happens, who does what, and in what order.
- **Information:** What information exists, how it changes, and what must persist.
- **Rules:** Required behavior, constraints, and invariants.
- **Environment:** Relevant language, platform, and external contracts.
- **Uncertainties:** Requirements that cannot be established from the available evidence.

Describe the activity, not the software architecture.

Do not propose a design, critique the implementation, or modify files.
