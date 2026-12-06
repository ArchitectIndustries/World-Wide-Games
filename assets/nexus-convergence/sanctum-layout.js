// Arcane Sanctum arena layout: the single source for gameplay collision AND the
// Blender build (art/nexus-convergence/blender/scripts/build_sanctum.py parses the
// JSON between the markers). Game space: +Y up, meters; the camera looks toward -Z.
export const SANCTUM = /*LAYOUT-BEGIN*/{
  "id": "arcane-sanctum",
  "name": "Arcane Sanctum",
  "floorRadius": 16,
  "boundRadius": 15.2,
  "killY": -12,
  "platforms": [
    {"id": "west-dais", "x": -9.5, "z": -3, "w": 5, "d": 6, "h": 1.5},
    {"id": "east-dais", "x": 9.5, "z": -3, "w": 5, "d": 6, "h": 1.5},
    {"id": "altar-step", "x": 0, "z": -8.6, "w": 5, "d": 1.8, "h": 1.4},
    {"id": "altar", "x": 0, "z": -11.6, "w": 9, "d": 4.2, "h": 2.8}
  ],
  "pillars": [
    {"x": -6, "z": 6.5, "r": 0.75, "h": 4.6},
    {"x": 6, "z": 6.5, "r": 0.75, "h": 3.4},
    {"x": -13, "z": -8.5, "r": 0.9, "h": 6.2},
    {"x": 13, "z": -8.5, "r": 0.9, "h": 5.4}
  ],
  "launchPads": [
    {"x": -4.5, "z": -3, "r": 1.1, "vy": 13.6},
    {"x": 4.5, "z": -3, "r": 1.1, "vy": 13.6}
  ],
  "crates": [[-3.5, 0, 3.5], [3.5, 0, 3.5], [-9.5, 1.5, -4], [9.5, 1.5, -2], [0, 0, 9]],
  "urns": [[-10.5, 0, 6], [10.5, 0, 6]],
  "fragmentSpots": [[0, 0, 0], [-7, 0, 9], [7, 0, 9], [-9.5, 1.5, -1.5], [9.5, 1.5, -4.5], [0, 2.8, -11.6], [-12, 0, 2], [12, 0, 2], [-3, 0, -6], [3, 0, -6], [0, 0, 12]],
  "spawns": [[-5, 0, 5, 1.5708], [5, 0, 5, -1.5708]]
}/*LAYOUT-END*/;
