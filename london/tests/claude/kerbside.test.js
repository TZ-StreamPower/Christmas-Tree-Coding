'use strict';
// node --test london/tests/claude/kerbside.test.js  (needs three@0.160.0, see THREE_CJS)
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const ROOT = path.resolve(__dirname, '..', '..', '..');
const THREE_PATH = [process.env.THREE_CJS, '/tmp/three-r160/node_modules/three/build/three.cjs',
  path.join(ROOT, 'node_modules', 'three', 'build', 'three.cjs')].filter(Boolean).find((p) => fs.existsSync(p));
if (!THREE_PATH) throw new Error('Three.js r160 not found. Set THREE_CJS or install three@0.160.0 in /tmp/three-r160.');
const THREE = require(THREE_PATH);

function load() {
  const forbid = (n) => () => { throw new Error('kerbside.js must not call ' + n); };
  const sandbox = { Math, requestAnimationFrame: forbid('requestAnimationFrame'), setInterval: forbid('setInterval'),
    setTimeout: forbid('setTimeout'), fetch: forbid('fetch') };
  sandbox.window = sandbox;
  vm.runInNewContext(fs.readFileSync(path.join(ROOT, 'london', 'addons', 'kerbside.js'), 'utf8'), sandbox);
  return sandbox.LondonKerbside;
}

// Existing scene objects on the island (london/index.html, addons/street.js): [x, z, clearance radius]
const OBSTACLES = [[0, 0, 3.6], [3.8, 5.75, 1.0], [-3.8, -10, 1.0]];
for (const x of [-4.55, 4.55]) for (const z of [-26, -16, -7, 3.5, 24]) OBSTACLES.push([x, z, 0.45]);
for (const x of [-4.72, 4.72]) for (const z of [-10, -6, -2, 2, 6, 10]) OBSTACLES.push([x, z, 0.3]);

test('budget, materials and no lights', () => {
  const g = load().create(THREE);
  let calls = 0, tris = 0;
  g.traverse((o) => {
    assert.ok(!o.isLight, 'no lights');
    if (o.isMesh) {
      calls++;
      const geo = o.geometry;
      tris += (geo.index ? geo.index.count : geo.attributes.position.count) / 3 * (o.count || 1);
      for (const k of ['map', 'normalMap', 'roughnessMap']) assert.equal(o.material[k], null, 'no textures');
      if (o.material.metalness > 0) assert.match(o.material.name, /copper/, 'only bare copper is metallic');
    }
  });
  assert.ok(calls <= 10, `draw calls ${calls}`);
  assert.ok(tris <= 8000, `triangles ${tris}`);
  assert.deepEqual({ ...g.userData.budget }, { drawCalls: calls, triangles: tris, props: 5 });
});

test('props sit on the island and clear existing objects', () => {
  const K = load();
  const g = K.create(THREE);
  g.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(g);
  assert.ok(box.min.y >= K.groundY - 0.01, `ground ${box.min.y}`);
  assert.ok(box.max.y < 2.2, `height ${box.max.y}`);
  assert.ok(Math.abs(box.min.x) < 4.4 && Math.abs(box.max.x) < 4.4, 'inside island');
  const all = [...K.layout.pillarBoxes, ...K.layout.barrows, ...K.layout.benches];
  for (const p of all) {
    for (const [x, z, r] of OBSTACLES) {
      const d = Math.hypot(p.x - x, p.z - z);
      assert.ok(d > r + 0.9, `prop at (${p.x},${p.z}) is ${d.toFixed(2)} m from (${x},${z})`);
    }
  }
});

test('dispose frees owned resources once', () => {
  const g = load().create(THREE);
  const owned = new Set();
  g.traverse((o) => { if (o.isMesh) { owned.add(o.geometry); owned.add(o.material); } });
  let n = 0;
  for (const r of owned) r.addEventListener('dispose', () => n++);
  g.dispose();
  g.dispose();
  assert.equal(n, owned.size);
  assert.equal(g.children.length, 0);
});

// RC1 geometry checks. Boxes are tested by world AABB, which is exact enough for
// the axis-aligned parts and conservative for the tilted ones.
function parts(g) {
  g.updateMatrixWorld(true);
  const out = [];
  const m = new THREE.Matrix4();
  for (const mesh of g.children) {
    mesh.geometry.computeBoundingBox();
    for (let i = 0; i < mesh.count; i++) {
      mesh.getMatrixAt(i, m);
      out.push({ name: mesh.name, box: mesh.geometry.boundingBox.clone().applyMatrix4(m), m: m.clone() });
    }
  }
  return out;
}

