// Controls, camera and interface.
import { Renderer } from './renderer.js'; import * as W from './world.js'; import { ZONES } from './places.js'; import { mul, view, persp } from './math.js';
const $ = i => document.getElementById(i), cv = $('view'), coarse = matchMedia('(pointer: coarse)').matches, still = matchMedia('(prefers-reduced-motion: reduce)'), EYE = 1.65, clamp = (x, a, b) => Math.min(Math.max(x, a), b), wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), ease = t => t * t * (3 - 2 * t);
const HIGH = { shadow: 4096, shadow2: 2048, cube: 256, msaa: 4, aniso: 8, lod: .75, sharp: .22, px: 3.2e6, dpr: 2, fine: true, packed: true, stills: 40 }, LOW = { shadow: 2048, shadow2: 2048, cube: 128, msaa: 4, aniso: 4, lod: 1.5, sharp: .15, px: 1.15e6, dpr: 1.6, fine: false, packed: true, stills: 20 };
const store = { get: k => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch {} } };
let level = store.get('quality') || (coarse || (navigator.deviceMemory || 8) <= 4 ? 'low' : 'high'), Q = level === 'low' ? LOW : HIGH, R, Z = null, zoneId = 'circus', mode = 'day', token = 0, scale = 1, ready = false;
const cam = { eye: [0, 0, EYE], yaw: 0, pitch: 0, fov: 1, shift: 0 }, orbit = { on: false, c: [0, 0, 9], d: 120, a: 0, e: .8 }; let fly = null, path = null, stroll = null, vel = [0, 0], keys = new Set(), stick = [0, 0], baseFov = 1, spot = 0, zoom = 1;
const cache = {};

// ---- camera
const lensFov = mm => { const a = cv.clientWidth / Math.max(cv.clientHeight, 1), v = 18 / mm * 9 / 16; return 2 * Math.atan(Math.min(Math.max(v, Math.min(.46, 18 / mm) / a), .84)); };
const dir = c => [Math.cos(c.pitch) * Math.cos(c.yaw), Math.cos(c.pitch) * Math.sin(c.yaw), Math.sin(c.pitch)];
function toSpot(i) { const [, e, l, mm] = ZONES[zoneId].views[i], dx = l[0] - e[0], dy = l[1] - e[1], t = Math.atan2(l[2] - e[2], Math.hypot(dx, dy)), up = Math.abs(t) < .55; Object.assign(cam, { eye: e.slice(), yaw: Math.atan2(dy, dx), pitch: up ? 0 : t, shift: up ? t : 0, lens: mm }); if (e[2] > 40) { startOrbitFrom(e, l); } else { orbit.on = false; } baseFov = lensFov(mm); zoom = 1; spot = i; halt(); marks(); }
function startOrbitFrom(e, l) { orbit.on = true; orbit.c = l.slice(); const v = e.map((x, i) => x - l[i]); orbit.d = Math.hypot(...v); orbit.a = Math.atan2(v[1], v[0]); orbit.e = Math.asin(v[2] / orbit.d); }
const orbitPose = o => { const f = [Math.cos(o.e) * Math.cos(o.a), Math.cos(o.e) * Math.sin(o.a), Math.sin(o.e)]; return { eye: o.c.map((x, i) => x + f[i] * o.d), yaw: Math.atan2(-f[1], -f[0]), pitch: -o.e }; };
function halt() { fly = path = null; stopStroll(); vel = [0, 0]; }
function level0() { if (cam.shift) { cam.pitch += Math.atan(cam.shift); cam.shift = 0; } }         // the still views use lens shift; free looking uses pitch
function flyTo(p, mm, done) { level0(); baseFov = lensFov(mm); zoom = 1; if (still.matches) { Object.assign(cam, p); done?.(); return; } const d = Math.hypot(...p.eye.map((x, i) => x - cam.eye[i])); fly = { t: 0, T: clamp(d / 55, .9, 2.2), a: { eye: cam.eye.slice(), yaw: cam.yaw, pitch: cam.pitch }, b: p, done }; }

