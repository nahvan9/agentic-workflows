---
name: coordinate-development
description: Divide substantial work among agents or worktrees, negotiate shared API changes, or resolve overlapping ownership. Use integration for a combined candidate across feature chats.
---

# Coordinate parallel development

Keep quick decisions and tightly coupled edits with one owner. Split work where separate outcomes can progress independently or an independent role is required. Bundle investigation, implementation, tests and fixes for each outcome. “Swarm” or “zerg” calls for all useful independent work in parallel. Sequence dependent edits.

## Assign once

1. Inspect project instructions, `git worktree list`, `git status --short --branch`, base and tip in the relevant checkouts. Preserve edits. Distinguish a subagent sharing a checkout from a separate sidebar chat with its own worktree. Only contact authorized threads.
2. Record the owner, permitted files, checkout, branch, base, dependencies, expected evidence, committer and stop point for each outcome. Separate simultaneous feature writers by worktree. In a shared checkout give agents disjoint files and reserve index and branch operations for one owner. Assign one writer for each shared file across the team.
3. Apply the project's model and effort settings per role, using its documented provider mapping where available. Record the actual settings. Report unavailable required settings and obtain authorization before substituting. Reuse compatible agents for follow-ups. Keep independent reviewers separate from authors. Agree on further delegation with the coordinator to avoid duplicate assignments.
4. Start ready owners together. Work on unassigned dependencies or wait for notifications. Intervene for changed scope, conflicts, missing decisions or blockers. Avoid duplicating an owner's investigation.

## Revise a shared contract

Identify affected consumers and compatibility requirements. Have the architecture owner record the decision, version, defaults, reference case and migration order. Preserve planning-only scope. Assign one implementation owner. Review and verify the shared change, then distribute its exact revision and migration notes to each consumer. Check adoption on each branch. Unaffected work continues. Compare ancestry and both sides of a moving base before reconciliation. Preserve other owners' history.

## Transfer control

Freeze only the checkout under verification. Coordinate exclusive resources across worktrees. Require the current owner to confirm release, revision, pending edits and running jobs before another writer takes over. Return it with the same information and explicit permission to resume. Use [handoff](../handoff/SKILL.md) for the transfer. The integration owner handles conflicts between outcomes and checks the combined result.
