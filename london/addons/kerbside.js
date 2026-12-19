/* ------------------------------------------------------------------ *
 *  LondonKerbside (A4) — pedestrian island street furniture.
 *  Three.js r160 plain browser script, Y-up, 1 unit = 1 metre.
 *
 *  window.LondonKerbside.create(THREE) -> THREE.Group (world space)
 *    group.dispose()        frees geometries and materials it owns
 *    group.userData.budget  { drawCalls, triangles, props }
 *
 *  Contents: two cylindrical pillar boxes, a roast-chestnut barrow with
 *  a glowing brazier, and two cast-iron and timber benches, placed on the
 *  snowbound island (|x| < 4.4, top at y = 0.04) clear of the tree,
 *  kiosks, lamps and bollards.
 *
 *  Budget: <= 10 draw calls, <= 8,000 triangles. No textures, lights,
 *  renderer, timers or animation loop. Original geometry, no lettering
 *  or insignia.
 * ------------------------------------------------------------------ */
(function (global) {
  'use strict';

  var GROUND_Y = 0.04;
  var TAU = Math.PI * 2;

  // Prop placements. rot turns the prop's local +z (its front) about Y.
  var LAYOUT = {
    pillarBoxes: [
      { x: -3.4, z: 8.6, rot: Math.PI * 0.5 },
      { x: 3.4, z: -13.5, rot: -Math.PI * 0.5 }
    ],
    barrows: [
      { x: -2.6, z: -14.6, rot: Math.PI * 0.5 }
    ],
    benches: [
      { x: 2.9, z: 10.5, rot: -Math.PI * 0.5 },
      { x: 2.6, z: -18.6, rot: -Math.PI * 0.5 }
    ]
  };

  var COLORS = {
    pillarRed: 0xa3121c,
    pillarRedDeep: 0x7e0d15,
    plinthBlack: 0x15161a,
    plateCream: 0xe9e1cc,
    barrowGreen: 0x27594f,
    canopyJade: 0x2f6157,
    canopyCream: 0xe6dabd,
    oldGold: 0xb69354,
    ironBlack: 0x1b1d22,
    ironGreen: 0x1f3631,
    timber: 0x7a5236,
    timberWet: 0x5e3e29,
    spoke: 0x5b3a24,
    chestnut: 0x5a2b16,
    chestnutSplit: 0xc89a5c
  };

  // Chamfered unit box, edges cut back by `bevel` on every axis, flat shaded.
  // 6 faces + 12 edge strips + 8 corner triangles = 44 triangles.
  function chamferedBox(THREE, bevel) {
    var h = 0.5, i = 0.5 - bevel;
    var pos = [];
    function v(x, y, z) { return [x, y, z]; }
    function tri(a, b, c) { pos.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]); }
    function quad(a, b, c, d) { tri(a, b, c); tri(a, c, d); }
    // Corner points: P(sx,sy,sz,axis) sits on the face whose normal is `axis`.
    function P(sx, sy, sz, axis) {
      return v(axis === 0 ? sx * h : sx * i, axis === 1 ? sy * h : sy * i, axis === 2 ? sz * h : sz * i);
    }
    var s = [-1, 1];
    // Faces
    for (var a = 0; a < 3; a++) {
      for (var k = 0; k < 2; k++) {
        var sg = s[k];
        var u = (a + 1) % 3, w = (a + 2) % 3;
        var corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(function (c) {
          var sv = [0, 0, 0];
          sv[a] = sg; sv[u] = c[0]; sv[w] = c[1];
          return P(sv[0], sv[1], sv[2], a);
        });
        if (sg > 0) quad(corners[0], corners[1], corners[2], corners[3]);
        else quad(corners[0], corners[3], corners[2], corners[1]);
      }
    }
    // Edge strips joining two faces along each of the 12 edges
    for (var e = 0; e < 3; e++) {
      var p = (e + 1) % 3, q = (e + 2) % 3;
      for (var sp = 0; sp < 2; sp++) {
        for (var sq = 0; sq < 2; sq++) {
          var vp = s[sp], vq = s[sq];
          function pt(se, axis) {
            var sv = [0, 0, 0];
            sv[e] = se; sv[p] = vp; sv[q] = vq;
            return P(sv[0], sv[1], sv[2], axis);
          }
          var a0 = pt(-1, p), a1 = pt(1, p), b1 = pt(1, q), b0 = pt(-1, q);
          if (vp * vq > 0) quad(a0, a1, b1, b0); else quad(a0, b0, b1, a1);
        }
      }
    }
    // Corner triangles
    for (var cx = 0; cx < 2; cx++) {
      for (var cy = 0; cy < 2; cy++) {
        for (var cz = 0; cz < 2; cz++) {
          var X = s[cx], Y = s[cy], Z = s[cz];
          var t0 = P(X, Y, Z, 0), t1 = P(X, Y, Z, 1), t2 = P(X, Y, Z, 2);
          if (X * Y * Z > 0) tri(t0, t1, t2); else tri(t0, t2, t1);
        }
      }
    }
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.computeVertexNormals();
    return g;
  }

  function create(THREE) {
    if (!THREE || !THREE.InstancedMesh) throw new Error('LondonKerbside.create needs Three.js r160');

    var root = new THREE.Group();
    root.name = 'LondonKerbside';

    var geometries = {
      box: chamferedBox(THREE, 0.08),
      cyl: new THREE.CylinderGeometry(1, 1, 1, 16, 1),
      dome: new THREE.SphereGeometry(1, 18, 5, 0, TAU, 0, Math.PI / 2),
      nut: new THREE.IcosahedronGeometry(1, 0),
      wheel: new THREE.TorusGeometry(1, 0.075, 5, 18)
    };
    geometries.box.name = 'kerbside-chamfered-box';

    // Painted surfaces are dielectric; only the bare copper pan is metallic.
    var materials = {
      // Enamel covers the pillar boxes, the barrow and the cast-iron work alike.
      paint: new THREE.MeshStandardMaterial({ roughness: 0.46, metalness: 0 }),
      wood: new THREE.MeshStandardMaterial({ roughness: 0.8, metalness: 0 }),
      copper: new THREE.MeshStandardMaterial({ color: 0xb06a3e, roughness: 0.34, metalness: 1 }),
      snow: new THREE.MeshStandardMaterial({ color: 0xeef3f8, roughness: 0.93, metalness: 0 }),
      ember: new THREE.MeshStandardMaterial({ color: 0x2a0d05, emissive: 0xff5a14, emissiveIntensity: 1.6, roughness: 0.9 })
    };
    Object.keys(materials).forEach(function (k) { materials[k].name = 'kerbside-' + k; });

    var buckets = {};
    var propMatrix = new THREE.Matrix4();
    var tmp = new THREE.Matrix4();
    var q = new THREE.Quaternion();
    var e = new THREE.Euler();
    var white = new THREE.Color(0xffffff);

    function add(geo, mat, color, x, y, z, sx, sy, sz, rx, ry, rz) {
      var key = geo + '|' + mat;
      if (!buckets[key]) buckets[key] = { geo: geo, mat: mat, items: [] };
      e.set(rx || 0, ry || 0, rz || 0);
      q.setFromEuler(e);
      tmp.compose(new THREE.Vector3(x, y, z), q, new THREE.Vector3(sx, sy, sz));
      buckets[key].items.push({ m: propMatrix.clone().multiply(tmp), c: color == null ? white : new THREE.Color(color) });
    }
    function at(p) {
      propMatrix.compose(new THREE.Vector3(p.x, GROUND_Y, p.z),
        new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), p.rot), new THREE.Vector3(1, 1, 1));
    }
    // Rod between two local points (cylinder axis is Y).
    function rod(mat, color, a, b, r) {
      var dir = new THREE.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
      var len = dir.length();
      var qq = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
      var ee = new THREE.Euler().setFromQuaternion(qq);
      add('cyl', mat, color, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2, r, len, r, ee.x, ee.y, ee.z);
    }

    // ---- Pillar box: ~1.64 m tall, 0.52 m body, cast iron in red enamel ----
    function pillarBox(p) {
      at(p);
      add('cyl', 'paint', COLORS.plinthBlack, 0, 0.06, 0, 0.29, 0.12, 0.29);
      add('cyl', 'paint', COLORS.pillarRed, 0, 0.13, 0, 0.275, 0.04, 0.275);
      add('cyl', 'paint', COLORS.pillarRed, 0, 0.74, 0, 0.26, 1.18, 0.26);
      add('cyl', 'paint', COLORS.pillarRedDeep, 0, 1.36, 0, 0.29, 0.05, 0.29);
      add('cyl', 'paint', COLORS.pillarRed, 0, 1.42, 0, 0.305, 0.07, 0.305);
      add('dome', 'paint', COLORS.pillarRed, 0, 1.455, 0, 0.29, 0.16, 0.29);
      // Snow cap: base tucked under the dome rim, crown 2 cm proud of the paint
      add('dome', 'snow', null, 0, 1.5, 0, 0.25, 0.135, 0.25);
      // Posting aperture with a projecting hood, collection plate, door
      add('box', 'paint', COLORS.plinthBlack, 0, 1.2, 0.245, 0.27, 0.028, 0.06);
      add('box', 'paint', COLORS.pillarRed, 0, 1.235, 0.245, 0.31, 0.035, 0.1, -0.35);
      add('box', 'paint', COLORS.plateCream, 0, 1.02, 0.255, 0.15, 0.1, 0.03);
      add('box', 'paint', COLORS.pillarRedDeep, 0, 0.62, 0.235, 0.27, 0.62, 0.06);
      add('box', 'paint', COLORS.plinthBlack, 0.1, 0.66, 0.27, 0.03, 0.05, 0.012);
      for (var y of [0.38, 0.86]) add('box', 'paint', COLORS.plinthBlack, -0.145, y, 0.235, 0.02, 0.09, 0.07);
    }

    // ---- Roast-chestnut barrow: 1.3 m chassis, iron brazier, striped canopy ----
    function barrow(p) {
      at(p);
      // Wheels with spokes, hub and axle (local x is the barrow's length)
      for (var s of [-1, 1]) {
        add('wheel', 'paint', COLORS.ironBlack, -0.32, 0.31, s * 0.4, 0.29, 0.29, 0.29);
        add('cyl', 'paint', COLORS.ironBlack, -0.32, 0.31, s * 0.41, 0.05, 0.07, 0.05, Math.PI / 2);
        for (var k = 0; k < 6; k++) {
          var a = k * TAU / 6;
          add('box', 'wood', COLORS.spoke, -0.32 + Math.cos(a) * 0.14, 0.31 + Math.sin(a) * 0.14, s * 0.4,
            0.27, 0.025, 0.025, 0, 0, a);
        }
      }
      rod('paint', COLORS.ironBlack, [-0.32, 0.31, -0.42], [-0.32, 0.31, 0.42], 0.018);
      // Body, rails and handles
      add('box', 'paint', COLORS.barrowGreen, 0, 0.66, 0, 1.12, 0.42, 0.6);
      add('box', 'wood', COLORS.timber, 0, 0.885, 0, 1.2, 0.04, 0.68);
      for (var r of [-1, 1]) add('box', 'paint', COLORS.oldGold, 0, 0.6, r * 0.305, 1.0, 0.03, 0.012);
      for (var h of [-1, 1]) {
        rod('paint', COLORS.timber, [0.52, 0.74, h * 0.26], [0.98, 0.8, h * 0.28], 0.022);
        add('box', 'paint', COLORS.oldGold, 0.98, 0.8, h * 0.28, 0.09, 0.05, 0.05);
        rod('paint', COLORS.ironBlack, [0.44, 0.48, h * 0.24], [0.5, 0, h * 0.26], 0.02);
      }
      // Brazier drum with vents showing the coals, copper pan and chestnuts
      add('cyl', 'paint', COLORS.ironBlack, -0.12, 1.06, 0, 0.23, 0.32, 0.23);
      for (var v = 0; v < 5; v++) {
        var b = (v - 2) * 0.32 + Math.PI / 2;
        add('box', 'ember', null, -0.12 + Math.sin(b) * 0.229, 1.0, Math.cos(b) * 0.229, 0.06, 0.035, 0.014, 0, b);
      }
      add('cyl', 'copper', null, -0.12, 1.245, 0, 0.27, 0.045, 0.27);
      var seed = 7;
      function rnd() { seed = (Math.imul(1664525, seed) + 1013904223) >>> 0; return seed / 4294967296; }
      for (var n = 0; n < 26; n++) {
        var ang = n * 2.39996, rr = 0.035 + 0.19 * Math.sqrt((n + 0.5) / 26);
        add('nut', 'wood', n % 5 === 0 ? COLORS.chestnutSplit : COLORS.chestnut,
          -0.12 + Math.cos(ang) * rr, 1.282 + rnd() * 0.006, Math.sin(ang) * rr,
          0.026, 0.021, 0.028, rnd() * 3, rnd() * 3, 0);
      }
      // Flue
      rod('paint', COLORS.ironBlack, [-0.38, 1.0, -0.2], [-0.38, 1.98, -0.2], 0.035);
      add('cyl', 'paint', COLORS.ironBlack, -0.38, 2.0, -0.2, 0.06, 0.04, 0.06);
      add('cyl', 'paint', COLORS.oldGold, -0.38, 1.875, -0.2, 0.055, 0.03, 0.055);
      // Canopy posts and a striped awning with settled snow on top
      for (var px of [-0.54, 0.4]) for (var pz of [-0.3, 0.3]) {
        rod('paint', COLORS.timber, [px, 0.9, pz], [px, 1.82, pz], 0.017);
      }
      // One roof board on the posts, jade and stone stripes laid flat on it,
      // a valance on both long sides and an old-gold edge bead.
      add('box', 'paint', COLORS.canopyCream, -0.07, 1.835, 0, 1.28, 0.03, 0.82);
      for (var st = 0; st < 7; st++) {
        var sx = -0.7 + st * 0.18 + 0.09;
        if (st % 2 === 0) add('box', 'paint', COLORS.canopyJade, sx, 1.853, 0, 0.18, 0.008, 0.82);
        if (st % 2 === 0) {
          for (var vz of [-1, 1]) add('box', 'paint', COLORS.canopyJade, sx, 1.77, vz * 0.409, 0.18, 0.11, 0.012);
        }
      }
      for (var cz of [-1, 1]) add('box', 'paint', COLORS.canopyCream, -0.07, 1.77, cz * 0.403, 1.26, 0.11, 0.012);
      for (var bz of [-1, 1]) add('box', 'paint', COLORS.oldGold, -0.07, 1.82, bz * 0.412, 1.28, 0.018, 0.014);
      add('box', 'snow', null, -0.03, 1.868, 0.02, 1.1, 0.025, 0.66);
    }

    // ---- Bench: 1.6 m, two cast-iron ends, five timber slats ----
    function bench(p) {
      at(p);
      for (var s of [-1, 1]) {
        var x = s * 0.7;
        rod('paint', COLORS.ironGreen, [x, 0, 0.2], [x, 0.44, 0.17], 0.024);
        rod('paint', COLORS.ironGreen, [x, 0, -0.22], [x, 0.44, -0.18], 0.024);
        rod('paint', COLORS.ironGreen, [x, 0.42, -0.2], [x, 0.86, -0.3], 0.022);
        add('box', 'paint', COLORS.ironGreen, x, 0.43, -0.01, 0.045, 0.05, 0.44);
        add('box', 'paint', COLORS.ironGreen, x, 0.63, 0.04, 0.05, 0.04, 0.36);
        rod('paint', COLORS.ironGreen, [x, 0.44, 0.19], [x, 0.63, 0.2], 0.018);
        add('box', 'paint', COLORS.ironGreen, x, 0.02, 0, 0.07, 0.04, 0.5);
      }
      for (var k = 0; k < 3; k++) {
        add('box', 'wood', k === 1 ? COLORS.timberWet : COLORS.timber, 0, 0.465, -0.13 + k * 0.13, 1.6, 0.035, 0.11);
      }
      for (var j = 0; j < 2; j++) {
        add('box', 'wood', COLORS.timber, 0, 0.6 + j * 0.15, -0.235 - j * 0.03, 1.6, 0.11, 0.035, -0.2);
      }
      // Snow only where people have not sat: one drift per end of the seat
      for (var d of [-1, 1]) add('box', 'snow', null, d * 0.5, 0.488, -0.03, 0.44, 0.016, 0.3);
      add('box', 'snow', null, 0, 0.814, -0.276, 1.56, 0.022, 0.05, -0.2);
    }

    LAYOUT.pillarBoxes.forEach(pillarBox);
    LAYOUT.barrows.forEach(barrow);
    LAYOUT.benches.forEach(bench);

    var drawCalls = 0, triangles = 0;
    Object.keys(buckets).forEach(function (key) {
      var b = buckets[key];
      var mesh = new THREE.InstancedMesh(geometries[b.geo], materials[b.mat], b.items.length);
      mesh.name = 'kerbside-' + key.replace('|', '-');
      b.items.forEach(function (it, idx) {
        mesh.setMatrixAt(idx, it.m);
        mesh.setColorAt(idx, it.c);
      });
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
      mesh.castShadow = b.mat !== 'ember' && b.geo !== 'nut';
      mesh.receiveShadow = true;
      mesh.computeBoundingSphere();
      root.add(mesh);
      var g = geometries[b.geo];
      var per = g.index ? g.index.count / 3 : g.attributes.position.count / 3;
      drawCalls += 1;
      triangles += per * b.items.length;
    });

    root.userData.budget = {
      drawCalls: drawCalls,
      triangles: triangles,
      props: LAYOUT.pillarBoxes.length + LAYOUT.barrows.length + LAYOUT.benches.length
    };
    root.userData.layout = LAYOUT;

    var disposed = false;
    root.dispose = function () {
      if (disposed) return;
      disposed = true;
      root.children.slice().forEach(function (m) {
        if (m.dispose) m.dispose();
        root.remove(m);
      });
      Object.keys(geometries).forEach(function (k) { geometries[k].dispose(); });
      Object.keys(materials).forEach(function (k) { materials[k].dispose(); });
    };
    return root;
  }

  global.LondonKerbside = { create: create, layout: LAYOUT, groundY: GROUND_Y };
})(typeof window !== 'undefined' ? window : this);
