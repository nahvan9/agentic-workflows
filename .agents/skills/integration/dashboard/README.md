# Integration Desk

A single coordinator updates a private JSON board. The read-only browser polls every three seconds. Expand a feature row for subagent details and copyable references. Open a thread tab for milestones, verification, activity and media. Swipe sideways through expanded captures or down to close.

The **Active agents** tree and each feature's subagent list have independent **Active only** switches, on by default. Turn off the overview switch to see inactive agents and their usage. Filled dots mark running agents. Hollow dots appear beside other agents with their reported status. The tree expands to its full height on phones and can be collapsed from its heading.

The count in the heading always shows running agents. Token totals include inactive agents even when hidden. Each feature title shows the combined lifetime usage of its thread and subagents. The right column in the tree shows individual usage. A partial total means at least one count is unavailable.

## Quick start

Run from this directory with Python 3.12+ and a new board path outside Git. These PowerShell examples use synthetic names. Replace the UUID with a real thread ID for local token lookup and Codex links.

```powershell
$board = "$HOME/integration-boards/example.json"
python desk.py $board init
python desk.py $board add api "API changes" --thread 00000000-0000-4000-8000-000000000001
python desk.py $board add design "Design review" --plan --track
python desk.py $board update api --current "Checking responses" --thread-status running --step 1 --status passed
'[{"id":"/review","name":"Reviewer","task":"Check API","status":"running","model":"example","effort":"high"}]' | python desk.py $board update api --agents
python desk.py $board serve
```

Open the printed loopback URL. Use another terminal for updates and Ctrl+C to stop. Serialize writes. Each `--agents` array replaces the previous snapshot. See `python desk.py $board update --help` for model, effort, event and other fields.

- **Add** creates active work. Use `--plan` for planning milestones.
- **Track** with `add ... --track` or `update design --mode tracked` for observation only.
- **Remove** with `update design --mode removed`. This hides the entry and its media without deleting files or stopping work. Restore with `--mode active` or `--mode tracked`. The initial integration entry stays active.
- **Attach** with `attach api path/to/image.png --caption "Response preview"`. PNG, JPEG, WebP, MP4 and WebM are copied beside the board in `<board>.media`. Supply `--revision` for a specific commit.

## Optional verification

Use `update api --revision <full-lowercase-40-character-SHA> --run path/to/build-42`. The directory ID starts with an ASCII letter or digit and may contain letters, digits, dots, underscores and hyphens (128 characters maximum). An optional UTF-8 `results.json` inside it looks like this.

```json
{
  "id": "build-42",
  "commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "task": "CI",
  "status": "passed",
  "steps": [{"step": "unit_tests", "status": "passed"}]
}
```

The ID and commit must match the folder and current revision. Use ASCII letters, digits, underscores or hyphens for task and step names. Steps start with a letter and allow up to 61 characters. Step states match `update --status`. Run states are passed, failed or stale. A pass requires a nonempty list of valid steps, each passed or reused. Inconsistent passes display as stale. Missing or mismatched evidence defaults to stale. Without a report, recent `*.txt` logs suggest running for 15 minutes. Only eligible log names appear and logs never prove success.

## Privacy

Keep boards, captures and runs outside version control. Anyone with local access to the listener can read visible board fields, including IDs, assignments, results, notes and attached media. Run directory paths and log contents stay local. For UUIDs, the server reads up to the last 4 MiB of matching rollout files under `$CODEX_HOME/sessions` (default `~/.codex/sessions`) and returns only cumulative token counts. Totals deduplicate session IDs across active and inactive work and show partial coverage when counts are missing.

Default serving binds only to 127.0.0.1. Only when explicitly authorized, `serve --tailscale` also starts foreground Tailscale Serve on a user-owned MagicDNS device. The separate proxy listener checks the owner's Tailscale login. Local access remains available. Stop with Ctrl+C. Never use public Funnel for this board.
