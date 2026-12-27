---
name: blender-authoring
description: Edit, regenerate or inspect Blender models, scenes, rigs and poses while preserving source files, dependencies and the geometry used by an exporter.
---

# Work on editable Blender assets

## Identify the source

Confirm the Blender version, file, scene, view layer, mode, selection and target objects. With a live connection, read scene information and the absolute file path to identify the owning instance. Check unsaved edits before writing. If the connection is unavailable, distinguish findings from the saved file or generator from the state of the open scene.

Trace the asset from its editable source through any generator, linked library, appended copy and downstream export. Identify which step would overwrite a manual edit. Check external paths, packed resources, missing dependencies, shared data blocks and source credits. Preserve a recoverable copy before destructive operations.

- **Generated scenes.** Inspect the script's inputs and every output path first. A preview can reset the scene, save beside the script or overwrite a tracked file before rendering. Run destructive generators in a clean background instance with isolated destinations. If locations are fixed, isolate the scripts and inputs together.
- **Linked and appended assets.** Identify the library owner, overrides and local copies. Reload changed links as appropriate. For an appended copy, locate and refresh the dependent copy deliberately, retaining local overrides. Compare geometry and any separately generated pivots, collision or pose data from the same revision.
- **Shared meshes.** Check which objects use the same data and whether a change should propagate. For an instance-specific change isolate the intended data first. Reopen the saved file to verify the intended objects changed.

## Inspect the asset the consumer will see

1. Measure a known dimension. Compare the document units, generator units, object origin, local axes and parent transform. For a hinge or slider inspect rest, intermediate and end positions against the fixed housing.
2. Check modifiers, constraints, shape keys, bind pose and animation before applying transforms. For a rig, compare the rest mesh and representative poses after any change. Check joint deformation, contact, clipping and the relationship between separately exported pose data and the rig.
3. Examine evaluated geometry for degenerate triangles, flipped faces, unintended duplicates and missing material slots. Preserve intended seams, split normals, UV scale and single-sided details. Check which node values, textures, attributes and material IDs the exporter actually reads.
4. For a moving grip, compare the hand pose, control travel and contact point at the same input value. A wrist check can pass while a fingertip slides through a button. Inspect from the intended camera and a view that exposes penetration.

Record the saved source, dependencies, generator options and exact file used for the proof. Identify which edits it includes. Leave export, import and runtime observations separate from the Blender inspection.
