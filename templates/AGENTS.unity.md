# Unity project safeguards

Merge the applicable sections into the project's instructions. Record the pinned Editor, render pipeline, packages, target platforms, supported input devices, fixed timestep and actual launchers.

## Protect assets and player data

- Preserve GUIDs. Never hand-edit scenes, prefabs, materials or metadata. Use the project's Editor tools, serialized APIs or established runtime composition. Move or rename assets through Unity's AssetDatabase. Never discard or regenerate existing metadata. Review import settings, dependencies, licensing, credit and unexpected reserialization.
- Isolate simulation, rules, completion, progression and economy in engine-independent C# where the architecture supports it. Keep engine components, rendering, transport and platform adapters at the boundary. Avoid string-based object lookup and message dispatch. Use explicit dependencies and lifecycle-safe event subscription.
- Preserve cameras, input bindings and control handoff unless explicitly in scope. Reuse shared views, input actions, menus and accessible device prompts. Exercise the changed consumer and a reference consumer.
- Preserve saves, identities, unlocks, rewards and replay compatibility. Use the project's platform abstraction. Keep account identifiers and keys private. Isolate test profiles and disposable progress. Keep debug tools, rehearsals and test shortcuts out of retail builds.

## Work safely

- Prefer managed launchers with isolated working copies, logs and caches. Keep one active verification owner per stable checkout. Never terminate by image name. Release only owned workers and leases, including on failure.
- During uninterrupted desktop use coordinate one low-impact headless operation at a time across checkouts. Defer rendering, heavy checks and display changes. Preserve focus, real input, clipboard, audio devices and system settings. Use virtual input and private captures.
- Keep automated audio inaudible from launch through exit. Preserve saved preferences. If private capture is unavailable, stay muted and report what remains unverified.
- Distinguish pure logic, Edit Mode, Play Mode, standalone, rendered, network, target device and human evidence. Check discovery and actual execution. A headless pass cannot establish displayed performance, visual quality or physical device behavior.
- Verify the combined internal build on the identified clean candidate and retain matching artifacts, checksum and evidence. Confirm supported platforms separately. Human evaluation and retail release are distinct decisions.
