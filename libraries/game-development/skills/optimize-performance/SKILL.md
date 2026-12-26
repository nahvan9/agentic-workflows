---
name: optimize-performance
description: Measure and improve game performance through repeatable workloads, targeted changes, and matched verification of frame time, loading, and resource use.
---

# Establish the workload

Identify the reported symptom, affected interaction, and target platform. Inspect existing performance evidence and project conventions before adding instrumentation. Choose a reproducible route with representative input, scene state, camera, character count, quality settings, and expensive moments. Record the revision, hardware, operating system, graphics backend, resolution, frame cap, and background workload.

Separate process startup, scene entry, warmed gameplay, and return to the menu. State exactly when each timer starts and stops. Run multiple independent launches for cold measurements and repeat visits for warmed measurements. Record sample counts and actual movement or completed actions so comparisons remain meaningful.

For a simulation optimization, measure normal play, heavy contact, settled objects and wake-up separately. Compare a pile with the same objects spread apart. Record active bodies or solver steps alongside contact counts and tick times. Resting contacts can outnumber active ones. Report idle gains separately and repeat noisy active measurements under comparable load before claiming a wider improvement.

# Diagnose before changing

- Measure frame time in milliseconds and report the median, p95, and p99 where enough samples exist. Inspect individual spikes and correlate them with CPU, rendering, allocation, loading, and simulation events.
- Distinguish main-thread work, render submission, GPU execution, and presentation waits when measurements permit. Treat missing samples as unavailable.
- Track allocations during steady play and resource totals after repeated entry and exit. Identify owners and distinguish retained caches from objects that should have been released.
- For loading, separate process initialization from scene preparation and the first usable rendered frame. Record whether storage and driver caches may be warm.

Use traces to identify the dominant cost. Change one factor at a time and retain the original workload. Preserve simulation timing, collision behavior, input responsiveness, networking, and gameplay outcomes. If visual quality changes, document what players may notice and inspect the affected views and interactions.

# Verify the improvement

Repeat matched measurements on the same configuration. Compare baseline and result, absolute and relative changes, variation, sample counts, and any regressions. Inspect both typical play and the expensive moment. Verify that resources return to the expected state after leaving and revisiting the scene.

Set provisional budgets from measured baselines and observed variation. Keep separate limits where cold and repeat visits behave differently. Validate limits with fresh launches and record the environment to which they apply. Investigate unexpected results before raising limits.

Keep raw evidence and commands alongside the report according to project conventions. Distinguish successful collection from meeting a budget. State which metrics could not be measured, which routes remain uncovered, and whether visual or gameplay review is still needed. Never infer displayed frame rate from hidden or offscreen measurements.