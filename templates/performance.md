# Performance comparison

Record the symptom, exact revisions, target hardware and OS, engine and build configuration, graphics API and driver, display, resolution, quality, cap and synchronization settings. Describe the camera route, inputs, player count and expected interaction. Identify the single intentional change.

| Metric and unit | Budget | Baseline | Candidate | Delta | Variation and sample count |
| --- | --- | --- | --- | --- | --- |
| Cold entry to usable frame, ms | | | | | |
| Repeat entry, ms | | | | | |
| Frame time median, p95 and p99, ms | | | | | |
| Steady allocations, bytes/frame | | | | | |
| Retained resources after repeated exits | | | | | |

Distinguish displayed, hidden, headless and offscreen samples. Record timing boundaries, warmup, launch count, actual motion, CPU and GPU evidence, missing samples and raw report locations. Identify proposed limits and their rationale.

Report whether each budget was met. Compare matched images and movement, controls, collision, simulation timing and multiplayer behavior. Record tradeoffs, remaining uncertainty and the next decision.
