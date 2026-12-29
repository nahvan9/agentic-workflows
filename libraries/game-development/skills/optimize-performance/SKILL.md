---
name: optimize-performance
description: Measure and improve game performance through repeatable workloads, targeted changes, and matched verification of frame time, loading, and resource use.
---

# Establish the workload

Identify the reported symptom, affected interaction, and target platform. Inspect existing performance evidence and project conventions before adding instrumentation. Choose a reproducible route with representative input, scene state, camera, character count, quality settings, and expensive moments. Record the revision, hardware, operating system, graphics backend, resolution, frame cap, and background workload.

Separate process startup, scene entry, warmed gameplay, and return to the menu. State exactly when each timer starts and stops. Run multiple independent launches for cold measurements and repeat visits for warmed measurements. Record sample counts and actual movement or completed actions so comparisons remain meaningful.

For a simulation optimization, measure normal play, heavy contact, settled objects and wake-up separately. Compare a pile with the same objects spread apart. Record active bodies or solver steps alongside contact counts and tick times. Resting contacts can outnumber active ones. Report idle gains separately and repeat noisy active measurements under comparable load before claiming a wider improvement.

Measure expensive actions alone and together. For example, compare moving, turning and moving while turning over matched input sequences. Report ticks over budget per case. An aggregate improvement can hide a regression in the combined action. Compare the resulting poses and contacts at matching ticks to detect changes in behavior.

Use real-time runs to measure frame pacing. A fixed-step capture can show the interaction at the chosen cadence even when rendering takes longer. Report the worst frame and the number of frames over budget alongside percentiles. GPU samples can lag the action, so confirm the cause of a spike with a trace.

Tag active frames within long phases so idle time cannot hide a slowdown. For example, report tool contact separately from the whole interaction. Count each frame once in the overall distribution, even when it also belongs to a subset. Check sample coverage and the budget for each required workload. A missing GPU sample series leaves that measurement unverified.

For playtest diagnostics, write a separate local report per launch with an allowlist of fields. Keep names, addresses, invitations, account IDs and raw console text out of shared reports. Record the active view, quality, resolution and focus with each timing window. Close partial windows at phase changes or exit and retain sample counts. Mark unavailable or warming counters as missing. GPU utilization measures busy time and cannot establish frame latency.

For asynchronous saves, use an isolated profile. Separate the time spent preparing and queuing a snapshot on the game thread from the time until the write completes. If the only timestamp comes from the next poll, report time to observed completion and note that it includes polling delay. Trigger another save, pause or quit with a write pending. Measure any wait on the game thread and reload the resulting save.

For buffered logs, check sequence continuity, a final record and the dropped-record count before treating a run as complete. Separate game updates from rendered frames. Isolate intervals that cross a change in scene, focus or pacing so neither steady-state window inherits the transition.

# Diagnose before changing

- Measure frame time in milliseconds and report the median, p95, and p99 where enough samples exist. Inspect individual spikes and correlate them with CPU, rendering, allocation, loading, and simulation events.
- Distinguish main-thread work, render submission, GPU execution, and presentation waits when measurements permit. Treat missing samples as unavailable.
- Track allocations during steady play and resource totals after repeated entry and exit. Identify owners and distinguish retained caches from objects that should have been released.
- For loading, separate process initialization from scene preparation and the first usable rendered frame. Record whether storage and driver caches may be warm.

Use traces to identify the dominant cost. Change one factor at a time and retain the original workload. Preserve simulation timing, collision behavior, input responsiveness, networking, and gameplay outcomes. If visual quality changes, document what players may notice and inspect the affected views and interactions.

# Verify the improvement

When reducing idle load, measure active play, foreground pause, and background operation separately. Check transitions in both orders, including returning to a still-paused game. Test a stricter existing frame cap and an uncapped start. Confirm the intended limit returns on resume and inspect the first tick for unintended jumps in timers or held actions. Distinguish simulated focus events from actual window switching.

Repeat matched measurements on the same configuration. Compare baseline and result, absolute and relative changes, variation, sample counts, and any regressions. Inspect both typical play and the expensive moment. Verify that resources return to the expected state after leaving and revisiting the scene.

Set provisional budgets from measured baselines and observed variation. Keep separate limits where cold and repeat visits behave differently. Validate limits with fresh launches and record the environment to which they apply. Investigate unexpected results before raising limits.

Keep raw evidence and commands alongside the report according to project conventions. Distinguish successful collection from meeting a budget. State which metrics could not be measured, which routes remain uncovered, and whether visual or gameplay review is still needed. Never infer displayed frame rate from hidden or offscreen measurements.