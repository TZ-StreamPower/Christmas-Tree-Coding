// GLSL for the viewer. World space is metres, z up. Materials follow src/materials.py; their numbers arrive in the table texture tMat.
const HEAD = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D; precision highp usampler2D; precision highp sampler3D; precision highp sampler2DArray; precision highp samplerCube; precision highp sampler2DShadow;
`;
const PULL = `
#ifdef MULTI
#define DRAW gl_DrawID
#else
uniform int uDraw;
#define DRAW uDraw
#endif
layout(location=0) in uvec4 aP; layout(location=1) in vec4 aN; layout(location=2) in vec2 aT;
uniform mat4 uVP; uniform sampler2D tInst; uniform usampler2D tIds; uniform vec3 uCam;
#ifdef MOVER
layout(location=3) in uvec4 aB; layout(location=4) in vec4 aW;      // people and vehicles: up to four bones, 49 texels per mover
ivec2 slot() { int i = int(texelFetch(tIds, ivec2(DRAW & 1023, DRAW >> 10), 0).r); return ivec2(i % 15 * 49, i / 15); }
void rows(out vec4 a, out vec4 b, out vec4 c) { ivec2 q = slot(); a = b = c = vec4(0.); for (int k = 0; k < 4; k++) { ivec2 r = q + ivec2(int(aB[k]) * 3, 0); a += aW[k] * texelFetch(tInst, r, 0); b += aW[k] * texelFetch(tInst, r + ivec2(1, 0), 0); c += aW[k] * texelFetch(tInst, r + ivec2(2, 0), 0); } }
#else
void rows(out vec4 a, out vec4 b, out vec4 c) { int i = int(texelFetch(tIds, ivec2(DRAW & 1023, DRAW >> 10), 0).r); ivec2 q = ivec2((i & 255) * 3, i >> 8); a = texelFetch(tInst, q, 0); b = texelFetch(tInst, q + ivec2(1, 0), 0); c = texelFetch(tInst, q + ivec2(2, 0), 0); }
#endif
`;
const head = (multi, def) => HEAD.replace('es\n', multi ? 'es\n#extension GL_ANGLE_multi_draw : require\n#define MULTI\n' : 'es\n') + def;
export const depthVS = (multi, def = '') => head(multi, def) + PULL + `
void main() { vec4 a, b, c; rows(a, b, c); vec4 p = vec4(vec3(aP.xyz), 1.); gl_Position = uVP * vec4(dot(a, p), dot(b, p), dot(c, p), 1.); }`;
export const depthFS = HEAD + `void main() {}`;

export const sceneVS = (multi, def = '') => head(multi, def) + PULL + `
uniform sampler2D tMat; out vec3 P; out vec3 vN; out vec2 UV; out float AO; flat out int MT;
#ifdef MOVER
flat out vec4 EX;
#endif
void main() {
  #ifdef MOVER
  EX = texelFetch(tInst, slot() + ivec2(48, 0), 0);
  #endif
  vec4 a, b, c; rows(a, b, c); vec4 p = vec4(vec3(aP.xyz), 1.); P = vec3(dot(a, p), dot(b, p), dot(c, p));
  vec3 c0 = vec3(a.x, b.x, c.x), c1 = vec3(a.y, b.y, c.y), c2 = vec3(a.z, b.z, c.z), n = aN.xyz / vec3(dot(c0, c0), dot(c1, c1), dot(c2, c2)); n = c0 * n.x + c1 * n.y + c2 * n.z; vN = dot(aN.xyz, aN.xyz) > .1 ? normalize(n) : vec3(0.);
  MT = int(aP.w & 255u); AO = float(aP.w >> 8) / 255.; UV = aT / 200.; gl_Position = uVP * vec4(P, 1.);
  float lift = texelFetch(tMat, ivec2(MT, 4), 0).w; if (lift > 0.) { vec4 q = uVP * vec4(mix(P, uCam, .0008 * lift), 1.); gl_Position.z = q.z / q.w * gl_Position.w; }   // road markings lie on the ground
}`;

const LIGHT = `
const float PI = 3.14159265;
uniform vec3 uCam, uSun, uSunE, uFog; uniform float uFogD, uSkyK; uniform vec2 uSkyR;
uniform sampler2D tSky;
vec3 skyAt(vec3 d) { vec2 r = vec2(d.x * uSkyR.x - d.y * uSkyR.y, d.x * uSkyR.y + d.y * uSkyR.x); float u = -atan(r.y, r.x) / (2. * PI) + .5, v = (.5 - asin(clamp(d.z, -1., 1.)) / PI) * (2048. / 1088.); vec3 c = textureLod(tSky, vec2(u, min(v, .955)), 0.).rgb; return c * c * 2. * uSkyK; }
`;
export const skyVS = HEAD + `uniform mat4 uInv; out vec3 D; void main() { vec2 p = vec2(gl_VertexID == 1 ? 3. : -1., gl_VertexID == 2 ? 3. : -1.); vec4 a = uInv * vec4(p, 1., 1.), b = uInv * vec4(p, -1., 1.); D = a.xyz / a.w - b.xyz / b.w; gl_Position = vec4(p, .9999999, 1.); }`;
export const skyFS = HEAD + LIGHT + `in vec3 D; out vec4 o;
uniform float uFrame; float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
void main() { vec3 d = normalize(D); float a = 6.2832 * fract(ign(gl_FragCoord.xy) + uFrame * .618034), k = fract(ign(gl_FragCoord.yx + 31.) + uFrame * .7548777); vec3 c = skyAt(normalize(d + vec3(cos(a), sin(a) * .7, sin(a)) * k * .0045));   // small random offsets hide 8-bit steps
  if (d.z < .0) { float t = uCam.z / max(-d.z, 1e-4); c = mix(vec3(.10, .10, .098) / PI * (uSunE * uSun.z + uFog * 2.2), uFog, 1. - exp(-t * uFogD * 3.)); } o = vec4(c, 1.); }`;

export const sceneFS = (def = '') => HEAD + def + LIGHT + `
in vec3 P; in vec3 vN; in vec2 UV; in float AO; flat in int MT; out vec4 o;
uniform sampler2D tMat, tNoise; uniform sampler2DArray tAlb, tNrm; uniform sampler3D tV0, tV1; uniform vec4 uVol, uVolD; uniform samplerCube tCube; uniform vec3 uCubeP; uniform float uCubeM;
uniform sampler2DShadow tSh0, tSh1; uniform mat4 uSM0, uSM1; uniform vec2 uShR; uniform vec3 uSkyUp; uniform sampler2D tGnd; uniform vec4 uGnd; uniform float uFrame, uWet, uDusk; uniform sampler2D tMirror; uniform vec2 uRes;
uniform sampler2DShadow tSh2; uniform mat4 uSM2; uniform float uSh2R; uniform sampler2D tDyn; uniform vec4 uDyn;      // shadows and ground light of whatever moves
#ifdef MOVER
flat in vec4 EX;                                                     // fade, brake light, tint, turn signal
#endif
float ramp(float v, float a, float b, float c, float d) { return mix(c, d, clamp((v - a) / (b - a), 0., 1.)); }
vec2 nq; vec2 Q3(vec3 p) { return vec2(p.x * .82 + p.y * .57 + p.z * .31, p.z * .93 - p.x * .37 + p.y * .44); }   // slanted projection: no stretching on walls or floors
float N5(vec2 q, float s) { return texture(tNoise, q * s / 16.).r; } float N2(vec2 q, float s) { return texture(tNoise, q * s / 16.).g; } float N7(vec2 q, float s) { return texture(tNoise, q * s / 16.).b; }
vec3 amb(vec3 n) { vec3 c = (P + n * 1.15 - uVol.xyz) / uVol.w; vec3 t = (c + .5) / uVolD.xyz, a = texture(tV0, t).rgb, b = texture(tV1, t).rgb; return PI * a * a * uVolD.w * max(1. + 4. * dot(b - .50196, n), .15) * (1. + max(n.z, 0.) * uSkyUp); }
float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
float shadow(vec3 n) {
  if (uSunE.x < .01) return 0.; vec3 p = P + n * .035 + uSun * .02; vec4 s = uSM1 * vec4(p, 1.); bool nearMap = all(lessThan(abs(s.xy - .5), vec2(.485))); if (!nearMap) { p += n * .06 + uSun * .05; s = uSM0 * vec4(p, 1.); if (any(greaterThan(abs(s.xy - .5), vec2(.499)))) return 1.; }
  #ifdef SIMPLE
  vec3 m = (uSM2 * vec4(P + n * .07 + uSun * .05, 1.)).xyz; float w = all(lessThan(abs(m.xy - .5), vec2(.49))) ? texture(tSh2, m) : 1.;
  return w * texture(tSh0, (uSM0 * vec4(P + n * .1 + uSun * .07, 1.)).xyz);
  #else
  float r = nearMap ? uShR.y : uShR.x, a = 6.2832 * fract(ign(gl_FragCoord.xy) + uFrame * .618034), v = 0.; vec2 e = vec2(cos(a), sin(a)); vec3 m = (uSM2 * vec4(P + n * .045 + uSun * .03, 1.)).xyz; bool mv = all(lessThan(abs(m.xy - .5), vec2(.49)));
  for (int i = 0; i < 5; i++) { float k = sqrt((float(i) + .5) / 5.); vec2 q = s.xy + e * k * r; v += (nearMap ? texture(tSh1, vec3(q, s.z)) : texture(tSh0, vec3(q, s.z))) * (mv ? texture(tSh2, vec3(m.xy + e * k * uSh2R, m.z)) : 1.); e = vec2(e.x * -.7374 - e.y * .6755, e.x * .6755 + e.y * -.7374); }
  return v / 5.;
  #endif
}
vec3 env(vec3 r, float rough) { vec3 d = normalize(P + r * (26. + distance(P, uCam)) - uCubeP); return textureLod(tCube, d, rough * uCubeM * 1.25).rgb; }
vec4 brick(vec2 p, float w, float h, float off, float m) {      // x: joint cover, y: id, zw: position in the brick
  float r = floor(p.y / h); vec2 q = vec2(p.x + (mod(r, 2.) > .5 ? off * w : 0.), p.y); float c = floor(q.x / w); vec2 f = vec2(q.x - c * w, q.y - r * h), e = min(f, vec2(w, h) - f), fw = max(fwidth(p), vec2(1e-5)); vec2 k = clamp((vec2(m) - e) / fw + .5, 0., 1.) * min(vec2(1.), 2. * m / fw + .15);
  return vec4(max(k.x, k.y), fract(sin(c * 127.1 + r * 311.7) * 43758.5453), f);
}
vec3 bumpN(vec3 n, vec3 t, vec2 uv, float k) { vec3 dx = dFdx(P), dy = dFdy(P); vec2 ux = dFdx(uv), uy = dFdy(uv); float d = ux.x * uy.y - ux.y * uy.x; vec3 T = (dx * uy.y - dy * ux.y), B = (dy * ux.x - dx * uy.x); float s = d < 0. ? -1. : 1.; T = normalize(T * s + 1e-9); B = normalize(B * s + 1e-9); return normalize(n + (T * t.x + B * t.y) * k); }
void main() {
  #ifdef MOVER
  if (EX.x < .99 && ign(gl_FragCoord.xy) > EX.x) discard;
  #endif
  #ifdef CLIP
  #ifdef MOVER
  if (P.z < -.075) discard;
  #else
  if (P.z < .02) discard;
  #endif
  #endif
  vec4 m0 = texelFetch(tMat, ivec2(MT, 0), 0), m1 = texelFetch(tMat, ivec2(MT, 1), 0), m2 = texelFetch(tMat, ivec2(MT, 2), 0), m3 = texelFetch(tMat, ivec2(MT, 3), 0), m4 = texelFetch(tMat, ivec2(MT, 4), 0);
  int ty = int(m0.w + .5); vec3 V = uCam - P; float dist = length(V); V /= dist; vec3 G = normalize(cross(dFdx(P), dFdy(P))); if (dot(G, V) < 0.) G = -G; vec3 N = dot(vN, vN) > .1 ? normalize(vN) : G; if (dot(N, G) < 0.) N = -N;
  vec2 q = Q3(P); vec3 c = m0.rgb, em = m4.rgb; float rough = m1.x, metal = m1.y, ao = clamp(AO, 0., 1.), spec = .04, mir = 0., trans = 0., near = clamp(1.6 - dist / 14., 0., 1.);
  vec3 pool = vec3(0.);
  #ifndef MOVER
  if (N.z > .75 && P.z < .05 && P.z > -.2) { vec2 g = (P.xy - uGnd.xy) * uGnd.zw; if (all(greaterThan(g, vec2(0.))) && all(lessThan(g, vec2(1.)))) ao = texture(tGnd, g).r; g = (P.xy - uDyn.xy) * uDyn.z; if (all(greaterThan(g, vec2(.002))) && all(lessThan(g, vec2(.998)))) { vec4 y = texture(tDyn, g); ao *= y.a; pool = y.rgb; } }
  #endif
  #ifdef GLASS
  vec2 w = (vec2(N2(q, .9), N2(q + 7.3, .9)) - .5) * .011; vec3 n = normalize(N + vec3(w, -w.x)); float cs = max(dot(n, V), 0.), F = min(pow(1. - cs, 5.) * .957 + .043, 1.); F = min(F * 1.75 + .015, 1.);
  vec3 R = reflect(-V, n); vec3 rl = env(R, 0.); float dust = ramp(N7(q, 1.7), .45, .8, 0., .035); vec3 E = amb(N) + uSunE * max(dot(N, uSun), 0.) * .6;
  vec3 col = rl * F + dust * (1. - F) * .55 / PI * E; float T = (1. - F) * (1. - dust) * dot(m0.rgb, vec3(.333)); float fg = exp(-dist * uFogD); o = vec4(mix(uFog * (1. - T), col, fg), T);
  #else
  if (ty == 9) { o = vec4(mix(uFog, min(em, vec3(6.)), exp(-dist * uFogD)), 1.); return; }
  #ifdef MOVER
  if (ty == 0) { em *= m2.x < 1.5 ? 1. + m2.x * (EX.y - 1.) : step(.5, (m2.x < 2.5 ? 1. : -1.) * EX.w); if (m2.y > .5) { vec3 k = fract(EX.z * vec3(7.13, 13.7, 29.1)); c = min(c * (.6 + .66 * k.x) * vec3(.88 + .24 * k.y, .93 + .14 * k.z, 1.12 - .24 * k.y), .8); } float a = N5(vec2(UV * 3.), m1.w); c *= 1. + (a - .5) * m1.z; }
  else if (ty == 8) { c = vec3(.02); rough = .03; spec = .09; }
  #else
  if (ty == 7) { vec2 u = (UV + m1.w * vec2(3.7, 1.3)) * vec2(.42, .30); u += (vec2(N2(u, 1.), N2(u + 3.1, 1.)) - .5) * 1.1; float f = N2(u, 1.); vec3 k = mix(m0.rgb, m3.rgb, ramp(f, .38, .62, 0., 1.)); k = mix(k, em / 1.15, ramp(f, .56, .60, 0., .9)); o = vec4(mix(uFog, k * 1.15, exp(-dist * uFogD)), 1.); return; }
  if (ty == 1 || ty == 2) {
    float big = N5(q, .22), mid = N7(q, 2.2); vec3 b0 = c * .94; c = mix(b0 * .9, min(b0 * 1.07, 1.), ramp(big, .35, .65, 0., 1.)); c = mix(c, b0 * .72, ramp(mid, .3, .75, 0., .22));
    #ifndef SIMPLE
    if (ty == 1) { vec4 b = brick(UV, 1.05, .42, .5, .0045); c *= mix(mix(vec3(.82, .815, .80), vec3(1.04, 1.03, 1.), b.y), vec3(.50, .48, .45), b.x); }
    float st = N5(dot(UV, UV) > 0. ? UV * vec2(3.2, .16) : vec2(dot(q, vec2(3., 0.)), P.z * .16), 1.); c = mix(c, vec3(.20, .185, .16), ramp(st, .52, .78, 0., .38) * m2.x * (1. - smoothstep(.6, .9, N.z)));
    if (near > 0. && dot(UV, UV) > 0.) { vec3 t = texture(tNrm, vec3(UV * .7, 4.)).rgb; N = bumpN(N, t * 2. - 1., UV, near * .55); }
    #endif
    float dirt = (1. - ramp(ao, .15, .85, 0., 1.)) * ramp(N7(q, 1.1), .25, .7, .45, 1.); c = mix(c, vec3(.085, .078, .068), min(dirt * m2.x * 1.25, 1.) * .8); c = mix(c, vec3(.17, .165, .15), ramp(N.z, .6, .95, 0., .55 * m2.x + .2)); rough = ramp(mid, .3, .7, .72, .92); spec = .025;
  } else if (ty == 3 || ty == 4) {
    vec2 u = (ty == 3 ? UV : P.xy) * m1.w; if (ty == 3 && dot(UV, UV) == 0.) u = vec2(q.x, P.z) * m1.w; vec3 a = texture(tAlb, vec3(u, m2.y)).rgb; float l = max(a.r, max(a.g, a.b)); a = mix(vec3(l), a, m2.z) * m3.rgb; c = max(a, 0.);
    #ifndef SIMPLE
    vec3 t = texture(tNrm, vec3(u, m2.y)).rgb; rough = mix(.45, 1., t.b); if (near > 0.) N = bumpN(N, t * 2. - 1., u, near * (ty == 3 ? .9 : .6));
    #endif
    if (ty == 4) { vec2 p = P.xy; if (m4.w < .5 || m2.z > .72) { c *= mix(1., .45, ramp(N2(p, 1.9), .62, .74, 0., .28)); c *= mix(.72, 1.33, ramp(N5(p, 55.), .35, .7, 0., 1.)) * vec3(1.13, 1.12, 1.17); c *= mix(1., 1.45, ramp(N5(p, .09), .35, .7, 0., .3)); c *= mix(1., .55, ramp(N7(p, .55), .56, .76, 0., .36)); } }
  } else if (ty == 5) {
    vec2 p = P.xy, v = vec2(p.x * .9725 - p.y * .2328, p.x * .2328 + p.y * .9725); bool fl = m1.w > .5; vec4 b = fl ? brick(v, .62, .31, .42, .006) : brick(v, .2, .1, .42, .012); vec3 g = texture(tAlb, vec3(p * 1.7, 3.)).rgb;
    c = mix(c, g * vec3(1.6, 1.65, 1.75), .55); c *= mix(mix(vec3(.66, .67, .70), vec3(1.14, 1.10, 1.02), b.y), vec3(.33, .32, .3), b.x); c = mix(c, vec3(.12, .115, .105), ramp(N7(p, .5), .5, .75, 0., .4));
    #ifndef SIMPLE
    if (near > 0.) { vec2 k = floor(p * 2.1), f = fract(p * 2.1), h = fract(sin(vec2(dot(k, vec2(127.1, 311.7)), dot(k, vec2(269.5, 183.3)))) * 43758.5453) * .8 + .1; c = mix(c, vec3(.09), .7 * near * smoothstep(.028, .02, length(f - h))); }
    #endif
    rough = ramp(N5(p, 3.), .3, .7, .55, .8);
  } else if (ty == 6) { c = mix(vec3(.035, .075, .018), vec3(.105, .16, .035), ramp(N5(q, 1.6), .3, .7, 0., 1.)); c *= .72; trans = .32; ao = ao * ao; }
  else if (ty == 8) { c = vec3(.02); rough = .03; spec = .09; }
  else { float a = N5(q, m1.w); c = mix(c * (1. - m1.z), min(c * (1. + m1.z), 1.), ramp(a, .3, .7, 0., 1.)); rough *= ramp(N5(q, m1.w * 2.3), .3, .7, .8, 1.2); }
  #endif
  #if !defined(SIMPLE) && !defined(MOVER)
  if (uWet > 0. && N.z > .8 && P.z < .05 && P.z > -.2) {
    vec2 p = P.xy; float pud = ty == 5 ? ramp(N5(p, .55), .69 - .15 * uWet, .77 - .12 * uWet, 0., 1.) : ramp(N5(p, .32) * .75 + N5(p, 1.7) * .25, .64 - .20 * uWet, .73 - .17 * uWet, 0., 1.), damp = max(pud, .58 * uWet); c *= mix(1., .45, damp); rough = mix(mix(rough, .28, damp), .035, pud); mir = damp; N = normalize(mix(N, vec3(0., 0., 1.), pud)); spec = .03;
  }
  #endif
  float in_ = m3.w; if (m1.y == 0. && ty >= 1 && ty <= 6) in_ = 0.; vec3 E = amb(N); if (in_ > 0.) E = E * in_ + vec3(1., .9, .76) * AO * AO * 6.5; else E = E * mix(ao, 1., .12) + pool;
  float nl = dot(N, uSun), sh = (nl > 0. || trans > 0.) ? shadow(nl > 0. || trans == 0. ? G : -G) : 0.; vec3 S = uSunE * sh; vec3 dif = c * (1. - metal);
  vec3 col = dif / PI * (E + S * max(nl, 0.) * (1. - trans)); if (trans > 0.) col += dif * vec3(1.6, 1.9, .9) / PI * trans * (S * max(-nl, 0.) + amb(-N) * ao);
  #ifndef SIMPLE
  vec3 f0 = mix(vec3(spec), c, metal), R = reflect(-V, N); float nv = clamp(dot(N, V), .001, 1.), a = max(rough * rough, .002);
  if (sh > 0. && nl > 0.) { vec3 H = normalize(V + uSun); float nh = max(dot(N, H), 0.), a2 = a * a, d = nh * nh * (a2 - 1.) + 1., D = a2 / (PI * d * d), k = a * .5, G_ = .25 / ((nl * (1. - k) + k) * (nv * (1. - k) + k)); col += S * nl * min(D * G_, 40.) * (f0 + (1. - f0) * pow(1. - max(dot(V, H), 0.), 5.)); }
  vec4 r_ = rough * vec4(-1., -.0275, -.572, .022) + vec4(1., .0425, 1.04, -.04); float a4 = min(r_.x * r_.x, exp2(-9.28 * nv)) * r_.x + r_.y; vec2 AB = vec2(-1.04, 1.04) * a4 + r_.zw; float so = clamp(pow(nv + ao, exp2(-10. * rough - 1.)) - 1. + ao, 0., 1.);
  vec3 L = in_ > 0. ? E / PI : mix(env(R, rough), amb(R) / PI, smoothstep(.35, .7, rough)); if (R.z < 0. && mir == 0.) L *= mix(1., .55, smoothstep(0., .5, -R.z)); vec3 Fr = f0 * AB.x + AB.y;
  if (mir > 0.) { vec2 s = gl_FragCoord.xy / uRes; vec2 wv = (vec2(N5(P.xy, 9.), N5(P.xy + 5., 9.)) - .5) * (rough * .09 + .004); L = textureLod(tMirror, s + wv * vec2(.35, 1.), clamp(rough * 11., 0., 4.)).rgb; so = mix(.3, 1., ao); float f = .02 + .98 * pow(1. - nv, 5.); Fr = vec3(mix(f * .4, f, smoothstep(.3, .05, rough))); }
  col += L * Fr * so;
  if (m2.w > .5 && in_ == 0.) { float f = .04 + .96 * pow(1. - nv, 5.); col = col * (1. - f) + env(reflect(-V, N), 0.) * f * mix(.75, 1., ao); if (sh > 0. && nl > 0.) { float nh = max(dot(N, normalize(V + uSun)), 0.); col += S * nl * f * min(pow(nh, 1800.) * 120., 60.); } }
  if (ty == 8) col = env(R, .0) * min((.043 + .957 * pow(1. - nv, 5.)) * 1.75 + .015, 1.) + vec3(.012) * E;
  #else
  if (ty == 8) col = skyAt(reflect(-V, N) * vec3(1., 1., sign(reflect(-V, N).z))) * .12 + .01 * E;
  #endif
  col += min(em, vec3(8.)); o = vec4(mix(uFog, col, exp(-dist * uFogD)), 1.);
  #endif
}`;

// what movers do to the ground, seen from above: alpha multiplies the sky light, colour adds lamp light
export const blobVS = HEAD + `layout(location=0) in vec4 aA; layout(location=1) in vec4 aK; uniform vec4 uDyn; out vec2 L; flat out vec4 K; void main() { L = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2. - 1.; L *= aK.xy; K = aK; vec2 p = aA.xy + vec2(aA.z * L.x - aA.w * L.y, aA.w * L.x + aA.z * L.y); gl_Position = vec4((p - uDyn.xy) * uDyn.z * 2. - 1., 0., 1.); }`;
export const blobFS = HEAD + `in vec2 L; flat in vec4 K; out vec4 o; void main() {
  if (K.z < .5) { vec2 e = 1. - smoothstep(vec2(-.6), vec2(.7), abs(L) - K.xy + .9); o = vec4(0., 0., 0., 1. - .88 * K.w * e.x * e.y); }
  else if (K.z < 1.5) { vec2 r = L / K.xy; float d = dot(r, r); o = vec4(0., 0., 0., 1. - K.w * exp(-2.8 * d) * smoothstep(1., .6, d)); }
  else if (K.z < 2.5) { float u = L.x + K.x, w = .4 + .17 * u, a = (L.y - .62) / w, b = (L.y + .62) / w; o = vec4(vec3(1., .92, .76) * K.w * 3.4 * (exp(-a * a) + exp(-b * b)) * smoothstep(.2, 3.4, u) * pow(max(1. - u / (2. * K.x), 0.), 1.8) * smoothstep(1., .7, abs(L.y) / K.y), 1.); }
  else { vec2 r = L / K.xy; float d = dot(r, r); o = vec4(vec3(1., .035, .02) * K.w * 1.5 * exp(-2.6 * d) * smoothstep(1., .6, d), 1.); } }`;

export const quadVS = HEAD + `out vec2 S; void main() { vec2 p = vec2(gl_VertexID == 1 ? 3. : -1., gl_VertexID == 2 ? 3. : -1.); S = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }`;
export const downFS = HEAD + `in vec2 S; out vec4 o; uniform sampler2D tIn; uniform float uFirst;
void main() { vec2 e = 1. / vec2(textureSize(tIn, 0)); vec3 c = vec3(0.); for (int y = 0; y < 2; y++) for (int x = 0; x < 2; x++) c += texture(tIn, S + e * (vec2(x, y) * 2. - 1.)).rgb; c *= .25; if (uFirst > .5) { float l = max(c.r, max(c.g, c.b)); c = min(c, vec3(8.)) * clamp((l - uFirst) / max(l, 1e-4), 0., 1.); } o = vec4(c, 1.); }`;
export const upFS = HEAD + `in vec2 S; out vec4 o; uniform sampler2D tIn, tAdd; uniform float uK;
void main() { vec2 e = 1. / vec2(textureSize(tAdd, 0)); vec3 c = texture(tAdd, S).rgb * 4.; c += (texture(tAdd, S + vec2(e.x, 0.)).rgb + texture(tAdd, S - vec2(e.x, 0.)).rgb + texture(tAdd, S + vec2(0., e.y)).rgb + texture(tAdd, S - vec2(0., e.y)).rgb) * 2.; c += texture(tAdd, S + e).rgb + texture(tAdd, S - e).rgb + texture(tAdd, S + vec2(e.x, -e.y)).rgb + texture(tAdd, S + vec2(-e.x, e.y)).rgb; o = vec4(texture(tIn, S).rgb + c / 16. * uK, 1.); }`;
export const toneFS = HEAD + `in vec2 S; out vec4 o; uniform sampler2D tIn, tBloom; uniform sampler3D tLut; uniform float uBloom, uSharp, uA; uniform vec2 uAsp;
vec3 lut(vec3 c) { return texture(tLut, (clamp((log2(max(c, 1e-6)) + 11.) / 18., 0., 1.) * 32. + .5) / 33.).rgb; }
void main() { vec2 e = 1. / vec2(textureSize(tIn, 0)); vec3 b = texture(tBloom, S).rgb * uBloom, c = lut(texture(tIn, S).rgb + b); if (uSharp > 0.) { vec3 n = lut(texture(tIn, S + vec2(e.x, 0.)).rgb + b) + lut(texture(tIn, S - vec2(e.x, 0.)).rgb + b) + lut(texture(tIn, S + vec2(0., e.y)).rgb + b) + lut(texture(tIn, S - vec2(0., e.y)).rgb + b); c = clamp(c + (c - n * .25) * uSharp, 0., 1.); }
  float r = length((S * 2. - 1.) * uAsp); c *= pow(1. - .16 * pow(clamp(r - .35, 0., 1.), 1.6), .4545); o = vec4(c, uA); }`;
// a standing camera with a moving street: earlier frames refine the picture, limited to the colours around each pixel now, so nothing leaves a trail
export const blendFS = HEAD + `in vec2 S; out vec4 o; uniform sampler2D tIn, tOld; uniform float uK; void main() { ivec2 p = ivec2(gl_FragCoord.xy), e = textureSize(tIn, 0) - 1; vec3 c = texelFetch(tIn, p, 0).rgb; if (uK > .99) { o = vec4(c, 1.); return; }
  vec3 a = vec3(0.), b = a, h = a; for (int i = 0; i < 9; i++) { ivec2 q = clamp(p + ivec2(i % 3, i / 3) - 1, ivec2(0), e); vec3 v = texelFetch(tIn, q, 0).rgb; a += v; b += v * v; h += texelFetch(tOld, q, 0).rgb; } a /= 9.; h /= 9.; vec3 d = sqrt(max(b / 9. - a * a, 0.)), r = abs(a - h) / (d + .012);
  float k = max(uK, smoothstep(.55, 1.1, max(r.x, max(r.y, r.z)))); d = d * 1.25 + .004; o = vec4(mix(clamp(texelFetch(tOld, p, 0).rgb, a - d, a + d), c, k), 1.); }`;
export const showFS = HEAD + `in vec2 S; out vec4 o; uniform sampler2D tIn; uniform float uFrame; void main() { vec3 c = texture(tIn, S).rgb; float g = fract(52.9829189 * fract(dot(gl_FragCoord.xy + uFrame, vec2(.06711056, .00583715)))) - .5; o = vec4(c + g / 255., 1.); }`;
