---
name: integrate-stage
description: Integrate a playable stage into campaign progression, checkpoints, saves, replays, rewards, and results.
---

# Integrate a stage into progression

Use this workflow when campaign or persistence changes are in scope. Map the intended route before promoting an isolated prototype.

- Record stable stage identity, entry conditions, live state, completion event, next checkpoint, and replay destination. Include interrupted travel, restart, and the final results flow.
- After inserting, moving or removing a stage, test transitions at the affected positions, including changes to the opening or ending. Enter through normal progression with only the state players can carry forward. Check that required routes are open or can be unlocked and that reachable resources suffice for the objective under the active settings.
- Preserve existing identifiers, serialized values, and earned progress. Append or migrate entries according to the project’s compatibility rules. Keep development-only entries separate from durable campaign ordering.
- Trace completion through the authoritative simulation, presentation, save service, and next destination. Handle failed writes before treating progress as durable. Preserve the distinction between shared session progress and each participant’s personal rewards.
- Distinguish a temporary write failure from a newer save by another writer. Test retry with the current visit intact and confirm that a stale retry cannot overwrite the newer file. If a recovery choice discards unsaved progress or disconnects peers, explain that consequence before confirmation.
- When a player can start from an archived result, use a disposable profile with unsaved work. Reject a damaged source or a destination that resolves to the archive itself. Force a checkpoint failure and verify that both the live work and the original file survive. For a self-contained copy, move the test archive aside and confirm the new session resumes with its own edits.
- Check arrival, travel, interface restoration, and control ownership across solo and supported multiplayer paths. Validate network state and protocol compatibility where relevant. Confirm that replay and rehearsal cannot overwrite ordinary progress.
- Exercise a new save, an older compatible save, interrupted resume, restart, replay, completed history, and participant departure or return where supported. When a route or record format changes, validate the route and record count together. Reject inconsistent data without overwriting the original, and leave unavailable historical measurements unknown. Verify normal player access separately from development selection.
- For versioned stage presets, keep a fixed example from each supported format. Validate the original before upgrading and detect duplicate keys before a parser can discard them. Apply historical defaults at each migration step. Verify that a second upgrade changes nothing, values behind disabled options survive an editor round trip, and the runtime reads the intended settings. Preview on a copy and confirm that loading malformed or newer unsupported data leaves the source intact.
- Update the relevant walkthroughs and progression documentation. Report schema or protocol changes, required content rebuilds, verification evidence, and remaining compatibility or multiplayer gaps.
