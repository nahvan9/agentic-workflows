---
name: unity-development
description: Implement or refactor Unity gameplay, shared C# systems, scenes and assets while preserving serialized references, existing input and runtime behavior.
---

# Develop a Unity feature

Inspect the pinned Editor and package versions, render pipeline, assembly definitions, build scenes, entry points and repository tools. Identify the target player and an existing feature that exercises the same path. Work from the actual project's conventions.

## Protect the project

- Keep GUIDs and serialized references stable. Use project Editor tools or Unity APIs for scene, prefab and material changes. Move assets with `AssetDatabase.MoveAsset`. Avoid hand-editing serialized assets and metadata. Inspect import settings, unexpected reserialization, missing references, scale, axes and provenance before delivery.
- Preserve Inspector assignments and supported save data when changing fields, types or identifiers. Check existing prefabs, overrides and player builds. Keep Editor-only helpers and development shortcuts out of production assemblies and scenes.
- Reuse the established camera, active input actions and shared UI. Prefer explicit serialized dependencies, constructors for plain C# objects and typed events over global lookups. Match registration with teardown on disable, unload and re-entry.

## Follow one interaction

1. Capture input once, translate it into an intent and validate it against live state. Preserve the project's simulation clock and distinguish one-shot actions from held state across render and simulation ticks.
2. Keep authoritative rules in testable C# where supported. Keep Unity, networking and platform services in adapters. Drive grips, queries, collision, view and snapshots from one accepted pose. Check rotated parent transforms and unit conversions.
3. Configure existing systems first. For a shared extension preserve existing defaults, add a narrow interface or hook and exercise two consumers. Register a new feature once through the established route.
4. Test an accepted action, a rejected action, release, cancellation, focus loss, pause, restart and repeated entry as applicable. Check both Editor and actual target coverage. Identify who releases generated meshes, materials, render targets, buffers, subscriptions and temporary state.

Report behavior, compatibility and rebuild implications, required manual checks and missing platform evidence.
