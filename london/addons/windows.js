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

    var WOOD_WALNUT = 0x563b2a;
    var WOOD_OAK = 0x765239;
    var IRON_DARK = 0x353f49;
    var IRON_WORN = 0x4b5661;
    var BRASS_POLISHED = 0xd8ae58;
    var BRASS_WARM = 0xc99844;
    var PINE_DEEP = 0x1e5039;
    var PINE_MID = 0x296547;
    var PINE_TIP = 0x347452;
    var POT_RED = 0x86392f;
    var BAUBLE_COLORS = [0xd8a84e, 0xb02a34, 0xe2c276, 0x962531];

    // ------------------------------------------------------------------
    // Reusable hero assembly 1: Classic 0-4-0 Toy Steam Train + Coach
    // Center zone: lz in [-0.41, +0.44], completely clear of gifts & fir
    // ------------------------------------------------------------------
    function addToyTrain(side, wz, themeIdx) {
      var theme = TRAIN_THEMES[themeIdx % TRAIN_THEMES.length];
      var railY = FLOOR_Y + 0.056; // sits atop 4cm plinth + 1.6cm sleepers
      var wheelR = 0.036;
      var axleY = railY + wheelR;

      // Full-width walnut window plinth + track bed & 5 timber sleepers in center zone
      pushWindowPart('woodBox', side, wz, 0.01, FLOOR_Y + 0.020, 0.00, 0.25, 0.040, 1.74, WOOD_WALNUT);
      pushWindowPart('woodBox', side, wz, 0.01, FLOOR_Y + 0.046, 0.02, 0.142, 0.012, 0.86, WOOD_OAK);
      for (var s = 0; s < 5; s++) {
        var sz = -0.34 + s * 0.18;
        pushWindowPart('woodBox', side, wz, 0.01, FLOOR_Y + 0.053, sz, 0.130, 0.008, 0.028, WOOD_WALNUT);
      }
      // Twin brass rails (gauge = 0.088m)
      pushWindowPart('brassBox', side, wz, 0.01 - 0.044, railY + 0.004, 0.02, 0.009, 0.009, 0.84, BRASS_WARM);
      pushWindowPart('brassBox', side, wz, 0.01 + 0.044, railY + 0.004, 0.02, 0.009, 0.009, 0.84, BRASS_WARM);

      // Helper for one flanged wheelset (2 flanged wheels + 1 solid axle)
      function addWheelset(zPos) {
        pushWindowPart('ironWheel', side, wz, 0.01 - 0.042, axleY, zPos, 0.020, wheelR, wheelR, IRON_WORN, 0, Math.PI, 0);
        pushWindowPart('ironWheel', side, wz, 0.01 + 0.042, axleY, zPos, 0.020, wheelR, wheelR, IRON_WORN, 0, 0, 0);
        pushWindowPart('brassCyl', side, wz, 0.01, axleY, zPos, 0.009, 0.106, 0.009, BRASS_WARM, 0, 0, Math.PI / 2);
      }

      // Locomotive (lz in [-0.36, +0.02], facing -Z toward gift cluster)
      addWheelset(-0.27);
      addWheelset(-0.07);

      // Chassis & buffer beam (beveled enamel)
      pushWindowPart('enamelBox', side, wz, 0.01, axleY + 0.036, -0.17, 0.122, 0.032, 0.38, theme.trim);
      // Boiler (enamel cylinder along Z) & smokebox front (charcoal iron)
      pushWindowPart('paintCyl', side, wz, 0.01, axleY + 0.104, -0.20, 0.054, 0.21, 0.054, theme.loco, Math.PI / 2, 0, 0);
      pushWindowPart('paintCyl', side, wz, 0.01, axleY + 0.104, -0.32, 0.056, 0.072, 0.056, IRON_DARK, Math.PI / 2, 0, 0);
      // Flared chimney + brass rim + brass steam dome + front brass buffers
      pushWindowPart('paintCyl', side, wz, 0.01, axleY + 0.186, -0.315, 0.020, 0.090, 0.020, IRON_DARK);
      pushWindowPart('brassCyl', side, wz, 0.01, axleY + 0.233, -0.315, 0.026, 0.016, 0.026, BRASS_POLISHED);
      pushWindowPart('brassCyl', side, wz, 0.01, axleY + 0.170, -0.20, 0.025, 0.040, 0.025, BRASS_POLISHED);
      pushWindowPart('bauble', side, wz, 0.01, axleY + 0.192, -0.20, 0.024, 0.018, 0.024, BRASS_POLISHED);
      pushWindowPart('brassCyl', side, wz, 0.01 - 0.035, axleY + 0.038, -0.375, 0.013, 0.030, 0.013, BRASS_POLISHED, Math.PI / 2, 0, 0);
      pushWindowPart('brassCyl', side, wz, 0.01 + 0.035, axleY + 0.038, -0.375, 0.013, 0.030, 0.013, BRASS_POLISHED, Math.PI / 2, 0, 0);

      // Locomotive cab & beveled roof
      pushWindowPart('enamelBox', side, wz, 0.01, axleY + 0.124, -0.04, 0.122, 0.146, 0.128, theme.loco);
      pushWindowPart('enamelBox', side, wz, 0.01, axleY + 0.206, -0.04, 0.138, 0.024, 0.152, theme.roof);

      // Brass coupling rod between locomotive and festive coach
      pushWindowPart('brassCyl', side, wz, 0.01, axleY + 0.036, 0.055, 0.008, 0.082, 0.008, BRASS_POLISHED, Math.PI / 2, 0, 0);

      // Festive passenger / parcel coach (lz in [+0.09, +0.40])
      addWheelset(0.16);
      addWheelset(0.33);
      pushWindowPart('enamelBox', side, wz, 0.01, axleY + 0.036, 0.245, 0.120, 0.028, 0.31, IRON_DARK);
      pushWindowPart('enamelBox', side, wz, 0.01, axleY + 0.116, 0.245, 0.124, 0.132, 0.295, theme.coach);
      pushWindowPart('enamelBox', side, wz, 0.01, axleY + 0.190, 0.245, 0.138, 0.022, 0.32, theme.roof);
    }

    // ------------------------------------------------------------------
    // Reusable hero assembly 2: Stacked Beveled Gift Boxes with Ribbons
    // Left zone: lz in [-0.85, -0.45], completely clear of locomotive
    // ------------------------------------------------------------------
    function addGiftCluster(side, wz, paletteIdx) {
      var pal = GIFT_PALETTES[paletteIdx % GIFT_PALETTES.length];
      var baseY = FLOOR_Y + 0.040; // rests on walnut window plinth

      // Wooden display riser in left zone
      pushWindowPart('woodBox', side, wz, 0.00, baseY + 0.040, -0.65, 0.19, 0.08, 0.39, WOOD_OAK);

      var specs = [
        // [lx, bottomY, lz, sx, sy, sz, color, rotY]
        [0.005, baseY + 0.08, -0.74, 0.155, 0.18, 0.175, pal[0],  0.07],
        [0.008, baseY + 0.08, -0.55, 0.145, 0.13, 0.150, pal[1], -0.09],
        [0.005, baseY + 0.26, -0.73, 0.112, 0.115, 0.120, pal[2], 0.14]
      ];

      for (var g = 0; g < specs.length; g++) {
        var sp = specs[g];
        var cy = sp[1] + sp[4] * 0.5;
        pushWindowPart('paperBox', side, wz, sp[0], cy, sp[2], sp[3], sp[4], sp[5], sp[6], 0, sp[7], 0);
        pushWindowPart('brassBox', side, wz, sp[0], cy, sp[2], sp[3] + 0.008, sp[4] + 0.008, 0.020, BRASS_POLISHED, 0, sp[7], 0);
        pushWindowPart('brassBox', side, wz, sp[0], cy, sp[2], 0.020, sp[4] + 0.008, sp[5] + 0.008, BRASS_POLISHED, 0, sp[7], 0);
      }
    }

    // ------------------------------------------------------------------
    // Reusable hero assembly 3: Miniature Layered Fir Tree in Turned Pot
    // Right zone: lz = +0.66, y in [0.54, 1.94] (<= 1.98), depth <= 0.27m
    // ------------------------------------------------------------------
    function addMiniFir(side, wz, variantIdx) {
      var baseY = FLOOR_Y + 0.040;
      var tz = 0.66;
      var tx = 0.0;

      // Turned terracotta/enamel pot + brass rim band
      pushWindowPart('paintCyl', side, wz, tx, baseY + 0.09, tz, 0.092, 0.18, 0.092, POT_RED);
      pushWindowPart('brassCyl', side, wz, tx, baseY + 0.175, tz, 0.099, 0.018, 0.099, BRASS_POLISHED);

      // 7 layered conifer foliage tiers rising cleanly to y = 1.85m
      var tierCount = 7;
      var foliageColors = [PINE_DEEP, PINE_MID, PINE_TIP];
      for (var t = 0; t < tierCount; t++) {
        var u = t / (tierCount - 1);
        var radius = 0.130 * (1 - u * 0.68);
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
        [0.092, baseY + 0.34, tz - 0.08],
        [0.084, baseY + 0.52, tz + 0.07],
        [0.076, baseY + 0.72, tz - 0.06],
        [0.064, baseY + 0.94, tz + 0.05],
        [0.050, baseY + 1.14, tz - 0.03]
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
