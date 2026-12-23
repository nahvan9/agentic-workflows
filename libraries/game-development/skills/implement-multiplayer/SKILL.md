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

## Verify across roles

Exercise host, guest, borrowed control, and full party cases. Test duplicate commands, stale commands after restart, contested ownership, permitted simultaneous interactions, and malformed snapshots.

Round-trip active and parked holds. Confirm rejected actions preserve the simulation and roster. Report local simulation tests, managed loopback, remote connectivity, and platform invitation support as separate evidence.