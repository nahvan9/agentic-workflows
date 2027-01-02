---
name: verify-gameplay
description: Plan and diagnose Unity gameplay verification across C# logic, Edit Mode, Play Mode, standalone players, rendering, audio and multiplayer.
---

# Choose the smallest sufficient Unity coverage

Inspect the changed paths and behavior, comparison base, target and project test instructions. Include staged, local and newly added files and both sides of renames. Use the supported launchers and actual pinned versions. Check standalone tooling directly. Keep documentation-only reviews proportionate to local rules.

| Question | Coverage |
| --- | --- |
| Does a rule or migration work? | Pure C# regression, boundary inputs and old data fixtures |
| Is the asset or registration valid? | Edit Mode, imports, serialization and reference discovery |
| Do timing, lifecycle, input and UI agree? | Play Mode with scripted devices and the real action path, including denial, release, restart and re-entry |
| Do peers agree? | Isolated loopback players, correct authority, handoff, rejection and reconnect. Record remote and platform checks separately. |
| Does the target render, load and operate correctly? | Standalone target player, supported quality tiers, resolutions, device input and rendered evidence |
| Can a person discover and enjoy the feature? | Human evaluation of the exact candidate, with assistance recorded |

A focused filter establishes only that selection. Check each intended case was discovered, eligible and executed. Validate test discovery independently for Editor and player, including parameterized cases. Use broader coverage for uncertain scope, shared systems and behavior inside presentation files. Verify the clean combined candidate through the project's distribution checks. Keep only matching artifacts and checksums in delivery.

For an isolated settings or cosmetic change, use focused coverage to finish only if project policy permits it. Review the whole diff against the last verified base and preview selection where supported. Name affected cases, including partial classes or fixtures, and check discovery and execution in each required platform. Check settings persistence and older values, and review changed visuals at supported sizes. Broaden for gameplay, input, focus, save-format, network or uncertain changes.

For a private playtest, use a narrower delivery check only when project policy explicitly permits it. Cover changes since the last build and the planned session on a clean reviewed commit. Package once, extract to a fresh directory and smoke-test the extracted player through the intended interaction and clean exit. Check fresh diagnostic output when relevant. Record the version, commit, archive digest, run IDs and gaps. If existing evidence covers that exact package, reuse it within policy. Keep required integration and release gates intact.

After a test-only correction, rerun affected methods and shared fixture consumers. Preserve the original failure and any outstanding broader checks.

## Make live checks repeatable

Check the scope of player-only categories, including every partial definition of a fixture. Keep pure checks out of expensive player fixtures. If the runner schedules whole methods, split independent expensive routes into separate methods and confirm each route still runs once.

Start from a reachable pose outside colliders and assert the setup separately. Observe the state immediately before and after a handoff. Time from the triggering event, wait for a bounded observable milestone and report the last state on timeout. Keep capture work outside input deadlines. Explain tolerances in physical or timing units and keep deterministic checks exact.

## Shut down custom batch probes

For a custom batch probe that controls Play Mode and exits the editor itself, omit `-quit`. Leave Unity Test Runner in control of its own lifecycle.

1. On success, failure or timeout in Play Mode, stop probe callbacks. Save the exit code under a probe-specific key in `SessionState`, register an `EditorApplication.playModeStateChanged` handler and call `EditorApplication.ExitPlaymode()`.
2. If a domain reload clears the handler, restore it with `[InitializeOnLoadMethod]` only while a result is pending. Unsubscribe before subscribing to avoid duplicate callbacks.
3. On `PlayModeStateChange.EnteredEditMode`, unsubscribe, read and clear the pending result, then schedule `EditorApplication.Exit(code)` through `EditorApplication.delayCall` in batch mode only.

Check the process exit code and read the log through shutdown for native allocation leaks even when assertions pass.

## Protect desktop and evidence

Prefer headless tests. During uninterrupted use run one light headless operation across worktrees and defer heavy or rendered work. Hidden graphics windows can still consume GPU and affect focus. Keep real input, display, system volume and saved preferences untouched. Test cursor intent and focus transitions with virtual input. Reserve actual pointer and display behavior for human checks. Keep all test output inaudible from startup to exit. Capture privately or stay muted and report the gap.

When the runner supports an isolated desktop, record the actual desktop mode and frame pacing with rendered results. Stop the launch if the requested isolation fails. The GPU and physical displays may still be shared. Match modes and pacing for comparisons and evidence reuse. Keep input-specific pacing overrides out of graphics, display and frame-limit tests.

Use isolated test saves and worker directories. Retain the first failure, raw reports, discovery inventory and run IDs. Diagnose the first divergence before retrying. Preserve logs before releasing only your own managed resources. Report reused evidence with its original identity, missing coverage and human checks separately. A headless run cannot establish GPU speed or displayed behavior.
