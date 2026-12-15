/* ------------------------------------------------------------------ *
 *  LondonStreet (A2) — Victorian Cast-Iron Bollards, Wet Curbside
 *  Drain Grates, and Upward-Facing Curb Snow Drifts.
 *  Three.js r160 plain browser script, Y-up, 1 unit = 1 metre.
 *  Placement along x = +/-4.72, z = +/-2, +/-6, +/-10 (12 stations).
 *  Datum: gutter base y = 0.05, curb top y = 0.112.
 *  Clears lamp posts (x=+/-4.55, z=-26,-16,-7,3.5,24), telephone
 *  kiosks ((3.8,5.75), (-3.8,-10)), and carriageways (|x|>=5.0).
 *  Budget: <= 8 draw calls, <= 6,000 triangles, zero external textures,
 *  no lights, no renderer, no animation loop.
 * ------------------------------------------------------------------ */
(function (global) {
  'use strict';

  var CURB_X = 4.72;
  var STATION_ZS = [-10, -6, -2, 2, 6, 10];
  var SIDES = [-1, 1];
  var BASE_Y = 0.05;
  var CURB_TOP_Y = 0.112;

  function createRng(seed) {
    var s = seed >>> 0;
    return function () {
      s = (Math.imul(1664525, s) + 1013904223) >>> 0;
      return s / 4294967296;
    };
  }

  // Procedural 64x64 roughness grain texture (zero DOM/network dependency)
  function createGrainTexture(THREE, seed, baseVal, spread) {
    var size = 64;
    var data = new Uint8Array(size * size * 4);
    var rand = createRng(seed);
    for (var i = 0; i < size * size; i++) {
      var v = Math.max(0, Math.min(255, Math.round((baseVal + (rand() - 0.5) * spread) * 255)));
      var o = i * 4;
      data[o] = v;
      data[o + 1] = v;
      data[o + 2] = v;
      data[o + 3] = 255;
    }
    var tex = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(2, 2);
    tex.needsUpdate = true;
    return tex;
  }

  // Millimetre-beveled unit box [-0.5, 0.5]^3 (44 triangles)
  function createBeveledBoxGeometry(THREE, bevel) {
    var b = typeof bevel === 'number' ? bevel : 0.06;
    var h = 0.5;
    var i = h - b;
    var verts = [
      h, -i, -i,  h,  i, -i,  h,  i,  i,  h, -i,  i,
      -h, -i,  i, -h,  i,  i, -h,  i, -i, -h, -i, -i,
      -i,  h,  i,  i,  h,  i,  i,  h, -i, -i,  h, -i,
      -i, -h, -i,  i, -h, -i,  i, -h,  i, -i, -h,  i,
      -i, -i,  h,  i, -i,  h,  i,  i,  h, -i,  i,  h,
      i, -i, -h, -i, -i, -h, -i,  i, -h,  i,  i, -h
    ];
    var idx = [];
    function quad(a, bIdx, c, d) {
      idx.push(a, bIdx, c, a, c, d);
    }
    function tri(a, bIdx, c) {
      idx.push(a, bIdx, c);
    }
    quad(0, 1, 2, 3);
    quad(4, 5, 6, 7);
    quad(8, 9, 10, 11);
    quad(12, 13, 14, 15);
    quad(16, 17, 18, 19);
    quad(20, 21, 22, 23);
    quad(2, 1, 10, 9);
    quad(0, 3, 14, 13);
    quad(3, 2, 18, 17);
    quad(1, 0, 20, 23);
    quad(6, 5, 8, 11);
    quad(4, 7, 12, 15);
    quad(5, 4, 16, 19);
    quad(7, 6, 22, 21);
    quad(19, 18, 9, 8);
    quad(17, 16, 15, 14);
    quad(23, 22, 11, 10);
    quad(21, 20, 13, 12);
    tri(2, 9, 18);
    tri(1, 23, 10);
    tri(3, 17, 14);
    tri(0, 13, 20);
    tri(5, 19, 8);
    tri(6, 11, 22);
    tri(4, 15, 16);
    tri(7, 21, 12);

    var geom = new THREE.BufferGeometry();
    geom.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    geom.setIndex(idx);
    geom.computeVertexNormals();
    return geom;
  }

  // Turned Westminster Victorian cast-iron bollard (height 0.92m, base radius 0.092m)
  // 11 profile points (10 segments) x 9 radial segments = 180 triangles per bollard
  function createBollardGeometry(THREE) {
    var profile = [
      new THREE.Vector2(0.092, 0.000), // grounded base at y = CURB_TOP_Y
      new THREE.Vector2(0.092, 0.090), // plinth foot
      new THREE.Vector2(0.076, 0.130), // chamfered plinth shoulder
      new THREE.Vector2(0.068, 0.240), // lower shaft
      new THREE.Vector2(0.060, 0.620), // tapered main shaft
      new THREE.Vector2(0.072, 0.665), // impact collar ring
      new THREE.Vector2(0.056, 0.705), // upper neck groove
      new THREE.Vector2(0.068, 0.785), // head swell
      new THREE.Vector2(0.062, 0.855), // dome shoulder
      new THREE.Vector2(0.036, 0.902), // finial dome
      new THREE.Vector2(0.000, 0.920)  // apex
    ];
    var lathe = new THREE.LatheGeometry(profile, 9);
    lathe.computeVertexNormals();
    return lathe;
  }

  // Upward-facing snow drift dome (only upper hemisphere -> snow strictly on upward surfaces)
  // 7 radial x 3 vertical rings -> 42 triangles per drift
  function createSnowDomeGeometry(THREE) {
    var geom = new THREE.SphereGeometry(1, 7, 3, 0, Math.PI * 2, 0, Math.PI * 0.48);
    geom.computeVertexNormals();
    return geom;
  }

  function create(THREE) {
    if (!THREE || typeof THREE.Group !== 'function') {
      throw new Error('LondonStreet.create(THREE) requires Three.js r160');
    }

    var root = new THREE.Group();
    root.name = 'LondonStreet';

    // Procedural roughness textures (owned & disposed by this module)
    var ironRoughTex = createGrainTexture(THREE, 5101, 0.48, 0.16);
    var wetRoughTex = createGrainTexture(THREE, 5119, 0.24, 0.10);
    var snowRoughTex = createGrainTexture(THREE, 5147, 0.90, 0.10);

    // Physically based materials (calibrated albedos, wet iron low roughness, non-metallic snow)
    var materials = {
      castIron: new THREE.MeshStandardMaterial({
        color: 0xffffff,
        roughness: 0.48,
        roughnessMap: ironRoughTex,
        metalness: 0.80
      }),
      wornBrass: new THREE.MeshStandardMaterial({
        color: 0xffffff,
        roughness: 0.28,
        roughnessMap: wetRoughTex,
        metalness: 0.88
      }),
      wetIron: new THREE.MeshStandardMaterial({
        color: 0xffffff,
        roughness: 0.25, // wet meltwater zone has reduced roughness
        roughnessMap: wetRoughTex,
        metalness: 0.82
      }),
      wetSump: new THREE.MeshStandardMaterial({
        color: 0xffffff,
        roughness: 0.18, // damp drainage channel
        roughnessMap: wetRoughTex,
        metalness: 0.12
      }),
      snow: new THREE.MeshStandardMaterial({
        color: 0xffffff,
        roughness: 0.92,
        roughnessMap: snowRoughTex,
        metalness: 0.0
      })
    };

    var geometries = {
      bollard: createBollardGeometry(THREE),            // 180 tris
      collar: new THREE.CylinderGeometry(1, 1, 1, 8),   // 32 tris
      bevelBox: createBeveledBoxGeometry(THREE, 0.08),  // 44 tris
      barBox: new THREE.BoxGeometry(1, 1, 1),           // 12 tris
      snowDome: createSnowDomeGeometry(THREE)           // 42 tris
    };

    // 6 InstancedMeshes total (limit <= 8 draw calls)
    var buckets = {
      bollardIron:   { geo: geometries.bollard,  mat: materials.castIron,  items: [] },
      bollardBrass:  { geo: geometries.collar,   mat: materials.wornBrass, items: [] },
      grateFrame:    { geo: geometries.bevelBox, mat: materials.wetIron,   items: [] },
      grateBars:     { geo: geometries.barBox,   mat: materials.wetIron,   items: [] },
      grateSump:     { geo: geometries.barBox,   mat: materials.wetSump,   items: [] },
      curbSnow:      { geo: geometries.snowDome, mat: materials.snow,      items: [] }
    };

    var dummy = new THREE.Object3D();
    var colorScratch = new THREE.Color();
    var rand = createRng(20261215);

    function pushInst(bucketName, x, y, z, sx, sy, sz, hexColor, rx, ry, rz) {
      dummy.position.set(x, y, z);
      dummy.rotation.set(rx || 0, ry || 0, rz || 0);
      dummy.scale.set(sx, sy, sz);
      dummy.updateMatrix();
      colorScratch.setHex(hexColor);
      buckets[bucketName].items.push([dummy.matrix.clone(), colorScratch.clone()]);
    }

    var IRON_CHARCOAL = 0x242a31;
    var IRON_WET = 0x1e252c;
    var IRON_GRATE_BAR = 0x2c343d;
    var SUMP_WET = 0x171d23;
    var BRASS_SCUFF = 0xc69c4f;
    var SNOW_FRESH = 0xdde7f0;
    var SNOW_PACKED = 0xcfdbe6;

    for (var si = 0; si < SIDES.length; si++) {
      var side = SIDES[si];
      var bx = side * CURB_X;

      for (var zi = 0; zi < STATION_ZS.length; zi++) {
        var bz = STATION_ZS[zi];

        // 1. Cast-iron Victorian bollard grounded on curb top (y = 0.112)
        //    Radius 0.092m -> |x| in [4.628, 4.812], clears kiosks (<=4.52), lamps, and road (>=5.00)
        pushInst('bollardIron', bx, CURB_TOP_Y, bz, 1, 1, 1, IRON_CHARCOAL, 0, rand() * Math.PI * 2, 0);

        // Worn bare-brass scuff ring at waist/impact collar (y = 0.112 + 0.665)
        pushInst('bollardBrass', bx, CURB_TOP_Y + 0.665, bz, 0.0735, 0.022, 0.0735, BRASS_SCUFF);

        // Small upward-facing snow cap resting on the bollard finial dome
        pushInst('curbSnow', bx, CURB_TOP_Y + 0.892, bz, 0.048, 0.024, 0.048, SNOW_FRESH);

        // 2. Wet curbside cast-iron gully drain grate at gutter base (y = 0.050)
        //    Tucked cleanly along outer curb edge |x| in [4.74, 4.97] (< 5.0 carriageway)
        var gx = side * 4.855;
        var gz = bz + 0.56;
        // Recessed wet sump plate (bottom at y = 0.050)
        pushInst('grateSump', gx, BASE_Y + 0.006, gz, 0.21, 0.012, 0.42, SUMP_WET);
        // Beveled wet cast-iron perimeter frame (y = 0.050..0.072)
        pushInst('grateFrame', gx, BASE_Y + 0.011, gz, 0.23, 0.022, 0.45, IRON_WET);
        // 6 wet transverse cast-iron grate bars (y = 0.068..0.078)
        for (var b = 0; b < 6; b++) {
          var barZ = gz - 0.165 + b * 0.066;
          pushInst('grateBars', gx, BASE_Y + 0.023, barZ, 0.185, 0.010, 0.026, IRON_GRATE_BAR);
        }

        // 3. Upward-facing settled snow drifts along curb top (y = 0.112)
        //    Placed near each bollard while clearing lamp posts (z=-7, 3.5) and wet drain grates
        var drift1Z = bz - 0.26 - rand() * 0.06;
        var drift1W = 0.12 + rand() * 0.03; // |x| max = 4.72 + 0.15 = 4.87 < 5.0
        var drift1L = 0.20 + rand() * 0.06;
        var drift1H = 0.036 + rand() * 0.020;
        pushInst('curbSnow', bx, CURB_TOP_Y, drift1Z, drift1W, drift1H, drift1L, SNOW_FRESH, 0, (rand() - 0.5) * 0.20, 0);

        var drift2Z = bz + 0.22;
        var drift2W = 0.10 + rand() * 0.03;
        var drift2L = 0.16 + rand() * 0.05;
        var drift2H = 0.026 + rand() * 0.016;
        pushInst('curbSnow', side * (CURB_X - 0.05), CURB_TOP_Y, drift2Z, drift2W, drift2H, drift2L, SNOW_PACKED, 0, (rand() - 0.5) * 0.18, 0);
      }
    }

    var meshes = [];
    var keys = Object.keys(buckets);
    for (var k = 0; k < keys.length; k++) {
      var key = keys[k];
      var bucket = buckets[key];
      if (bucket.items.length === 0) {
        continue;
      }
      var mesh = new THREE.InstancedMesh(bucket.geo, bucket.mat, bucket.items.length);
      mesh.name = 'LondonStreet_' + key;
      for (var i = 0; i < bucket.items.length; i++) {
        mesh.setMatrixAt(i, bucket.items[i][0]);
        mesh.setColorAt(i, bucket.items[i][1]);
      }
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.instanceColor) {
        mesh.instanceColor.needsUpdate = true;
      }
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      root.add(mesh);
      meshes.push(mesh);
    }

    var disposed = false;
    function dispose() {
      if (disposed) {
        return;
      }
      disposed = true;
      for (var m = 0; m < meshes.length; m++) {
        if (meshes[m].parent === root) {
          root.remove(meshes[m]);
        }
        if (typeof meshes[m].dispose === 'function') {
          meshes[m].dispose();
        }
      }
      meshes.length = 0;

      var gKeys = Object.keys(geometries);
      for (var g = 0; g < gKeys.length; g++) {
        geometries[gKeys[g]].dispose();
      }
      var mKeys = Object.keys(materials);
      for (var mt = 0; mt < mKeys.length; mt++) {
        materials[mKeys[mt]].dispose();
      }
      ironRoughTex.dispose();
      wetRoughTex.dispose();
      snowRoughTex.dispose();
    }

    root.dispose = dispose;
    root.userData.dispose = dispose;
    return root;
  }

  global.LondonStreet = {
    create: create
  };
})(typeof window !== 'undefined' ? window : globalThis);
