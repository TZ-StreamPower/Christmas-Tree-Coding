// People and traffic: signals, car following, crowd steering, gait. Everything runs on the CPU and ends as one matrix per bone.
export const STRIDE = 49, PER = 15;                                 // texels per mover (16 bones x 3 rows + 1), movers per row of a 768 wide texture
const TAU = 2 * Math.PI, wrap = a => a - TAU * Math.round(a / TAU), clamp = (x, a, b) => x < a ? a : x > b ? b : x, D2R = Math.PI / 180, ROAD = -.11, rnd = Math.random, pick = a => a[Math.floor(rnd() * a.length)];
// Walking joint angles in degrees over one stride from heel strike, every 5 %: thigh from the vertical, knee flexion, ankle dorsiflexion.
const HIP = [22, 20, 17, 12, 7, 2, -3, -7, -11, -15, -18, -17, -11, -1, 10, 19, 24, 26, 25, 24], KNEE = [4, 8, 11, 12, 11, 10, 8, 7, 6, 7, 11, 22, 39, 55, 63, 62, 52, 34, 15, 5], ANK = [0, -5, -3, 1, 4, 6, 7, 8, 9, 8, 4, -5, -15, -14, -6, 0, 3, 3, 2, 1];
const curve = (T, f) => { f = (f - Math.floor(f)) * 20; const i = Math.floor(f), t = f - i, a = T[(i + 19) % 20], b = T[i % 20], c = T[(i + 1) % 20], d = T[(i + 2) % 20]; return b + .5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a))); };
const turn = (x, z, a) => { const c = Math.cos(a), s = Math.sin(a); return [x * c + z * s, z * c - x * s]; };   // pitch about the left axis

// Distance covered as a function of phase, from the foot that is on the ground: driving the phase by distance keeps feet from sliding.
function stride(p, amp) {
  const J = p.j, N = 80, at = (f, sd) => {
    const h = 7 + sd * 4, c = p.c[sd], t1 = -curve(HIP, f) * amp * D2R, t2 = t1 + curve(KNEE, f) * amp * D2R, t3 = t2 - curve(ANK, f) * amp * D2R, v = (a, b) => [J[b][0] - J[a][0], J[b][2] - J[a][2]]; let [x, z] = turn(...v(h, h + 1), t1); const q = turn(...v(h + 1, h + 2), t2); x += q[0]; z += q[1];
    return [c[0], c[1], c[2]].map((cx, i) => { const r = turn((i === 2 ? c[1] : cx) - J[h + 2][0], -J[h + 2][2], t3); if (i === 2) { r[0] += c[2] - c[1]; } return [x + r[0], z + r[1]]; });
  }, S = new Float32Array(N + 1); let prev = [...at(0, 0), ...at(.5, 1)];
  for (let i = 1; i <= N; i++) { const q = [...at(i / N, 0), ...at(i / N + .5, 1)], m = Math.min(...q.map((a, k) => a[1] + prev[k][1])); let w = 0, d = 0; q.forEach((a, k) => { const e = Math.exp(-(a[1] + prev[k][1] - m) / .012); w += e; d += e * (prev[k][0] - a[0]); }); S[i] = S[i - 1] + Math.max(d / w, .002); prev = q; }
  for (let i = N, m = S[N] / N; i > 0; i--) S[i] = S[i] * .72 + m * i * .28;      // a little of even pace on top
  const L = S[N], inv = new Float32Array(N + 1); let k = 0; for (let i = 0; i <= N; i++) { const s = L * i / N; while (k < N - 1 && S[k + 1] < s) k++; inv[i] = (k + clamp((s - S[k]) / (S[k + 1] - S[k]), 0, 1)) / N; } return { L, phase: d => { const t = (d / L - Math.floor(d / L)) * N, i = Math.min(Math.floor(t), N - 1); return inv[i] + (inv[i + 1] - inv[i]) * (t - i); } };
}

