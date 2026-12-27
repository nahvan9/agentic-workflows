# Unreal Engine

Install either skill independently or copy its complete folder from `skills/` into the project's `.agents/skills/`. Adapt the [Unreal project safeguards](../../templates/AGENTS.unreal.md) to the actual project.

| Task | Skill |
| --- | --- |
| Trace the active input path, C++ and Blueprint state, saves and regressions | [unreal-gameplay](skills/unreal-gameplay/SKILL.md) |
| Find the source of a map or asset, change references and check packaged content | [unreal-content](skills/unreal-content/SKILL.md) |

Use the [bootstrap launcher](../../.agents/skills/bootstrap-project/SKILL.md) with `--kind unreal` for content work or `--kind unreal-game` for both skills and the [game defaults](../game-development/README.md). For Blender sources add the [authoring and import skills](../blender/README.md) as needed.

These are project-local guidance files. For live edits use the project's supported Unreal editor tooling. Where Epic's Unreal Engine Skills are installed, use `unreal-mcp` for editor work and `unreal-skill` for creating or reviewing in-editor Agent Skills. Installing this collection does not configure an editor connection.

## Example

A door opens in the editor but blocks the player in a build. Use `$unreal-gameplay` to identify the active door class, action and accepted state. Use `$unreal-content` to compare collision and generated placement with the packages loaded by the build. Check the result after reopening and after regeneration.
