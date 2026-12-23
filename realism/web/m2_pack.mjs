// Movers, step 2: levels of detail, then quantise and compress. Usage: node m2_pack.mjs <movers dir> <out dir>
import fs from 'fs'; import path from 'path'; import zlib from 'zlib';
const [dir, out] = process.argv.slice(2), mo = f => import(path.resolve(dir, '../node_modules/meshoptimizer/index.js')).then(m => m[f]), S = await mo('MeshoptSimplifier'), E = await mo('MeshoptEncoder'); await S.ready; await E.ready;
const buf = (f, T) => { const b = fs.readFileSync(`${dir}/${f}`); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); }, V = buf('V.bin', Float32Array), K = buf('S.bin', Uint8Array), I = buf('I.bin', Uint32Array), M = buf('M.bin', Uint8Array), P = JSON.parse(fs.readFileSync(`${dir}/movers.json`));
const ERR = [.003, .012, .05], TEXT = P.mats.indexOf('blindtext'), GLASS = new Set(P.mats.flatMap((m, i) => /^(busglass|busglass_o)$/.test(m) ? [i] : [])), INDOOR = new Set(P.mats.flatMap((m, i) => /^(seat|bus_floor|paint_yellow)$/.test(m) ? [i] : []));
const BOX = { lamp: [[-.2, -.4, 2.2], [.2, 0, 3.2]] }, parts = []; let size = 0; const put = u8 => { const o = size, pad = (4 - u8.length % 4) % 4; parts.push(u8); if (pad) parts.push(new Uint8Array(pad)); size += u8.length + pad; return [o, u8.length]; }, tot = [0, 0, 0];
const geoms = P.geoms.map(g => {
  const [vo, nv] = g.v, [io, ni] = g.i, by = new Map(); for (let t = io; t < io + ni; t++) { const k = M[t]; let a = by.get(k); if (!a) by.set(k, a = []); a.push(I[t * 3] - 0, I[t * 3 + 1], I[t * 3 + 2]); }
  let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = vo; i < vo + nv; i++) for (let c = 0; c < 3; c++) { lo[c] = Math.min(lo[c], V[i * 9 + c]); hi[c] = Math.max(hi[c], V[i * 9 + c]); } if (BOX[g.name]) [lo, hi] = BOX[g.name];      // pieces that ride on one set of bones share one box
  if (g.name === 'bus') { lo = lo.map(x => x - .05); hi = hi.map(x => x + .05); BOX.blind = [lo, hi]; }
  const ex = Math.max(...lo.map((x, c) => hi[c] - x), 1e-3);
  const l = ERR.map((err, L) => {
    const vs = [], op = [], tr = []; for (const [k, tri] of by) {
      if (L === 2 && INDOOR.has(k)) continue;
      const map = new Map(), src = [], idx = []; for (const a of tri) { const o = (vo + a) * 9, h = L ? `${Math.round(V[o] * 2000)},${Math.round(V[o + 1] * 2000)},${Math.round(V[o + 2] * 2000)}` : a; let j = map.get(h); if (j === undefined) { map.set(h, j = src.length); src.push(vo + a); } idx.push(j); }
      const t0 = []; for (let a = 0; a < idx.length; a += 3) if (idx[a] !== idx[a + 1] && idx[a + 1] !== idx[a + 2] && idx[a] !== idx[a + 2]) t0.push(idx[a], idx[a + 1], idx[a + 2]); if (!t0.length) continue;
      const n = src.length, p = new Float32Array(n * 3), at = new Float32Array(n * 3); src.forEach((s, i) => { for (let c = 0; c < 3; c++) { p[i * 3 + c] = V[s * 9 + c]; at[i * 3 + c] = L ? 0 : V[s * 9 + 3 + c]; } });
      const e = k === TEXT ? [.003, .01, .05][L] : err, [r] = S.simplifyWithAttributes(Uint32Array.from(t0), p, 3, at, 3, [e * .5, e * .5, e * .5], null, 0, e, ['ErrorAbsolute', 'Prune', 'Permissive']);
      const re = new Map(); for (const a of r) { let j = re.get(a); if (j === undefined) { re.set(a, j = vs.length); vs.push([src[a], k, a]); } (GLASS.has(k) ? tr : op).push(j); }
    }
    let idx = Uint32Array.from([...op, ...tr]); if (!idx.length) return null; const [remap, n] = E.reorderMesh(idx, true, true); const back = new Uint8Array(n); vs.forEach(([, k], i) => { if (remap[i] < n) back[remap[i]] = GLASS.has(k) ? 1 : 0; }); const a = [], b = []; for (let t = 0; t < idx.length; t += 3) (back[idx[t]] ? b : a).push(idx[t], idx[t + 1], idx[t + 2]); idx = Uint32Array.from([...a, ...b]);
    // far levels have welded corners: their normals are averaged again over the simplified surface
    const N = new Float64Array(n * 3), q = new Float32Array(n * 3); vs.forEach(([s], i) => { if (remap[i] < n) for (let c = 0; c < 3; c++) q[remap[i] * 3 + c] = V[s * 9 + c]; });
    if (L) for (let t = 0; t < idx.length; t += 3) { const [x, y, z] = [idx[t] * 3, idx[t + 1] * 3, idx[t + 2] * 3], u = [0, 1, 2].map(c => q[y + c] - q[x + c]), w = [0, 1, 2].map(c => q[z + c] - q[x + c]), m = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]; for (const v of [x, y, z]) for (let c = 0; c < 3; c++) N[v + c] += m[c]; }
    const d = new ArrayBuffer(n * 24), U16 = new Uint16Array(d), U8 = new Uint8Array(d), I8 = new Int8Array(d), I16 = new Int16Array(d);      // 16 bytes as in 5_pack.mjs, then 4 bones and 4 weights
    vs.forEach(([s, k], i) => { const j = remap[i], o = s * 9; if (j >= n) return; for (let c = 0; c < 3; c++) U16[j * 12 + c] = Math.round((V[o + c] - lo[c]) / ex * 65535); U8[j * 24 + 6] = k; U8[j * 24 + 7] = Math.round(Math.min(Math.max(V[o + 8], 0), 1) * 255); let v = [V[o + 3], V[o + 4], V[o + 5]]; if (L && g.name === 'person') { const e = Math.hypot(N[j * 3], N[j * 3 + 1], N[j * 3 + 2]); if (e > 1e-12) v = [N[j * 3] / e, N[j * 3 + 1] / e, N[j * 3 + 2] / e]; } else if (L) v = [0, 0, 0]; for (let c = 0; c < 3; c++) I8[j * 24 + 8 + c] = Math.round(v[c] * 127); I16[j * 12 + 6] = Math.round(V[o + 6] * 200); I16[j * 12 + 7] = Math.round(V[o + 7] * 200); for (let c = 0; c < 8; c++) U8[j * 24 + 16 + c] = K[s * 8 + c]; });
    tot[L] += idx.length / 3; return [n, idx.length, b.length, ...put(E.encodeVertexBuffer(U8, n, 24)), ...put(E.encodeIndexBuffer(new Uint8Array(idx.buffer), idx.length, 4))];
  }); return { b: [...lo, ex, ...hi].map(x => +x.toFixed(4)), l };
});
const z = zlib.gzipSync(Buffer.concat(parts), { level: 9 }), rows = []; for (let i = 0; i < z.length; i += 196608) rows.push(JSON.stringify(z.subarray(i, i + 196608).toString('base64'))); const j = `[${rows.join(',\n')}]`; fs.writeFileSync(`${out}/movers-mesh.json`, j);
const { geoms: _, ...rest } = P; fs.writeFileSync(`${out}/movers.json`, JSON.stringify({ ...rest, geoms, bytes: j.length })); console.log('movers', (j.length / 1e6).toFixed(2), 'MB, triangles by level', tot.map(Math.round).join(' ')); for (const k of [0, 1, 32, 33, 34, 38]) console.log(P.geoms[k].name, geoms[k].l.map(l => l && l[1] / 3).join(' '));
