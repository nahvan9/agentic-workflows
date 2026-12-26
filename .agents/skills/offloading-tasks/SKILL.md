---
name: offloading-tasks
description: Assess remote capacity or dispatch an authorized independent task to another device. Ordinary local delegation and requests for parallel work stay local by default.
---

# Offload a task

Read the project instructions and any device preferences, such as `.agents/offloading.md`. Use labels for preferred hosts, allowed workloads, resource constraints and fallback order. Keep credentials and private connection details out of shared guidance. A listed device grants no authority to message, launch jobs or publish changes. For a feasibility request, report available evidence and unknowns without dispatching work.

## Select a host

1. Identify the repository, full commit ID, required tools, expected evidence and resource needs. Keep staged checks with the actual index. Confirm the host can access the required revision through approved routes. Never copy a dirty checkout. Publishing a local commit for remote access requires separate authorization for the branch, revision and destination.
2. Check current connections and match the intended host, project and worker or dispatcher unambiguously. Confirm availability, required settings, active owners and desktop constraints before sending task details. Respect the user's target and project preferences. Consider queue, setup and transfer time alongside execution.
3. Honor existing authorization for the specific host, task, communication and follow-up. If an essential permission or capability is missing, report the gap. Use a fallback only when allowed and after confirming the original task was never dispatched or has ended without completing the work. Check for partial results and side effects before retrying.

## Dispatch once and verify

Give each task a unique label and one owner. If a dispatcher is required, have it create a dedicated worker and return its ID without executing the assignment itself. Record both host and task IDs for follow-up. Resolve a lost acknowledgement against the original queue or task history before retrying.

Send the goal, constraints, owned paths, exact revision, required settings, command or outcome, evidence and stop point. Require the worker to read its checkout's instructions and confirm identity, clean inputs and available resources before starting. Isolate runs and edits in a dedicated workspace. For changes, specify the branch, committer, independent review and integration owner. Stop on a mismatch. Keep further delegation and publication within explicit authority.

When an early feature-branch push for remote verification is authorized, confirm the owned non-protected feature branch, remote destination and exact reviewed commit. Complete required local prerequisites and focused checks first. Verify the remote tip and have the worker confirm the clean revision. Report pending broader checks separately. Integration and release retain their own authorization and verification requirements.

Keep retries and cleanup with the same worker. Inspect the original report on the executing host. Return the host label, revision, command, report ID, queue and execution times, results, reused evidence and gaps. Keep independent runs distinct. A pass on another revision cannot establish acceptance of the requested candidate.