class Track {                                                       // a polyline read by distance
  constructor(p, step = .5) { const S = [0]; for (let i = 1; i < p.length; i++) S.push(S[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); this.L = S[S.length - 1]; this.n = Math.ceil(this.L / step); this.q = this.L / this.n; this.x = new Float32Array(this.n + 1); this.y = new Float32Array(this.n + 1); let k = 0; for (let i = 0; i <= this.n; i++) { const s = this.q * i; while (k < p.length - 2 && S[k + 1] < s) k++; const t = clamp((s - S[k]) / (S[k + 1] - S[k] || 1), 0, 1); this.x[i] = p[k][0] + (p[k + 1][0] - p[k][0]) * t; this.y[i] = p[k][1] + (p[k + 1][1] - p[k][1]) * t; } }
  at(s, o) { const t = s / this.q, i = clamp(Math.floor(t), 0, this.n - 1), f = t - i; o[0] = this.x[i] + (this.x[i + 1] - this.x[i]) * f; o[1] = this.y[i] + (this.y[i + 1] - this.y[i]) * f; return o; }
  near(x, y, s, r) { const a = clamp(Math.floor((s - r) / this.q), 0, this.n), b = clamp(Math.ceil((s + r) / this.q), 0, this.n); let k = a, d = 1e9; for (let i = a; i <= b; i++) { const e = (this.x[i] - x) ** 2 + (this.y[i] - y) ** 2; if (e < d) { d = e; k = i; } } return k * this.q; }
}
async function bits(t) { const s = atob(t), b = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i); return new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); }

