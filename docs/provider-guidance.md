# Provider guidance

[AGENTS.md](../AGENTS.md) is the shared source of repository instructions. Read the applicable instructions and selected skill in the current checkout. The `$name` notation identifies a skill even when a client does not list it. Open its `SKILL.md` directly and follow its linked references.

## Load instructions

Use the client's supported project instruction mechanism. If a target project uses a native instruction file, keep it short and reference `AGENTS.md`. Claude Code projects can use `CLAUDE.md` with `@AGENTS.md` and Gemini CLI projects can use `GEMINI.md` with `@./AGENTS.md`. Add or change those files only when the target project calls for them. Keep the canonical skills and scripts together. Recheck instructions after changing worktrees.

## Select roles and settings

Follow the project's documented model and effort requirements. If the client uses different model names, use an approved project mapping where available. Choose settings from the client's documented controls and record the actual model and effort when known. Model names across providers do not establish equivalent performance. If a user requires a specific setting and it is unavailable, report the limitation and obtain authorization before substituting.

| Role | Selection when the project leaves it open |
| --- | --- |
| Scoped implementation or test authoring | A capable coding model with sufficient reasoning effort for the task |
| Complex work | A strong reasoning model with effort suited to the uncertainty |
| Independent review | A separate authorized reviewer with strong reasoning capabilities |
| Established verification commands | A reliable model with low effort when the client supports it |

If the client has no effort control, say so and carry the role, scope and checks into the assignment. A reviewer must be independent of the author. If required independent review is unavailable, report the gap and leave the change uncommitted.

Use the client's authorized equivalents for skill commands and sessions. Report missing capabilities and continue independent work where possible. Separate simultaneous writers by worktree. Cross-session messaging, remote access and publication require their own authorization. Never invent tool results, session IDs or settings.