test('no floating parts: every piece touches another piece or the ground', () => {
  const K = load();
  const all = parts(K.create(THREE));
  const near = (a, b) => a.box.clone().expandByScalar(0.005).intersectsBox(b.box);
  for (const p of all) {
    const grounded = p.box.min.y <= K.groundY + 0.005;
    const touching = all.some((q) => q !== p && near(p, q));
    assert.ok(grounded || touching, `${p.name} at ${p.box.getCenter(new THREE.Vector3()).toArray().map((n) => n.toFixed(2))} floats`);
  }
});

test('pillar box snow cap shows above the dome and its fittings sit into the body', () => {
  const K = load();
  const all = parts(K.create(THREE));
  const domes = all.filter((p) => p.name === 'kerbside-dome-paint');
  const caps = all.filter((p) => p.name === 'kerbside-dome-snow');
  assert.equal(domes.length, 2);
  for (const d of domes) {
    const cap = caps.find((c) => c.box.getCenter(new THREE.Vector3()).distanceTo(d.box.getCenter(new THREE.Vector3())) < 0.3);
    assert.ok(cap.box.max.y > d.box.max.y + 0.01, `snow crown ${cap.box.max.y} vs dome ${d.box.max.y}`);
  }
  // Front fittings: in each pillar box's local frame, the back face must reach inside
  // the 0.26 m body at the fitting's outer edge.
  for (const pb of K.layout.pillarBoxes) {
    const inv = new THREE.Matrix4().makeRotationY(-pb.rot).multiply(new THREE.Matrix4().makeTranslation(-pb.x, -K.groundY, -pb.z));
    const fittings = all.filter((p) => p.name === 'kerbside-box-paint').map((p) => p.box.clone().applyMatrix4(inv))
      .filter((b) => Math.hypot(b.getCenter(new THREE.Vector3()).x, b.getCenter(new THREE.Vector3()).z) < 0.35 && b.min.y > 0.3 && b.max.y < 1.3);
    assert.ok(fittings.length >= 6, `found ${fittings.length} fittings`);
    const door = fittings.reduce((a, b) => (b.max.y - b.min.y > a.max.y - a.min.y ? b : a));
    const onDoor = (b) => b !== door && b.min.z >= door.max.z - 0.005 && b.min.x >= door.min.x && b.max.x <= door.max.x;
    for (const b of fittings.filter((f) => !onDoor(f))) {
      const edge = Math.max(Math.abs(b.min.x), Math.abs(b.max.x));
      const surface = Math.sqrt(Math.max(0, 0.26 * 0.26 - edge * edge)) * Math.cos(Math.PI / 16);
      assert.ok(b.min.z <= surface, `fitting back ${b.min.z.toFixed(3)} floats off body ${surface.toFixed(3)} at x=${edge.toFixed(3)}`);
    }
  }
});

test('barrow canopy posts carry the roof board and vents stand proud of the drum', () => {
  const K = load();
  const all = parts(K.create(THREE));
  const b = K.layout.barrows[0];
  const inv = new THREE.Matrix4().makeRotationY(-b.rot).multiply(new THREE.Matrix4().makeTranslation(-b.x, -K.groundY, -b.z));
  const local = all.map((p) => ({ ...p, lb: p.box.clone().applyMatrix4(inv) }))
    .filter((p) => Math.hypot(p.lb.getCenter(new THREE.Vector3()).x, p.lb.getCenter(new THREE.Vector3()).z) < 1.2);
  const roof = local.find((p) => p.name === 'kerbside-box-paint' && p.lb.max.x - p.lb.min.x > 1.2 && p.lb.min.y > 1.8);
  assert.ok(roof, 'roof board present');
  const posts = local.filter((p) => p.name === 'kerbside-cyl-paint' && p.lb.min.y > 0.85 && p.lb.min.y < 0.95 && p.lb.max.y > 1.7);
  assert.equal(posts.length, 4);
  for (const p of posts) assert.ok(Math.abs(p.lb.max.y - roof.lb.min.y) < 0.01, `post top ${p.lb.max.y} vs roof ${roof.lb.min.y}`);
  const vents = local.filter((p) => p.name === 'kerbside-box-ember');
  assert.equal(vents.length, 5);
  const drumFlat = 0.23 * Math.cos(Math.PI / 16);
  for (const v of vents) {
    const c = v.lb.getCenter(new THREE.Vector3());
    assert.ok(Math.hypot(c.x + 0.12, c.z) > drumFlat, 'vent hidden inside the drum');
  }
});
