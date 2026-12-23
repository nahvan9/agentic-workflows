---
name: verify-change
description: Choose proportionate project checks, diagnose a failed run or report revision-specific evidence for a feature or combined candidate.
---

# Verify a change

Read the target project's instructions, CI configuration and scripts. Confirm comparison base, intended revision, working edits, platform and resource limits. Use the project's supported runner. If a required check is undefined or unavailable, explain the gap and collect other relevant evidence.

| Change | Evidence to seek |
| --- | --- |
| Documentation or instructions only | Direct diff, examples, links, file case, embeds and archive inspection. Follow project rules for additional checks. |
| Tool or script | Run its relevant behavior with disposable inputs, including failure and recovery. |
| Focused diagnosis | Smallest reproducer. State the filter and limits. |
| Feature or shared contract | Exercise the changed behavior, regressions, reference consumers and supported compatibility paths. Check that intended tests actually ran. |
| Combined candidate | Run the project's required combined checks against the clean exact candidate and verify any deliverable and its identity. |

Select coverage once for the batch. Broaden it if automatic selection misses behavioral risk. Keep one owner per stable checkout and coordinate conflicting jobs, shared resources and interactive checks. Let independent checkouts proceed when resources permit. Avoid disrupting an active desktop.

Record the command, environment, inputs, revision or dirty state, run identifier, outputs and omissions. Inspect results beyond the exit code. Trace reused evidence to the original run and ensure inputs and coverage still match under project policy. Mark missing, partial, blocked, stale and failed results explicitly.

On failure preserve the original evidence, find the first actionable error and distinguish product, infrastructure and cleanup problems. Diagnose before retrying. Route fixes to the responsible owner. Recheck affected coverage and outstanding broader requirements. Preserve evidence before releasing only resources you own. Report technical results separately from review and human acceptance.
