---
name: design-puzzle
description: Design a playable puzzle, including its solution, clues, difficulty, recovery, and cooperative variants.
---

# Design a solvable puzzle

Produce a design that another developer can implement and a player can understand. Establish the intended experience and constraints before choosing mechanics.

- Describe the initial state and the observable result of success. Define the conditions that actually satisfy the goal and a plausible near miss that must remain incomplete.
- Sketch the space or interaction graph. Mark sight lines, accessible targets, movement routes, occupied resources, hazards, and room to recover. Identify which existing mechanics can express the puzzle and the smallest new behavior needed.
- If solo play is supported, trace a complete solo solution. For each step, record the prerequisite, action, resource held, visible response, and next available move. Check whether an unattended control releases, remains latched, or needs a replacement operator.
- If cooperative play is supported, distribute actions across the intended participants. Check access, shared ownership, communication, and handoffs. Avoid requiring simultaneous input unless the intended experience calls for it.
- Walk through foreseeable mistakes, including wrong order, premature release, and blocked access. Specify recovery or restart and the feedback that explains what happened. Provide a visible clue that works without sound.
- Adjust difficulty one factor at a time, such as timing, search space, or coordination. Finish with a minimal playable experiment, a repeatable solution trace, and a question an unaided playtest can answer.
