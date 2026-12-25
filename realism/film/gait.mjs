// Film: people on marks. Given where each one is, which way, how far along and how much of a walk it is, the same gait as the crowd's.
// Usage: gait.mjs <web data dir> <zone> <in.json: [{k, tr: [[x, y, heading, distance, walk 0..1], ...]}]> <out.json>
import fs from 'fs'; import { pathToFileURL } from 'url'; import path from 'path';
const [data, zone, inp, out] = process.argv.slice(2), here = path.dirname(new URL(import.meta.url).pathname), J = f => JSON.parse(fs.readFileSync(f)), tmp = fs.mkdtempSync('/tmp/life-');
fs.copyFileSync(`${here}/../web/viewer/life.js`, `${tmp}/life.mjs`); const { Life } = await import(pathToFileURL(`${tmp}/life.mjs`)); const L = await Life.make(J(`${data}/movers.json`), zone, J(`${data}/${zone}-move.json`), 1); let cur; L.put = function (i, n) { cur = Array.from(this.M.subarray(0, n * 12), x => +x.toFixed(4)); };
fs.writeFileSync(out, JSON.stringify(J(inp).map((w, n) => { const p = { k: w.k, seed: n * 7.3, look: 0, a: 1, tint: 0 }; return w.tr.map(([x, y, h, d, s], i) => { L.t = i / 12; L.dt = 1 / 12; L.items.length = 0; L.nq = 0; Object.assign(p, { x, y, h, d, w: s }); L.pose(p, 0); return cur; }); })));
