---
name: unreal-gameplay
description: Trace and change Unreal Engine gameplay in C++ or Blueprint, including input routing, state transitions, persistence, runtime module boundaries and regression checks.
---

# Trace a gameplay change in Unreal Engine

Describe one player action, its expected effect and a nearby case that must stay unchanged. Record the map, play mode, player role, input device and starting state. For live inspection, confirm the connected project, active world and selected objects read-only. Inspect tool capabilities and schemas before performing an edit. If editor access is unavailable, continue with source and test evidence and identify the missing observations.

## Find the code or graph that actually runs

Start with the project descriptor, enabled plugins and configured maps. Check the level's game mode override, the classes selected at runtime and the pawn actually possessed. Inspect Blueprint children, placed instance overrides and any runtime replacements before modifying a native default. A template asset with a matching name may never load.

| Symptom | Trace | Discriminating check |
| --- | --- | --- |
| Prompt appears but input does nothing | Follow the device binding, installed mapping contexts or direct bindings, controller, focus and interaction target. Check UI input consumption. | Compare press, hold, release and cancellation before and after a menu takes focus. |
| The display and the rule disagree | Follow the hit result and coordinate conversion to the state owner, then the presentation event, component or HUD that reads it. | Record the accepted value and the displayed value on the same frame. Use an asymmetric target to reveal mirroring. |
| A transition fires twice or a resumed action jumps | Check who owns the transition, event subscriptions and their cleanup on re-entry, possession changes or travel. | Interrupt immediately before and after the transition. Re-enter and count state changes. |
| Progress disappears or an old save loads incorrectly | Follow the checkpoint trigger, stable identifiers, schema validation, migration and fallback. | Use disposable saves. Compare an older supported record, a fresh round trip and a damaged primary with the expected recovery path. |

For networked play identify the authority for each write. Compare local prediction, authoritative state and what another client sees. Reproduce on the affected role.

For cursor confinement, check the viewport lock mode and the actual desktop cursor bounds separately. In an authorized foreground test, confirm the game has focus and compare the bounds with the client area in screen coordinates. Check release when focus leaves and recovery when play resumes. Offscreen tests can check the requested policy. Leave desktop confinement unverified if the window never gained focus.

## Keep the change at its owner

- Follow the project's native and Blueprint split. Keep a single owner for each rule. Expose a narrow operation or readout for designer tuning and presentation. Measure expensive per-frame work before moving it between C++ and Blueprint.
- For native projects inspect module declarations, target files and `Build.cs`. Keep editor import and authoring dependencies out of runtime targets. Match conditional dependencies to their callers. Make dependencies public when consumers need their types through public headers and private when implementation alone needs them.
- Keep serialized names and IDs compatible. When a format must change, identify the migration and test a real previous version on a copy. Keep automation away from player saves.

## Show that the change works

1. Add the smallest regression that fails on the original behavior. For a hold-to-confirm action, test an early release, one completed hold and a second press after cancellation. Verify the rule separately from input delivery.
2. Build the affected native editor target where applicable. Compile changed Blueprints and dependent graphs, inspect diagnostics and the Output Log, and replay the action in Play in Editor (PIE). Use the game target for runtime dependency or build-guard changes.
3. Check expected case names and results in a fresh automation report. Run the relevant standalone or packaged scenario when startup, persistence, input focus or target configuration differs. Record revision, configuration, observed outcome and gaps. Label scripted input separately from physical device checks.
