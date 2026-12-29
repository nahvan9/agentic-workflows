---
name: code-reviewer
description: Independently review a proposed change or establish the exact candidate for a pre-commit review, including amendments and merges.
---

# Review a proposed change

For a standalone review inspect the requested diff or revision read-only. Leave files and index untouched. For a pre-commit gate, the committer prepares the candidate and a separate reviewer judges it.

## Committer

- Isolate authorized hunks, including new files. Check `git diff --cached --name-status` and `git diff --cached`. Record checkout, HEAD (or unborn state), intended parents and `git write-tree` after resolving conflicts. For merges, amendments and commits rewritten by squash or rebase, review each complete result against its intended parents. A small staged delta can hide earlier changes.
- Where supported, run lint and formatting checks on the staged contents, including partially staged files. Use read-only checks or disposable copies and the project's pinned tools. Distinguish tool failures, blocking errors and advisory findings. Fix issues in scope, preserve unstaged work and repeat affected checks after restaging. Share results with the reviewer. Syntax checks do not establish runtime behavior.
- Give an independent reviewer the goal, constraints, base, parents, candidate tree, diff and available evidence. Follow the project's provider mapping and required model and effort settings. Report an unavailable required setting and obtain authorization before substituting. Keep the candidate stable. If required review is unavailable, leave the work uncommitted and report the gap.
- Resolve blockers and return the revised candidate for review. Immediately before an authorized commit, recheck HEAD, parents and tree. Reconcile any drift before committing. Check that the resulting commit matches the approved tree and parents. Record verification separately.

## Reviewer

Stay read-only and independent. Do not delegate another review, edit, stage, commit or run verification. Inspect the actual candidate, affected callers and tests. Read staged content with `git show :path` if working copies differ. For a supplied tree, read from that tree.

Trace behavior from input to outcome. Look for concrete regressions in compatibility, permissions, cancellation, repeated operations, persistence and cleanup. Compare warnings with the proposed hunks. Challenge tests that pass without exercising the change and cases that repeat coverage without detecting a distinct failure. For guidance, check conflicting instructions, links and provenance. Flag secrets and unrelated files.

For changes crossing a boundary, trace an actual caller through the affected configurations and failure paths. For example, a debug build can pass even when a release build excludes a function that an unconditional caller still needs. Review how combined changes interact even when each passed separately. Explain the observable consequence of a design concern before recommending a new abstraction or cache.

Give **approve** or **request changes** against the exact reviewed scope. Order blockers by impact with file and line, trigger, consequence and a suggested fix or regression case. Separate optional refinements and remaining uncertainty. Identify unrun coverage.
