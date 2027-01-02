---
name: verify-change
description: Choose proportionate project checks, design regression coverage, diagnose a failed run or report revision-specific evidence for a feature or combined candidate.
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

## Scope focused checks

Review the full diff against the last verified base. Where project policy allows, focused settings or cosmetic checks can finish an isolated change after selection is previewed where supported and affected cases are named and executed, including cases in partial classes or fixtures. Check settings persistence and older values, and review changed visuals at supported sizes. Broaden for behavior outside the isolated scope or uncertain impact. Preserve mandatory checks.

After an isolated test correction, rerun affected cases and consumers of changed helpers. Retain the original failure, retry and outstanding broader checks.

When checking a protocol model, record its bounds and confirm the changed actions are reachable. Identify which events the implementation trace captures and how they map to model actions. Where fault controls exist, confirm the model checker reports the expected violation. Separately, inject a fault into a disposable copy of the implementation and confirm the trace check fails for the intended reason. Keep counterexamples and report unobserved paths. A model-only pass leaves implementation behavior unverified.

## Decide whether to add a test

Find the closest existing scenario. Would it catch the defect or fail if the feature disappeared? If so, run it. For a gap, prefer a focused assertion where the relevant state already exists. Explain the distinct failure each new case or parameter row catches. Preserve independent setup for unrelated scenarios and all required platform coverage.

Exercise shared rules once at the lowest useful layer. Check each distinct consumer's wiring and outcomes. Keep an end-to-end journey intact when the transition itself is at risk.

## Verify packaged deliverables

When a build replaces a known-good download, stage it under a unique temporary name. Reject incompatible build options early. Inspect the finished archive against the intended distribution profile. Check required runtime files and notices, and exclude secrets, prior test data and files reserved for other profiles. Verify that a failed package leaves the previous download intact. Replace it only after validation and authorization, using an atomic replacement where supported.

## Reduce verification cost

- Plan once for the stable batch. Include all unverified changes, deletions, both sides of renames and affected consumers. Broaden automatic selections that miss behavioral risk. Use focused regressions during development. Go directly to a required combined run when it covers the lower tiers. Preserve mandatory earlier checks.
- For each required step, record run, reuse or blocked and why. A warm cache alone cannot establish a pass. Reuse only when project policy permits matching inputs, tools, platform, options and coverage. Check intact original evidence and its original expiry. A newer overlapping failure blocks older passes. If uncertain, rerun the affected suite.
- Keep one owner per stable checkout. Isolate writable resources for parallel suites and reserve exclusive devices without disrupting an active desktop. Balance groups by measured duration including startup delays. Reconcile fresh discovery with one passing result per expected case, platform and configuration. Flag missing, duplicate, skipped or misplaced results. Keep retries distinct.
- If the runner supports recovery, keep the original failed attempt visible. Resume only independently validated batches with intact original evidence. Reject batches implicated in a failed combined check. Rerun gaps and revalidate discovery, assignments and artifacts across the whole retry. Label resumed runs and exclude them from fresh benchmarks.
- For validation, group compatible acceptance checks into a representative walkthrough. Include recovery and record assistance. Keep judgments about usability and human acceptance separate from automation.
- Compare optimizations using fresh matched runs in both orders. Compare case identities, outcomes and required artifacts before reporting elapsed time including setup and cleanup. Report uncertainty and coverage gaps.

## Record results and handle failures

Record the command, environment, inputs, revision or dirty state, original run ID, outputs and omissions. Inspect results beyond the exit code. Mark missing, partial, blocked, stale and failed results explicitly.

Preserve the original evidence and identify the first actionable error. Distinguish product, infrastructure and cleanup problems. Diagnose before retrying and route fixes to the responsible owner. Recheck affected coverage and outstanding broader requirements. Release only resources you own. Report technical results separately from review and human acceptance.
