---
name: unity-profiling
description: Profile and optimize Unity rendering, frame pacing, allocations, scene loading, and resource lifetime using matched player measurements and visual checks.
---

# Choose the measurement

Inspect existing Unity profiling tools, test launchers, and reference scenes. Record Unity version, render pipeline, graphics API, GPU and driver, resolution, quality tier, and frame pacing settings. Prefer a representative standalone player for platform performance. Editor measurements can help locate problems, but label their environment.

Define a repeatable route with fixed camera motion, input, scene state, and quality. Measure fresh process entry separately from warmed scene visits. Record the first active camera render and the point when controls become usable. Repeat launches and visits, keeping sample counts and actual movement. Use the Unity Profiler to inspect main-thread, render-thread, and GPU markers where supported. Report unavailable markers explicitly.

# Investigate rendering

Use the Frame Debugger and rendering statistics to inspect draw calls, batches, passes, shadow rendering, and overdraw. Check camera culling and bounds. Combining meshes can reduce submission cost while limiting culling, so measure both effects. Share materials where appropriate and inspect accidental material instances created through renderer access. Consider instancing or pipeline batching where compatible with the shader and per-object data.

Inspect expensive shadows, additional lights, transparency, reflection updates, render targets, and post-processing. Reduce costs selectively through quality settings while preserving readable silhouettes, interaction cues, and lighting. Reuse static lighting work when scene changes do not invalidate it. Release temporary textures and buffers after use.

For procedural meshes, reuse buffers and update only changing data where practical. Avoid repeated mesh allocation and unnecessary normal or bounds recalculation. Preserve collision geometry and gameplay positions across visual quality tiers.

# Measure and verify

Compare fixed and moving camera views. If timing offscreen rendering, document target size, warmup, batch size, and whether synchronous readback includes GPU completion. Offscreen timing excludes presentation and may omit overlay composition. Hidden windows can suppress rendering callbacks, so validate actual render counts before interpreting results.

Before trusting a zero allocation count, make a known allocation on the measured thread outside the sample window and confirm the counter detects it. If the control fails, report the counter as unavailable. Record profiler marker sample counts separately. Pair frame durations with simulation step counts in order and inspect adjacent frames before attributing a hitch to catch-up work.

When extending a benchmark, preserve the reference route order and warm cache history. Run additions in separate processes if they would disturb the baseline. After an engine upgrade or a change to timing boundaries, keep the old calibration labeled and validate new limits on independent runs before using them as gates.

Measure steady-state managed allocations and inspect garbage collection spikes. Check meshes, materials, textures, native buffers, and scene objects across repeated loads, exits, and quality changes. Allow deferred destruction to complete. Track ownership and distinguish intended caches from leaked resources. Check both active and unloaded scenes.

Repeat the same player workload after each change. Report median and tail frame times, available CPU and GPU timings, allocation totals, resource counts, and variation. Compare screenshots and moving interactions across affected quality tiers. Keep simulation rates and physics behavior unchanged.

Use project-managed launch and cleanup procedures. Keep audio muted unless an approved private capture path is available. Respect active desktop use and defer rendered checks when they would disrupt it. Report missing evidence and retain original logs for follow-up.