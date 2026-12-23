---
name: implement-audio
description: Implement and diagnose spatial sound effects, music, and audio cues with reliable event lifetimes and private listening checks.
---

# Trace a cue from cause to listener

Identify the accepted event that triggers the cue, its source position, intensity, audience, and stop condition. Decide whether it is a one-shot, a sustained loop, or a transition. Preserve a visual indication for essential gameplay information.

## Wire and mix

1. Reuse the existing cue catalog and playback routing. Give new cues stable identifiers and preserve compatibility when identifiers cross a network boundary. Record source rights and attribution.
2. Convert simulation coordinates into audio coordinates once. Check attenuation, occlusion, spatial position, and listener ownership using the same physical reference as the interaction.
3. Trigger one-shots on accepted state transitions. For loops, handle starting, changing intensity, obstruction, stopping, and interruption. Clear owned sources on restart, scene change, and disconnect.
4. Trace local and replicated events together. Prevent duplicate playback when a local action is later confirmed by the authority. Verify expected silence for denied actions.
5. Match the asset format to the playback pipeline. Check clipping, onset, decay, overlap, and relative level against surrounding cues.

## Verify privately

Keep automated tests, rehearsals, and playtests silent on the user’s speakers and headphones from launch through exit. Use private capture for sound review without changing system volume, other applications, or saved preferences. If private capture is unavailable, keep playback muted and report the listening gap.

Review captures through a private audio-capable tool. Separate signal assertions from listening observations. Report spatial direction as unverified when the capture format cannot establish it.