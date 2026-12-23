---
name: handoff
description: Prepare or resume a concise assignment across agents, chats or worktrees, including feature delivery, shared revisions and defect reports.
---

# Transfer work

Write a self-contained continuation in the current conversation. In a coordinated run, leave it in the assigned thread for the integration owner. A handoff request alone grants no permission to modify files, transfer checkout control, publish or contact other threads.

Use the relevant lines below. Omit private details when the recipient cannot use them.

```text
Goal and stop point —
Decisions and constraints —
Owner and next authorized action —
Checkout, branch, base and tip —
Files, local edits, running jobs and release status —
Changed behavior and dependencies —
Independent review — reviewer, decision, staged tree, ordered parents and resulting commit
Tests — regression case, expected failure and focused results
Verification — revision or working state, environment, commands, run IDs, results and omissions
Validation — scenario, expected outcome, observed outcome and remaining human checks
Evidence — original reports or artifacts, limitations and open risks
Committed / pushed / integrated / human accepted / released —
```

- **Shared revision** — give affected consumers, agreed interface, compatibility, required migration or rebuild and dependency order.
- **Feature** — identify overlaps, evidence paths and what requires human evaluation. Share relevant, captioned progress captures before cleanup. Use the exact capture revision or label work in progress.
- **Defect** — give the affected revision, environment, smallest reproduction, expected and observed behavior and evidence. Separate suspected causes from observations.
- **Unfinished work** — identify which changes or artifacts exist only in one checkout and what would unblock progress.

On resume, reconcile the current request and project instructions with the actual checkout, owners, tips, edits and jobs. Confirm release before writing. Check evidence against current inputs. Continue at the first unfinished authorized step.
