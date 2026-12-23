# Unity development

Copy the desired folders from `skills/` into the target's `.agents/skills/`. Merge the [Unity safeguards](../../templates/AGENTS.unity.md) where appropriate. Supply project versions, tool commands and platform policy locally.

| Task | Skill |
| --- | --- |
| Runtime architecture, asset safety and shared behavior | [unity-development](skills/unity-development/SKILL.md) |
| Player measurements, rendering and allocation lifetime | [unity-profiling](skills/unity-profiling/SKILL.md) |
| Test selection, isolation and delivery evidence | [verify-gameplay](skills/verify-gameplay/SKILL.md) |

Use the [game development library](../game-development/README.md) for design, gameplay systems and engine-independent performance analysis.

## Scaling verification

For larger suites keep discovery authoritative. Schedule expensive methods by historical median duration on the same platform, keeping parameterized cases together. Account for setup, build and import cost. Separate exclusive graphics and device tests. Provide a deterministic assignment for new cases and compare every partition with fresh discovery. Require one result for each eligible case. Investigate skips, duplicates, missing cases and inconsistent inventories.

Compare sequential and parallel schedules using the same revision, platform, suite and workload. Measure wall time including startup and teardown. Do not sum overlapping job durations. Preserve the original records and investigate contention before raising concurrency. Reuse evidence only where project policy permits matching inputs, settings, tools, filters and preserved outputs. Invalidate affected evidence after a later failure.

## Example acceptance checks

A shared pause menu should work in the changed scene and a reference scene. Pause while holding an object, enter settings, cancel, switch device, resume and check the next input. Confirm ownership, pointer intent, selection, prompts and underlying simulation. Check the smallest supported UI size and a different aspect ratio. Test focus loss in automation without taking desktop control. Leave physical cursor capture and multi-display evaluation to an available human tester.
