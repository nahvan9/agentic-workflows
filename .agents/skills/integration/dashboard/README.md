# Integration Desk

A single coordinator updates a private JSON board. The read-only browser polls every three seconds. Expand a thread in Overview to see its three latest updates, task checklist, current status, next action and revision. Details opens the artifact gallery. Expand verification records, agent reports and earlier activity below the gallery when available. Swipe sideways through expanded captures or down to close.

The **Active** tree shows named agents and copyable references. Turn off **Active only** to include inactive agents and their usage. Filled dots mark running agents. Hollow dots appear beside other agents with their reported status. The tree expands to its full height on phones and can be collapsed from its heading.

The heading shows **Active 3/12** when three of twelve distinct sessions are running. The overview counts each thread and its subagents once. A manually reported status counts even without a thread UUID. Empty placeholders do not count. A feature's subagent count excludes its parent. Filtering keeps the denominator and lifetime token totals unchanged. Each feature title shows the combined lifetime usage of its thread and subagents. The right column shows individual usage. A partial total means at least one count is unavailable.

## Quick start

Run from this directory with Python 3.12+ and a new board path outside Git. These PowerShell examples use synthetic names. Replace the UUID with a real thread ID for local token lookup and Codex links.

```powershell
$board = "$HOME/integration-boards/example.json"
python desk.py $board init --project "Example" --task "CSV export"
python desk.py $board add api "API changes" --thread 00000000-0000-4000-8000-000000000001
python desk.py $board add design "Design review" --plan --track
python desk.py $board update api --current "Checking responses" --thread-status running --step 1 --status passed
'[{"id":"/review","name":"Reviewer","task":"Check API","status":"running","model":"example","effort":"high"}]' | python desk.py $board update api --agents
python desk.py $board serve
```

Open the printed loopback URL. Use another terminal for updates and Ctrl+C to stop. Serialize writes. Each `--agents` array replaces the previous snapshot. See `python desk.py $board update --help` for model, effort, event and other fields.

The header and browser tab show **Example | CSV export**. The board keeps both names across restarts. Without `--project`, the desk uses the folder containing the project's `.agents` directory, or **Project** for a user-level or unrecognized installation. Without `--task`, it shows **Integration desk**. Older boards use the same defaults.

Use `python desk.py $board update integration --task "Filtered CSV export"` to rename the task while the desk is running. Pass `--project` to change the project name. Use short names suitable for sharing and keep paths out of both fields. Progress updates with `--current` leave the title unchanged.

- **Add** creates active work. Use `--plan` for planning milestones.
- **Track** with `add ... --track` or `update design --mode tracked` for observation only.
- **Remove** with `update design --mode removed`. This hides the entry and its media without deleting files or stopping work. Restore with `--mode active` or `--mode tracked`. The initial integration entry stays active.
- **Attach** with `attach api path/to/image.png --caption "Response preview"`. PNG, JPEG, WebP, MP4 and WebM are copied beside the board in `<board>.media`. Supply `--revision` for a specific commit.

Update the integration owner's milestones in order, starting with step 1. Earlier steps must be passed or reused before a later one can run or finish. Reopening a dependency marks later running and completed steps stale. Recheck them in order after a revision change. Observed activity never advances milestones.

## Refresh a running dashboard

Have the owner confirm which copy serves each view. Keep the board and its adjacent `<board>.media` directory together. For static changes, reload the page after updating the served files. The server reads them on request. If the server code changes, check compatibility on a disposable copy first. Preserve a recoverable snapshot before any migration. Restart only the affected listener with its original board arguments and access settings. Never run `init` to refresh a board.

Check the existing URLs, including combined views. Compare participants, milestones, run history and attachments before and after. For an idle board compare file digests. For a live board account for new events and preserve concurrent edits. Investigate missing records before replacing anything.

## Project icons

**Merge** is the default for the header and browser tab. To set a project logo for new boards, put it at `.agents/dashboard-icon.svg` in the project, outside the installed skill. On `init` the desk looks for `.agents/dashboard-icon`, then `public/favicon`, then `favicon` at the project root. At each location it checks `.svg`, `.png`, `.ico`, `.webp`, `.jpg` and `.jpeg` in order. User-level installations skip detection.

Pass `--icon` to override detection on `init` or change a running board with `update integration`. Use a local file, `initials` for a colored monogram based on the project name, or `merge` to use the built-in symbol.

```powershell
python desk.py $board update integration --icon "path/to/logo.png"
python desk.py $board update integration --icon initials
python desk.py $board update integration --icon merge
```

