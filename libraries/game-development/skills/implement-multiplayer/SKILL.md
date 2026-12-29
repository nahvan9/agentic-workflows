---
name: implement-multiplayer
description: Implement authoritative multiplayer commands, state snapshots, admission, ownership handoffs, and disconnect recovery with validation and compatibility checks.
---

# Trace one multiplayer action

Record who requests the action, when it is permitted, what changes on acceptance, and what each peer should display. Follow the command from input through authority validation and back to the replicated view.

## Protect authoritative state

1. Validate sender identity, controlled actor, session or round, sequence, phase, action bounds, and finite numeric values. Recheck reach, visibility, ownership, and physical eligibility against authoritative state.
2. Execute accepted commands through the same gameplay operations used locally. Denied commands should leave gameplay unchanged. Advance the authoritative simulation once and distribute its accepted state.
3. Decode snapshots into temporary state. Validate lengths, indices, ranges, ownership, and relationships before publishing the complete update. Reject malformed late fields without partially changing live state.
4. Include persistent grips, movable fixtures, transient input where needed, and ownership transitions. Version incompatible wire changes on both ends and maintain explicit adapters for supported versions.
5. Define admission windows and disconnect behavior. Clear transient input on departure, preserve permitted parked holds, and keep player identity associated with the correct actor during handoffs.

Track the wire protocol separately from the game version. Reject unsupported peers before admission. To catch a decoder that rejects legal state, replay a recorded host sequence through the guest decoder and compare accepted updates by sequence number. Include transitions and boundary values.

When combining branches, compare message layouts and their meaning even if both branches chose the same protocol number. Give incompatible combined behavior a distinct version and check that both earlier builds are rejected unless explicitly supported.

## Compare connection routes

Test invitation lookup, transport and host admission separately. A direct connection to a test room can bypass the normal join flow. Exercise the player-facing path too, including rejection of revoked invitations and recovery with a fresh one.

For a direct versus relayed comparison, keep the build, machines, roles, party size and input sequence fixed. Confirm the actual route on each run and repeat in reverse order. Match host and guest samples by round, phase and player slot. Report acknowledgement delay, round-trip time and gaps between snapshots separately. Label summaries of window percentiles explicitly and report the longest gap. A median of window p95s cannot establish the p95 of all samples.

## Verify across roles

Exercise host, guest, borrowed control, and full party cases. Test duplicate commands, stale commands after restart, contested ownership, permitted simultaneous interactions, and malformed snapshots.

For alternating turns, exercise a full handoff from host to guest and back. On each turn, confirm the waiting player cannot advance play while the active player acts. Keep both peers connected until the host observes control returning and confirm the same guest is still on the roster at that point. Test departure separately so disconnect recovery cannot pass as a normal handoff.

For delta snapshots, keep a bounded history per peer. Choose a base that the receiving peer has acknowledged. Send a full snapshot when the base is unavailable, the session changes or the delta saves no space. Reconstruct and validate the entire update before publishing or acknowledging it. Test a lost acknowledgement, an evicted base and a malformed final range. Check that rejection leaves state intact and a full update restores agreement.

Drop the snapshot containing a one-time result. Deliver a later snapshot after play has moved on and verify that the guest recovers the correct outcome without replaying its effects. Reject contradictory updates for the same result and clear it at the intended reset boundary.

For a required briefing, deliver the first guest snapshot after the transition has finished. The guest should still see the pending briefing once. Repeat the snapshot during the reveal and while acknowledgement is in flight. Verify it neither restarts the animation nor reopens a dismissed briefing. Verify that movement or interaction input bundled with an acknowledgement cannot trigger gameplay during the briefing. Reject mixed commands if the protocol requires separate messages. Check that acknowledgements from a previous round cannot dismiss a new prompt.

Round-trip active and parked holds. Confirm rejected actions preserve the simulation and roster. Report local simulation tests, managed loopback, remote connectivity, and platform invitation support as separate evidence.
