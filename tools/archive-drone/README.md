# Archive drone presentation prototype

Opt in with `games/nexus-fighters/arena.html?stage=archive&sentinel=drone`.
Default Arcane Sanctum and the base Archive preview remain unchanged. The portable GLB is derived from the exact vertex/face and PBR material recipe used to author the five original pieces in Blender. It is not the native Blender-host export and does not contain authored animation clips. Rebuild it using:

```sh
python tools/archive-drone/pack.py tools/archive-drone/mesh-recipe.json assets/nexus-convergence/archive-drone.glb
```

The charge and strike ray only visualize the existing simulation's locked ground cue and strike event. They never select targets, change the dodge window, move fighters, alter damage or add a collision volume. Reduced motion suppresses hover and lowers intensity. A failed GLB load falls back to the existing Archive sentinel.

Art direction reference: Capcom's original Power Stone showcase (https://www.youtube.com/watch?v=XU1p9dVCweU). Use arena movement, contested objects and readable transformations as design benchmarks. All Nexus art here is original; no reference assets are embedded. This prototype only replaces the sentinel in the opt-in variant, not the entire arena or fighter roster.
