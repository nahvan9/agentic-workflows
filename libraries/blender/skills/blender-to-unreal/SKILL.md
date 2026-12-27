---
name: blender-to-unreal
description: Diagnose or rebuild a Blender-to-Unreal asset pipeline, compare expected outputs without opening either editor, and verify transforms, rig data, import ownership and recovery.
---

# Trace a Blender asset into Unreal

Start with one failing asset and a known-good comparison. Record the saved blend, exporter and settings, intermediate files, importer, destination package and runtime consumer. Identify the actual import route, whether interchange files, a plugin or a custom build step. Check whether regeneration of the blend is a separate operation. A new export of a scene containing an old appended copy can reproduce stale geometry.

## Check the inventory without an import

Prefer a project inventory derived from the producer's expected outputs. Compare files before and after the run, including new or unexpected packages. Check companion data against the runtime reader's schema, identifiers, dimensions and units. For example, check that each pivot names an exported part and has three finite coordinates. Use the project's own checks for transformed or partial data.

For a declared set of outputs, the optional [read-only checker](scripts/check_inventory.py) accepts a UTF-8 JSON manifest. Adapt these illustrative paths to the project. Derive the list independently of the files being checked.

```json
{
  "files": ["Content/Props/SM_Valve.uasset", "Content/Props/SM_Handle.uasset"],
  "json_pairs": [["Art/Pivots.json", "Content/Data/Pivots.json"]]
}
```

From the project root after installation, with the adapted manifest saved as `inventory.json`, run the checker with Python 3.12.

```text
python -I -B .agents/skills/blender-to-unreal/scripts/check_inventory.py --root . --manifest inventory.json
```

`files` is a nonempty list of unique, case-exact paths to nonempty regular files. Use forward slashes relative to the supplied root. Avoid links and parent traversal. Optional `json_pairs` compare whole JSON documents by value, ignoring object key order and preserving array order and types. A difference or invalid input returns a nonzero exit code. The checker examines declared paths only. It cannot establish freshness, package validity, geometry, custom schema compliance or successful loading.

## Locate the first discrepancy

- **Missing or extra geometry.** Read the exporter's selection rules for collections, nested objects, instances, view layers and render visibility. Compare static and rigged export paths. A hidden object can still be exported. Exclude proof geometry using the actual filter and check for multiple links to the same object.
- **Pivot, scale or shading.** Follow one asymmetric landmark and a known length through local, parent, world, export and engine coordinates. Locate where units, axis order, handedness and pivot offsets change. Account for importer conversions and negative scales before changing winding. Test a mirrored instance, a single-sided face, split normals, UV seams and material indices. Compare moving parts against the fixed body throughout travel.
- **Evaluated meshes and rigs.** For custom Blender Python exporters, inspect the evaluated object and preserve per-corner data through triangulation. Release temporary meshes with `to_mesh_clear()` on the owning object in `finally`. Keep temporary rest poses and export transforms out of the saved source. Validate the target skeleton, bone identities, bind transforms, influence limits, normalized weights and any paired data or checksums together.
- **Works only in the editor.** Trace the emitted name through import rules, runtime lookup and cook or staging configuration. Check whether the runtime loads a package or opens companion data by filename. Exercise that lookup in a packaged build.

## Run and recover

1. Inventory dirty files, map packages, external actors and side effects of each step. An exporter can replace project data before an import begins. Isolate trial runs, including any scripts that write relative to themselves. Coordinate one writer and preserve a recovery point covering the real output set.
2. Use the project's supported versions and launchers. For a Blender command-line export, preserve argument order. Load the input file before the script and place `--python-exit-code 1` before `--python` so script exceptions produce a failure status. For an Unreal commandlet confirm the editor target and required modules are built and the target packages are free for writing.
3. Inspect each exit status, completion log and changed file. On failure retain logs and partial output. Compare with the initial inventory, separate newly created files from replacements and restore only owned changes within scope. Check for stale intermediates before retrying.
4. Reopen the intended Unreal asset and level. Compare the landmark, dimensions, surface scale, collision, full travel and contact from the intended camera. Report inventory, export, import, editor and packaged results separately.
