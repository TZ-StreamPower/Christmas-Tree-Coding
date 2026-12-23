// Step 3: levels of detail per geometry. Usage: node 3_simplify.mjs <work dir> [part/parts]
import fs from 'fs'; import { createRequire } from 'module'; import path from 'path';
const [dir, part = '0/1'] = process.argv.slice(2), [pi, pn] = part.split('/').map(Number);
const { MeshoptSimplifier: S } = await import(path.resolve(dir, '../node_modules/meshoptimizer/index.js')); await S.ready;
const buf = (f, T) => { const b = fs.readFileSync(`${dir}/${f}`); return new T(b.buffer, b.byteOffset, b.byteLength / T.BYTES_PER_ELEMENT); };
const V = buf('V.bin', Float32Array), I = buf('I.bin', Uint32Array), M = buf('M.bin', Uint8Array), P = JSON.parse(fs.readFileSync(`${dir}/plan.json`));
const ERR = [.014, .06, .30], TEXT = new Set(['blindtext', 'signwhite', 'signblue', 'signred']), id = n => P.mats.indexOf(n), INDOOR = new Set(['room', 'roomfloor', 'blind', 'shopwall', 'shoplamp', 'lamp', 'cloth1', 'cloth2', 'cloth3', 'cloth4', 'shopwarm', 'shopdark'].map(id)), LEAF = id('leaf'), KEEP = [.30, .12, .04];
const UVS = new Set(P.mats.flatMap((m, i) => /^(stone|stone_warm|stone_white|stone_old|terracotta_buff|brick|brick_yellow|slate|slate_green|poster\d)$/.test(m) ? [i] : [])), CLOTH = new Set(P.mats.flatMap((m, i) => /^cloth/.test(m) ? [i] : [])), IRON = id('black');
function weld(v, i, L, k) {                                      // far levels: flat shading from derivatives, so corners share vertices
  const uv = UVS.has(k) && (L < 2 || /poster/.test(P.mats[k])), n = v.length / 8, map = new Map(), r = new Uint32Array(n), w = []; let c = 0;
  for (let a = 0; a < n; a++) { const o = a * 8, q = [v[o], v[o + 1], v[o + 2], ...(L < 1 ? [v[o + 3], v[o + 4], v[o + 5]] : [0, 0, 0]), ...(uv ? [v[o + 6], v[o + 7]] : [0, 0])], h = q.map((x, j) => Math.round(x * (j < 3 ? 2000 : j < 6 ? 20 : 200))).join(); let j = map.get(h); if (j === undefined) { map.set(h, j = c++); w.push(...q); } r[a] = j; }
  const t = []; for (let a = 0; a < i.length; a += 3) { const x = r[i[a]], y = r[i[a + 1]], z = r[i[a + 2]]; if (x !== y && y !== z && x !== z) t.push(x, y, z); } return [Float32Array.from(w), Uint32Array.from(t)];
}
const SOFT = n => /person|bus|cab|car|van/.test(n), hash = i => { let x = Math.imul(i ^ 0x9e3779b9, 0x85ebca6b); x ^= x >>> 13; x = Math.imul(x, 0xc2b2ae35); return ((x ^ x >>> 16) >>> 0) / 2 ** 32; };
function gather(g) {                                             // one vertex/index soup per material
  const by = new Map();
  for (const [m, ...A] of g.parts) {
    const [vo, , io, ic] = P.H[m];
    for (let t = io; t < io + ic; t++) {
      const k = M[t]; let s = by.get(k); if (!s) by.set(k, s = { v: [], i: [], map: new Map(), nm: 0 });
      for (let c = 0; c < 3; c++) {
        const vi = vo + I[t * 3 + c], key = m * 4e8 + vi; let j = s.map.get(key);
        if (j === undefined) {
          j = s.v.length / 8; s.map.set(key, j); let [x, y, z, a, b, c2, u, w] = V.subarray(vi * 8, vi * 8 + 8);
          if (A.length) { const q = [x, y, z], n = [a, b, c2], R = (r, p) => A[r * 4] * p[0] + A[r * 4 + 1] * p[1] + A[r * 4 + 2] * p[2]; const l = [0, 1, 2].map(k => 1 / (A[k] ** 2 + A[k + 4] ** 2 + A[k + 8] ** 2)); [x, y, z] = [0, 1, 2].map(r => R(r, q) + A[r * 4 + 3]); const m2 = n.map((e, k) => e * l[k]); [a, b, c2] = [0, 1, 2].map(r => R(r, m2)); const L = Math.hypot(a, b, c2) || 1; a /= L; b /= L; c2 /= L; }
          s.v.push(x, y, z, a, b, c2, u, w);
        } s.i.push(j);
      }
    }
    for (const s of by.values()) s.map.clear();
  } return by;
}
function leaves(s, keep) {                                       // fewer, larger leaves: total leaf area stays
  const n = s.v.length / 8, p = new Int32Array(n).map((_, i) => i), f = a => { while (p[a] !== a) a = p[a] = p[p[a]]; return a; }, pos = new Map();
  for (let i = 0; i < n; i++) { const k = `${Math.round(s.v[i * 8] * 2e4)},${Math.round(s.v[i * 8 + 1] * 2e4)},${Math.round(s.v[i * 8 + 2] * 2e4)}`, j = pos.get(k); if (j === undefined) pos.set(k, i); else p[f(i)] = f(j); }
  for (let t = 0; t < s.i.length; t += 3) { p[f(s.i[t])] = f(s.i[t + 1]); p[f(s.i[t + 2])] = f(s.i[t + 1]); }
  const C = new Map(); for (let i = 0; i < n; i++) { const r = f(i); let c = C.get(r); if (!c) C.set(r, c = { n: 0, c: [0, 0, 0], on: hash(C.size) < keep }); c.n++; for (let k = 0; k < 3; k++) c.c[k] += s.v[i * 8 + k]; }
  const v = Float32Array.from(s.v), q = Math.sqrt(1 / keep) * .95; for (let i = 0; i < n; i++) { const c = C.get(f(i)); for (let k = 0; k < 3; k++) { const m = c.c[k] / c.n; v[i * 8 + k] = m + (v[i * 8 + k] - m) * q; } }
  const i = []; for (let t = 0; t < s.i.length; t += 3) if (C.get(f(s.i[t])).on) i.push(s.i[t], s.i[t + 1], s.i[t + 2]); return [v, Uint32Array.from(i), C.size];
}
const out = [], VO = [], IO = []; let vo = 0, io = 0; const tot = [0, 0, 0];
P.geoms.forEach((g, gi) => {
  if (gi % pn !== pi) return; const by = gather(g), lods = [];
  for (let L = g.fine; L < 3; L++) {
    const vs = [], is = []; let nv = 0, ni = 0;
    for (const [k, s] of by) {
      if (L === 2 && INDOOR.has(k) || L > 0 && CLOTH.has(k)) continue; let v, i, e = TEXT.has(P.mats[k]) ? [.003, .012, .06][L] : ERR[L] * (SOFT(g.name) ? .6 : CLOTH.has(k) ? 6 : 1);
      if (k === LEAF) [v, i] = leaves(s, KEEP[L]);
      else {
        [v, i] = weld(Float32Array.from(s.v), Uint32Array.from(s.i), L, k); const n = v.length / 8, at = new Float32Array(n * 5); for (let a = 0; a < n; a++) at.set(v.subarray(a * 8 + 3, a * 8 + 8), a * 5);
        if (i.length) [i] = S.simplifyWithAttributes(i, v, 8, at, 5, [e * .35, e * .35, e * .35, .3, .3], null, 0, e, ['ErrorAbsolute', 'Prune', 'Permissive']);
      }
      if (!i.length) continue; const map = new Int32Array(v.length / 8).fill(-1), idx = new Uint32Array(i.length); let c = 0; const w = [];
      for (let a = 0; a < i.length; a++) { let j = map[i[a]]; if (j < 0) { j = map[i[a]] = c++; const o = i[a] * 8; for (let b = 0; b < 8; b++) w.push(v[o + b]); w.push(k); } idx[a] = j + nv; }
      vs.push(Float32Array.from(w)); is.push(idx); nv += c; ni += idx.length;
    }
    if (!ni && L === 2 && lods.length) { lods.push(null); continue; }
    lods.push([vo, nv, io, ni]); vs.forEach(a => VO.push(a)); is.forEach(a => IO.push(a)); vo += nv; io += ni; tot[L] += ni / 3;
  }
  out.push({ g: gi, fine: g.fine, lods });
});
const wr = (f, A) => { const h = fs.openSync(`${dir}/${f}`, 'w'); for (const a of A) fs.writeSync(h, Buffer.from(a.buffer, a.byteOffset, a.byteLength)); fs.closeSync(h); };
wr(`sv${pi}.bin`, VO); wr(`si${pi}.bin`, IO); fs.writeFileSync(`${dir}/s${pi}.json`, JSON.stringify(out)); console.log(path.basename(dir), part, 'geoms', out.length, 'verts', vo, 'tris by level', tot.map(Math.round).join(' '));
