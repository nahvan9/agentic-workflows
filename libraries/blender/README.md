# Blender

Each skill stands alone. Copy the complete folder from `skills/` to the project's `.agents/skills/` or use the [bootstrap launcher](../../.agents/skills/bootstrap-project/SKILL.md). Adapt the [Blender project safeguards](../../templates/AGENTS.blender.md) to the project's sources and tools.

| Task | Skill |
| --- | --- |
| Edit a model, regenerate a scene, check a rig or inspect a proof | [blender-authoring](skills/blender-authoring/SKILL.md) |
| Check a Blender export, diagnose an Unreal import or recover a failed rebuild | [blender-to-unreal](skills/blender-to-unreal/SKILL.md) |

Use `--kind blender` for authoring. For an [Unreal game](../unreal/README.md) that also builds its own Blender assets, use `--kind unreal-game --include blender-authoring --include blender-to-unreal`. For just the import workflow use `--only blender-to-unreal`. Keep its `scripts/` folder alongside the skill.

## Example

A valve handle turns around the wrong point. Check the saved assembly for an older appended handle, compare its pivot with the exported data and measure the same point on the imported mesh. The optional [inventory checker](skills/blender-to-unreal/scripts/check_inventory.py) can compare declared files and matching JSON documents before a rebuild. Verify the rotation in the consuming level separately.
