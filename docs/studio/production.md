# Studio workflow and research

## An iteration

1. **Research and creative direction.** Pick a player decision or defect. Identify a comparable scene, game mechanic or first-party implementation. Describe the intended player input and observable outcome.
2. **Asset production and engineering.** Build original editable geometry, art, animation and sound where the slice needs them. Keep gameplay collision, sight lines and navigation aligned with visible obstacles. Integrate the slice into its catalog launch path.
3. **Playtesting and critique.** Play through the objective. Record the first point where the camera loses the action, controls fail, the player cannot infer a route or the game produces the wrong outcome. For defects, keep a fixture that fails against the pre-fix mechanics.
4. **Refinement and QA.** Repair the observed failure and repeat the same input. Check alternate routes, terminal conditions, retry, pause/resume, supported inputs, saves, viewport and asset delivery as applicable. Verify a clean browser console. Run the matching package suites and `npm run build`. Distinguish actual device testing from emulation.
5. **Release.** Reconcile concurrent work, inspect the PR checks and apply the documented gate. When releasing, tie the tested commit to its production deployment and repeat the affected player flow there. Record missing evidence precisely. [Development standards](../../DEVELOPMENT_STANDARDS.md)

For Quiet Protocol, start at each mission’s spawn and reach every active signal with the actual player collision radius, then reach extraction. Crown Node is a named regression case. For Aurora Hockey, place a slow or stationary puck in each corner and observe the AI move it back into play while respecting the boards. A valid test checks the puck's eventual position and continued play. Merely seeing a skater approach the puck misses the reported defect. [Quiet Protocol route suite](../../tests/quiet-protocol-routes.test.cjs)

## Artistic benchmarks

Use the following questions when reviewing gameplay footage or playing a reference. The publisher pages below identify references. The cloud network blocked those pages during initialization, so these are prompts for direct observation. No hands-on session with those titles was recorded.

| Reference | Question to bring back to an original game |
| --- | --- |
| Crimson Desert | Which background landmark remains visible as the camera drops to melee distance? [Pearl Abyss](https://crimsondesert.pearlabyss.com/en-US/Main/Index) |
| Elden Ring | At what moment does an opponent commit to its strike, and how does its pose give the player time to respond? [Bandai Namco](https://en.bandainamcoent.eu/elden-ring/elden-ring) |
| Skyrim | How does a settlement or ruin lead the player from a distant silhouette to its entrance? [Bethesda](https://elderscrolls.bethesda.net/en/skyrim) |
| Fable | How does the world communicate a consequence when the player returns? Record the specific installment and quest observed. [Xbox](https://www.xbox.com/en-US/games/fable) |
| ARC Raiders | Can the player infer a machine's search direction from motion and sound while staying behind cover? [Embark](https://arcraiders.com/) |
| Fortnite | Where does encounter readability start to suffer as visible set dressing increases? Pair observation with Epic’s memory tooling guidance. [Epic Games](https://dev.epicgames.com/documentation/en-us/fortnite/memory-management-in-unreal-editor-for-fortnite) |
| GTA V | Which street-level cues distinguish adjacent districts without looking at a map? Use licensed gameplay and publisher materials. [Rockstar Games](https://www.rockstargames.com/gta-v) |

TweetCraft's community tools identify the browser title at `tweetcraft.jai.vin` and document player-adjustable field of view and shader controls. The live title was inaccessible during initialization. Use these as questions for a browser playtest and keep third-party art out of original assets. [TweetCraft](https://tweetcraft.jai.vin/) · [Tool author's documentation](https://github.com/AndresTube/tweetcraft-scripts)

Vibe Jet’s author documents building a 3D browser game with Gemini. In the author’s gameplay capture, the player aircraft occupies the lower center while the horizon and tall structures remain visible above its wings. Its client interpolates the camera toward a desired position each animation frame before looking at a target. The interpolation uses a fixed fraction per frame. For an original chase camera, measure recovery after a sharp turn at low and high frame rates and use elapsed-time damping if settling time varies. [Author's development account](https://github.com/cedrickchee/vibe-jet) · [Gameplay capture](https://github.com/cedrickchee/vibe-jet/blob/main/docs/screenshots/game-visual.png) · [Client implementation](https://github.com/cedrickchee/vibe-jet/blob/main/game.html)

## Technology decisions for the Foundry

Start with the existing WebGL path. It already integrates the Foundry camera and game simulation. Evaluate a change against the same encounter, viewport and recorded device. Compare scene readability, frame time, initial download and first playable frame. Check the license of the exact version and any bundled assets before distribution.

| Candidate | Experiment that would justify adoption |
| --- | --- |
| Blender and glTF/GLB | Export an original articulated machine. Check axes, pivots, joint hierarchy, animation and materials in the runtime. Keep editable sources alongside export instructions. GLB can package the scene in a binary container. [Blender exporter](https://github.com/KhronosGroup/glTF-Blender-IO) · [glTF specification](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/Specification.adoc) |
| Three.js | Compare the current articulated mesh path with a skinned character and clip transitions. The official example uses an AnimationMixer and crossfades between actions. [Animation example](https://github.com/mrdoob/three.js/blob/dev/examples/webgl_animation_skinning_blending.html) |
| WebGL2 and WebGPU | Compare repeated Foundry geometry with instanced rendering on supported devices. Consider a WebGPU backend after measuring the gain and testing feature detection and fallback. [Khronos WebGL](https://github.com/KhronosGroup/WebGL) · [WebGPU specification](https://github.com/gpuweb/gpuweb) |
| Godot and WebAssembly | Compare export size, startup, input, browser headers and save behavior for the same slice. Godot 4 web exports use WebAssembly and the WebGL2 compatibility renderer. [Godot export documentation](https://github.com/godotengine/godot-docs/blob/master/tutorials/export/exporting_for_web.rst) · [WebAssembly specification](https://github.com/WebAssembly/spec) |
| Rapier | Consider a physics prototype when moving bodies, stacked objects or continuous collision justify it. Re-run tight passage, corner and fast-contact fixtures against the current collision implementation. [Rapier](https://github.com/dimforge/rapier) |
| meshoptimizer | With authored meshes, measure transfer size, decoding time and vertex work on a real scene. Inspect simplified silhouettes and moving joints at gameplay distance. [meshoptimizer](https://github.com/zeux/meshoptimizer) |

The repository already contains reference implementations for articulated vehicle silhouettes and validated checkpoint restoration. Inspect them when a slice needs similar behavior. Follow title-specific design and measure the result in context. [Aegis Verge](../Aegis-3D-upgrade.md) · [Solstice Wilds](../Solstice-Wilds.md)

## Tool selection for browser production

Use Playwright to exercise the catalog iframe with real controls. Assert a visible objective change, its saved outcome after reload, and the absence of a reward on failure. Capture the frame at the problem location for art review. A successful page load alone cannot establish these behaviors. [Playwright](https://github.com/microsoft/playwright)

For the next editable character, evaluate a Blender-to-glTF export against the existing Ironfall rig on the same camera and device. Compare silhouette, animation transitions, download size and frame time. The Blender MCP bridge is an optional authoring tool. Three.js already has a pinned distribution in the catalog. Consider Rapier when a title needs rigid-body contacts that its current collision model cannot resolve. [Blender MCP](https://github.com/ahujasid/mcp-for-blender) · [Three.js](https://github.com/mrdoob/three.js) · [Rapier](https://github.com/dimforge/rapier)
