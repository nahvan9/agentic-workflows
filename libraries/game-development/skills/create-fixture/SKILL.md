---
name: create-fixture
description: Design or extend portable interactive hardware with consistent grips, movement, collision, and a matching visual representation.
---

# Define a portable fixture

Begin with the physical behavior that must be reusable. Determine whether an existing control, mount, or movement model can be configured for the task. Keep room objectives and eligibility rules in the system that owns the activity.

## Establish the contract

1. Define the fixture’s origin, axes, units, dimensions, travel limits, contact surfaces, grip locations, and reset behavior. Specify which parts move and which remain fixed.
2. Represent accepted state independently of the rendering engine where practical. Give each interaction a stable identity and an explicit lifetime. Distinguish momentary presses, sustained controls, planted grips, and portable holds.
3. Validate proposed motion before committing it. Check reach from the actor’s viewpoint, ownership, occupancy, swept clearance, and load constraints. A rejected action should preserve the previous state.
4. Build the visual representation around the same anchors and pivots. Update collision and walking surfaces from accepted state. Interpolate presentation separately when needed.
5. Include moving pose, ownership, and persistent claims in replicated state. Release only resources and claims owned by the fixture.

## Exercise reuse

For tools that leave a continuous mark, compare two passes with the same endpoints. Keep contact across a long frame and check that the midpoint receives the effect. Repeat with a release, missed hit, tool change, or save and restore between samples. Verify that the new contact works and the gap stays untouched. Check the underlying state as well as the displayed mark.

Test multiple placements, including a rotated fixture under a rotated parent. Compare grip surfaces with their actual hit targets and inspect the extremes of travel. Attempt blocked movement, retreat, release, and reset through normal commands.

For fixtures that capture another object, test capture and release away from the starting position. Document placement requirements, update responsibilities, and caller obligations alongside the reusable implementation.