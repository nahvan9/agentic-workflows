# Blender project safeguards

Record the supported Blender version, editable sources, unit and axis conventions, generators, export selection rules and destinations when adopting this section.

## Protect Blender sources

- Confirm the connected instance, blend path, scene, mode, target objects and unsaved state before editing. Preserve editable sources, libraries, packed and external dependencies, manual changes and credits.
- Check where scripts write before running them, including proof renders. Isolate destructive trials. Keep generated outputs distinct from their editable inputs and account for appended copies that need refreshing.
- Verify a known dimension, axes, parent transforms, pivot, evaluated geometry and material slots. For rigs or moving parts, inspect rest and posed contact. Record the exact source used for previews and verify exported results separately in the consuming application.
