---
name: tune-physics
description: Configure and diagnose interactive physics, including flexible objects, contact stability, reach, clipping, motion constraints, and release behavior.
---

# Trace the physical interaction

Use the existing simulation and contact conventions as the baseline. Identify the physical object, its material or grip coordinate, the actor’s intent, and the surfaces involved. Keep rendering, simulation, and replicated state aligned through the interaction.

## Check the full motion

1. Trace a pick from the actor’s eye ray through visibility, reach, and the live contact point. Test both shoulders, obstructed targets, and different viewing angles.
2. Make grip modes explicit. Decide whether a grip follows the actor, anchors a fixture, permits movement, or ends on release. Preserve the same material point during a hold and across supported handoffs.
3. Inspect prediction, constraints, contact resolution, and velocity updates in order. Check stretched link interiors as well as endpoints. Apply resistance only where a supported or loaded span requires it.
4. Sweep moving bodies and fixtures through their motion. Confirm that loose material yields and that genuine obstructions resist in the expected direction. Preserve sliding and retreat.
5. Follow partial release and final release. Retain shape, position, velocity, and identity as the object falls, settles, and becomes available for pickup.

For a held tool, check both the hand on the grip and the working end against the surface. A reachable target can still leave a visible gap. Reverse direction under load and step through the frames before, during and after a hand change. Compare the actual grip and contact positions with their targets in the same coordinate space. Repeat near the limits of reach and with different tool lengths.

For flexible surfaces, test a narrow opening in a C-shaped sheet. Lift one tip and compare motion at two points equally distant from the grip in the starting pose, one along the same arm and one across the gap. Trace how motion travels through connected material. Check that no simulation link or rendered triangle bridges the gap. Compare the grip position with the deformed surface on the first frame of carry.

## Check sleep and wake

For objects that sleep, compare pickup during a drop with pickup after settling. Verify that resting objects remain selectable and that pickup or a support change wakes the affected objects. Lift a lower object in a pile while another actor stands nearby. Measure displacement at each contact on the first simulation tick and check the final pose. Repeat after the pile settles again. For flexible objects, check that a free end can still move.

## Diagnose and verify

Record the shortest failing sequence, actor stance, grip, input direction, fixture pose, and first incorrect tick. Measure penetration, clearance, drift, or velocity. Compare authoritative state with displayed motion.

Add a regression case and change one mechanism at a time. Check units, normals, margins, and relative motion before increasing solver work. Repeat in reverse, with a parked actor, and with a second valid grip.
