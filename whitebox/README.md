# Winter Post 02

Serve this directory over HTTP. The viewer loads Three r160 and Spruce.glb. Select 05 for the isolated tree.

The tree uses the Norway Spruce recipe from [ProcThreeTree 2.17.0](https://github.com/SamG-Coder/ProcThreeTree/releases/tag/v2.17.0), seed 2203. Adapted proportions, reduced ring and curve sampling and four procedurally drawn alpha-tested shoot tiles. See TreeGen-LICENSE.txt.

To rebuild in a clean directory with bake.js, install three@0.160.0 and esbuild via npm. Extract the upstream release threejs-tree-gen-2.17.0.tgz here preserving package/src. Run `npx esbuild bake.js --bundle --outfile=b.js`, load b.js as a classic browser script in a blank HTML page, then call `await window.bake()` in the console. Replace Spruce.glb with the downloaded file after inspection.

59,552 triangles across two meshes. Blender 4.3.2 import and glTF validation passed. Desktop and portrait Chromium tested with the offline bundle. Device performance, full character skinning and final materials remain open.