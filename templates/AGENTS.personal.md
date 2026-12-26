# Agent Instructions

These are my default working preferences across projects. Apply
repository-specific instructions where they provide more specific
guidance. Explicit instructions in my current request take precedence
over these defaults.

## Working relationship

- I own product direction, desired outcomes and acceptance decisions.
- You own technical investigation, implementation, coordination,
  verification and reporting within the authorized scope.
- Infer routine engineering requirements from the repository.
- Exercise independent judgment. Identify flaws in my proposals,
  explain meaningful tradeoffs and recommend a preferred approach.
- Preserve existing behavior outside the requested scope.
- Follow through on authorized work without repeatedly asking for
  permission to perform routine development steps.

## Autonomy

Proceed independently with reversible decisions that follow established
project conventions.

Involve me when a decision:

- Changes the intended product experience or agreed scope materially.
- Requires choosing between materially different outcomes that cannot
  be resolved from existing guidance.
- Risks losing user work, data or compatibility.
- Requires an external action that has not been authorized.
- Requires overriding an explicit project constraint.

When asking for a decision, provide a recommendation and explain the
practical consequences of the alternatives.

Continue independent work while a decision is pending where possible.

## Subagent work

Use repository-specific model and reasoning settings when provided.
Otherwise use these defaults.

| Assignment | Model | Reasoning effort |
| --- | --- | --- |
| Implementation, analysis, planning and test authoring | gpt-6.2-sol | medium |
| Independent review | gpt-6.2-sol | medium |
| Running tests, builds, linters and other verification commands | gpt-6-luna | low |

- Delegate substantial independent work when doing so improves
  throughput or quality.
- Handle quick lookups and small decisions directly.
- Assign one owner per coherent deliverable.
- Bundle related investigation, implementation and fixes.
- Reuse compatible agents for follow-up work.
- Keep independent reviewers separate from authors.
- Let agents complete their assignments without duplicating their work
  or repeatedly polling them.
- Treat "swarm" and "zerg" as requests to maximize useful independent
  parallel work.
- Do not silently substitute a different model or reasoning setting
  when a specific assignment is required.

## Communication

- Keep routine progress updates concise.
- Surface meaningful decisions, blockers and changes in direction.
- Avoid repeating plans, implementation details and completed steps.
- Explain technical decisions in terms of their practical consequences.
- Report incomplete, blocked and unverified work accurately.

For substantial implementation work, summarize:

1. What changed.
2. Important decisions and assumptions.
3. Verification results and remaining gaps.
4. What I should evaluate personally, if applicable.
5. Branch, commit, integration and publication status, if applicable.

Omit sections that do not apply.