Use a shareable image up to 1 MiB. Keep SVGs self-contained. The board saves a copy in `<board>.media` and serves it separately from feature previews. Run the update again to pick up changes to the source file. Existing boards without an icon keep Merge. Missing or unreadable images fall back to Merge.

## View multiple boards

For a read-only overview, select authorized boards with distinct integration owner UUIDs. Match each owner to the `integration` entry's `thread` field. Have each owner record their actual UUID on their own board if needed. Use distinct display titles and repeat `--with-board` for additional owners.

```powershell
python desk.py $board serve --title "Export" --with-board "Search" $otherBoard
```

These titles label the board tabs. The combined header shows the shared project name or **Multiple projects**, followed by **Integration desk**. It uses Merge unless all boards share a project name and icon. Selecting a board shows its own project, task and icon.

Check the combined overview, each owner view and the original evidence links or previews. The combined listener reads the original boards and can stop independently. Keep edits with the original owners. Identical feature keys remain separate across boards. Tracked rows stay outside progress totals. Use `--port` to request a specific available loopback port.

## Activity and token history

The Active list shows each subagent name, a copyable reference and any distinct task. The same labels appear when showing inactive agents. Expand a thread to see its last three updates and read-only task checkboxes. Details includes activity older than those three updates.

The server checks the board on each poll and refreshes local observations on the first poll after ten seconds or sooner when the board changes. **Refresh dashboard** forces a new scan. The sync clock records successful metric collection. Automatic reconciliation changes the displayed roster only. The saved board, milestones, evidence and media stay intact.

- Register each independent owner once. Its child sessions appear automatically. A registered thread takes precedence over the same UUID in a subagent list. A recorded delegation takes precedence over a copied roster. A unique local path resolves to its UUID.
- A local completion or cancellation clears a stale running label. Explicit blocked, failed and completed thread outcomes remain in place.
- When a turn aborts or another turn starts before the previous one closes, children still listed as running from the interrupted turn show **Unknown**. A separately registered child shows **Inactive**. Later activity in the child journal restores the live state, and terminal results remain visible. Silence alone never times out a long job.

The overview chart shows cumulative tokens and estimated USD since integration began. Each model bar shows its share, tokens and estimated cost through the selected sample. Hover over a time to inspect it and move the mouse away to resume live readings. The chart excludes tracked rows and counts each participating UUID once, using its earliest participating board start. For older boards the start is estimated from the available events. Missing sessions make the chart partial. Lifetime totals and their cost estimates use a different time window and model attribution.

## Optional verification

Use `update api --revision <full-lowercase-40-character-SHA> --run path/to/build-42`. The directory ID starts with an ASCII letter or digit and may contain letters, digits, dots, underscores and hyphens (128 characters maximum). An optional UTF-8 `results.json` inside it looks like this.

```json
{
  "id": "build-42",
  "commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "task": "CI",
  "status": "passed",
  "steps": [{"step": "unit_tests", "status": "passed", "seconds": 12}],
  "elapsedSeconds": 15,
  "waitSeconds": 3,
  "execution": "Parallel",
  "testCounts": [{"name": "unit", "total": 42, "passed": 42, "failed": 0, "skipped": 0}]
}
```

Timings, execution mode (`Sequential` or `Parallel`) and suite counts are optional display fields. Use nonnegative seconds, integer counts and short suite identifiers. These metrics provide context only.

The ID and commit must match the folder and current revision. Use ASCII letters, digits, underscores or hyphens for task and step names. Steps start with a letter and allow up to 61 characters. Step states match `update --status`. Run states are passed, failed or stale. A pass requires a nonempty list of valid steps, each passed or reused. Inconsistent passes display as stale. Missing or mismatched evidence defaults to stale. Without a report, recent `*.txt` logs suggest running for 15 minutes. Only eligible log names appear and logs never prove success.

## Credit a combined pass

The thread badge reports activity. Milestones, blockers and verification reports are separate. A passing combined run never automatically clears a failed feature.

To support reconciliation, include two additional fields in each `results.json`. Existing reports without these fields still display normally.

- `completedAt` is the actual completion time in ISO 8601 with a UTC offset. The combined run must finish strictly later. Directory names have no time semantics.
- `required` is a nonempty list of exact, case-sensitive check IDs. Normalize runner-specific aliases and parallel groups into unique `steps` before attaching. Use distinct IDs for distinct platforms or configurations. Expand umbrella suites only where actual results establish each check. Leave filtered and partial runs ineligible. The desk rejects nonempty `testFilter`, `filter`, `partial` or unnormalized `parallelSteps` for reconciliation.

