/* ------------------------------------------------------------------ *
 *  LondonWindows (A1) — West End Christmas Shop Window Displays.
 *  Three.js r160 plain browser script, Y-up, 1 unit = 1 metre.
 *  World-space placement at x = +/-11.36, z = 0, +/-8 (6 windows).
 *  Bounds per window: width 1.8m (Z), depth 0.3m (X), y in [0.50, 1.98].
 *  Budget: <= 12 draw calls, <= 10,000 triangles, zero external textures,
 *  no lights, no renderer, no animation loop.
 * ------------------------------------------------------------------ */
(function (global) {
  'use strict';

  var WINDOW_X = 11.36;
  var WINDOW_ZS = [-8, 0, 8];
  var SIDES = [-1, 1];
  var FLOOR_Y = 0.50;

  // Deterministic PRNG for procedural grain texture & subtle per-window variation
  function createRng(seed) {
    var s = seed >>> 0;
    return function () {
      s = (Math.imul(1664525, s) + 1013904223) >>> 0;
      return s / 4294967296;
    };
  }

  // Procedural 64x64 tileable roughness/grain DataTexture (no DOM/network dependency)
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
    tex.repeat.set(3, 3);
    tex.needsUpdate = true;
    return tex;
  }

  // Millimetre-beveled unit box [-0.5, 0.5]^3 (44 triangles, smooth chamfered edges)
  function createBeveledBoxGeometry(THREE, bevel) {
    var b = typeof bevel === 'number' ? bevel : 0.045;
    var h = 0.5;
    var i = h - b;

    // 24 vertices: 4 per face inset by bevel b
    var verts = [
      // +X face (0..3)
      h, -i, -i,  h,  i, -i,  h,  i,  i,  h, -i,  i,
      // -X face (4..7)
      -h, -i,  i, -h,  i,  i, -h,  i, -i, -h, -i, -i,
      // +Y face (8..11)
      -i,  h,  i,  i,  h,  i,  i,  h, -i, -i,  h, -i,
      // -Y face (12..15)
      -i, -h, -i,  i, -h, -i,  i, -h,  i, -i, -h,  i,
      // +Z face (16..19)
      -i, -i,  h,  i, -i,  h,  i,  i,  h, -i,  i,  h,
      // -Z face (20..23)
      i, -i, -h, -i, -i, -h, -i,  i, -h,  i,  i, -h
    ];

    var idx = [];
    function quad(a, bIdx, c, d) {
      idx.push(a, bIdx, c, a, c, d);
    }
    function tri(a, bIdx, c) {
      idx.push(a, bIdx, c);
    }

    // 6 main faces (12 tris)
    quad(0, 1, 2, 3);     // +X
    quad(4, 5, 6, 7);     // -X
    quad(8, 9, 10, 11);   // +Y
    quad(12, 13, 14, 15); // -Y
    quad(16, 17, 18, 19); // +Z
    quad(20, 21, 22, 23); // -Z

    // 12 beveled edges (24 tris)
    quad(2, 1, 10, 9);    // +X / +Y
    quad(0, 3, 14, 13);   // +X / -Y
    quad(3, 2, 18, 17);   // +X / +Z
    quad(1, 0, 20, 23);   // +X / -Z

    quad(6, 5, 8, 11);    // -X / +Y
    quad(4, 7, 12, 15);   // -X / -Y
    quad(5, 4, 16, 19);   // -X / +Z
    quad(7, 6, 22, 21);   // -X / -Z

    quad(19, 18, 9, 8);   // +Z / +Y
    quad(17, 16, 15, 14); // +Z / -Y
    quad(23, 22, 11, 10); // -Z / +Y
    quad(21, 20, 13, 12); // -Z / -Y

    // 8 corner bevel triangles (8 tris) -> Total = 44 tris
    tri(2, 9, 18);   // +X +Y +Z
    tri(1, 23, 10);  // +X +Y -Z
    tri(3, 17, 14);  // +X -Y +Z
    tri(0, 13, 20);  // +X -Y -Z
    tri(5, 19, 8);   // -X +Y +Z
    tri(6, 11, 22);  // -X +Y -Z
    tri(4, 15, 16);  // -X -Y +Z
    tri(7, 21, 12);  // -X -Y -Z

    var geom = new THREE.BufferGeometry();
    geom.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    geom.setIndex(idx);
    geom.computeVertexNormals();
    return geom;
  }

  // Flanged railway wheel aligned with axle along local X axis (radius ~1, flange at inner side -X)
  // 5-point profile x 7 radial segments -> 56 triangles per wheel (explicit flange + tread + hub)
  function createFlangedWheelGeometry(THREE) {
    var profile = [
      new THREE.Vector2(0.0, -0.48),
      new THREE.Vector2(1.00, -0.48), // inner flange back rim
      new THREE.Vector2(1.00, -0.22), // flange step
      new THREE.Vector2(0.82,  0.36), // wheel tread outer edge
      new THREE.Vector2(0.0,   0.44)  // hub boss center
    ];
    var lathe = new THREE.LatheGeometry(profile, 7);
    // Rotate so symmetry axis is along local X (pointing inward/outward across window depth)
    lathe.rotateZ(-Math.PI / 2);
    lathe.computeVertexNormals();
    return lathe;
  }

  function create(THREE) {
    if (!THREE || typeof THREE.Group !== 'function') {
      throw new Error('LondonWindows.create(THREE) requires Three.js r160');
    }

    var root = new THREE.Group();
    root.name = 'LondonWindows';

    // Shared procedural textures (owned & disposed by this module)
    var paintRoughTex = createGrainTexture(THREE, 4011, 0.42, 0.14);
    var paperRoughTex = createGrainTexture(THREE, 4027, 0.74, 0.18);
    var metalRoughTex = createGrainTexture(THREE, 4051, 0.30, 0.14);

    // Physically based materials (no pure black/white, no emissive faking)
    // Colored paint & gift paper are non-metallic; bare brass & cast iron are metallic
    var materials = {
      enamel: new THREE.MeshStandardMaterial({
        color: 0xffffff,
        roughness: 0.38,
        roughnessMap: paintRoughTex,
        metalness: 0.04
      }),
      paper: new THREE.MeshStandardMaterial({
        color: 0xffffff,
        roughness: 0.72,
        roughnessMap: paperRoughTex,
        metalness: 0.0
      }),
      wood: new THREE.MeshStandardMaterial({
        color: 0xffffff,
        roughness: 0.76,
        roughnessMap: paperRoughTex,
        metalness: 0.0
      }),
      iron: new THREE.MeshStandardMaterial({
        color: 0xffffff,
        roughness: 0.48,
        roughnessMap: metalRoughTex,
        metalness: 0.80
      }),
      brass: new THREE.MeshStandardMaterial({
        color: 0xffffff,
        roughness: 0.28,
        roughnessMap: metalRoughTex,
        metalness: 0.88
      }),
      foliage: new THREE.MeshStandardMaterial({
        color: 0xffffff,
        roughness: 0.84,
        roughnessMap: paperRoughTex,
        metalness: 0.0
      }),
      ornament: new THREE.MeshStandardMaterial({
        color: 0xffffff,
        roughness: 0.26,
        roughnessMap: metalRoughTex,
        metalness: 0.76
      })
    };

    // Shared geometries (owned & disposed by this module)
    var geometries = {
      bevelBox: createBeveledBoxGeometry(THREE, 0.055), // 44 tris
      box: new THREE.BoxGeometry(1, 1, 1),              // 12 tris
      cyl8: new THREE.CylinderGeometry(1, 1, 1, 6),     // 24 tris
      cyl6: new THREE.CylinderGeometry(1, 1, 1, 6),     // 24 tris
      wheel: createFlangedWheelGeometry(THREE),         // 56 tris
      cone: new THREE.ConeGeometry(1, 1, 7, 1, true),   // 7 tris (open bottom overlapped by lower tier)
      bauble: new THREE.IcosahedronGeometry(1, 0)       // 20 tris
    };

    // Instance buckets -> 1 InstancedMesh per bucket = exact draw-call control (target <= 10)
    var buckets = {
      enamelBox: { geo: geometries.bevelBox, mat: materials.enamel, items: [] },
      paperBox:  { geo: geometries.bevelBox, mat: materials.paper,  items: [] },
      woodBox:   { geo: geometries.box,      mat: materials.wood,   items: [] },
      paintCyl:  { geo: geometries.cyl8,     mat: materials.enamel, items: [] },
      ironWheel: { geo: geometries.wheel,    mat: materials.iron,   items: [] },
      brassCyl:  { geo: geometries.cyl6,     mat: materials.brass,  items: [] },
      brassBox:  { geo: geometries.box,      mat: materials.brass,  items: [] },
      pineCone:  { geo: geometries.cone,     mat: materials.foliage,items: [] },
      bauble:    { geo: geometries.bauble,   mat: materials.ornament,items: [] }
    };

    var dummy = new THREE.Object3D();
    var colorScratch = new THREE.Color();

    // Window-local coordinate helper:
    //   lx in [-0.145, +0.145] : depth (+lx faces toward street axis x=0)
    //   ly in [0.50, 1.98]     : world height Y
    //   lz in [-0.89, +0.89]   : along storefront width Z
    function pushWindowPart(bucketName, side, wz, lx, ly, lz, sx, sy, sz, hexColor, rx, ry, rz) {
      var faceSign = -side; // side=-1 faces +X; side=+1 faces -X
      var worldX = side * WINDOW_X + faceSign * lx;
      var worldZ = wz + faceSign * lz;

      dummy.position.set(worldX, ly, worldZ);
      dummy.rotation.set(rx || 0, (ry || 0) + (side > 0 ? Math.PI : 0), rz || 0);
      dummy.scale.set(sx, sy, sz);
      dummy.updateMatrix();

      colorScratch.setHex(hexColor);
      buckets[bucketName].items.push([dummy.matrix.clone(), colorScratch.clone()]);
    }

    // Color palettes (calibrated PBR albedos, no pure black/white)
    var TRAIN_THEMES = [
      { loco: 0x1e5638, trim: 0x8e1f28, coach: 0x8d222c, roof: 0x262e36 }, // British racing green & crimson
      { loco: 0x8f1f2a, trim: 0x1e4c36, coach: 0x1f4d3a, roof: 0x2a313a }, // Victorian crimson & pine
      { loco: 0x213b5c, trim: 0x8e2430, coach: 0x9b2a34, roof: 0x252d36 }  // Royal blue & burgundy
    ];

    var GIFT_PALETTES = [
      [0x9a212b, 0x1f5944, 0xc8a368],
      [0x243e5e, 0x9c2938, 0xd4b684],
      [0x255b43, 0x88243a, 0xc49c62]
    ];

    var WOOD_WALNUT = 0x4b3324;
    var WOOD_OAK = 0x6a4932;
    var IRON_DARK = 0x252b31;
    var IRON_WORN = 0x3b434b;
    var BRASS_POLISHED = 0xd2a854;
    var BRASS_WARM = 0xc39240;
    var PINE_DEEP = 0x1c4a35;
    var PINE_MID = 0x275e42;
    var PINE_TIP = 0x316c4c;
    var POT_RED = 0x7c342b;
    var BAUBLE_COLORS = [0xd4a44a, 0xa82630, 0xdfbe72, 0x8f222d];

    // ------------------------------------------------------------------
    // Reusable hero assembly 1: Classic 0-4-0 Toy Steam Train + Coach
    // Built with flanged wheels, solid axles, enamel paint & bare brass
    // ------------------------------------------------------------------
    function addToyTrain(side, wz, themeIdx) {
      var theme = TRAIN_THEMES[themeIdx % TRAIN_THEMES.length];
      var railY = FLOOR_Y + 0.056; // sits atop 4cm plinth + 1.6cm sleepers
      var wheelR = 0.036;
      var axleY = railY + wheelR;

      // Track bed & 5 timber sleepers along z in [-0.76, +0.34]
      pushWindowPart('woodBox', side, wz, 0.01, FLOOR_Y + 0.020, 0.00, 0.25, 0.040, 1.72, WOOD_WALNUT);
      pushWindowPart('woodBox', side, wz, 0.01, FLOOR_Y + 0.046, -0.22, 0.145, 0.012, 1.12, WOOD_OAK);
      for (var s = 0; s < 5; s++) {
        var sz = -0.70 + s * 0.24;
        pushWindowPart('woodBox', side, wz, 0.01, FLOOR_Y + 0.053, sz, 0.132, 0.008, 0.032, WOOD_WALNUT);
      }
      // Twin brass rails (gauge = 0.088m)
      pushWindowPart('brassBox', side, wz, 0.01 - 0.044, railY + 0.004, -0.22, 0.009, 0.009, 1.10, BRASS_WARM);
      pushWindowPart('brassBox', side, wz, 0.01 + 0.044, railY + 0.004, -0.22, 0.009, 0.009, 1.10, BRASS_WARM);

      // Helper for one flanged wheelset (2 flanged wheels + 1 solid brass/steel axle)
      function addWheelset(zPos) {
        // Left & right flanged wheels (flanges facing inward toward track centre)
        pushWindowPart('ironWheel', side, wz, 0.01 - 0.042, axleY, zPos, 0.020, wheelR, wheelR, IRON_WORN, 0, Math.PI, 0);
        pushWindowPart('ironWheel', side, wz, 0.01 + 0.042, axleY, zPos, 0.020, wheelR, wheelR, IRON_WORN, 0, 0, 0);
        // Solid axle spanning across both wheels (cylinder rotated onto X)
        pushWindowPart('brassCyl', side, wz, 0.01, axleY, zPos, 0.009, 0.106, 0.009, IRON_WORN, 0, 0, Math.PI / 2);
      }

      // Locomotive (z in [-0.66, -0.18], facing -Z along the window)
      addWheelset(-0.56);
      addWheelset(-0.32);

      // Chassis & buffer beam (beveled enamel)
      pushWindowPart('enamelBox', side, wz, 0.01, axleY + 0.036, -0.42, 0.125, 0.032, 0.48, theme.trim);
      // Boiler (enamel cylinder along Z) & smokebox front (dark iron)
      pushWindowPart('paintCyl', side, wz, 0.01, axleY + 0.105, -0.45, 0.056, 0.28, 0.056, theme.loco, Math.PI / 2, 0, 0);
      pushWindowPart('paintCyl', side, wz, 0.01, axleY + 0.105, -0.60, 0.058, 0.085, 0.058, IRON_DARK, Math.PI / 2, 0, 0);
      // Flared chimney (iron) + brass chimney rim + brass steam dome + front brass buffers
      pushWindowPart('paintCyl', side, wz, 0.01, axleY + 0.188, -0.59, 0.021, 0.092, 0.021, IRON_DARK);
      pushWindowPart('brassCyl', side, wz, 0.01, axleY + 0.236, -0.59, 0.027, 0.016, 0.027, BRASS_POLISHED);
      pushWindowPart('brassCyl', side, wz, 0.01, axleY + 0.172, -0.45, 0.026, 0.042, 0.026, BRASS_POLISHED);
      pushWindowPart('bauble', side, wz, 0.01, axleY + 0.194, -0.45, 0.025, 0.018, 0.025, BRASS_POLISHED);
      // Twin front brass buffers (grip/impact hardware)
      pushWindowPart('brassCyl', side, wz, 0.01 - 0.036, axleY + 0.038, -0.675, 0.013, 0.032, 0.013, BRASS_POLISHED, Math.PI / 2, 0, 0);
      pushWindowPart('brassCyl', side, wz, 0.01 + 0.036, axleY + 0.038, -0.675, 0.013, 0.032, 0.013, BRASS_POLISHED, Math.PI / 2, 0, 0);

      // Locomotive cab & beveled roof
      pushWindowPart('enamelBox', side, wz, 0.01, axleY + 0.125, -0.25, 0.124, 0.148, 0.145, theme.loco);
      pushWindowPart('enamelBox', side, wz, 0.01, axleY + 0.208, -0.25, 0.142, 0.024, 0.172, theme.roof);

      // Brass coupling rod between locomotive and festive coach
      pushWindowPart('brassCyl', side, wz, 0.01, axleY + 0.036, -0.14, 0.008, 0.095, 0.008, BRASS_WARM, Math.PI / 2, 0, 0);

      // Festive passenger / parcel coach (z in [-0.10, +0.30])
      addWheelset(-0.01);
      addWheelset(0.21);
      pushWindowPart('enamelBox', side, wz, 0.01, axleY + 0.036, 0.10, 0.122, 0.028, 0.39, IRON_DARK);
      pushWindowPart('enamelBox', side, wz, 0.01, axleY + 0.118, 0.10, 0.126, 0.136, 0.37, theme.coach);
      pushWindowPart('enamelBox', side, wz, 0.01, axleY + 0.194, 0.10, 0.140, 0.022, 0.40, theme.roof);
    }

    // ------------------------------------------------------------------
    // Reusable hero assembly 2: Stacked Beveled Gift Boxes with Ribbons
    // ------------------------------------------------------------------
    function addGiftCluster(side, wz, paletteIdx) {
      var pal = GIFT_PALETTES[paletteIdx % GIFT_PALETTES.length];
      var baseY = FLOOR_Y + 0.040; // rests on walnut window plinth

      // Wooden display riser on the left/back side behind the train
      pushWindowPart('woodBox', side, wz, -0.02, baseY + 0.045, -0.56, 0.17, 0.09, 0.44, WOOD_OAK);

      var specs = [
        // [lx, bottomY, lz, sx, sy, sz, color, rotY]
        [-0.015, baseY + 0.09, -0.64, 0.155, 0.17, 0.19, pal[0],  0.08],
        [-0.010, baseY + 0.09, -0.44, 0.145, 0.13, 0.16, pal[1], -0.10],
        [-0.012, baseY + 0.26, -0.62, 0.115, 0.11, 0.125, pal[2], 0.16]
      ];

      for (var g = 0; g < specs.length; g++) {
        var sp = specs[g];
        var cy = sp[1] + sp[4] * 0.5;
        // Beveled gift box (matte non-metallic paper)
        pushWindowPart('paperBox', side, wz, sp[0], cy, sp[2], sp[3], sp[4], sp[5], sp[6], 0, sp[7], 0);
        // Crossed metallic gold satin ribbons
        pushWindowPart('brassBox', side, wz, sp[0], cy, sp[2], sp[3] + 0.008, sp[4] + 0.008, 0.022, BRASS_POLISHED, 0, sp[7], 0);
        pushWindowPart('brassBox', side, wz, sp[0], cy, sp[2], 0.022, sp[4] + 0.008, sp[5] + 0.008, BRASS_POLISHED, 0, sp[7], 0);
      }
    }

    // ------------------------------------------------------------------
    // Reusable hero assembly 3: Miniature Layered Fir Tree in Turned Pot
    // Fits strictly inside y in [0.54, 1.94] (<= 1.98) and depth <= 0.28m
    // ------------------------------------------------------------------
    function addMiniFir(side, wz, variantIdx) {
      var baseY = FLOOR_Y + 0.040;
      var tz = 0.62;
      var tx = 0.0;

      // Turned terracotta/enamel pot + brass rim band
      pushWindowPart('paintCyl', side, wz, tx, baseY + 0.09, tz, 0.095, 0.18, 0.095, POT_RED);
      pushWindowPart('brassCyl', side, wz, tx, baseY + 0.175, tz, 0.102, 0.018, 0.102, BRASS_POLISHED);

      // 7 layered conifer foliage tiers rising cleanly to y = 1.85m
      // Radius clamped to <= 0.132m so tree never clips the 0.30m window depth
      var tierCount = 7;
      var foliageColors = [PINE_DEEP, PINE_MID, PINE_TIP];
      for (var t = 0; t < tierCount; t++) {
        var u = t / (tierCount - 1);
        var radius = 0.132 * (1 - u * 0.70);
        var tierH = 0.26 - u * 0.09;
        var tierY = baseY + 0.27 + t * 0.165;
        var rotY = t * 0.65 + variantIdx * 0.4;
        pushWindowPart(
          'pineCone',
          side,
          wz,
          tx,
          tierY,
          tz,
          radius,
          tierH,
          radius,
          foliageColors[t % foliageColors.length],
          0,
          rotY,
          0
        );
      }

      // Bare brass star finial at y = 1.90m (strictly <= 1.98m)
      var starY = baseY + 1.36;
      pushWindowPart('brassBox', side, wz, tx, starY, tz, 0.016, 0.088, 0.016, BRASS_POLISHED, 0, 0, 0);
      pushWindowPart('brassBox', side, wz, tx, starY, tz, 0.016, 0.088, 0.016, BRASS_POLISHED, Math.PI / 2, 0, 0);

      // 5 miniature baubles arranged on the street-facing side of the fir
      var baubleSpecs = [
        [0.095, baseY + 0.34, tz - 0.09],
        [0.085, baseY + 0.52, tz + 0.08],
        [0.078, baseY + 0.72, tz - 0.06],
        [0.066, baseY + 0.94, tz + 0.05],
        [0.052, baseY + 1.14, tz - 0.03]
      ];
      for (var b = 0; b < baubleSpecs.length; b++) {
        var bs = baubleSpecs[b];
        pushWindowPart(
          'bauble',
          side,
          wz,
          bs[0],
          bs[1],
          bs[2],
          0.022,
          0.022,
          0.022,
          BAUBLE_COLORS[(b + variantIdx) % BAUBLE_COLORS.length]
        );
      }
    }

    // Populate all 6 street-facing windows (x = +/-11.36, z = -8, 0, +8)
    var winIndex = 0;
    for (var si = 0; si < SIDES.length; si++) {
      var side = SIDES[si];
      for (var zi = 0; zi < WINDOW_ZS.length; zi++) {
        var wz = WINDOW_ZS[zi];
        addToyTrain(side, wz, winIndex);
        addGiftCluster(side, wz, winIndex);
        addMiniFir(side, wz, winIndex);
        winIndex += 1;
      }
    }

    // Build InstancedMeshes (1 draw call per non-empty bucket)
    var meshes = [];
    var bucketKeys = Object.keys(buckets);
    for (var k = 0; k < bucketKeys.length; k++) {
      var key = bucketKeys[k];
      var bucket = buckets[key];
      if (bucket.items.length === 0) {
        continue;
      }
      var mesh = new THREE.InstancedMesh(bucket.geo, bucket.mat, bucket.items.length);
      mesh.name = 'LondonWindows_' + key;
      for (var idx = 0; idx < bucket.items.length; idx++) {
        mesh.setMatrixAt(idx, bucket.items[idx][0]);
        mesh.setColorAt(idx, bucket.items[idx][1]);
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

    // Own-resource-only disposal (idempotent)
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

      var geoKeys = Object.keys(geometries);
      for (var g = 0; g < geoKeys.length; g++) {
        geometries[geoKeys[g]].dispose();
      }
      var matKeys = Object.keys(materials);
      for (var mt = 0; mt < matKeys.length; mt++) {
        materials[matKeys[mt]].dispose();
      }
      paintRoughTex.dispose();
      paperRoughTex.dispose();
      metalRoughTex.dispose();
    }

    root.dispose = dispose;
    root.userData.dispose = dispose;
    return root;
  }

  global.LondonWindows = {
    create: create
  };
})(typeof window !== 'undefined' ? window : globalThis);
