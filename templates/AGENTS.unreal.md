# Unreal Engine project safeguards

Record the project's engine association, project descriptor, startup maps, enabled plugins, native targets, build commands and supported platforms when adopting these sections.

## Protect Unreal packages

- Confirm the project, world, package paths and object classes before live edits. When using an editor connection, discover available operations, inspect their schemas and confirm the target read-only. Distinguish source inspection from editor observations.
- Find the source of generated content before editing it. Coordinate one writer for each binary change, including map-owned external actor and object packages. Inventory unsaved work and establish a recovery point before bulk edits. Save only intended packages.
- Move or rename assets through the editor. Check referencers, generated names, configuration and runtime lookup paths. Resolve binary conflicts with the owners and preserve unresolved versions.

## Verify Unreal changes

- Keep editor-only dependencies outside runtime targets. Build affected native targets, compile affected Blueprints and inspect diagnostics and the Output Log. Exercise changed behavior in the intended map in Play in Editor.
- Verify cook, staging and actual loading in a packaged build when package paths, target dependencies or deployment rules change. Use disposable save data and identify the tested revision, platform, configuration and remaining gaps.
