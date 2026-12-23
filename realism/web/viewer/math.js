// Column-major 4x4 helpers, right-handed, z up.
export const mul = (a, b) => { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; };
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], norm = a => { const l = Math.hypot(...a) || 1; return a.map(x => x / l); };
export function view(eye, fwd, up) { const f = norm(fwd), s = norm(cross(f, up)), u = cross(s, f); return new Float32Array([s[0], u[0], -f[0], 0, s[1], u[1], -f[1], 0, s[2], u[2], -f[2], 0, -dot(s, eye), -dot(u, eye), dot(f, eye), 1]); }
export function persp(vfov, asp, n, f, sx = 0, sy = 0) { const t = 1 / Math.tan(vfov / 2); return new Float32Array([t / asp, 0, 0, 0, 0, t, 0, 0, sx, sy, -(f + n) / (f - n), -1, 0, 0, -2 * f * n / (f - n), 0]); }
export function ortho(l, r, b, t, n, f) { return new Float32Array([2 / (r - l), 0, 0, 0, 0, 2 / (t - b), 0, 0, 0, 0, -2 / (f - n), 0, -(r + l) / (r - l), -(t + b) / (t - b), -(f + n) / (f - n), 1]); }
export function invert(m) {
  const o = new Float32Array(16), [a, b, c, d, e, f, g, h, i, j, k, l, p, q, r, s] = m, A = a * f - b * e, B = a * g - c * e, C = a * h - d * e, D = b * g - c * f, E = b * h - d * f, F = c * h - d * g, G = i * q - j * p, H = i * r - k * p, I = i * s - l * p, J = j * r - k * q, K = j * s - l * q, L = k * s - l * r, t = 1 / (A * L - B * K + C * J + D * I - E * H + F * G);
  o.set([f * L - g * K + h * J, c * K - b * L - d * J, q * F - r * E + s * D, k * E - j * F - l * D, g * I - e * L - h * H, a * L - c * I + d * H, r * C - p * F - s * B, i * F - k * C + l * B, e * K - f * I + h * G, b * I - a * K - d * G, p * E - q * C + s * A, j * C - i * E - l * A, f * H - e * J - g * G, a * J - b * H + c * G, q * B - p * D - r * A, i * D - j * B + k * A]); return o.map(x => x * t);
}
// Six normalised frustum planes from a view-projection matrix.
export function planes(m) { const o = []; for (const [r, s] of [[0, 1], [0, -1], [1, 1], [1, -1], [2, 1], [2, -1]]) { const p = [0, 1, 2, 3].map(c => m[c * 4 + 3] + s * m[c * 4 + r]), l = Math.hypot(p[0], p[1], p[2]); o.push(p.map(x => x / l)); } return o; }
