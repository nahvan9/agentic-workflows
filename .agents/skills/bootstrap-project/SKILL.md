---
name: bootstrap-project
description: Set up or preview project-local Codex skills and AGENTS.md for software, games, Unity or Unreal projects and Blender authoring using the Agentic Workflows library.
---

# Bootstrap a project

Turn the user's description and the target repository into a small, relevant set of working agreements and local skills. Bootstrap only the requested project. Leave application scaffolding, Git initialization, global preferences, commits, publication, team messages and dashboard launch out of scope unless separately requested.

## Establish the source and target

- Use the user's named library checkout or the checkout containing this skill at `.agents/skills/bootstrap-project`. For a user installation, read the adjacent `library-path.txt` if present, or use the user's `AGENTIC_WORKFLOWS_HOME` setting. Locate `.agents/skills/bootstrap-project/scripts/bootstrap.py` and `templates/AGENTS.project.md` inside this trusted library. If moved, resolve its location before proceeding. Do not fetch or run an unknown copy.
- Use the named target or the current project root. Confirm the resolved location and applicable instructions, including nested guidance. Inspect existing skills, README, manifests, build/test scripts, CI, project settings, Git status if available, supported platforms and user constraints. Do not execute project code just to identify the project. Keep the library and target separate.
- A description is enough for an empty directory. If the user requests creation of a named directory, create it only for an actual setup. Preview for a nonexistent target can use a disposable empty directory, clearly naming the intended destination. Ask only about consequential ambiguity such as which checkout, engine or conflicting policy to adopt.

## Select by intended outcome

For specific skill installs, use `--only` once per requested skill instead of a profile. For example, `--only integration` installs integration and its dependencies, skips unrelated defaults and leaves AGENTS.md untouched. Repeat the flag for multiple skills. Do not enumerate dependencies manually. Show the resolved additions in the preview. If a required skill conflicts with an explicit exclusion, stop and explain the dependency before applying.

For project setup, start with `software` for an app, service, website, CLI or general library. Its five defaults cover review, verification, coordination, handoff and planning. Use `--exclude` for unneeded defaults, respecting dependencies. A tiny utility may need only review and verification. Avoid enabling a skill because its name appears in an unrelated dependency.

| Kind | Additional defaults |
| --- | --- |
| `game` | Playable prototype, gameplay review and performance |
| `unity` | Unity development and profiling for tools or non-game apps |
| `unity-game` | Both sets plus Unity gameplay verification |
| `unreal` | Unreal content and package workflows for tools or asset projects |
| `unreal-game` | Game defaults plus Unreal content and gameplay workflows |
| `blender` | Blender source authoring |

For a Blender-to-Unreal export and import workflow, add `--include blender-to-unreal` or install the bridge alone with `--only blender-to-unreal`. The bridge includes `scripts/check_inventory.py`. Unreal profiles and projects including Unreal skills receive package protection and verification guidance. Blender profiles and projects including Blender skills receive source protection guidance. The import skill selects both sets of guidance when creating project instructions.

Read the relevant library indexes. Add capabilities with one `--include` per skill. Examples include `design-puzzle` and `rehearse-puzzle` for a puzzle, `implement-multiplayer` for network play, `implement-hud` for menus, `implement-audio` for sound, `build-environment` for level layout, `create-fixture` and `tune-physics` for physical interactions, `storyboard-transition` for cinematics and `integrate-stage` for progression. Respect exclusions and avoid speculative future features.

Include `offloading-tasks` for projects that dispatch work to other devices. Keep device preferences in the target project and confirm authorization separately. Include `integration` for users who want parallel feature chats or combined-candidate orchestration. Installing it does not authorize outreach or launch the dashboard. Do not copy this bootstrap skill into the target. If the library lacks a specialist, use relevant core skills and state the gap.

## Preview and apply

Run the library's Python 3.12 helper with explicit absolute paths. The following is a PowerShell example for an existing directory. Substitute the selected options and a short non-sensitive goal. Keep argument values separate from executable commands.

```powershell
$script = Join-Path $library '.agents/skills/bootstrap-project/scripts/bootstrap.py'
$options = @('--library', $library, '--target', $project, '--kind', 'unity-game',
             '--include', 'design-puzzle', '--include', 'rehearse-puzzle',
             '--purpose', 'A solo puzzle game about restoring old machines.')
python -I -B $script @options
```

Review the file plan, including bundled assets and generated instructions. For advice, read-only or preview requests, report choices and stop. For an authorized setup, proceed with the same arguments plus `--apply`. The helper preflights collisions, creates missing files exclusively, keeps identical skills and preserves an existing AGENTS.md. It follows sibling SKILL.md links recursively and rejects unlisted assets, cycles or missing dependencies. Keep private files out of bundles. If the source library changes its distributed files, review its support list and tests before adopting new assets.

A differing skill requires comparison. Preserve local edits, reconcile compatible additions only within scope, and rerun the preview. Never force replacement. After an interrupted write inspect the partial result before resuming.

## Tailor and check

- For new instructions, replace generic setup advice with known facts. Add actual entry points, stack and version constraints, exact supported commands for focused tests and batch verification, protected paths, evidence locations, relevant platform rules and a concrete validation scenario. Identify missing commands honestly. Keep guidance proportionate to the project.
- For an existing AGENTS.md, read the selected template sections and add only compatible missing guidance and skill links when authorized. Preserve local policy, formatting and user changes. Respect a skills-only request. For skills-only with no existing instructions use the helper's `--skills-only` flag. Never import personal defaults, optional model settings, messaging authorization or publishing permissions automatically.
- Preserve the project's required order. The library default is focused tests during implementation, independent review of the exact staged candidate before each authorized Conventional Commit, verification of the stable batch before delivery or push, and validation against the intended user outcome. Keep human acceptance and publication separate.
- Recheck selected folders, links, support files and changes against the preview. Repeat the preview with the same options to confirm no pending copies. Report the destination, selections and reasons, skipped items, changes to instructions, missing coverage and a useful first prompt. Do not claim application tests ran during setup.
