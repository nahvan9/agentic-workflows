---
name: build-environment
description: Lay out playable spaces, place existing interactive hardware, and validate traversal, lighting, imported art, and visual readability.
---

# Lay out the playable space

Start with a room that supports the intended activity. Map arrivals, focal objects, interaction points, approaches, turning space, and exits. Walk the routes at player eye height before adding detail. Include crouching, carrying, passing another player, and retreating from an obstruction when those actions are supported.

## Assemble and validate

Before regenerating a scene, identify which assets the importer can replace, including linked objects stored in separate files. Coordinate one writer for that set, check for unsaved work, and snapshot the affected files. Record the output list so recovery can distinguish newly created files from replacements. After import, compare the changed files with that list and check a known dimension, orientation, and movable pivot in the game.

1. Inventory reusable fixtures and architectural pieces. Configure existing hardware first. Extend a fixture only when the room needs a genuinely new interaction.
2. Establish a consistent coordinate system and physical units. Place the visual geometry, interaction targets, collision surfaces, and navigation boundaries from the same accepted transforms.
3. Fit collision to the task. Use simple volumes for movement, preserve meaningful openings and edges for objects, and provide precise targets for controls. Check moving geometry across its full travel.
4. Inspect imported assets for scale, pivots, normals, material assignments, UVs, and bounds. Remove accidental duplicate faces while preserving intentional seams. Record asset provenance and usage rights.
5. Light for readable silhouettes, contacts, and affordances. Check critical actions with sound muted and at the supported quality settings. Ensure essential cues survive changes in shadows and detail.
6. Batch static pieces that share visibility and materials. Keep moving parts independently controlled. Release resources on unload and verify that re-entry leaves no stale geometry.

Compare the same camera route across quality settings. Verify that physical boundaries remain consistent and that players can identify and operate important hardware.