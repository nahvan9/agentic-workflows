# Prompting agents

[Home](../README.md) · [Reference](reference.md) · [Development workflow](workflow.md)

A good prompt describes the desired outcome, important constraints
and any necessary stopping point.

Engineering procedures belong in persistent project guidance.

## Request types

| Intent | Example |
| --- | --- |
| Explore | Investigate the performance problem and recommend a fix. |
| Design | Design a simpler onboarding experience. |
| Plan | Plan the migration and identify incompatible dependencies. |
| Implement | Implement the agreed migration. |
| Review | Review this branch for regressions. |
| Verify | Verify the candidate and report remaining gaps. |
| Assess remote capacity | $offloading-tasks Check whether the approved build host can run these tests at this commit. Report feasibility only. Do not contact a worker or start a run. |
| Integrate | Combine these completed branches into a candidate. |
| Release | Prepare the approved candidate for distribution. |

## Example requests

With the [user-scoped launcher](../.agents/skills/bootstrap-project/SKILL.md) installed, preview the project setup before making changes.

```text
$bootstrap-project Build a solo Unity puzzle game. Preview only.

$bootstrap-project Preview the Unreal game profile with blender-authoring and blender-to-unreal.

$blender-to-unreal Investigate a shifted hinge after reimport. Compare the saved source, exported pivot and imported placement. Keep this read-only.
```

> Investigate why export drops rows with empty values. Keep this read-only.

> Fix the export so the downloaded rows match the current filters. Preserve column order. Add a regression test and leave changes unstaged.

> Independently review the staged export fix. If approved, make a local Conventional Commit and verify the batch. Compare the downloaded rows with the filtered view. Stop before pushing.

```text
$integration
- Export filtered results
- Remember saved searches
- Architecture: codex://threads/<plan-id>
- Existing sorting work: codex://threads/<feature-id>
```

Use the [project agreement](../templates/AGENTS.project.md) to define recurring permissions. Omit the architecture line when the integration owner can resolve shared decisions. During the run, use `Track <id>` for observation, `Add <id>` for participation, or `Remove <id>` to stop following an existing chat. Paste a dashboard reference with an instruction to address one active owner. A reference alone selects it.

> $handoff — summarize what the next owner can safely resume.

## Useful modifiers

| Modifier | Expected behavior |
| --- | --- |
| Read-only | Investigate without changes. |
| Draft only | Present proposed changes in the response. |
| Plan first | Wait for approval after presenting the plan. |
| Use your judgment | Resolve routine choices independently. |
| Swarm or zerg | Parallelize useful independent work. |
| Local only | Keep changes local. Commit only with existing or explicit authorization. |
| Leave main untouched | Preserve the main branch. |
| Ready for review | Stop at the review handoff. |
| Ready for integration | Complete the feature handoff. |
| Ready for acceptance | Provide a verified evaluation candidate. |

## Follow-up prompts

Preserve established constraints and decisions across related requests.

- Continue with the recommended approach.
- Implement option B and preserve the existing API.
- Return this defect to the original feature owner.
- Incorporate the shared revision and resume.
- Prepare the combined candidate.
- I accept revision <sha>. Promote it according to the project policy.

## What the agent should infer

- Relevant project instructions and existing conventions.
- Technical investigation and dependency analysis.
- Appropriate ownership and delegation.
- Review and verification requirements.
- Documentation affected by the requested change.
- The expected handoff.

## What the human should communicate

- Desired behavior and product priorities.
- Important constraints that are absent from the project.
- Material creative preferences.
- Decisions about meaningful tradeoffs.
- Explicit approval and publication boundaries.
