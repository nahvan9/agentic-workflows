# Agentic Workflows

## Bootstrap a project

1. Keep a trusted checkout of this library and install Python 3.12.
2. Copy only the [launcher SKILL.md](.agents/skills/bootstrap-project/SKILL.md) into `~/.agents/skills/bootstrap-project/`. If a launcher already exists, compare it before making changes.
3. Beside that copy, save the absolute path to this library's root in `library-path.txt` as a single UTF-8 line without quotes.
4. Open the target project in Codex and describe it. Review the preview, then ask Codex to apply the selections you want.

```text
$bootstrap-project Build a solo Unity puzzle game. Preview only.

$bootstrap-project Preview an Unreal game with Blender authoring and Blender-to-Unreal imports.
```

## Use skills directly

In a project with skills installed, type `$` followed by the skill name and your request.

```text
$code-reviewer Review the staged changes for regressions.
$verify-change Run the relevant checks and report coverage gaps.
$integration Combine the CSV export and saved search branches into a verified candidate for review.
```

## Adopt in an existing project

**With the launcher**, name the skills you want. Bootstrap includes required skills automatically and lists them in the preview.

```text
$bootstrap-project Install only code-reviewer and verify-change. Leave AGENTS.md and existing skills unchanged.

$bootstrap-project Install integration.
```

**Manually**, copy each complete skill folder into the project's `.agents/skills/`. For just one skill, copy only the first row. Skip any destination that already exists.

| From this library | To your project |
| --- | --- |
| [`.agents/skills/code-reviewer/`](.agents/skills/code-reviewer/) | `.agents/skills/code-reviewer/` |
| [`.agents/skills/verify-change/`](.agents/skills/verify-change/) | `.agents/skills/verify-change/` |

For a manual [`$integration`](.agents/skills/integration/SKILL.md) install, copy both folders above plus `integration/` (including its dashboard and references), `coordinate-development/` and `handoff/` from [the core library](.agents/skills/).

Use the same destination for [game development](libraries/game-development/skills/), [Unity](libraries/unity/skills/), [Unreal Engine](libraries/unreal/README.md) and [Blender](libraries/blender/README.md) skills. Keep `bootstrap-project` at user scope.

Projects keep local copies. Rerun the preview to compare updates before applying them.

## License

This project is licensed under the [MIT License](LICENSE).
