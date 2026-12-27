# Development handbook

[Home](../README.md) · [Reference](reference.md) · [Prompt examples](prompting.md) · [Project agreement](../templates/AGENTS.project.md)

Start with the requested outcome and stop at the earliest agreed boundary. A review, local commit, push, merge, deployment and release are separate actions. Examples in this handbook grant no permission. Follow the target project's stricter checks and earlier deadlines. If instructions conflict, resolve the conflict before the affected action.

**For each change**, define success, implement and test, review the exact staged result, then commit if authorized. **For each stable batch**, verify the revision, validate the outcome and hand off the evidence. **For release**, match the human decision and publication authority to the exact candidate.

## 1. Choose the scope and owner

Read the project instructions, scripts and CI configuration. Inspect the checkout, branch, base, existing edits and running jobs. Preserve unrelated work. State what must change, what must keep working, how to observe success and where to stop. Clarify choices that affect the product, compatibility, data or authority. Continue independent work while a decision is pending.

| Situation | Smallest useful arrangement |
| --- | --- |
| Investigation or plan only | Inspect read-only and report findings or a proposal. |
| Focused change | One owner in the current checkout. |
| Independent features | [Coordinate owners](../.agents/skills/coordinate-development/SKILL.md) with one writer per worktree and explicit shared-file ownership. |
| Shared contract | One architecture owner records the [decision](../templates/architecture.md), consumers, compatibility, migration and dependency order. |
| Combined candidate | An [integration owner](../.agents/skills/integration/SKILL.md) combines reviewed tips on an isolated branch. |

Use a separate architecture thread or worktree when ongoing shared development warrants it. Otherwise record the decision with the change. Give affected owners the reviewed dependency revision and migration steps through authorized channels. Unaffected work can continue.

## 2. Implement and test the behavior

Translate each acceptance criterion into a scenario with inputs, expected behavior and evidence. Establish a baseline. For a bug, reproduce the failure with the nearest existing check when possible. Extend it or add a case if coverage is missing. Confirm it fails for the expected reason before the fix when practicable. For a feature, cover the normal path, relevant boundaries and failure recovery. Include existing consumers when changing a contract.

Make the smallest coherent change. Update affected docs, examples and tests together. Run focused checks while iterating. Inspect what actually ran, including filters, skipped cases and assertions. If automation cannot observe the outcome, record a repeatable manual check and its limits. Keep unmet requirements visible.

Plan required pre-commit checks around their inputs. Run staged checks after preparing the candidate in step 3. A project may require a full suite here. Otherwise reserve expensive combined checks for the stable batch. If the request ends at an unstaged patch, report the working state and evidence here.

## 3. Review every proposed commit

Use the [independent review procedure](../.agents/skills/code-reviewer/SKILL.md) for each ordinary commit, merge commit and amendment. A review of a branch or earlier working copy cannot approve a different staged result.

1. Stage only authorized changes. Check new files, deletions, generated output, credentials and unrelated hunks. Record the base, current HEAD or unborn state, ordered intended parents and staged tree.
2. Give a separate read-only reviewer the outcome, constraints, exact candidate, relevant callers, tests and evidence. For a merge include the resolved result against each parent. For an amendment review the full replacement against its parents. A root commit has no parents.
3. Resolve blockers and request a fresh decision. If independent review is required and unavailable, leave the candidate uncommitted. An author self-check cannot satisfy this gate.
4. Immediately before committing, compare HEAD, intended parents and staged tree with the approved snapshot. If any differ, inspect the drift and repeat review on the new candidate. Refresh tests affected by changed inputs.

Useful checks for the committer, run in the intended checkout:

```sh
git status --short --branch
git diff --cached --name-status
git diff --cached --check
git diff --cached
git write-tree
```

The tree ID identifies staged content. Record parent IDs separately. Check unstaged edits too, since a test run against a mixed working tree may exercise code absent from the proposed commit.

## 4. Make a coherent local commit when authorized

Group a behavior change with its tests and documentation. Split unrelated work into separately reviewed commits. Follow local hooks and message rules. Use the following Conventional Commits form where adopted. Brackets indicate optional parts.

```text
<type>[(scope)][!]: <short description>

[body explaining why and any tradeoffs]

[footer(s)]
```

Use `fix` for a correction and `feat` for new behavior. Use project-supported types such as `test`, `docs` and `refactor` when they describe the whole change. A scope names the affected area. Mark an incompatible change with `!` before the colon or a `BREAKING CHANGE:` footer. Provide migration guidance and obtain any required compatibility decision first.

```text
fix(export): preserve empty values in filtered rows
```

```text
feat(filters)!: require explicit operators in saved searches

Remove the ambiguous default for empty values.

BREAKING CHANGE: Migrate saved filters to specify an operator before loading them.
```

