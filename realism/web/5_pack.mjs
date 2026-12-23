// Step 5: quantise and compress for the viewer. Usage: node 5_pack.mjs <work dir> <zone> <out dir>
import fs from 'fs'; import path from 'path'; import zlib from 'zlib';
const [dir, zone, out] = process.argv.slice(2), mo = path.resolve(dir, '../node_modules/meshoptimizer/index.js'), { MeshoptEncoder: E } = await import(mo); await E.ready;
const buf = (f, T) => { const b = fs.readFileSync(`${dir}/${f}`); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); };
const V = buf('sv0.bin', Float32Array), I = buf('si0.bin', Uint32Array), AO = buf('ao.bin', Uint8Array), P = JSON.parse(fs.readFileSync(`${dir}/plan.json`)), G = JSON.parse(fs.readFileSync(`${dir}/s0.json`)).sort((a, b) => a.g - b.g), vol = JSON.parse(fs.readFileSync(`${dir}/vol.json`)); fs.mkdirSync(out, { recursive: true });
const GLASS = new Set(P.mats.flatMap((m, i) => /^(glass|shopglass|busglass|busglass_o)$/.test(m) ? [i] : []));
const files = { base: [], fine: [] }, size = { base: 0, fine: 0 }, put = (f, u8) => { const o = size[f]; files[f].push(u8); const pad = (4 - u8.length % 4) % 4; if (pad) files[f].push(new Uint8Array(pad)); size[f] += u8.length + pad; return [o, u8.length]; };
const geoms = G.map(g => {
  let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const l of g.lods) if (l) for (let i = l[0]; i < l[0] + l[1]; i++) for (let c = 0; c < 3; c++) { const x = V[i * 9 + c]; if (x < lo[c]) lo[c] = x; if (x > hi[c]) hi[c] = x; }
  const ex = Math.max(...lo.map((x, c) => hi[c] - x), 1e-3);   // one scale for all axes keeps normals simple
  return { b: [...lo, ex, ...hi].map(x => +x.toFixed(4)), f: g.fine, l: g.lods.map((l, k) => {
    if (!l) return null; const [vo, nv, io, ni] = l; let idx = I.slice(io, io + ni); const [remap, n] = E.reorderMesh(idx, true, true), gl = new Uint8Array(n);
    for (let i = 0; i < nv; i++) if (remap[i] < n) gl[remap[i]] = GLASS.has(V[(vo + i) * 9 + 8]) ? 1 : 0;
    const op = [], tr = []; for (let t = 0; t < ni; t += 3) (gl[idx[t]] ? tr : op).push(idx[t], idx[t + 1], idx[t + 2]); idx = Uint32Array.from([...op, ...tr]);   // glass triangles last
    const v = new ArrayBuffer(nv * 16), s = new Uint16Array(v), b = new Int8Array(v), u = new Uint8Array(v);   // xyz u16 + material u8 + ao u8 | normal i8x3 + pad | uv i16x2
    for (let i = 0; i < nv; i++) {
      const j = remap[i], o = (vo + i) * 9; if (j >= n) continue; for (let c = 0; c < 3; c++) s[j * 8 + c] = Math.max(0, Math.min(65535, Math.round((V[o + c] - lo[c]) / ex * 65535)));
      u[j * 16 + 6] = V[o + 8]; u[j * 16 + 7] = AO[vo + i]; for (let c = 0; c < 3; c++) b[j * 16 + 8 + c] = Math.round(V[o + 3 + c] * 127); new Int16Array(v)[j * 8 + 6] = Math.round(V[o + 6] * 200); new Int16Array(v)[j * 8 + 7] = Math.round(V[o + 7] * 200);
    }
    const f = g.fine + k === 0 ? 'fine' : 'base', ve = E.encodeVertexBuffer(new Uint8Array(v, 0, n * 16), n, 16), ie = E.encodeIndexBuffer(new Uint8Array(idx.buffer), ni, 4); return [n, ni, tr.length, ...put(f, ve), ...put(f, ie)];
  }) };
});
const inst = new Float32Array(P.inst.flat()), extra = [['inst', new Uint8Array(inst.buffer)], ['walk', fs.readFileSync(`${dir}/walk.bin`)], ['day', fs.readFileSync(`${dir}/vol_day.bin`)], ['dusk', fs.readFileSync(`${dir}/vol_dusk.bin`)], ['gnd', fs.readFileSync(`${dir}/gnd.bin`)]], ex = {}; for (const [k, b] of extra) ex[k] = put('base', new Uint8Array(b));
const head = { zone, geoms, mats: P.mats, instances: P.inst.length, extra: ex, walk: JSON.parse(fs.readFileSync(`${dir}/walk.json`)), vol, gnd: JSON.parse(fs.readFileSync(`${dir}/gnd.json`)) };
head.bytes = {};                                                    // page hosts often serve only text and pictures, so the packed bytes go out as a JSON array of base64 rows
for (const f of ['base', 'fine']) { const b = Buffer.concat(files[f]), z = zlib.gzipSync(b, { level: 9 }); const rows = []; for (let i = 0; i < z.length; i += 196608) rows.push(JSON.stringify(z.subarray(i, i + 196608).toString('base64'))); const j = `[${rows.join(',\n')}]`; fs.writeFileSync(`${out}/${zone}-${f}.json`, j); head.bytes[f] = j.length; console.log(zone, f, (b.length / 1e6).toFixed(1), 'MB raw,', (z.length / 1e6).toFixed(1), 'MB gz'); }
fs.writeFileSync(`${out}/${zone}.json`, JSON.stringify(head)); console.log('header', (fs.statSync(`${out}/${zone}.json`).size / 1e6).toFixed(2), 'MB');