// ---- walking
function goTo(x, y, look) { const p = Z.walk.path(cam.eye, [x, y]); if (!p) return; let L = 0; for (let i = 1; i < p.length; i++) L += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); path = { p, i: 1, v: clamp(L / 4.5, 1.7, 9), look, end: p[p.length - 1] }; }
function follow(dt) { let left = path.v * dt; while (left > 0 && path.i < path.p.length) { const q = path.p[path.i], dx = q[0] - cam.eye[0], dy = q[1] - cam.eye[1], d = Math.hypot(dx, dy); if (d <= left) { cam.eye[0] = q[0]; cam.eye[1] = q[1]; left -= d; path.i++; } else { cam.eye[0] += dx / d * left; cam.eye[1] += dy / d * left; left = 0; } } return path.i < path.p.length; }
function startStroll() { const s = ZONES[zoneId].stroll; let k = 0, bd = 1e9; s.forEach((p, i) => { const d = Math.hypot(p[0] - cam.eye[0], p[1] - cam.eye[1]); if (d < bd) { bd = d; k = i; } }); if (orbit.on || cam.eye[2] > 3) { orbit.on = false; const n = Z.walk.nearest(...s[0]); cam.eye = [...n, EYE]; k = 0; } level0(); stroll = { k }; leg(); marks(); }
function leg() { const s = ZONES[zoneId].stroll; for (let n = 0; n < s.length; n++) { stroll.k = (stroll.k + 1) % s.length; const p = Z.walk.path(cam.eye, s[stroll.k]); if (p && p.length > 1 && Math.hypot(p[p.length - 1][0] - cam.eye[0], p[p.length - 1][1] - cam.eye[1]) > 2) { path = { p, i: 1, v: 1.5 }; return; } } stopStroll(); }
function stopStroll() { if (stroll) { stroll = path = null; marks(); } }
function ahead(m) { let p = cam.eye, i = path.i, l = m; while (i < path.p.length) { const q = path.p[i], d = Math.hypot(q[0] - p[0], q[1] - p[1]); if (d >= l) return [p[0] + (q[0] - p[0]) * l / d, p[1] + (q[1] - p[1]) * l / d]; l -= d; p = q; i++; } return p; }

