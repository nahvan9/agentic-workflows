---
name: implement-hud
description: Build or revise shared HUDs, menus, device prompts, focus navigation, and pointer behavior across gameplay states and player roles.
---

# Change the shared presentation

Identify the current screen, gameplay phase, player role, input device, initial focus, and intended destination. Trace permissions for solo and networked players. Separate room-specific content from shared navigation and interaction behavior.

## Implement through shared owners

1. Reuse existing widgets for objectives, player identity, interaction hints, reticles, and progress. Supply current content and actions through a narrow interface. Update displayed values when state changes.
2. Keep device prompts bound to the active input mapping and grip preferences. Distinguish a brief interaction animation from a persistent physical hold.
3. Trace menu choices through the shared dispatcher. Keep focus, cancellation, confirmation, resume, and pointer policy in their established owners. Restore the originating selection when returning from a dialog.
4. Define initial focus on an available action. Skip disabled actions during navigation. Preserve selection when the input device changes, while updating its prompts.
5. Release pointer capture for menus and restore it for play. Consume the return click and initial pointer motion so resuming cannot trigger an accidental interaction.

## Exercise the paths

Check entry, briefing, pause, settings, restart, results, and re-entry through actual input. Verify role restrictions and whether pausing affects other players. Include long names, overlapping hints, different aspect ratios, and the smallest supported window sizes.

For a reveal that requires fresh confirmation, hold the opening control through the entire animation. Wait for the screen to become interactive, then release and press again. Check that the held input cannot skip the reveal, the new press advances exactly once and the same press cannot trigger gameplay underneath. Repeat with each supported input method.

When retiring a feedback setting, check defaults and older saved values. Preserve independent display settings. For miss indicators, verify that feedback appears on a miss and clears on successful interaction in each affected shared HUD.

Compare the changed screen with another consumer of the shared components. Confirm stale labels, callbacks, and focus do not survive navigation.