# Three.js r187

Source: https://github.com/mrdoob/three.js/releases/tag/r187

Package: `three@0.187.0`, from https://registry.npmjs.org/three/-/three-0.187.0.tgz. Verified November 26, 2026. Archive size: 4,795,351 bytes. Archive SHA-256: `ff540832ded0cfe919764d24a3d88f3e2a05f23303f876423e4f893841e90728`. Registry SHA-1: `face29ee2de9bcc31a1b573a76f224e35e0b2894`. Three.js authors retain their MIT copyright; see LICENSE.

The build downloads the pinned public npm archive only when verified local generated files are absent or invalid. A bounded, checksummed tar reader extracts only `package/build/three.module.js` and `package/build/three.core.js`. Both files are the **original unmodified, unminified upstream modules**, including their original legal comments and relative import. No package installation, minifier or third-party dependency is required for this preparation step.

- `three.core.js` — 1,474,799 bytes; SHA-256 `613e370f76638fdef83926642bf256dc9615684922de1ce1f63a8583e5d78578`.
- `three.module.js` — 658,900 bytes; SHA-256 `104f56145899722094556490d787aae0617cc2fc3382f31df02d724ea1aee341`.

The precise approved URLs, sizes and hashes are tracked in `tools/asset-sources.json`, and preparation is implemented by `tools/fetch-public-assets.mjs`. Clean builds require access to the public provider; failed status, timeout, size or hash checks stop the build before publishing. The finished site serves these modules locally and makes no runtime CDN or npm request.

## Example modules for the Nexus Fighters Convergence arena (added December 6, 2026)

The same pinned archive also supplies three unmodified example modules, extracted by the same bounded tar reader and verified by size and SHA-256 in `tools/asset-sources.json`. They load Blender-exported GLB characters and clone skinned rigs. Pages that use them map the bare `three` import to the local `three.module.js` with an import map.

- `examples/jsm/loaders/GLTFLoader.js` (from `package/examples/jsm/loaders/GLTFLoader.js`): 119,861 bytes; SHA-256 `532ac726e120039acbcd6cf54328c57acbf7b438176afaa6951257126d11bff1`.
- `examples/jsm/utils/BufferGeometryUtils.js`: 39,153 bytes; SHA-256 `7bda2a8ba836b2bcf67cb938d4b9e1bb5d1b1bc616817103ed858c0b58296ce7`.
- `examples/jsm/utils/SkeletonUtils.js`: 11,535 bytes; SHA-256 `b1632a703206c3d830de9fcbe515696770d04b71a15ee6b50afa6d2c3298c86f`.

## Meshopt decoder for Cyber Wars (added January 1, 2027)

- `examples/jsm/libs/meshopt_decoder.module.js`: 29,256 bytes; SHA-256 `d428e73a000057c6c94bfcedc3412d0c2dc14ca8800e88553aab05113ad2bf19`. Unmodified from the same pinned archive; the decoder is by Arseny Kapoulkine, MIT. It unpacks the compressed Cyber Wars models.
