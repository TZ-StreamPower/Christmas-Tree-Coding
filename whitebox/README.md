# Winter Post 1.0

From the repository root run the following commands. Use Node 22+ with Three.js 0.160.0 and esbuild. For browser checks only, install playwright-core with a compatible Chromium in an isolated test environment.

```sh
npm install --no-save --package-lock=false three@0.160.0 esbuild
node whitebox/build.cjs
node --test whitebox/release.test.cjs london/tests/antigravity/addons.test.js london/tests/claude/kerbside.test.js tests/mobile-qa/modules.test.js
```

Open WinterPost.html in a WebGL2 browser. For the optional browser inspection and static export run `node whitebox/smoke.cjs WinterPost.html --inspect`. The static model omits animated walkers, snowfall and shader effects. The source entry requires the sibling london/addons directory, so serve the entire repository.

[Final checks](FINAL-QA.md) · [RC2 report](RC1-QA.md) · [Planning archive](wrap-up/README.md)

## Earlier model notes

# Winter Post 02

Serve this directory over HTTP. The viewer loads Three r160 and Spruce.glb. Select 05 for the isolated tree.

The tree uses the Norway Spruce recipe from [ProcThreeTree 2.17.0](https://github.com/SamG-Coder/ProcThreeTree/releases/tag/v2.17.0), seed 2203. Adapted proportions, reduced ring and curve sampling and four procedurally drawn alpha-tested shoot tiles. See TreeGen-LICENSE.txt.

To rebuild in a clean directory with bake.js, install three@0.160.0 and esbuild via npm. Extract the upstream release threejs-tree-gen-2.17.0.tgz here preserving package/src. Run `npx esbuild bake.js --bundle --outfile=b.js`, load b.js as a classic browser script in a blank HTML page, then call `await window.bake()` in the console. Replace Spruce.glb with the downloaded file after inspection.

59,552 triangles across two meshes. Blender 4.3.2 import and glTF validation passed. Desktop and portrait Chromium tested with the offline bundle. Device performance, full character skinning and final materials remain open.