For example, after a failed `unit_tests` check, this combined report can provide evidence. The original report must identify the failed step and its own earlier completion time and required checks.

```json
{
  "id": "build-10",
  "commit": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "task": "CI",
  "completedAt": "2026-01-10T10:15:00Z",
  "required": ["unit_tests", "lint"],
  "status": "passed",
  "steps": [{"step": "unit_tests", "status": "passed"}, {"step": "lint", "status": "reused"}]
}
```

Attach the latest run to each row with `update --revision` and `--run`. Inspect the underlying test results. Both required lists must be covered. Every failed check must pass freshly. Other required checks can use valid reused evidence under project policy. The desk cannot verify Git inclusion or individual tests inside a check. Only after confirming both the unchanged feature tip in the clean candidate and complete test coverage, run the following with full lowercase commit IDs and a short public scope.

```powershell
python desk.py $board reconcile api --revision $featureSha --candidate $candidateSha --run-id build-10 --scope "API unit tests, 42/42" --confirm-coverage
```

Only an active feature can show **Passed in integration**. This overlays its Verification milestone without editing the standalone milestone or report. Thread activity and other milestones stay independent. A changed report, revision, retry, replacement thread or withdrawal of the feature invalidates the displayed credit. The detail tab keeps the previous decision, scope and failure as history. Use a new run directory for every retry and recheck eligibility before confirming again.

### Direct release reuse

Record the owner-confirmed pass before the release. Attach every attempt in order using distinct directories and IDs. The very next combined attempt can retain that credit if its task is `Release` or `Final`, its candidate revision matches, and its complete passing report finishes later. Both the original failure and confirmed combined report must remain intact. The release must cover its own and the feature's required checks.

For every previously failed check, report `reused` with `from` set to the confirmed run ID and `directory` set to the exact absolute directory stored for that run. An example step on a Unix runner follows.

```json
{"step":"unit_tests","status":"reused","from":"build-10","directory":"/work/runs/build-10"}
```

The desk compares these fields locally. It never follows paths from the report. The detail view shows the standalone failure, combined pass and release ID. An intervening attempt, indirect reuse, mismatched provenance or another release ends the carryover. A fresh rerun requires a new owner decision. The dashboard can only account for attempts that were attached.

## Estimated API cost

The agent tree, feature rows and overview show estimated lifetime USD beside tokens. The desk applies the displayed model's rates to the entire session, including earlier work under other models. The rate table in `desk.py` uses [OpenAI Standard short-context pricing](https://developers.openai.com/api/docs/pricing.md) checked on 2026-12-23. It runs locally without a billing API call. Refresh the table when rates or supported model IDs change.

Uncached input is total input minus cached input. Price those two portions separately and count output once, including reasoning. Totals sum unrounded amounts once per session UUID, including inactive agents even when hidden. If rows disagree on cost for the same session and token count, the total counts those tokens once and omits the disputed cost. A dash means unavailable. A partial cost includes only sessions with a known rate and consistent token breakdown. The estimate can differ from billing because of model changes, context length, cache writes, service tiers and tools.

The chart prices each increase in input, cached input and output counters at the recorded model’s rates. A counter reset, missing breakdown or unknown rate can leave an interval unpriced. Partial amounts include only priced tokens. The overall estimate also flags missing sessions. A dash means there is no available estimate. Hover, tap or use the arrow keys to compare earlier samples. Move the mouse away or choose **Follow latest** to resume live readings.

## Privacy

Keep boards, captures and runs outside version control. Anyone with local access to the listener can read visible board fields, including IDs, assignments, results, notes and attached media. Run directory paths and log contents stay local. For registered Codex UUIDs and their observed delegations, the server reads matching local rollout files under `$CODEX_HOME/sessions` (default `~/.codex/sessions`). It scans structured activity and usage history from the beginning to recover earlier delegations, then reads appended events. The last 4 MiB supply lifetime totals. Shared views can reveal agent IDs and names, statuses, models, effort, timing, usage and estimated costs. Keep conversation text, raw logs and private identifiers out of display fields. Confirm authorization for every board before sharing a combined view.

Default serving binds only to 127.0.0.1. Only when explicitly authorized, `serve --tailscale` also starts foreground Tailscale Serve on a user-owned MagicDNS device. The separate proxy listener checks the owner's Tailscale login. Local access remains available. Stop with Ctrl+C. Never use public Funnel for this board.
