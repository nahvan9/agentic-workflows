# Library reference

[Home](../README.md) · [Workflow](workflow.md) · [Prompting](prompting.md)

Use the [bootstrap launcher](../.agents/skills/bootstrap-project/SKILL.md) to select project skills. The [game development](../libraries/game-development/README.md), [Unity](../libraries/unity/README.md), [Unreal Engine](../libraries/unreal/README.md) and [Blender](../libraries/blender/README.md) collections are optional.

## Project skills

| Skill | When to use it |
| --- | --- |
| [$coordinate-development](../.agents/skills/coordinate-development/SKILL.md) | Split work and assign ownership of shared changes |
| [$offloading-tasks](../.agents/skills/offloading-tasks/SKILL.md) | Dispatch authorized work to another device and verify the returned evidence |
| [$integration](../.agents/skills/integration/SKILL.md) | Coordinate feature threads and verify a combined candidate |
| [$handoff](../.agents/skills/handoff/SKILL.md) | Resume, transfer work or route a defect |
| [$code-reviewer](../.agents/skills/code-reviewer/SKILL.md) | Review a specific change independently |
| [$verify-change](../.agents/skills/verify-change/SKILL.md) | Choose coverage, diagnose failures and report evidence |
| [$maintain-planning](../.agents/skills/maintain-planning/SKILL.md) | Keep guides, media, archives and credits current |

## Unreal Engine and Blender

| Skill | When to use it |
| --- | --- |
| [$unreal-gameplay](../libraries/unreal/skills/unreal-gameplay/SKILL.md) | Trace input, Blueprint and C++ behavior, runtime targets and persistence |
| [$unreal-content](../libraries/unreal/skills/unreal-content/SKILL.md) | Edit packages, maps, references and collision or diagnose cook and staging failures |
| [$blender-authoring](../libraries/blender/skills/blender-authoring/SKILL.md) | Preserve editable models, library dependencies, rigs and generator inputs |
| [$blender-to-unreal](../libraries/blender/skills/blender-to-unreal/SKILL.md) | Compare declared outputs, trace transform errors and recover an interrupted import |

These skills can be installed individually. The import skill includes a read-only Python checker that uses the project's own list of expected files.

## Field guides and templates

Read the [development workflow](workflow.md), [prompting guide](prompting.md), [provider guidance](provider-guidance.md) and [guide to faster verification and validation](verification.md). Start with a template for [architecture](../templates/architecture.md), [a feature](../templates/feature.md), [integration](../templates/integration.md), [human acceptance](../templates/acceptance.md) or [performance comparisons](../templates/performance.md).

## Maintaining the launcher

For targeted installs, repeat `--only SKILL` for each requested skill in place of `--kind`. This skips profile defaults and leaves project instructions unchanged. For example, `--only integration` includes its four dependencies. Profile installs keep their defaults and resolve dependencies for every selected skill.

Declare a required skill with an inline Markdown link in the body of the consuming SKILL.md. Use a relative destination of `../skill-name/SKILL.md`, as in [coordination](../.agents/skills/coordinate-development/SKILL.md). The helper follows those links recursively across collections, including links with a section fragment. Use plain text for optional suggestions. Missing, ambiguous, circular or explicitly excluded requirements stop installation before any writes.

The [helper](../.agents/skills/bootstrap-project/scripts/bootstrap.py) reads specific headings in the project, Unity, [Unreal](../templates/AGENTS.unreal.md) and [Blender](../templates/AGENTS.blender.md) templates. Keep its `section()` calls aligned with those headings. When adding distributed files, update the `SUPPORT` allowlist and [regression tests](../.agents/skills/bootstrap-project/tests/test_bootstrap.py) together. Run `python -I -B .agents/skills/bootstrap-project/tests/test_bootstrap.py` from the library root and preview against a disposable target.

## Original diagrams

These diagrams preserve the original examples. Use the written workflow and each project's instructions for current roles, verification and model choices.

[Proposed workflow source](diagrams/integration/worktree-workflow-proposed.drawio)

![Proposed workflow](diagrams/integration/worktree-workflow-proposed.drawio.png)

[Original workflow source](diagrams/integration/worktree-workflow.drawio)

![Current workflow](diagrams/integration/worktree-workflow.drawio.png)
