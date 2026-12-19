'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const ROOT = path.resolve(__dirname, '..', '..', '..');
const WINDOWS_SRC = fs.readFileSync(path.join(ROOT, 'london', 'addons', 'windows.js'), 'utf8');
const STREET_SRC = fs.readFileSync(path.join(ROOT, 'london', 'addons', 'street.js'), 'utf8');

function loadThree() {
  const candidates = [
    process.env.THREE_CJS,
    '/tmp/three-r160/node_modules/three/build/three.cjs',
    path.join(ROOT, 'node_modules', 'three', 'build', 'three.cjs')
  ].filter(Boolean);

  for (const p of candidates) {
    if (fs.existsSync(p)) {
      return require(p);
    }
  }
  throw new Error(
    'Three.js r160 not found. Set THREE_CJS or install three@0.160.0 in /tmp/three-r160 or node_modules.'
  );
}

const THREE = loadThree();

function loadAddon(source, filename) {
  const sandbox = {
    Math,
    Number,
    Boolean,
    Uint8Array,
    Array,
    Object,
    Error,
    requestAnimationFrame() {
      throw new Error(`${filename} must not create an independent animation loop`);
    },
    setInterval() {
      throw new Error(`${filename} must not create timers`);
    },
    fetch() {
      throw new Error(`${filename} must not make network requests`);
    }
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  vm.runInNewContext(source, sandbox, { filename });
  return sandbox;
}

function inspectGroup(group) {
  let drawCalls = 0;
  let totalTriangles = 0;
  const geometries = new Set();
  const materials = new Set();
  const textures = new Set();
  const instances = [];
  const v = new THREE.Vector3();
  const mat4 = new THREE.Matrix4();

  group.traverse((obj) => {
    assert.ok(!obj.isLight, `Addon must not create lights: ${obj.name || obj.type}`);
    if (obj.isInstancedMesh || obj.isMesh) {
      drawCalls += 1;
      const g = obj.geometry;
      geometries.add(g);
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      for (const m of mats) {
        materials.add(m);
        for (const prop of ['map', 'roughnessMap', 'metalnessMap', 'normalMap', 'bumpMap']) {
          if (m[prop]) textures.add(m[prop]);
        }
      }
      const trisPerInst = g.index ? g.index.count / 3 : g.attributes.position.count / 3;
      const count = obj.isInstancedMesh ? obj.count : 1;
      totalTriangles += trisPerInst * count;

      const pos = g.attributes.position;
      for (let i = 0; i < count; i++) {
        if (obj.isInstancedMesh) {
          obj.getMatrixAt(i, mat4);
        } else {
          obj.updateMatrixWorld(true);
          mat4.copy(obj.matrixWorld);
        }
        let minX = Infinity, maxX = -Infinity;
        let minY = Infinity, maxY = -Infinity;
        let minZ = Infinity, maxZ = -Infinity;
        for (let k = 0; k < pos.count; k++) {
          v.fromBufferAttribute(pos, k).applyMatrix4(mat4);
          if (v.x < minX) minX = v.x;
          if (v.x > maxX) maxX = v.x;
          if (v.y < minY) minY = v.y;
          if (v.y > maxY) maxY = v.y;
          if (v.z < minZ) minZ = v.z;
          if (v.z > maxZ) maxZ = v.z;
        }
        instances.push({ name: obj.name, index: i, minX, maxX, minY, maxY, minZ, maxZ });
      }
    }
  });

  return { drawCalls, totalTriangles, geometries, materials, textures, instances };
}

test('A1 LondonWindows: synchronous Group, budget <=12 calls & <=10,000 tris, 6 window bounds', () => {
  const env = loadAddon(WINDOWS_SRC, 'windows.js');
  assert.equal(typeof env.LondonWindows?.create, 'function');

  const group = env.LondonWindows.create(THREE);
  assert.ok(group instanceof THREE.Group, 'create(THREE) must synchronously return THREE.Group');
  assert.equal(typeof group.dispose, 'function');

  const stats = inspectGroup(group);
  assert.ok(stats.drawCalls > 0 && stats.drawCalls <= 12, `Expected <=12 draw calls, got ${stats.drawCalls}`);
  assert.ok(
    stats.totalTriangles > 0 && stats.totalTriangles <= 10000,
    `Expected <=10,000 triangles, got ${stats.totalTriangles}`
  );

  // Verify every single instance stays inside one of the 6 shop windows:
  // x = +/-11.36 (depth 0.30 -> +/-0.15), y in [0.50, 1.98], z in {-8, 0, +8} (width 1.80 -> +/-0.90)
  const visitedWindows = new Set();
  for (const inst of stats.instances) {
    assert.ok(
      inst.minY >= 0.499 && inst.maxY <= 1.981,
      `${inst.name}[${inst.index}] Y out of [0.50, 1.98]: [${inst.minY.toFixed(3)}, ${inst.maxY.toFixed(3)}]`
    );
    const side = inst.minX < 0 ? -1 : 1;
    const cx = side * 11.36;
    assert.ok(
      Math.abs(inst.minX - cx) <= 0.151 && Math.abs(inst.maxX - cx) <= 0.151,
      `${inst.name}[${inst.index}] X depth exceeded 0.30m around ${cx}`
    );
    const wz = [-8, 0, 8].reduce((a, b) => (Math.abs(inst.minZ - a) < Math.abs(inst.minZ - b) ? a : b));
    assert.ok(
      Math.abs(inst.minZ - wz) <= 0.901 && Math.abs(inst.maxZ - wz) <= 0.901,
      `${inst.name}[${inst.index}] Z width exceeded 1.80m around ${wz}`
    );
    visitedWindows.add(`${side}:${wz}`);
  }
  assert.equal(visitedWindows.size, 6, 'All 6 shop windows (x=+/-11.36, z=-8,0,+8) must be populated');

  // Verify PBR material standards (no emissive faking, procedural textures <= 1024)
  for (const mat of stats.materials) {
    assert.ok(mat.isMeshStandardMaterial, 'Window materials must use physically based MeshStandardMaterial');
    assert.equal(mat.emissiveIntensity === 0 || mat.emissive.getHex() === 0, true, 'No emissive faking');
  }
  for (const tex of stats.textures) {
    assert.ok(tex.image.width <= 1024 && tex.image.height <= 1024, 'Procedural textures must be <= 1024px');
  }

  // Verify own-resource disposal & idempotency
  group.dispose();
  assert.equal(group.children.length, 0);
  group.dispose();
});

test('A2 LondonStreet: synchronous Group, budget <=8 calls & <=6,000 tris, clearances & datum', () => {
  const env = loadAddon(STREET_SRC, 'street.js');
  assert.equal(typeof env.LondonStreet?.create, 'function');

  const group = env.LondonStreet.create(THREE);
  assert.ok(group instanceof THREE.Group, 'create(THREE) must synchronously return THREE.Group');
  assert.equal(typeof group.dispose, 'function');

  const stats = inspectGroup(group);
  assert.ok(stats.drawCalls > 0 && stats.drawCalls <= 8, `Expected <=8 draw calls, got ${stats.drawCalls}`);
  assert.ok(
    stats.totalTriangles > 0 && stats.totalTriangles <= 6000,
    `Expected <=6,000 triangles, got ${stats.totalTriangles}`
  );

  // Known scene obstacles from london/index.html
  const lamps = [];
  for (const x of [-4.55, 4.55]) {
    for (const z of [-26, -16, -7, 3.5, 24]) {
      lamps.push({ x, z, r: 0.24 });
    }
  }
  const kiosks = [
    { x: 3.8, z: 5.75, hx: 0.72, hz: 0.72 },
    { x: -3.8, z: -10.0, hx: 0.72, hz: 0.72 }
  ];

  let minY = Infinity;
  let bollardMinY = Infinity;
  for (const inst of stats.instances) {
    minY = Math.min(minY, inst.minY);
    if (inst.name === 'LondonStreet_bollardIron') {
      bollardMinY = Math.min(bollardMinY, inst.minY);
    }

    assert.ok(inst.minY >= 0.0499, `${inst.name}[${inst.index}] dipped below gutter base y=0.05`);
    assert.ok(
      Math.abs(inst.minX) < 5.0 && Math.abs(inst.maxX) < 5.0,
      `${inst.name}[${inst.index}] intruded into carriageway |x|>=5.0`
    );

    for (const ksk of kiosks) {
      const overlapX = inst.maxX > ksk.x - ksk.hx && inst.minX < ksk.x + ksk.hx;
      const overlapZ = inst.maxZ > ksk.z - ksk.hz && inst.minZ < ksk.z + ksk.hz;
      assert.ok(!(overlapX && overlapZ), `${inst.name}[${inst.index}] overlapped telephone kiosk`);
    }

    for (const lp of lamps) {
      const cx = (inst.minX + inst.maxX) / 2;
      const cz = (inst.minZ + inst.maxZ) / 2;
      const rx = (inst.maxX - inst.minX) / 2;
      const rz = (inst.maxZ - inst.minZ) / 2;
      assert.ok(
        Math.hypot(cx - lp.x, cz - lp.z) > lp.r + Math.max(rx, rz),
        `${inst.name}[${inst.index}] collided with lamp post at (${lp.x}, ${lp.z})`
      );
    }
  }

  assert.ok(Math.abs(minY - 0.05) < 0.002, `Gutter base expected at y=0.05, got ${minY}`);
  assert.ok(Math.abs(bollardMinY - 0.112) < 0.002, `Bollard base expected at curb y=0.112, got ${bollardMinY}`);

  // Verify PBR material standards
  for (const mat of stats.materials) {
    assert.ok(mat.isMeshStandardMaterial, 'Street materials must use physically based MeshStandardMaterial');
    assert.equal(mat.emissiveIntensity === 0 || mat.emissive.getHex() === 0, true, 'No emissive faking');
  }

  group.dispose();
  assert.equal(group.children.length, 0);
  group.dispose();
});
