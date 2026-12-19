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
