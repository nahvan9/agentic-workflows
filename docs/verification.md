# Faster verification and validation

[Development workflow](workflow.md) · [Verify a change](../.agents/skills/verify-change/SKILL.md) · [Evidence handoff](../.agents/skills/handoff/SKILL.md)

Start with a list of required behaviors and technical checks. Save time by avoiding duplicate work, overlapping independent steps and finding problems earlier. A faster run is useful only if it still answers the same questions.

## Find the bottleneck

| Symptom | First change to try | Evidence to preserve |
| --- | --- | --- |
| Every edit starts the full pipeline | Use a focused reproducer while iterating, then one required run for the stable batch | Regression result and final coverage |
| Imports or builds dominate | Keep an isolated warm workspace for related focused checks, or build once for compatible workers | Tool and input identity, cold and warm timings |
| Workers finish far apart | Schedule groups by duration and actual worker start time | Per-group timings, assignment and test inventory |
| More workers make the run slower | Measure CPU, memory, disk and GPU contention, then serialize the scarce resource | End-to-end elapsed time, resource peaks and retries |
| A small fix triggers a complete rerun | Invalidate affected evidence by dependency and input identity where policy allows | Original reports and an explanation for each reuse |
| Manual evaluation repeats the same setup | Prepare disposable starting states and a short scenario per decision | Expected and observed outcomes, candidate and assistance level |

## Select once for the batch

1. Find the comparison base that includes every unverified change. Include committed, staged, unstaged and new inputs, deletions and both sides of renames. Check shared dependencies, configuration, toolchain and test changes. If the base or impact is uncertain, expand coverage.
2. Select the cheapest check that can detect each failure during development. Keep mandatory review and pre-commit checks. A filter adds a targeted regression to required coverage. Never let it remove a required suite. A visual file can change behavior.
3. Before launching expensive work, record each required step, its reason, inputs and expected evidence. Mark it **run**, **reuse** with original ID or **blocked** with reason. Recheck the plan at launch. Compare actual results with the plan at handoff.
4. Go directly to the required combined check on a stable candidate when it already includes lower tiers. A combined feature set still needs evidence for its interactions. Preserve any mandatory fresh CI or release runs.

## Focus a small change

Review the full diff against the last verified base. Use a focused settings or cosmetic check to finish a change only when project policy supports it and the whole change stays within that scope. Preview the runner's selection when available. Name the affected cases, including tests in partial classes or fixtures, and confirm they actually ran.

For settings, check apply and persistence behavior with defaults and older saved values. For cosmetic changes, review the affected visuals at supported sizes. Broaden coverage when a change affects input, focus, navigation, simulation, save formats, permissions or network behavior, or when the impact is uncertain. Preserve all mandatory platform and release checks.

After an isolated test correction, rerun the affected cases and consumers of any changed helper. Keep the original failure and retry results. Leave unrelated or broader checks open until their required coverage passes.

## Keep tests focused

Check which failure each new case detects. For example, if three screens use the same export dialog, cover escaping and column order in the shared exporter. Verify each distinct screen binding supplies the intended selection. Add a combination of screen, format and platform only where their interaction matters or coverage is required.

Review fresh timings by platform and by the unit the runner schedules. Look for repeated setup, new tests without estimates and groups finishing late. Separate queue wait from execution and check machine load before blaming a test. Use timing outliers to guide investigation. Refresh estimates from complete, comparable passing runs and verify the new assignments against discovery.

## Reuse evidence conservatively

A warm build cache speeds up execution. A prior test result replaces execution only under an explicit evidence policy. Treat each suite or independently verifiable step separately.

- Match required revision or approved input fingerprint, transitive inputs, runner and tool versions, dependencies, environment, platform, flags, schedule and selected tests. Default to the exact revision. Cross-revision reuse requires project support for proving equivalent inputs.
- Require complete passing original results, intact reports and required artifacts. Check their recorded digests. Retain source revision, original run, completion time and expiry. Copying, archiving or reusing a report never renews it. A filtered pass covers only the same selection.
- Search by completion order. A later failure on the same inputs blocks older passes for overlapping coverage. If overlap cannot be ruled out, rerun the affected suite. An unrelated failure need not discard independent evidence. Missing, corrupt, stale or partial records cannot supply a pass.
- Record every attempt. On failure preserve the first diagnostic and distinguish product, setup, infrastructure and cleanup failures. Retry with a stated hypothesis. Refresh dependent steps after fixes. A rerun cannot silently erase a flaky result.

**Example.** A full UI suite passed, then a focused test for cancelling a dialog failed on the same inputs. The earlier UI pass can no longer satisfy that suite. Independent parser evidence can remain eligible. After the fix, check the regression and complete the still-required UI coverage. A single green rerun of the focused test cannot establish a full pass.

### Resume a failed run