function update(dt) {
  const a = JSON.stringify([cam.eye, cam.yaw, cam.pitch, cam.shift, cam.fov]);
  if (fly) { fly.t += dt / fly.T; const t = ease(clamp(fly.t, 0, 1)), { a: p, b: q } = fly; cam.eye = p.eye.map((x, i) => x + (q.eye[i] - x) * t); cam.yaw = p.yaw + wrap(q.yaw - p.yaw) * t; cam.pitch = p.pitch + (q.pitch - p.pitch) * t; if (fly.t >= 1) { const d = fly.done; fly = null; d?.(); } }
  else if (orbit.on) { const f = (keys.has('KeyW') || keys.has('ArrowUp') ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') ? 1 : 0), s = (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0) - (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0); if (f || s) { const v = orbit.d * .4 * dt, c = Math.cos(cam.yaw), n = Math.sin(cam.yaw), h = Z.h.walk; level0(); orbit.moved = true; orbit.c[0] = clamp(orbit.c[0] + (c * f + n * s) * v, h.o[0], h.o[0] + h.w * h.q); orbit.c[1] = clamp(orbit.c[1] + (n * f - c * s) * v, h.o[1], h.o[1] + h.h * h.q); } if (!cam.shift || dragging) { level0(); const o = orbitPose(orbit); if (orbit.moved) Object.assign(cam, o); } }
  else {
    const f = (keys.has('KeyW') || keys.has('ArrowUp') ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') ? 1 : 0) - stick[1], s = (keys.has('KeyD') ? 1 : 0) - (keys.has('KeyA') ? 1 : 0) + stick[0], turn = (keys.has('ArrowLeft') || keys.has('KeyQ') ? 1 : 0) - (keys.has('ArrowRight') || keys.has('KeyE') ? 1 : 0), run = keys.has('ShiftLeft') || keys.has('ShiftRight') ? 8 : 3.2;
    if (f || s || turn) { if (stroll) stopStroll(); path = null; level0(); } if (turn) cam.yaw += turn * dt * 1.3; const l = Math.max(1, Math.hypot(f, s)), c = Math.cos(cam.yaw), n = Math.sin(cam.yaw), tx = (c * f + n * s) / l * run, ty = (n * f - c * s) / l * run, k = 1 - Math.exp(-dt * 9); vel[0] += (tx - vel[0]) * k; vel[1] += (ty - vel[1]) * k;
    if (Math.hypot(...vel) > .02 && Z) { const p = Z.walk.step(cam.eye, vel[0] * dt, vel[1] * dt); cam.eye[0] = p[0]; cam.eye[1] = p[1]; } else vel = [0, 0];
    if (path) { const on = follow(dt); if (stroll) { const q = on ? ahead(9) : null; if (q) { const y = Math.atan2(q[1] - cam.eye[1], q[0] - cam.eye[0]); cam.yaw += wrap(y - cam.yaw) * (1 - Math.exp(-dt * .9)); cam.pitch += (.09 - cam.pitch) * (1 - Math.exp(-dt * .7)); } if (!on) leg(); } else if (!on) path = null; }
    const h = path || Math.hypot(...vel) > .05 ? EYE : cam.eye[2]; if (cam.eye[2] !== h) { cam.eye[2] += (h - cam.eye[2]) * (1 - Math.exp(-dt * 5)); if (Math.abs(cam.eye[2] - h) < .002) cam.eye[2] = h; }
  }
  const F = clamp(2 * Math.atan(Math.tan(baseFov / 2) / zoom), .12, 1.45); cam.fov = Math.abs(F - cam.fov) < 1e-4 || !ready ? F : cam.fov + (F - cam.fov) * (1 - Math.exp(-dt * 12)); return a !== JSON.stringify([cam.eye, cam.yaw, cam.pitch, cam.shift, cam.fov]);
}

// ---- frame loop, with resolution that follows the frame rate
let last = 0, slow = 0, quick = 0;
function fit() { const r = Math.min(devicePixelRatio || 1, Q.dpr), w = cv.clientWidth, h = cv.clientHeight, k = Math.min(r, Math.sqrt(Q.px / Math.max(w * h, 1))) * scale; R.resize(Math.max(2, Math.round(w * k)), Math.max(2, Math.round(h * k))); }
function pose() { return { eye: cam.eye, fwd: dir(cam), up: Math.abs(cam.pitch) > 1.5 ? [Math.cos(cam.yaw), Math.sin(cam.yaw), 0] : [0, 0, 1], fov: cam.fov, shift: cam.shift }; }
function tick(t) {
  requestAnimationFrame(tick); const raw = t - last, dt = Math.min(raw / 1000, .1); last = t; if (!ready || R.lost || document.hidden) return; const m = update(dt); fit(); if (!m && R.still >= Q.stills) { ring(); return; }
  try { R.render(pose(), m); } catch (e) { ready = false; fail('这台设备的显卡无法运行这个三维场景。请换用新一些的浏览器，或在电脑上打开。', e); return; } ring();
  if (m && raw < 400) { slow = raw > 27 ? slow + 1 : Math.max(0, slow - 1); quick = raw < 14 ? quick + 1 : 0; if (slow > 14 && scale > .5) { scale = Math.max(.5, scale - .125); slow = quick = 0; } else if (quick > 240 && scale < 1) { scale = Math.min(1, scale + .125); quick = 0; } }
}
function ring() { const g = $('goal'); if (!path || stroll || orbit.on) { g.hidden = true; return; } const p = project([...path.end, .05]); g.hidden = !p; if (p) g.style.transform = `translate(${p[0]}px, ${p[1]}px)`; }
const vp = () => { const a = cv.clientWidth / cv.clientHeight; return mul(persp(cam.fov, a, .1, 4000, 0, cam.shift / Math.tan(cam.fov / 2)), view(cam.eye, dir(cam), [0, 0, 1])); };
function project(q) { const m = vp(), w = m[3] * q[0] + m[7] * q[1] + m[11] * q[2] + m[15]; if (w < .1) return null; const x = (m[0] * q[0] + m[4] * q[1] + m[8] * q[2] + m[12]) / w, y = (m[1] * q[0] + m[5] * q[1] + m[9] * q[2] + m[13]) / w; return [(x * .5 + .5) * cv.clientWidth, (.5 - y * .5) * cv.clientHeight]; }
function ground(px, py) { const t = Math.tan(cam.fov / 2), a = cv.clientWidth / cv.clientHeight, x = (px / cv.clientWidth * 2 - 1) * t * a, y = (1 - py / cv.clientHeight * 2) * t + cam.shift, f = dir(cam), r = [Math.sin(cam.yaw), -Math.cos(cam.yaw), 0], u = [r[1] * f[2], -r[0] * f[2], r[0] * f[1] - r[1] * f[0]], d = [0, 1, 2].map(i => f[i] + r[i] * x + u[i] * y); if (d[2] > -.012) return null; const k = -cam.eye[2] / d[2]; return [cam.eye[0] + d[0] * k, cam.eye[1] + d[1] * k]; }

// ---- pointer, touch, wheel, keys
const pts = new Map(); let dragging = false, travel = 0, pinch = 0;
cv.addEventListener('pointerdown', e => { closeMenu(); cv.focus({ preventScroll: true }); try { cv.setPointerCapture(e.pointerId); } catch {} pts.set(e.pointerId, [e.clientX, e.clientY]); travel = pts.size > 1 ? 99 : 0; dragging = true; cv.classList.add('drag'); pinch = 0; });
cv.addEventListener('pointermove', e => {
  const p = pts.get(e.pointerId); if (!p || !ready) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; pts.set(e.pointerId, [e.clientX, e.clientY]); travel += Math.abs(dx) + Math.abs(dy);
  if (pts.size === 2) { const [a, b] = [...pts.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) zoomBy(d / pinch); pinch = d; return; } if (travel < 6 || fly) return; unhint(); if (stroll) stopStroll(); level0(); const k = 2 * Math.tan(cam.fov / 2) / cv.clientHeight;
  if (orbit.on) { orbit.a -= dx * .005; orbit.e = clamp(orbit.e + dy * .004, .16, 1.45); orbit.moved = true; } else { cam.yaw = wrap(cam.yaw + dx * k); cam.pitch = clamp(cam.pitch + dy * k, -1.35, 1.35); }
});
const lift = e => { if (!pts.delete(e.pointerId)) return; pinch = 0; if (pts.size) return; dragging = false; cv.classList.remove('drag'); if (e.type === 'pointerup' && travel < 8 && ready && !fly) { const g = ground(e.clientX, e.clientY); if (g) press(g); } };
cv.addEventListener('pointerup', lift); cv.addEventListener('pointercancel', lift); cv.addEventListener('wheel', e => { e.preventDefault(); if (ready) zoomBy(Math.exp(-e.deltaY * (e.deltaMode ? .03 : .0011))); }, { passive: false }); cv.addEventListener('contextmenu', e => e.preventDefault());
function zoomBy(k) { unhint(); if (orbit.on) { level0(); orbit.d = clamp(orbit.d / k, 45, 260); orbit.moved = true; } else zoom = clamp(zoom * k, .62, 5); }
function press(g) { const n = Z.walk.nearest(g[0], g[1], orbit.on ? 25 : 5); if (!n) return; unhint(); if (orbit.on) { land(n); return; } if (Math.hypot(n[0] - cam.eye[0], n[1] - cam.eye[1]) > 150) return; if (stroll) stopStroll(); goTo(...n); }
function land(n) { const yaw = cam.yaw; flyTo({ eye: [...n, EYE], yaw, pitch: .06 }, 24); orbit.on = false; marks(); }
function rise() { const z = ZONES[zoneId], [d, a, e] = z.orbit; halt(); Object.assign(orbit, { on: true, c: z.centre.slice(), d: d * (cv.clientWidth < cv.clientHeight ? 1.35 : 1), a: a + 0, e, moved: true }); orbit.a = wrap(cam.yaw + Math.PI); flyTo(orbitPose(orbit), 28); spot = -1; marks(); }
addEventListener('keydown', e => { if (e.ctrlKey || e.metaKey || e.altKey) return; if (e.code === 'Escape') { closeMenu(true); document.body.classList.remove('bare'); return; } const t = e.target; if (t.closest?.('#menu, #dock') && /Arrow|Enter|Space|Tab/.test(e.code)) return; if (/^(Key[WASDQE]|Arrow\w+|Shift\w+)$/.test(e.code)) { keys.add(e.code); if (/Arrow/.test(e.code)) e.preventDefault(); unhint(); } if (e.code === 'KeyH') document.body.classList.toggle('bare'); });
addEventListener('keyup', e => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
const st = $('stick'); let sid = null; const nub = () => st.firstElementChild.style.transform = `translate(${stick[0] * 32}px, ${stick[1] * 32}px)`, sm = e => { const b = st.getBoundingClientRect(), x = (e.clientX - b.left - b.width / 2) / 42, y = (e.clientY - b.top - b.height / 2) / 42, l = Math.max(1, Math.hypot(x, y)); stick = [x / l, y / l]; nub(); unhint(); };
st.addEventListener('pointerdown', e => { sid = e.pointerId; try { st.setPointerCapture(sid); } catch {} sm(e); }); st.addEventListener('pointermove', e => { if (e.pointerId === sid) sm(e); }); for (const k of ['pointerup', 'pointercancel']) st.addEventListener(k, e => { if (e.pointerId === sid) { sid = null; stick = [0, 0]; nub(); } });

// ---- interface
let hintT = 0; function hint(s, ms = 9000) { const h = $('hint'); h.textContent = s; h.hidden = false; h.classList.remove('gone'); clearTimeout(hintT); hintT = setTimeout(unhint, ms); } function unhint() { const h = $('hint'); if (h.hidden || h.classList.contains('gone')) return; clearTimeout(hintT); h.classList.add('gone'); setTimeout(() => { if (h.classList.contains('gone')) h.hidden = true; }, 520); }
for (const id in ZONES) { const b = document.createElement('button'); b.textContent = ZONES[id].name; b.dataset.id = id; b.onclick = () => open(id); $('zones').append(b); }
function marks() { for (const b of $('zones').children) b.setAttribute('aria-current', b.dataset.id === zoneId); $('air').setAttribute('aria-pressed', orbit.on); $('stroll').setAttribute('aria-pressed', !!stroll); $('time').setAttribute('aria-pressed', mode === 'dusk'); st.hidden = !coarse || orbit.on || !ready; $('where').textContent = ZONES[zoneId].en; for (const k of ['spots', 'time', 'air', 'stroll']) $(k).disabled = !ready; }
let opener = null; function closeMenu(focus) { if (!opener) return; $('menu').hidden = true; opener.setAttribute('aria-expanded', 'false'); if (focus) opener.focus(); opener = null; }
function menu(btn, items, note) { if (opener === btn) { closeMenu(); return; } closeMenu(); const m = $('menu'); m.replaceChildren(...items.map(([t, s, fn, on]) => { const b = document.createElement('button'); b.setAttribute('role', 'menuitem'); b.append(t); if (s) { const e = document.createElement('small'); e.textContent = s; b.append(e); } if (on) b.setAttribute('aria-current', 'true'); b.onclick = () => { closeMenu(true); fn(); }; return b; })); if (note) { const p = document.createElement('p'); p.textContent = note; m.append(p); } m.hidden = false; const r = btn.getBoundingClientRect(); m.style.left = clamp(r.left - 6, 12, Math.max(12, innerWidth - m.offsetWidth - 12)) + 'px'; m.style.right = 'auto'; opener = btn; btn.setAttribute('aria-expanded', 'true'); m.querySelector('button')?.focus({ preventScroll: true }); }
$('menu').addEventListener('keydown', e => { const b = [...$('menu').querySelectorAll('button')], i = b.indexOf(document.activeElement); if (e.code === 'ArrowDown') { b[(i + 1) % b.length].focus(); e.preventDefault(); } if (e.code === 'ArrowUp') { b[(i - 1 + b.length) % b.length].focus(); e.preventDefault(); } });
$('spots').onclick = e => menu(e.currentTarget, ZONES[zoneId].views.map((v, i) => [v[0], '', () => cut(() => toSpot(i)), i === spot]));
$('air').onclick = () => { closeMenu(); if (fly) return; if (orbit.on) { const c = ZONES[zoneId].views[0][1]; land(Z.walk.nearest(c[0], c[1])); } else rise(); };
$('stroll').onclick = () => { closeMenu(); if (stroll) stopStroll(); else { fly = null; startStroll(); } };
$('time').onclick = () => { closeMenu(); setMode(mode === 'day' ? 'dusk' : 'day'); };
$('more').onclick = e => menu(e.currentTarget, [[level === 'high' ? '改用流畅画质' : '改用精细画质', level === 'high' ? '现在：精细' : '现在：流畅', () => quality(level === 'high' ? 'low' : 'high')], ['全屏', '', full], ['隐藏界面', coarse ? '点画面恢复' : 'H 键或 Esc 恢复', () => { document.body.classList.add('bare'); if (coarse) setTimeout(() => cv.addEventListener('pointerdown', () => document.body.classList.remove('bare'), { once: true }), 300); }]], (coarse ? '拖动转视角，点地面走过去，左下摇杆走动，双指缩放。' : '拖动转视角，点地面走过去，W A S D 或方向键走动，Shift 加速，滚轮变焦。') + '建筑与街道数据 © OpenStreetMap 贡献者（ODbL），贴图与天空来自 Poly Haven。');
async function full() { try { if (document.fullscreenElement) await document.exitFullscreen(); else await document.documentElement.requestFullscreen(); } catch { hint('这里不允许全屏，可以在新标签页里打开后再试。', 4000); } }
function cut(fn) { if (still.matches || !ready) { fn(); return; } cv.style.transition = 'opacity .18s'; cv.style.opacity = 0; setTimeout(() => { fn(); requestAnimationFrame(() => requestAnimationFrame(() => { cv.style.transition = 'opacity .35s'; cv.style.opacity = 1; })); }, 190); }
function fail(msg, e) { console.error(e); $('fail').hidden = false; $('fail').querySelector('p').textContent = msg; $('load').hidden = true; } $('retry').onclick = () => { if (R && !R.lost && R.tAlb) open(zoneId); else location.reload(); };
async function quality(l) { store.set('quality', l); level = l; Q = l === 'low' ? LOW : HIGH; scale = 1; const keep = orbit.on ? null : { eye: cam.eye.slice(), yaw: cam.yaw, pitch: cam.pitch, shift: cam.shift }; ready = false; Z = null; for (const n in cache) { R.dropZone(cache[n]); delete cache[n]; } R.setQuality(Q); await open(zoneId); if (ready && keep) Object.assign(cam, keep); }
function progress(f, text) { $('load').hidden = false; $('load').classList.toggle('quiet', f === null); if (f !== null) $('bar').firstElementChild.style.transform = `scaleX(${f})`; $('loadtext').textContent = text; }
async function setMode(m) { const k = ++token; progress(null, m === 'dusk' ? '正在切换到黄昏' : '正在切换到白天'); await W.sky(R, m); if (k !== token) return; W.light(R, Z, m); $('load').hidden = true; cut(() => { mode = m; R.show(Z, m); marks(); }); if (Q.fine && !Z.full) detail(Z); }
async function detail(z) { if (z.loading) return; z.loading = true; progress(null, '正在补充近景细节'); try { z.full = await W.details(R, z.name, z, () => {}, () => cache[z.name] === z && !R.lost); if (Z === z) R.fresh(); } catch (e) { console.warn(e); } z.loading = false; if (Z === z) $('load').hidden = true; }
let shared = null;
async function open(id, first) {
  if (ready && Z?.name === id && !first) { cut(() => toSpot(0)); return; } const k = ++token; zoneId = id; ready = false; halt(); orbit.on = false; const po = $('poster'); po.src = `./data/poster_${id}.jpg`; po.classList.remove('gone'); marks(); $('fail').hidden = true; $('hint').hidden = true;
  try {
    let z = cache[id]; if (!z) {
      const h = await W.header(id), total = h.bytes.base + (shared ? 0 : W.ASSET_BYTES); let got = 0; const on = n => { got += n; if (k === token) progress(Math.min(got / total, 1), got < total ? `正在载入 ${(got / 1e6).toFixed(1)} / ${(total / 1e6).toFixed(1)} MB` : '正在布置街景'); }; on(0);
      if (Q === LOW) for (const n in cache) { R.dropZone(cache[n]); delete cache[n]; } shared = shared || W.assets(R, on); const [, , y] = await Promise.all([shared, W.sky(R, mode), W.zone(R, id, h, Q.fine, on, () => k === token)]); z = y; if (!z || k !== token) return; cache[id] = z;
    }
    if (mode === 'dusk') await W.sky(R, mode); W.light(R, z, mode); if (k !== token) return; Z = z; R.show(z, mode); ready = true; toSpot(0); cam.fov = baseFov; $('load').hidden = true; marks(); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); po.classList.add('gone'); if (first) hint(coarse ? '拖动转视角，点地面走过去' : '拖动转视角，点地面走过去，W A S D 走动'); if (Q.fine && !z.full) detail(z);
  } catch (e) { if (k === token) { shared = null; fail('场景没有载入成功，可能是网络中断。请重新载入。', e); } }
}
addEventListener('resize', () => { if (cam.lens && !orbit.on) baseFov = lensFov(cam.lens); closeMenu(); });
try { R = new Renderer(cv, Q); R.onlost = () => fail('显卡暂停了这个页面。请重新载入。', 'context lost'); globalThis.viewer = { R, cam, orbit, get Z() { return Z; }, toSpot, open, setMode, pose, get ready() { return ready; }, get scale() { return scale; } }; if (matchMedia('(max-width: 760px)').matches) $('stroll').textContent = '漫步'; marks(); open(ZONES[location.hash.slice(1)] ? location.hash.slice(1) : 'circus', true); requestAnimationFrame(tick); }
catch (e) { fail('这个浏览器不支持所需的三维功能（WebGL 2）。请换用新版的 Chrome、Edge、Safari 或 Firefox。', e); }
