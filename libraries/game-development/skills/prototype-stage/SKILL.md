---
name: prototype-stage
description: Build the first playable version of a game room, encounter, puzzle, or isolated trial using existing systems.
---

# Build a playable slice

Start with the smallest complete interaction that can answer the design question. Establish how players enter, act, succeed, fail, and restart.

- Inspect the nearest working stage and identify reusable simulation rules, movement, interactions, presentation, and interface components. Configure existing behavior first. Add a narrow extension when a concrete rule differs.
- Define arrival state, first useful action, physical or logical completion conditions, and a viable solo route when solo play is supported. Keep authoritative state and eligibility in the simulation, with rendering and input handled through adapters.
- Assemble the space and interactable objects using shared components. Give objects stable identifiers and derive visuals and collision from the same accepted pose. For physical interactions, test contact, movement, release, and recovery from the first playable version.
- Register the stage through the existing development or practice entry point. Provide objectives, contextual prompts, restart, and exit. Keep prototype progress isolated from persistent player progression unless integration is requested.
- Trace an accepted and a rejected input through validation, simulation advancement, and presentation. Check switching characters, changing views, releasing held objects, and leaving and re-entering where applicable. Release stage-owned resources on exit.
- For session-only developer access, start with a disposable profile that still contains an old enabled flag. Confirm a fresh launch honors the current default. Enable access, save an unrelated preference and reopen the profile in a new session. The preference should persist while the temporary switch stays active only in the original session. Check that disabling access prevents resuming a restricted prototype without disturbing a normal save.
- Add a repeatable developer rehearsal using legal actions. Report how to enter and play, which systems were reused or extended, what was verified, and any gaps in multiplayer or platform coverage.
