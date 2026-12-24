// Film, step 1: positions and bones of the people and vehicles near the camera, twelve times a second.
// Usage: movers.mjs <web data dir> <zone> <signal phase at start> <seconds> <crowd> <camera.json> <out.json>
import fs from 'fs'; import { pathToFileURL } from 'url'; import path from 'path';
const [data, zone, phase, secs, crowd, camf, out] = process.argv.slice(2), here = path.dirname(new URL(import.meta.url).pathname);
let a = 20180606; Math.random = () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };      // the same street every time
const tmp = fs.mkdtempSync('/tmp/life-'); fs.copyFileSync(`${here}/../web/viewer/life.js`, `${tmp}/life.mjs`); const { Life } = await import(pathToFileURL(`${tmp}/life.mjs`));
const J = f => JSON.parse(fs.readFileSync(f)), L = await Life.make(J(`${data}/movers.json`), zone, J(`${data}/${zone}-move.json`), +crowd), cam = J(camf), frames = [];
let cur = null; L.put = function (i, n) { cur = Array.from(this.M.subarray(0, n * 12), x => +x.toFixed(4)); };
const id = new Map(), num = o => { if (!id.has(o)) id.set(o, id.size); return id.get(o); };
for (let q = 0; q < 1600 && Math.abs((L.t % 80) - +phase) > .06; q++) L.step(.05, null);
// the rotten street: no traffic; a column of people walks down the carriageway against the camera and parts just enough
const march = []; if (zone === 'selfridges') { L.cars.length = 0; for (const l of L.lanes) { l.v.length = 0; l.next = 1e9; } const A = [-655, -133], u = [-.9806, -.1961], n = [.1961, -.9806];
  for (let i = 0; i < 46; i++) { const s = 21 + i * 1.75 + Math.random() * 1.2, o = (i % 2 ? 1 : -1) * (1.05 + Math.random() ** 1.4 * 5.2), v = 1.05 + Math.random() * .35; march.push({ s, o, v, p: { k: Math.floor(Math.random() * 32), x: A[0] + u[0] * s + n[0] * o, y: A[1] + u[1] * s + n[1] * o, h: Math.atan2(-u[1], -u[0]), idle: false, v, w: 1, d: Math.random() * 2, seed: i, tint: 0, look: 0, a: 1 }, u }); } }
for (let f = 0; f < secs * 12; f++) {
  for (const m of march) { m.p.x -= m.u[0] * m.v / 12; m.p.y -= m.u[1] * m.v / 12; m.p.d += m.v / 12; L.dt = 1 / 12; }
  const e = cam[Math.min(f * 2, cam.length - 1)], eye = [e[0], e[1], 1.6, Math.cos(e[3]), Math.sin(e[3])]; for (let k = 0; k < 4; k++) L.step(1 / 48, eye);
  const F = { cars: [], people: [], t: +L.t.toFixed(2) }; L.items.length = 0; L.nq = 0;
  for (const c of L.cars) if (Math.hypot(c.x - e[0], c.y - e[1]) < 150) { L.drive(c, 0, true); F.cars.push([num(c), c.name, cur.slice(0, 12), +c.v.toFixed(1), c.b ? [c.b.no, c.b.to] : 0]); }
  for (const p of L.peds) if (Math.hypot(p.x - e[0], p.y - e[1]) < 85) { L.pose(p, 0); F.people.push([num(p), p.k, cur]); }
  for (const m of march) { L.pose(m.p, 0); F.people.push([num(m), m.p.k, cur]); }
  for (const s of L.signals) (F.lights ||= []).push(L.light(s.arm)); frames.push(F);
}
fs.writeFileSync(out, JSON.stringify(frames)); console.log(zone, frames.length, 'steps, people', frames[0].people.length, '-', frames.at(-1).people.length, 'vehicles', frames[0].cars.length, 'signal phase', frames[0].t % 80);