Use checkpoints only if the runner independently validates completed batches. Let active workers finish safely and check cleanup and input stability. Keep the failed run failed. Verify each eligible batch against its original inventory, results, logs and required artifacts. Preserve its original ID and expiry through retries. Reject affected checkpoints if combined validation failed or a newer failure superseded them. Rerun the suite if the affected scope is unclear.

For example, a later packaging failure may leave independent parser tests usable. A combined inventory mismatch calls the partition results into question. After filling gaps, repeat the combined coverage and artifact checks. A resumed pass cannot supply a fresh benchmark or satisfy a mandatory fresh run.

## Parallelize without losing tests

Keep each checkout stable with a single coordinator. Give workers separate writable directories, profiles, ports, databases and output paths as applicable. Share immutable builds only across compatible consumers. Reserve exclusive devices or graphics checks. Release owned leases even on failure and preserve evidence first.

When setup can rewrite inputs, capture the source inventory and digest once per dispatch. Validate each worker copy against it and restore the original inputs in that worker copy before a later build that requires the same bytes. Keep compatible caches separate from the inputs. Recheck the source before accepting results. For sparse CI checkouts, include root files that discovery and filtering read and exercise the actual sparse file set.

For configurable worker storage, resolve a dedicated absolute directory outside the checkout. Reject unexpected links or junctions along the path and refuse to adopt occupied directories without proof of ownership. Use the same root through cleanup. Test rejection with unrelated files that must survive.

A finished test can leave a build in use by a player or reviewer. Before removing obsolete outputs, confirm that use has ended, check for running processes and verify ownership of the resolved paths. Limit cleanup to generated outputs. Preserve saves, local edits, backups and review evidence even when they share a parent directory with the build.

Coordinate scarce devices across all checkouts sharing a host. Queue work fairly, honor exclusive phases and admit extra workers only within measured capacity. Account for jobs outside the queue. When pausing new launches, let active work finish safely. Keep each run and its recovery evidence together. Independent reports from different hosts cannot establish a combined pass unless the runner validates that arrangement.

Use fresh discovery to define the required cases per platform. A schedule assigns work and must never decide which tests exist. Keep related and parameterized cases together where setup or state requires it. Assign new cases deterministically. Check each worker against its intended partition and reconcile the combined results by full case ID, platform and configuration. Require one passing result per expected case for that attempt. Flag empty discovery, inconsistent inventories, missing, duplicate, unexpected, skipped or misassigned results. Keep retries separate.

For uneven partitions, estimate group cost using the median of recent matching complete runs on that platform. Start each worker's predicted finish at its startup and prerequisite cost. Assign the longest remaining group to the earliest predicted finisher, using stable tie breaks. Keep exclusive work outside the parallel groups.

**Example.** Worker A needs 40 seconds of setup and B is ready immediately. Groups take 60, 45, 30 and 15 seconds. B takes 60, A takes 45, B takes 30 and A takes 15. Predicted finishes are 100 and 90 seconds. If another independent build takes 130 seconds, improving these groups alone cannot reduce the batch below 130 seconds.

When memory limits concurrency, cap simultaneous workers and queue excess work without dropping required cases. Record the cap and observed peak. Include setup and background steps that run alongside the suites. Account separately for other checkouts and child processes within each worker.

For a release pipeline, finish required workers, reconcile results, confirm cleanup and recheck inputs before packaging. Exercise the coordinator with disposable workers and a small test archive. Check that a failed worker, cleanup error or input change prevents publication. With partial reuse, confirm only uncovered steps run and the reported digest matches the archive actually tested.

## Validate what the user experiences

Map each acceptance criterion to one representative scenario. Combine compatible observations in a single walkthrough. Include recovery from the most consequential mistake and a reference consumer for shared changes. Use automation to set up repeatable states when appropriate. For unaided discovery or first-use behavior, start from the real entry point without hints. Preserve the distinction between scripted completion and a person's judgment.

Record the revision, artifact, environment, inputs, assistance, expected and actual behavior, and a relevant capture or timecode. Separate evidence collection from visual, listening and usability judgments. Revisit affected scenarios when inputs change and renew human acceptance where required.

## Prove the speedup

Compare fresh runs on the same clean candidate with the same required workload, platform, tool versions and comparable load. Change one factor. Repeat in reverse order to expose warmup bias. Keep cold builds, warm builds and reused results separate. Compare exact case identities and outcomes plus required artifact inventories. Matching counts alone can hide a missing case.

Measure wall time from setup through cleanup. Record first actionable failure time where available, worker finish gaps and the slowest dependency chain. Avoid summing overlapping durations. Report the number of pairs, variation and absolute and percentage differences. Retain the reference schedule if coverage differs or the change repeatedly regresses elapsed time.

```text
Candidate and environment —
Change under evaluation and fixed conditions —
Run pairs and order, cold or warm, fresh or reused —
Elapsed time, variation, setup and slowest step —
Expected versus executed cases and artifact differences —
Validation scenarios and remaining human checks —
Decision, limitations and fallback —
```
