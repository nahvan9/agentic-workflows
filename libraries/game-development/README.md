# Game development

Copy any complete folder under `skills/` to the target project's `.agents/skills/`. Each skill stands alone. Apply only the supported player counts, mechanics, platforms and persistence model. For engine-specific checks see the [Unity](../unity/README.md) and [Unreal Engine](../unreal/README.md) collections. For model authoring and export see [Blender](../blender/README.md).

| Outcome | Skill |
| --- | --- |
| Puzzle design, clues, difficulty and recovery | [design-puzzle](skills/design-puzzle/SKILL.md) |
| Reveals, travel and control handoff | [storyboard-transition](skills/storyboard-transition/SKILL.md) |
| First playable interaction | [prototype-stage](skills/prototype-stage/SKILL.md) |
| Layout, imported art, boundaries and lighting | [build-environment](skills/build-environment/SKILL.md) |
| Reusable interactive objects and their views | [create-fixture](skills/create-fixture/SKILL.md) |
| Reach, clipping, contact and release | [tune-physics](skills/tune-physics/SKILL.md) |
| Menus, prompts, focus and pointer behavior | [implement-hud](skills/implement-hud/SKILL.md) |
| Spatial playback and private mix review | [implement-audio](skills/implement-audio/SKILL.md) |
| Commands, snapshots and control ownership | [implement-multiplayer](skills/implement-multiplayer/SKILL.md) |
| Repeatable developer solutions and takeover | [rehearse-puzzle](skills/rehearse-puzzle/SKILL.md) |
| Saves, progression, replay and rewards | [integrate-stage](skills/integrate-stage/SKILL.md) |
| Playtest notes, footage and usability | [review-gameplay](skills/review-gameplay/SKILL.md) |
| Frame pacing, loading and memory budgets | [optimize-performance](skills/optimize-performance/SKILL.md) |

## Example progression

For a counterweight puzzle, first describe a solution and recoverable mistakes. Prototype the working lever with an existing input scheme, HUD and restart path. Check hand placement, clearance and release under load. Rehearse the route using legal inputs. Ask an unaided player what they think the lever does. Keep the trial isolated until progression and save integration are requested.

Use the [measurement record](../../templates/performance.md) for a baseline and comparison. For acceptance, record what a person experienced on the [identified candidate](../../templates/acceptance.md).
