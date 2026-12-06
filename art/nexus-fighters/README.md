# Nexus Fighters editable art library

`nexus-roster.gltf` contains all 16 original fighters as neutral-pose rigid-part meshes with named nodes, shared mesh buffers, and metallic/roughness materials. Open with a glTF 2.0-compatible editor such as Blender. Select the desired scene or import a single fighter using an editor's scene selection. The exported dimensions are scaled from game coordinates by 0.01. This is not an exported skinned animation rig: game motion uses procedural IK and poses. Model refinements need a deliberate runtime import pipeline, not a blind replacement of collision geometry.

Regenerate the external-buffer version with `npm run export:nexus-art -- ./art/nexus-export`. The checked-in self-contained asset is provided for immediate review. Geometry and material data are original; no third-party models are embedded. Art assets are outside the public deployment bundle.