const CYCLE = 80, SPEED = { bus: 7.2, cab: 8.4, van: 7.8, car1: 8.2, car2: 8.4, car3: 8, car4: 8.6 }, MIX = { circus: { S: ['bus', 'cab', 'cab', 'bus', 'car4', 'cab', 'van', 'car1'], N: ['bus', 'cab', 'cab', 'car2', 'bus', 'cab', 'car3', 'van'], E: ['bus', 'cab', 'bus', 'cab'], W: ['bus', 'cab', 'bus', 'cab', 'cab'] }, quadrant: { W: ['bus', 'cab', 'cab', 'car1', 'bus', 'van', 'car4', 'cab', 'car2'], E: ['bus', 'cab', 'cab', 'car3', 'bus', 'car2', 'cab', 'van'] }, selfridges: { E: ['bus', 'cab', 'bus', 'cab', 'cab'], W: ['bus', 'cab', 'cab', 'bus'] } }, WAYS = { quadrant: { W: 'N', E: 'S' } };
export class Life {
  static async make(head, zone, data, people) { const L = new Life(); L.free = await bits(data.grid.free); L.road = await bits(data.grid.road); L.init(head, zone, data, people); return L; }
  init(head, zone, d, people) {
    this.head = head; this.zone = zone; this.g = d.grid; this.row = Math.ceil(d.grid.n / 8); this.t = 0; this.stairs = d.stairs; this.eye = null; this.lights = d.signals.length > 0;
    this.lanes = Object.entries(d.lanes).map(([k, l]) => ({ k, T: new Track(l.p), stop: l.stop, v: [], next: 0, way: WAYS[zone]?.[k] || k })); this.routes = d.routes.map(r => ({ T: new Track(r.p), x: r.x, w: r.w, down: r.down })); this.wsum = this.routes.reduce((a, r) => a + r.w, 0);
    this.kind = Object.fromEntries(head.cars.map(c => [c.name, c])); this.gait = head.people.map(p => { const slow = p.bag ? .94 : 1; return stride(p, .9 * slow); });
    this.signals = d.signals.map(([a, b, c, x, e, f, g, y]) => ({ x, y, ux: a, uy: e, vx: b, vy: f, arm: null })); const A = this.lanes; for (const s of this.signals) { let k = 0, bd = 1e9; A.forEach((l, i) => { const p = l.T.at(l.stop ?? 0, [0, 0]), q = l.T.at((l.stop ?? 0) + 2, [0, 0]), e = Math.hypot(p[0] - s.x, p[1] - s.y), face = (q[0] - p[0]) * s.vx + (q[1] - p[1]) * s.vy; if (e + (face < 0 ? 40 : 0) < bd) { bd = e + (face < 0 ? 40 : 0); k = i; } }); s.arm = A[k].k; }
    this.cars = []; this.peds = []; this.still = d.idle; this.grid = new Map(); this.max = people + d.idle.length + 70 + this.signals.length; const rows = Math.ceil(this.max / PER); this.pal = new Float32Array(768 * 4 * rows); this.rows = rows; this.used = 0; this.busy = [false, false]; this.M = new Float32Array(12 * 16); this.quads = new Float32Array(8 * (this.max * 4)); this.nq = 0; this.items = [];
    d.idle.forEach(([x, y, h], i) => { const k = (i * 7 + 3) % 32; this.peds.push({ k, x, y, h, idle: true, v: 0, w: 0, d: 0, seed: rnd() * 100, tint: rnd(), look: 0, a: 1 }); });
    for (let i = 0; i < people; i++) this.peds.push(this.person({}, true));
    // start with traffic on the road and the crowd in motion; the junction opens on the pedestrian phase
    this.t = 47 - 32; for (const l of this.lanes) { let s = l.T.L - 14 - rnd() * 20; while (s > 12) { const c = this.car(l, s); if (c) l.v.push(c); s -= 17 + rnd() * 34; } } for (let i = 0; i < 320; i++) this.step(.1, null); for (const p of this.peds) p.a = 1; for (const c of this.cars) c.a = 1;
  }
  cell(b, x, y) { const i = Math.floor((x - this.g.o[0]) / this.g.q), j = Math.floor((y - this.g.o[1]) / this.g.q); return i >= 0 && j >= 0 && i < this.g.n && j < this.g.n && (b[j * this.row + (i >> 3)] >> (i & 7)) & 1; }
  ground(x, y) { for (const s of this.stairs) { const dx = x - s[0], dy = y - s[1], d = -(dx * s[2] + dy * s[3]); if (d > 0 && d < 8 && Math.abs(dx * -s[3] + dy * s[2]) < 1.3) return Math.min(0, -.4627 * (d - .32)); } return this.cell(this.road, x, y) ? ROAD : 0; }
  // ---- signals: Regent Street, Oxford Street, then everything red while people cross, diagonals included
  light(arm) { const t = this.t % CYCLE; if (!this.lights) return 'green'; const g = arm === 'N' || arm === 'S' ? [0, 20] : [25, 41]; if (t >= g[0] && t < g[1]) return 'green'; if (t >= g[1] && t < g[1] + 3) return 'amber'; if (t >= g[0] + CYCLE - 2 || (g[0] > 0 && t >= g[0] - 2 && t < g[0])) return 'ready'; return 'red'; }
  get walk() { const t = this.t % CYCLE; return !this.lights || (t >= 46 && t < 59 && !this.busy[0] && !this.busy[1]); }
  // ---- vehicles
  car(l, s) { let n = 0, name; do name = pick(MIX[this.zone][l.k]); while (++n < 4 && name === l.last); l.last = name; const K = this.kind[name], blinds = this.head.blinds.filter(b => b.ways.includes(l.way)), c = { l, K, name, s, v: SPEED[name] * (.6 + .3 * rnd()), v0: SPEED[name] * (.9 + .2 * rnd()), acc: 0, pitch: 0, spin: 0, steer: 0, b: name === 'bus' ? pick(blinds) : null, a: 0, x: 0, y: 0, h: 0, brake: 0 }; this.place(c); this.cars.push(c); return c; }
  place(c) { const T = c.l.T, w = c.K.wheels, f = T.at(c.s + w[0][0], [0, 0]), r = T.at(c.s + w[2][0], [0, 0]), h = Math.atan2(f[1] - r[1], f[0] - r[0]), n = T.at(c.s + w[0][0] + 1.2, [0, 0]); c.steer = clamp(wrap(Math.atan2(n[1] - f[1], n[0] - f[0]) - h), -.35, .35); c.x = r[0] - Math.cos(h) * w[2][0]; c.y = r[1] - Math.sin(h) * w[2][0]; c.h = h; }
  traffic(dt, eye) {
    const onRoad = this.peds.filter(p => !p.idle && this.cell(this.road, p.x, p.y)); if (eye && eye[2] < 3 && this.cell(this.road, eye[0], eye[1])) onRoad.push({ x: eye[0], y: eye[1], r: .5 });
    this.busy = [false, false]; if (this.lights) for (const l of this.lanes) for (const c of l.v) if (c.s + c.K.L / 2 > l.stop + .4 && c.s - c.K.L / 2 < l.stop + 33) this.busy[+(l.k === 'E' || l.k === 'W')] = true;   // the box must be empty before the other street, or people, may go
    for (const l of this.lanes) {
      let L = l.light = this.light(l.k); if (L === 'green' && this.busy[+(l.k === 'N' || l.k === 'S')]) L = 'ready'; l.v.sort((a, b) => b.s - a.s);
      l.v.forEach((c, i) => {
        const half = c.K.L / 2; let gap = 1e3, dv = 0; if (i) { const e = l.v[i - 1]; gap = e.s - e.K.L / 2 - c.s - half; dv = c.v - e.v; }
        if (l.stop !== null && L !== 'green' && L !== undefined) { const g = l.stop - .7 - c.s - half; if (g > -1.2 && !(L === 'amber' && g < c.v * c.v / 5) && g < gap) { gap = Math.max(g, .01) + 2; dv = c.v; } }
        const ch = Math.cos(c.h), sh = Math.sin(c.h); for (const p of onRoad) { const dx = p.x - c.x, dy = p.y - c.y, u = dx * ch + dy * sh - half, w = Math.abs(dy * ch - dx * sh); if (u > -1 && u < 24 && w < c.K.W / 2 + .55) { const g = u - .6; if (g < gap) { gap = Math.max(g, .05); dv = c.v; } } }
        const a0 = c.name === 'bus' ? .9 : 1.3, s0 = 2.1, want = s0 + Math.max(0, c.v * 1.25 + c.v * dv / (2 * Math.sqrt(a0 * 2))), a = clamp(a0 * (1 - (c.v / c.v0) ** 4 - (want / Math.max(gap, .1)) ** 2), -6, a0); c.acc += (a - c.acc) * Math.min(1, dt * 6); if (gap < .4) c.acc = Math.min(c.acc, -4); const v = Math.max(0, c.v + c.acc * dt); c.s += (c.v + v) / 2 * dt; c.spin += (c.v + v) / 2 * dt; c.v = v; if (v < .02 && a < .05) c.v = 0;
        c.brake = clamp(c.brake + (c.acc < -.35 || c.v < .05 ? 1 : -1) * dt * 8, 0, 1); c.pitch += (clamp(-c.acc, -1.4, 4) * .0085 - c.pitch) * Math.min(1, dt * 4); c.a = Math.min(1, c.a + dt * 1.6, Math.max(0, (l.T.L - c.s - half) / 5)); this.place(c);
      });
      while (l.v.length && l.v[0].s + l.v[0].K.L / 2 >= l.T.L - .2) { this.cars.splice(this.cars.indexOf(l.v[0]), 1); l.v.shift(); }
      l.next -= dt; const e = l.v[l.v.length - 1]; if (l.next < 0 && this.cars.length < 66 && (!e || e.s - e.K.L / 2 > 9)) { const c = this.car(l, 7); l.v.push(c); if (e) c.v = Math.min(c.v, e.v + 1); l.next = 5 + rnd() * 10; }
    }
  }
  // ---- people
  person(p, anywhere) {
    let r, n = 0; for (;;) {
      let w = rnd() * this.wsum; r = this.routes.find(q => (w -= q.w) < 0) || this.routes[0]; const dir = rnd() < .5 ? 1 : -1, T = r.T, s = anywhere ? rnd() * T.L : dir > 0 ? .6 : T.L - .6, q = T.at(s, [0, 0]); if (!anywhere && n++ < 12 && !(r.down && dir < 0) && this.seen(q[0], q[1], 70)) continue;
      const k = Math.floor(rnd() * 32), l = anywhere && rnd() < .5 ? (rnd() - .5) * 2.4 : (rnd() - .5) * 2, a = T.at(clamp(s + .5, 0, T.L), [0, 0]), b = T.at(clamp(s - .5, 0, T.L), [0, 0]), h = Math.atan2(a[1] - b[1], a[0] - b[0]), ok = this.cell(this.free, q[0] - Math.sin(h) * l, q[1] + Math.cos(h) * l); const m = ok ? l : 0;
      Object.assign(p, { k, r, dir, s, lat: l, x: q[0] - Math.sin(h) * m, y: q[1] + Math.cos(h) * m, h: dir > 0 ? h : h + Math.PI, v: 1, v0: clamp(1.32 + (rnd() + rnd() + rnd() - 1.5) * .42, .95, 1.75), w: 1, d: rnd() * 1.4, goal: h, gv: 1, think: rnd() * .15, stuck: 0, hold: .5 + rnd() * rnd() * 3.2, seed: rnd() * 100, tint: rnd(), look: 0, a: anywhere ? 1 : 0, last: 0, jam: 0, mark: s, due: this.t + 2 + rnd(), side: rnd() < .5 ? 1 : -1 }); p.goal = p.h; p.z = undefined; return p;
    }
  }
  seen(x, y, far) { const e = this.eye; if (!e) return false; const dx = x - e[0], dy = y - e[1], d = Math.hypot(dx, dy); return d < far && (d < 6 || dx * e[3] + dy * e[4] > d * .35); }
  crowd(dt, eye) {
    const G = this.grid, P = this.peds, key = (i, j) => i * 4096 + j; G.clear(); const me = eye && eye[2] < 3 ? { x: eye[0], y: eye[1], v: 0, h: 0, r: .75 } : null; for (const p of me ? [...P, me] : P) { const k = key(Math.floor(p.x / 3) + 2048, Math.floor(p.y / 3) + 2048), c = G.get(k); if (c) c.push(p); else G.set(k, [p]); }
    const o = [0, 0], nb = []; for (const p of P) {
      if (p.idle) continue; const T = p.r.T; p.think -= dt;
      if (p.think <= 0) {
        p.think = .11 + rnd() * .07; const s = p.s = T.near(p.x, p.y, p.s, 4); let v = p.v0; p.wait = p.bar = false;
        if (this.t > p.due) { const go = Math.abs(s - p.mark) > .5 || p.held; p.jam = go ? 0 : p.jam + 1; p.mark = s; p.due = this.t + 2; p.held = false; if (p.jam > 3) { if (!this.seen(p.x, p.y, 70)) this.person(p, false); else { p.dir = -p.dir; p.jam = 0; } continue; } }
        if (p.r.x.length && !this.walk) { const kerb = p.dir > 0 ? p.r.x[0] : p.r.x[1], ds = (kerb - s) * p.dir - p.hold; p.bar = Math.abs(ds) < 9 && !this.cell(this.road, p.x, p.y); if (ds > -p.hold + .05 && ds < 7) { p.held = true; v = ds < .15 ? 0 : Math.min(v, .25 + ds * .5); p.wait = ds < 1; } }
        if (this.lights && p.r.x.length && (s - p.r.x[0]) * (p.r.x[1] - s) > 0) v *= (this.t % CYCLE) > 60 ? 1.28 : 1.06;
        const la = clamp(s + p.dir * (p.jam ? .9 : 2.4), 0, T.L), a = T.at(clamp(la + .6, 0, T.L), [0, 0]), b = T.at(clamp(la - .6, 0, T.L), [0, 0]), tx = a[0] - b[0], ty = a[1] - b[1], tl = Math.hypot(tx, ty) || 1; T.at(la, o); let l = p.jam ? 0 : p.lat * (p.r.down && T.L - la < 10 ? .5 : 1); for (let i = 0; i < 4 && !this.cell(this.free, o[0] - ty / tl * l, o[1] + tx / tl * l); i++) l = i < 2 ? l * .5 : 0;
        const want = Math.atan2(o[1] + tx / tl * l - p.y, o[0] - ty / tl * l - p.x), cx = Math.floor(p.x / 3) + 2048, cy = Math.floor(p.y / 3) + 2048; nb.length = 0; for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) { const c = G.get(key(cx + i, cy + j)); if (c) for (const q of c) if (q !== p && (q.x - p.x) ** 2 + (q.y - p.y) ** 2 < 10) nb.push(q); }
        let best = 1e9, ba = 0, bv = 0; const tight = p.stuck > 3 ? .3 : .56; for (const da of [0, .22, -.22, .45, -.45, .8, -.8, 1.25, -1.25]) { const h = want + da * p.side, ux = Math.cos(h), uy = Math.sin(h); let c0 = Math.abs(da) * 1.1 + Math.abs(da * p.side - p.last) * .35; if (!this.cell(this.free, p.x + ux * .45, p.y + uy * .45) || p.bar && this.cell(this.road, p.x + ux * .5, p.y + uy * .5)) c0 += 6; else if (!this.cell(this.free, p.x + ux * 1.1, p.y + uy * 1.1)) c0 += 1.6;
          for (const f of [1, .55, .12]) { const w = v * f; let c = c0 + (1 - f) * (v > 0 ? 1.7 : 0); for (const q of nb) { const rx = q.x - p.x, ry = q.y - p.y, vx = ux * w - Math.cos(q.h) * q.v, vy = uy * w - Math.sin(q.h) * q.v, vv = vx * vx + vy * vy, t = vv > 1e-4 ? clamp((rx * vx + ry * vy) / vv, 0, 2.6) : 0, m = Math.hypot(rx - vx * t, ry - vy * t), R = q.r || tight; if (m < R && (t > 0 || rx * ux + ry * uy > 0)) c += (R - m) / R * 4.5 / (t + .45); } if (c < best) { best = c; ba = da * p.side; bv = w; } if (v === 0) break; } }
        p.last = ba; p.goal = v === 0 ? (p.wait ? want : p.h) : want + ba; p.gv = bv; if (bv < .3 && v > .3) p.stuck += .15; else p.stuck = Math.max(0, p.stuck - .1); if (p.stuck > 5) { p.lat = (rnd() - .5) * 2; p.stuck = 1.5; }
      }
      p.v += clamp(p.gv - p.v, -2.6 * dt, 1.5 * dt); if (p.v < .06 && p.gv < .12) p.v = 0; const dh = wrap(p.goal - p.h), rate = (p.v > .3 ? 2.6 : 1.5) * dt; p.h = wrap(p.h + clamp(dh * Math.min(1, 5 * dt), -rate, rate)); const step = p.v * dt, nx = p.x + Math.cos(p.h) * step, ny = p.y + Math.sin(p.h) * step, ox = p.x, oy = p.y;
      if (p.bar && this.cell(this.road, nx, ny)) p.v = 0; else if (this.cell(this.free, nx, ny) || !this.cell(this.free, p.x, p.y)) { p.x = nx; p.y = ny; } else if (this.cell(this.free, nx, p.y)) p.x = nx; else if (this.cell(this.free, p.x, ny)) p.y = ny; const went = Math.hypot(p.x - ox, p.y - oy); p.d += went; if (went < step * .8) p.v = Math.max(went / dt, p.v - 4 * dt); const m = clamp((p.v - .05) / .55, 0, 1); p.w += clamp(m - p.w, -2.4 * dt, 2.4 * dt); p.a = Math.min(1, p.a + dt * 2);
      const c = G.get(key(Math.floor(p.x / 3) + 2048, Math.floor(p.y / 3) + 2048)); if (c) for (const q of c) if (q !== p && q !== me) { const dx = p.x - q.x, dy = p.y - q.y, e = dx * dx + dy * dy; if (e < .203 && e > 1e-6) { const f = Math.sqrt(e), k = (.45 - f) / f * Math.min(1, dt * 8) * (q.idle ? 1 : .5); if (this.cell(this.free, p.x + dx * k, p.y + dy * k)) { p.x += dx * k; p.y += dy * k; } } }
      const end = p.dir > 0 ? T.L - p.s : p.s; if (end < (p.r.down && p.dir > 0 ? .5 : 1.2)) { if (p.r.down && p.dir > 0 || !this.seen(p.x, p.y, 70)) this.person(p, false); else { p.dir = -p.dir; p.think = 0; } }
    }
  }
  // a way for the viewer to stroll: along the pavement route nearest to (x, y), towards `yaw`; `hold` is the point after the kerb
  way(x, y, yaw, not) {
    let b = null; const o = [0, 0], q = [0, 0]; for (const r of this.routes) { if (r.down || r === not) continue; const T = r.T, s = T.near(x, y, 0, 1e4), d = Math.hypot(T.at(s, o)[0] - x, o[1] - y); for (const dir of [1, -1]) { const left = dir > 0 ? T.L - s : s; if (left < 25) continue; T.at(clamp(s + dir * 5, 0, T.L), q); const e = d + 9 * (1 - Math.cos(Math.atan2(q[1] - o[1], q[0] - o[0]) - yaw)) + rnd() * 3; if (!b || e < b.e) b = { e, r, dir, s }; } }
    if (!b) return null; const { r, dir } = b, T = r.T, p = []; let hold = -1; const kerb = r.x.length ? (dir > 0 ? r.x[0] - .7 : r.x[1] + .7) : null; for (let s = b.s, e = dir > 0 ? T.L - 8 : 8; (e - s) * dir > 0; s += dir * 1.5) { if (kerb !== null && hold < 0 && (kerb - s) * dir <= 0 && (kerb - b.s) * dir > 0) { p.push(T.at(kerb, [0, 0])); hold = p.length; } p.push(T.at(s, [0, 0])); } return { r, p, hold };
  }
  step(dt, eye) { this.eye = eye; this.dt = dt; this.t += dt; this.traffic(dt, eye); this.crowd(dt, eye); }

  // ---- matrices. B: bone k at world point (x, y, z) with yaw, roll and pitch about its joint J
  B(k, x, y, z, yaw, r, t, J) { const M = this.M, o = k * 12, cy = Math.cos(yaw), sy = Math.sin(yaw), cr = Math.cos(r), sr = Math.sin(r), c = Math.cos(t), s = Math.sin(t), b0 = sr * s, b2 = -sr * c; const a0 = cy * c - sy * b0, a1 = -sy * cr, a2 = cy * s - sy * b2, d0 = sy * c + cy * b0, d1 = cy * cr, d2 = sy * s + cy * b2, e0 = -cr * s, e1 = sr, e2 = cr * c; M[o] = a0; M[o + 1] = a1; M[o + 2] = a2; M[o + 3] = x - a0 * J[0] - a1 * J[1] - a2 * J[2]; M[o + 4] = d0; M[o + 5] = d1; M[o + 6] = d2; M[o + 7] = y - d0 * J[0] - d1 * J[1] - d2 * J[2]; M[o + 8] = e0; M[o + 9] = e1; M[o + 10] = e2; M[o + 11] = z - e0 * J[0] - e1 * J[1] - e2 * J[2]; }
  J(k, p, q) { const M = this.M, o = k * 12; q[0] = M[o] * p[0] + M[o + 1] * p[1] + M[o + 2] * p[2] + M[o + 3]; q[1] = M[o + 4] * p[0] + M[o + 5] * p[1] + M[o + 6] * p[2] + M[o + 7]; q[2] = M[o + 8] * p[0] + M[o + 9] * p[1] + M[o + 10] * p[2] + M[o + 11]; return q; }
  put(i, n, box, a, glow, tint) { const D = this.pal, M = this.M, at = (Math.floor(i / PER) * 768 + i % PER * STRIDE) * 4, s = box[3] / 65535; for (let k = 0; k < n * 3; k++) { const m = k * 4, o = at + m; D[o] = M[m] * s; D[o + 1] = M[m + 1] * s; D[o + 2] = M[m + 2] * s; D[o + 3] = M[m] * box[0] + M[m + 1] * box[1] + M[m + 2] * box[2] + M[m + 3]; } const e = at + 192; D[e] = a; D[e + 1] = glow; D[e + 2] = tint; D[e + 3] = 0; }
  quad(x, y, h, hx, hy, kind, k) { const q = this.quads, o = this.nq++ * 8; q[o] = x; q[o + 1] = y; q[o + 2] = Math.cos(h); q[o + 3] = Math.sin(h); q[o + 4] = hx; q[o + 5] = hy; q[o + 6] = kind; q[o + 7] = k; }
  pose(p, i) {
    const H = this.head.people[p.k], j = H.j, S = this.gait[p.k], w = p.w * p.w * (3 - 2 * p.w), f = S.phase(p.d), t = this.t + p.seed, c1 = Math.cos(TAU * f), s1 = Math.sin(TAU * (f - .05)), A = .9 * w * (H.bag ? .94 : 1), q = this.q0 || (this.q0 = [0, 0, 0]), z = this.ground(p.x, p.y); p.z = p.z === undefined ? z : p.z + clamp(z - p.z, -1.3 * this.dt, 1.3 * this.dt);
    const sway = (1 - w) * Math.sin(t * .5) * .012, side = .016 * s1 * w, roll = .045 * s1 * w, py = -.07 * c1 * w, x0 = p.x - Math.sin(p.h) * side, y0 = p.y + Math.cos(p.h) * side; p.look += ((Math.sin(t * .31) * Math.sin(t * .17 + 2) * (p.idle || p.wait ? .8 : .32)) - p.look) * .06;
    let low = 1e9; const foot = []; for (let pass = 0; pass < 2; pass++) {
      const z0 = p.z + (pass ? j[0][2] - low : j[0][2]); this.B(0, x0, y0, z0, p.h + py, roll, .02 * w, j[0]);
      for (let sd = 0; sd < 2; sd++) {
        const h = 7 + sd * 4, F = f + sd * .5, sg = sd ? -1 : 1, t1 = -curve(HIP, F) * A * D2R, t2 = t1 + curve(KNEE, F) * A * D2R + .02, t3 = t2 - curve(ANK, F) * A * D2R - .02, rx = -side / .86 - .03 * sg * w; this.J(0, j[h], q); this.B(h, q[0], q[1], q[2], p.h, rx, t1, j[h]); this.J(h, j[h + 1], q); this.B(h + 1, q[0], q[1], q[2], p.h, rx, t2, j[h + 1]); this.J(h + 1, j[h + 2], q);
        this.B(h + 2, q[0], q[1], q[2], p.h + sg * .08, 0, t3, j[h + 2]); if (pass) foot.push(q[0] + Math.cos(p.h) * .06, q[1] + Math.sin(p.h) * .06, q[2] - p.z); this.J(h + 2, j[h + 3], q); const e = F - Math.floor(F), fl = t3 * (.7 - .58 * clamp((e - .22) * 10, 0, 1) * clamp((.76 - e) * 6, 0, 1)); this.B(h + 3, q[0], q[1], q[2], p.h + sg * .08, 0, t3 > 0 ? fl : t3, j[h + 3]);
        if (!pass) { const c = H.c[sd]; for (const [b, x] of [[h + 2, c[0]], [h + 2, c[1]], [h + 3, c[2]]]) { this.J(b, [x, c[3], .003], q); low = Math.min(low, q[2] - p.z); } }
      }
    }
    const cy = p.h + .1 * c1 * w, lean = .035 * w + .012 * Math.sin(t * 1.1) * (1 - w), breathe = .004 * Math.sin(t * 1.7); this.J(0, j[1], q); this.B(1, q[0], q[1], q[2], cy + sway * 2, sway, lean + breathe, j[1]); this.J(1, j[2], q); this.B(2, q[0], q[1], q[2], p.h + p.look, 0, .03 * Math.sin(t * .43), j[2]);
    for (let sd = 0; sd < 2; sd++) { const b = 3 + sd * 2, sg = sd ? -1 : 1, load = H.bag === sg, sw = -sg * c1 * w * (load ? .4 : 1), flex = (.02 + sw * .34 + (1 - w) * .02 * Math.sin(t * .6 + sd)), el = -.34 + w * (load ? .03 : .16 + .17 * sw); this.J(1, j[b], q); this.B(b, q[0], q[1], q[2], cy, sg * (.03 + .02 * w), -flex, j[b]); this.J(b, j[b + 1], q); this.B(b + 1, q[0], q[1], q[2], cy + sg * -.1 * w, sg * .02, -flex - el, j[b + 1]); }
    if (H.bag) { this.J(H.bag > 0 ? 4 : 6, j[15], q); this.B(15, q[0], q[1], q[2], p.h, 0, -.12 * -H.bag * c1 * w, j[15]); } else this.B(15, x0, y0, p.z, p.h, 0, 0, j[15]);
    const G = H.g; this.put(i, 16, this.head.geoms[G].b, p.a, 1, p.tint); this.items.push([i, G, p.x, p.y, p.z + H.h / 2, H.h / 2 + .15]);
    if (p.z > -.3) { this.quad(p.x, p.y, p.h, .62, .55, 1, .3 * p.a); for (let k = 0; k < 6; k += 3) this.quad(foot[k], foot[k + 1], p.h, .23, .15, 1, .62 * p.a * clamp(1.25 - foot[k + 2] * 4.5, 0, 1)); }
  }
  drive(c, i, dusk) {
    const W = c.K.wheels, z = ROAD, O = [0, 0, .55], ch = Math.cos(c.h), sh = Math.sin(c.h), bob = Math.sin(this.t * 5 + c.s * .4) * .0009 * Math.min(c.v, 6); this.B(0, c.x, c.y, z + .55 + bob * 2, c.h, bob, c.pitch, O); W.forEach(([x, y, r], k) => this.B(k + 1, c.x + ch * x - sh * y, c.y + sh * x + ch * y, z + r, c.h + (k < 2 ? c.steer : 0), 0, c.spin / r, [x, y, r])); for (let k = 5; k < 16; k++) this.M.copyWithin(k * 12, 0, 12);
    const L = c.K.L, at = [c.x, c.y, z + (c.name === 'bus' ? 2.2 : .9), Math.hypot(L / 2, c.name === 'bus' ? 2.6 : 1.3) + .3], glow = dusk ? .9 + 3.4 * c.brake : .35 + 2.2 * c.brake; this.put(i, 6, this.head.geoms[c.K.g].b, c.a, glow, 0); this.items.push([i, c.K.g, ...at]); if (c.b) for (const g of c.b.g) this.items.push([i, g, ...at]);
    this.quad(c.x, c.y, c.h, L / 2 + .9, c.K.W / 2 + .9, 0, c.a); if (dusk) { const f = L / 2 + 6.5; this.quad(c.x + ch * f, c.y + sh * f, c.h, 7, 4, 2, .8 * c.a); this.quad(c.x - ch * (L / 2 + .9), c.y - sh * (L / 2 + .9), c.h, 1.7, 1.9, 3, (.25 + .9 * c.brake) * c.a); }
  }
  // fills the palette and lists what is to be drawn: [mover, geometry, centre, radius]
  write(dusk) {
    this.items.length = 0; this.nq = 0; let i = 0; for (const c of this.cars) this.drive(c, i++, dusk); for (const p of this.peds) this.pose(p, i++); const O = this.head.lamps;
    for (const s of this.signals) { const l = this.light(s.arm), M = this.M; M.set([s.ux, s.vx, 0, s.x, s.uy, s.vy, 0, s.y, 0, 0, 1, 0]); this.put(i, 1, this.head.geoms[O.red].b, 1, 1, 0); for (const g of l === 'ready' ? ['red', 'amber'] : [l]) this.items.push([i, O[g], s.x, s.y, 2.7, .7]); i++; } this.used = i; return this;
  }
}