After committing, inspect `git show -s --format="%H %T %P" HEAD` for the commit, tree and ordered parents. Compare them with the review record. If hooks or concurrent changes altered the result, stop delivery, investigate and obtain review of the correction. Preserve history unless rewriting it is explicitly authorized.

## 5. Assemble and verify the batch

For one feature, the batch may be a single tip. For integration, freeze the list of base, dependency and feature revisions. Confirm each handoff against Git. Combine in dependency order, resolve shared wiring centrally and apply the same staged review gate to every merge commit. Use a merge method that pauses before creating a commit where review is required. A fast-forward creates no commit but still requires authority to move the ref. For linear history, [check the entire incoming range](../.agents/skills/integration/SKILL.md#monitor-and-combine) for merge commits.

Finish any authorized history edits before release verification. For a tagged release, record the exact passing commit, artifact digest and run ID together. When authorized, tag that commit and confirm the published tag resolves to it. If promotion is required, check that the refreshed destination contains it. Keep published release tags fixed and give a replacement build a distinct identity.

**Verification asks whether the candidate meets its technical requirements.** Before delivery or push, use [verify-change](../.agents/skills/verify-change/SKILL.md) on the clean, exact batch. Select required checks from project policy and risk. Include regressions, affected consumers, integration behavior and deliverable identity. Keep the checkout stable during the run. Record commands, environment, discovered and executed coverage, failures, omissions and original evidence.

Run the required suite once per stable batch unless project rules or changed inputs require more. Reuse earlier evidence only when policy permits and revision, inputs, tools, settings and coverage match. A new combined revision needs its own applicable checks. For remote-only CI, complete local prerequisites, obtain push authority and report CI as pending until its result matches the pushed revision. Missing required checks block a claim of readiness.

Use the [verification and validation guide](verification.md) to plan parallel runs, check evidence reuse and measure speedups without losing coverage.

## 6. Validate the outcome and hand off

**Validation asks whether the result solves the intended problem.** Exercise the actual workflow with representative inputs. Compare observed results to each criterion from step 1. Include visible behavior, recovery and any deliverable a person will use. A passing suite can coexist with an unusable outcome. Record discrepancies and any scenarios that still require human judgment.

Copy the [evidence and handoff record](../.agents/skills/handoff/SKILL.md). Identify the exact candidate, known limits and a short evaluation path. Use the [human evaluation template](../templates/acceptance.md) for the person's decision and any conditions. Leave acceptance pending until given. Refresh affected validation and human evaluation after subsequent changes.

## 7. Publish within the agreed boundary

Confirm the authorized action, destination, accepted revision where required and current target tip. A feature push for review can precede human acceptance when permitted. Promotion or release requires the applicable acceptance and explicit authority. If the target moved, reconcile the new candidate and repeat affected gates. Verify the resulting remote ref or artifact identity and report what actually happened. Preserve rollback evidence and the last known good revision.

## Worked example — filtered CSV export

A user wants the download to match a saved search, including blank values, with the existing column order. They authorize local commits and a candidate for evaluation. They reserve the push decision.

1. Create three rows. A and B match the selected category, C does not. A has a blank note. Reopen the saved search. The screen shows A and B, but the CSV contains only B.
2. Add a failing test for the missing row. Confirm the shared parser already preserves blanks. Fix only the exporter and run the regression plus existing column-order checks.
3. Stage the fix and tests. The reviewer finds that a blank final column drops its delimiter. Add that case, fix it, rerun focused checks and submit the new tree for independent review. After approval, commit the `fix(export)` example above and confirm the tree and parents.
4. Verify the clean batch with the project's required checks. For validation, download the file from the reopened search and parse it. Expect A and B exactly once, an empty note field for A, unchanged headers and no C. Record actual observations and the run ID.
5. Hand off the local commit and ask the user to evaluate it with a representative saved search. Report acceptance pending and no push. If the shared parser had failed, coordinate one compatible revision with both consumers first.

## Troubleshooting and recovery

| Symptom | Next action |
| --- | --- |
| Index, HEAD or merge parents changed after approval | Preserve edits, compare snapshots, isolate the intended change and review the replacement. |
| Green run with zero expected tests | Inspect discovery, filters, skipped cases and reports. Mark coverage missing until exercised. |
| Check fails intermittently | Retain the first failure, distinguish product, environment and cleanup causes, then retry with a stated hypothesis. Record both runs. |
| Verification passes but the user sees a defect | Record revision, environment, smallest reproduction, expected and actual behavior. Reopen validation and route to the feature, shared-contract or integration owner. |
| Published change causes a regression | Pause further rollout within your authority. Identify affected users, last good artifact, data migrations and rollback risks. Follow the authorized recovery procedure. Escalate irreversible or unsafe choices. |
| Rollback needs a code change | Prefer a reviewed revert on shared history. Verify restored behavior and data compatibility, validate the original scenario and confirm the deployed identity if authorized. Track the underlying defect separately. |
