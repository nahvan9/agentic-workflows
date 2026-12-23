---
name: rehearse-puzzle
description: Create or repair repeatable developer puzzle rehearsals using legal actions, including recovery and takeover.
---

# Rehearse through legal actions

Build a repeatable route through the same interaction rules used by players. Use it to establish feasibility and diagnose stalls.

- Start with a solution trace for the supported player count. Trace a solo route when solo play is supported. Break the route into approach, aim, acquire, manipulate, release, and observe phases. For each phase, specify the actor, target, prerequisite, success evidence, and next available action.
- Drive the rehearsal through validated commands. Respect movement, reach, ownership, collision, timing, and resource constraints. Avoid teleporting actors, setting success flags, or changing object state directly.
- Advance the simulation through its normal clock. Reset phase timers when entering a new phase and bound retries. On failure, record the first stalled phase, simulation time, actor, target, held resource, and rejection reason.
- Include a recovery path for a missed interaction or dropped object. Let the route observe actual state before advancing. If simulated helpers participate, ensure the route remains achievable by the intended number of players.
- Exercise restart and takeover during an active interaction. Clear pending automated input while preserving legitimate live state and ownership. Verify that the player can continue or release safely.
- Keep rehearsal sessions isolated from persistent saves, rewards, and player customization. Compare relevant data before and after. Record the starting layout, endpoint, and whether intervention occurred. Distinguish partial routes, continuous automated completion, and unaided human play when reporting results.
