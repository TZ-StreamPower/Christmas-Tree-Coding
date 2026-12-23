// Loading of zones and assets, and movement over the walkable mask.
import { MeshoptDecoder as Fast } from './meshopt_decoder.js'; import { MeshoptDecoder as Plain } from './meshopt_decoder_reference.js';
import { Life } from './life.js';
const D = './data/'; let dec = null;
async function decoder() { if (dec) return dec; try { await Fast.ready; dec = Fast; } catch { dec = Plain; } return dec; }   // plain JavaScript where WebAssembly is not allowed
const pause = () => new Promise(r => { const c = new MessageChannel(); c.port1.onmessage = r; c.port2.postMessage(0); });
async function bytes(url, onBytes) { const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status); if (!r.body) { const b = new Uint8Array(await r.arrayBuffer()); onBytes?.(b.length); return b; } const rd = r.body.getReader(), parts = []; let n = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; onBytes?.(value.length); } const o = new Uint8Array(n); n = 0; for (const p of parts) { o.set(p, n); n += p.length; } return o; }
// Packed data is stored as a JSON array of base64 rows.
async function packed(url, onBytes) { const rows = JSON.parse(new TextDecoder().decode(await bytes(url, onBytes))), out = []; let n = 0, t = performance.now(); for (let k = 0; k < rows.length; k++) { let b; if (Uint8Array.fromBase64) b = Uint8Array.fromBase64(rows[k]); else { const s = atob(rows[k]); b = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i); } rows[k] = null; out.push(b); n += b.length; if (performance.now() - t > 14) { await pause(); t = performance.now(); } } const o = new Uint8Array(n); n = 0; for (const b of out) { o.set(b, n); n += b.length; } return o; }
async function unzip(b) { if (b[0] !== 0x1f || b[1] !== 0x8b) return b; return new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); }
const bitmap = async (url, onBytes) => createImageBitmap(new Blob([await bytes(url, onBytes)]), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
export const ASSET_BYTES = 4.8e6;
export async function assets(R, onBytes) {
  const im = n => bitmap(D + n, onBytes), [a, n, noise, ld, lk, m] = await Promise.all([Promise.all([0, 1, 2, 3, 4].map(i => im(`a${i}.webp`))), Promise.all([0, 1, 2, 3, 4].map(i => im(`n${i}.webp`))), im('noise.png'), packed(D + 'lut_day.json', onBytes), packed(D + 'lut_dusk.json', onBytes), fetch(D + 'materials.json').then(r => r.json())]);
  R.setAssets({ alb: a, nrm: n, noise, luts: { day: ld, dusk: lk }, materials: m });
}
export async function sky(R, mode) { if (!R.sky[mode]) R.setSky(mode, await bitmap(D + `sky_${mode}.webp`)); }
export const header = z => fetch(`${D}${z}.json`).then(r => { if (!r.ok) throw new Error(z); return r.json(); });
async function decode(R, Z, buf, fine, alive) { const d = await decoder(); let t = performance.now(); for (const L of Z.lod) for (const l of L) { if (!l || l.fine !== fine) continue; if (!l.ni) { l.ok = true; continue; } const v = new Uint8Array(l.nv * 16), i = new Uint32Array(l.ni); d.decodeVertexBuffer(v, l.nv, 16, buf.subarray(l.src[0], l.src[0] + l.src[1])); d.decodeIndexBuffer(new Uint8Array(i.buffer), l.ni, 4, buf.subarray(l.src[2], l.src[2] + l.src[3])); R.fill(Z, l, v, i); if (performance.now() - t > 14) { await pause(); if (!alive()) return false; t = performance.now(); } } return true; }
export async function zone(R, name, h, fine, onBytes, alive = () => true) {
  const buf = await unzip(await packed(`${D}${name}-base.json`, onBytes)); if (!alive()) return null; const cut = k => buf.slice(h.extra[k][0], h.extra[k][0] + h.extra[k][1]), Z = R.addZone(h, new Float32Array(cut('inst').buffer), fine, cut('gnd')); Z.name = name; Z.walk = new Walk(h.walk, cut('walk')); Z.raw = { day: cut('day'), dusk: cut('dusk') };
  if (!await decode(R, Z, buf, false, alive)) { R.dropZone(Z); return null; } return Z;
}
// people and traffic: shapes are shared by all zones, lanes and routes belong to one
let shapes = null;
export function movers(name, onBytes) {
  shapes = shapes || (async () => { const h = await fetch(D + 'movers.json').then(r => { if (!r.ok) throw new Error('movers'); return r.json(); }), b = await unzip(await packed(D + 'movers-mesh.json', onBytes)); return [h, b, await decoder()]; })().catch(e => { shapes = null; throw e; });
  const p = Promise.all([shapes, fetch(`${D}${name}-move.json`).then(r => { if (!r.ok) throw new Error('move'); return r.json(); })]); p.catch(() => {}); return p; }
export async function life(R, Z, name, people, s, d) { if (!R.mov) R.addMovers(...s); Z.life = await Life.make(s[0], name, d, people); }
export const light = (R, Z, mode) => { if (!Z.vol[mode]) R.setLight(Z, mode, Z.raw[mode]); };
export async function details(R, name, Z, onBytes, alive) { const buf = await unzip(await packed(`${D}${name}-fine.json`, onBytes)); return alive() && decode(R, Z, buf, true, alive); }

export class Walk {
  constructor(h, bits) { Object.assign(this, h); this.bits = bits; this.row = Math.ceil(h.w / 8); }
  cell(i, j) { return i >= 0 && j >= 0 && i < this.w && j < this.h && (this.bits[j * this.row + (i >> 3)] >> (i & 7)) & 1; }
  free(x, y) { return this.cell(Math.floor((x - this.o[0]) / this.q), Math.floor((y - this.o[1]) / this.q)); }
  nearest(x, y, R = 40) { const i = Math.floor((x - this.o[0]) / this.q), j = Math.floor((y - this.o[1]) / this.q); if (this.cell(i, j)) return [x, y]; let best = null, bd = 1e9; for (let r = 1; r < R / this.q; r++) { if (bd < r * r) break; for (let a = -r; a <= r; a++) for (const [u, v] of [[a, -r], [a, r], [-r, a], [r, a]]) if (this.cell(i + u, j + v) && u * u + v * v < bd) { bd = u * u + v * v; best = [this.o[0] + (i + u + .5) * this.q, this.o[1] + (j + v + .5) * this.q]; } } return best; }
  step(p, dx, dy) { if (!this.free(p[0], p[1])) { const q = this.nearest(p[0], p[1]), d = q ? Math.hypot(q[0] - p[0], q[1] - p[1]) : 0; return d < .05 || !q ? (q || p) : [p[0] + (q[0] - p[0]) * Math.min(1, .06 / d), p[1] + (q[1] - p[1]) * Math.min(1, .06 / d)]; } const n = Math.max(1, Math.ceil(Math.hypot(dx, dy) / .12)); dx /= n; dy /= n; let [x, y] = p; for (let k = 0; k < n; k++) { if (this.free(x + dx, y + dy)) { x += dx; y += dy; } else { let ok = false; for (const a of [.5, -.5, 1, -1, 1.4, -1.4]) { const c = Math.cos(a), s = Math.sin(a), u = (dx * c - dy * s) * c, v = (dx * s + dy * c) * c; if (this.free(x + u, y + v)) { x += u; y += v; ok = true; break; } } if (!ok) break; } } return [x, y]; }
  clear(a, b) { const d = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(d / .15); for (let k = 0; k <= n; k++) if (!this.free(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)) return false; return true; }
  // shortest way over the mask, straightened wherever the line of sight is free
  path(a, b) {
    const W = this.w, id = p => Math.floor((p[1] - this.o[1]) / this.q) * W + Math.floor((p[0] - this.o[0]) / this.q), A = this.nearest(...a), B = this.nearest(...b); if (!A || !B) return null; if (this.clear(A, B)) return [A, B]; const s = id(A), g = id(B), gx = g % W, gy = (g / W) | 0, G = new Float32Array(W * this.h).fill(1e9), F = new Int32Array(W * this.h).fill(-1), done = new Uint8Array(W * this.h), heap = [];
    const push = (f, n) => { let i = heap.length; heap.push([f, n]); while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= f) break; heap[i] = heap[p]; i = p; } heap[i] = [f, n]; }, pop = () => { const t = heap[0], e = heap.pop(); if (heap.length) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= heap.length) break; if (c + 1 < heap.length && heap[c + 1][0] < heap[c][0]) c++; if (heap[c][0] >= e[0]) break; heap[i] = heap[c]; i = c; } heap[i] = e; } return t; };
    G[s] = 0; push(0, s); while (heap.length) { const n = pop()[1]; if (n === g) break; if (done[n]) continue; done[n] = 1; const x = n % W, y = (n / W) | 0; for (let v = -1; v < 2; v++) for (let u = -1; u < 2; u++) { if (!u && !v || !this.cell(x + u, y + v)) continue; const m = n + v * W + u, c = G[n] + (u && v ? 1.414 : 1); if (c < G[m]) { G[m] = c; F[m] = n; push(c + Math.hypot(x + u - gx, y + v - gy), m); } } }
    if (F[g] < 0) return null; const P = []; for (let n = g; n >= 0; n = F[n]) P.push([this.o[0] + (n % W + .5) * this.q, this.o[1] + (((n / W) | 0) + .5) * this.q]); P.reverse(); const out = [A]; let i = 0; while (i < P.length - 1) { let j = Math.min(P.length - 1, i + 120); while (j > i + 1 && !this.clear(P[i], P[j])) j = Math.max(i + 1, j - 4); out.push(P[j]); i = j; } return out;
  }
}
