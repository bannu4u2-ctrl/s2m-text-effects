// Wave Fabric engine: letters made of black cloth with thousands of small curved sequins, moved by layered wind waves.
// Every sequin is real bent geometry (one instanced draw). Its look comes from what it mirrors: a wide coloured lamp, a few narrow white lamps, a dark room.
// The letters are cut out at the very end with the exact glyph mask, so nothing can leak outside and no outline moves.
import * as THREE from "./vendor/three.module.js";
import { layout, draw, plain, sdf, stroke, grid } from "./glyphs.js";

export const DEFAULTS = {
  text: { lines: [{ text: "HAPPY", colours: null }, { text: "NEW YEAR", colours: null }, { text: "2027", colours: null }], family: "Sora", weight: 800, spacing: .01, align: "fill", size: .9, gap: .14, embolden: 0, maskQuality: 2, plain: [] },
  fabric: { shape: "square", size: .86, pitch: 0, density: 4.7, aspect: 1, depth: 1, curve: 1, reflection: 1, shift: false },
  wave: { amplitude: 1, frequency: 1, direction: 8, speed: 1, complexity: 1, ripple: 1, intensity: 1, turn: 1 },
  colour: { colours: ["#12d6b0", "#19c8e6", "#10b877", "#2a6bff", "#7b3df0", "#e02bd0"], count: 6, speed: 1, direction: 70, spread: .55, base: 1, highlight: 1 },
  light: { strength: 1, roughness: .22, metallic: .75, shadow: 1, ambient: 1, exposure: 1, coverage: 1 },
  scene: { background: "#050507", glow: .5, seam: .8, transparent: false },
  seconds: 15, fps: 30,
};
export const merge = (a, b) => { const o = Array.isArray(a) ? [...a] : { ...a }; for (const k in b || {}) o[k] = b[k] && typeof b[k] == "object" && !Array.isArray(b[k]) ? merge(a[k] || {}, b[k]) : b[k]; return o; };
const lin = h => { const c = new THREE.Color(); c.setStyle(h, THREE.SRGBColorSpace); return new THREE.Vector3(c.r, c.g, c.b); };

// ---------------------------------------------------------------- the wind
const WAVE = /* glsl */`
uniform float uT, uLoop, uPitch, uAmp, uFreq, uDir, uSpeed, uCplx, uRip, uDepth;
const float TAU = 6.2831853;
vec2 rot(vec2 p, float a){ float c = cos(a), s = sin(a); return vec2(c * p.x + s * p.y, -s * p.x + c * p.y); }
float turns(float perSecond){ return max(1., floor(perSecond * uSpeed * uLoop + .5)) / uLoop; }       // whole turns in one loop, so the end meets the start
float fold(float a){ return sin(a + .42 * sin(a + .6)) ; }                                            // one side of a fold is steeper than the other
// height of the cloth in sequins; p in sequins, t in seconds
float cloth(vec2 p, float t){
  vec2 q = rot(p, radians(uDir)) * uFreq; float s = uCplx;
  // the wind is not even: slow eddies push the folds about
  vec2 e = vec2(sin(TAU * (q.y / 37. - t * turns(.10)) + 1.9 * sin(TAU * (q.x / 53. + t * turns(.07)) + .7)), sin(TAU * (q.x / 41. - t * turns(.13)) + 1.6 * sin(TAU * (q.y / 29. - t * turns(.08)) + 2.1)));
  q += s * vec2(2.6 * e.x, 3.4 * e.y);
  float gust = .70 + .30 * sin(TAU * (q.x / 58. - t * turns(.21)) + 1.3 * e.y);
  float h = 1.25 * fold(TAU * (q.x / 15. - t * turns(.70)) + .9 * e.x);
  h += .95 * s * fold(TAU * (rot(q, -.30).x / 29. - t * turns(.37)) + 1.7);
  h += .22 * s * fold(TAU * (rot(q, .46).x / 8.7 - t * turns(1.05)) + 2.3 * e.y);
  h += .050 * uRip * sin(TAU * (rot(q, 1.15).x / 4.9 - t * turns(1.33)) + 2.6 * e.x);
  h += .030 * uRip * sin(TAU * (rot(q, -.95).x / 3.6 - t * turns(1.71)) + 1.1);
  return h * gust * uAmp;
}
// the cloth also sways sideways as a whole, softly, never the same everywhere (in sequins)
vec2 sway(vec2 p, float t){ vec2 q = rot(p, radians(uDir)); float a = sin(TAU * (q.x / 34. - t * turns(.30)) + 1.4 * sin(TAU * (q.y / 47. + t * turns(.11)))), b = sin(TAU * (q.x / 21. - t * turns(.52)) + 2. + sin(TAU * q.y / 31.)); return rot(vec2(.95 * a + .45 * b, .20 * b), -radians(uDir)) * min(uAmp, 1.6) * uDepth; }
vec3 clothD(vec2 p, float t){ const float e = .35; float h = cloth(p, t); return vec3(h, (cloth(p + vec2(e, 0.), t) - h) / e, (cloth(p + vec2(0., e), t) - h) / e); }
`;
// ---------------------------------------------------------------- the lamps a sequin can mirror; e = direction, as the slope that sends the eye there
const LIGHT = /* glsl */`
uniform sampler2D uPal, uWho; uniform float uLines, uColT, uColDir, uSpread, uRough, uStrength, uHi, uAmb, uCover; uniform vec2 uSize; uniform float uLoop2;
float soft(vec2 d, vec2 h, float s){ vec2 a = smoothstep(h + s, h - s, abs(d)); return a.x * a.y; }
vec3 hue(vec2 p, float row){                                        // every word can have its own colours: uWho says which ones belong to this place
  float line = texelFetch(uWho, ivec2(clamp(int(p.x / uSize.x * 1024.), 0, 1023), int(row + .5)), 0).r;                                       // the colour of the big lamp drifts over the cloth
  vec2 d = vec2(cos(radians(uColDir)), sin(radians(uColDir))); float w = dot(p / uSize.y, d);
  float u = w * uSpread * 1.6 - uColT + .10 * uSpread * sin(6.2831853 * (p.x / uSize.x * .8 + uColT) + 3. * w); return texture(uPal, vec2(fract(u), (line + .5) / uLines)).rgb;
}
float big(vec2 e, float r){ vec2 c = vec2(.255, .02), h = vec2(.135 * uCover, .62); float k = soft(e - c, h, .05 + .16 * r); vec2 d = (e - c) / vec2(.16 * uCover, .7); return k * (.42 + .90 * exp(-dot(d, d) * 1.5)); }
float back(vec2 e, float r){ return soft(e - vec2(-.30, -.05), vec2(.17 * uCover, .6), .08 + .15 * r); }
float dot_(vec2 e, vec2 c, vec2 h, float s){ return 1. - smoothstep(1. - s, 1. + s, length((e - c) / h)); }
float white(vec2 e, float r){                                      // small bright lamps
  float s = .25 + .9 * r * r; float o = dot_(e, vec2(-.085, .05), vec2(.024, .042), s) + .9 * dot_(e, vec2(-.27, -.06), vec2(.022, .038), s) + .8 * dot_(e, vec2(.50, .10), vec2(.028, .042), s);
  o += .85 * dot_(e, vec2(-.02, .33), vec2(.075, .055), s) + .7 * dot_(e, vec2(-.46, .22), vec2(.03, .03), s) + .6 * dot_(e, vec2(.06, -.36), vec2(.04, .03), s) + .7 * dot_(e, vec2(-.17, .20), vec2(.020, .020), s); return o;
}
`;
const VERT = /* glsl */`precision highp float; precision highp int;
in vec3 position; in vec4 aPlace; in vec4 aRnd; uniform mat4 viewMatrix, projectionMatrix; uniform vec3 uCam; uniform vec2 uHalf; uniform float uTilt, uTurn, uCurve; uniform vec2 uSize0;
${WAVE}
out vec2 vUV; out vec3 vN, vT, vB, vW; out vec2 vC; out float vLine, vH; out vec4 vR;
void main(){
  vec2 c = aPlace.xy, p = c / uPitch; float lag = .012 + .05 * aRnd.x; vec3 w = clothD(p, uT), l = clothD(p, uT - lag);
  // a sequin hangs on one thread: it follows the cloth a little late and never lies exactly like its neighbour
  vec2 swing = (w.yz - l.yz) * 1.6 * (.6 + aRnd.w); vec2 own = (vec2(aRnd.y + aRnd.z - 1., aRnd.w + fract(aRnd.y * 7.31) - 1.)) * .15;
  vec2 s = -(l.yz * uDepth * uTurn - swing) + own * uTilt; s = clamp(s, vec2(-1.7), vec2(1.7));
  vec3 N = normalize(vec3(s, 1.)), T = normalize(vec3(1., 0., -s.x)), B = cross(N, T); float r = (aRnd.z - .5) * .16 * uTilt; vec2 q = vec2(cos(r) * position.x - sin(r) * position.y, sin(r) * position.x + cos(r) * position.y);
  float dome = -.085 * uCurve * dot(position.xy, position.xy); vec3 o = (T * q.x * uHalf.x + B * q.y * uHalf.y + N * dome * uHalf.x);
  vec2 slide = sway(p, uT) - w.yz * w.x * .16 * uDepth;                                      // the cloth is not made longer by a fold: it moves sideways a little
  vec3 P = vec3((c + slide * uPitch), (w.x * uDepth * .8 + .16) * uPitch) + o;
  vUV = position.xy; vN = N; vT = T; vB = B; vW = P; vC = c; vLine = aPlace.z; vH = w.x / max(uAmp, .05); vR = aRnd;
  gl_Position = projectionMatrix * viewMatrix * vec4(P, 1.);
}`;
const FRAG = /* glsl */`precision highp float; precision highp int; precision highp sampler2D;
in vec2 vUV; in vec3 vN, vT, vB, vW; in vec2 vC; in float vLine, vH; in vec4 vR; out vec4 oC;
uniform vec3 uCam; uniform float uShape, uCurve, uMetal, uShade, uExpo, uRefl;
${LIGHT}
float shape(vec2 u){ if (uShape < .5) return length(u) - 1.; float n = uShape < 1.5 ? 2.75 : 5.; vec2 a = abs(u); return pow(pow(a.x, n) + pow(a.y, n), 1. / n) - 1.; }
void main(){
  float d = shape(vUV), w = max(fwidth(d), 1e-4), a = clamp(.5 - d / w, 0., 1.); if (a < .004) discard;
  // the leaf is a shallow cup with a pressed rim, and thin foil is never perfectly even
  float rim = smoothstep(-.20, -.02, d); vec2 ax = vec2(cos(vR.x * 12.57), sin(vR.x * 12.57)); vec2 g = (vUV * (.035 + .50 * rim) + ax * dot(vUV, ax) * (.050 + .085 * vR.y)) * uCurve;      // every leaf is bent along its own direction, so a small lamp shows as a bar
  g += .0035 * vec2(sin(vUV.y * 6. + vR.z * 40.), sin(vUV.x * 7. + vR.w * 40.));
  vec3 N = normalize(vN + vT * g.x + vB * g.y), V = normalize(uCam - vW), R = reflect(-V, N); if (R.z < -.6) { oC = vec4(0., 0., 0., a); return; } vec2 e = R.xy / (1.02 + R.z);
  vec3 c = hue(vC, vLine); float lum = dot(c, vec3(.2126, .7152, .0722)), k = big(e, uRough) * uRefl * (1. - .85 * rim), b = back(e, uRough) * (1. - rim), s = white(e, uRough) * uHi, f = pow(1. - max(dot(N, V), 0.), 4.);
  vec3 hot = pow(c / max(max(c.r, max(c.g, c.b)), 1e-3), vec3(.42)), col = c * k * 1.9 + hot * k * k * .60 * uHi;                     // brightest leaves turn towards white, like foil
  col += c * b * .045 * uAmb + s * mix(vec3(1.), c / max(lum * 3., .2), .12 * uMetal) * 1.9;
  col += (vec3(.0035, .0038, .0065) + c * .006) * uAmb * (1. + 1.2 * f) * (.7 + .3 * N.y);
  col *= mix(1., .60 + .40 * smoothstep(-1.2, .9, vH), .75 * uShade);                      // deep in a fold there is less light
  col *= 1. - .35 * uShade * smoothstep(-.30, 0., d) * (1. - rim * .5);
  oC = vec4(col * uStrength * uExpo, a);
}`;
const CVERT = /* glsl */`precision highp float; precision highp int; in vec3 position; uniform mat4 viewMatrix, projectionMatrix;
${WAVE}
out vec3 vW; out vec3 vD; out vec2 vC; void main(){ vec2 c = position.xy; vec3 w = clothD(c / uPitch, uT); vec3 P = vec3(c + (sway(c / uPitch, uT) - w.yz * w.x * .16 * uDepth) * uPitch, w.x * uDepth * .8 * uPitch); vW = P; vD = w; vC = c; gl_Position = projectionMatrix * viewMatrix * vec4(P, 1.); }`;
const CFRAG = /* glsl */`precision highp float; precision highp int; precision highp sampler2D; in vec3 vW, vD; in vec2 vC; out vec4 oC;
uniform vec2 uCell; uniform vec2 uHalf; uniform float uDepth, uBase, uShade, uExpo, uShift, uPitch, uAmp; uniform vec4 uRows[8]; uniform int uNR; uniform vec3 uCam;
${LIGHT}
void main(){
  float line = 0., y0 = 0.; float best = 1e9; for (int i = 0; i < 8; i++) { if (i >= uNR) break; float m = max(max(uRows[i].x - vC.y, vC.y - uRows[i].y), 0.); if (m < best) { best = m; line = float(i); y0 = uRows[i].z; } }
  vec2 g = vec2(vC.x / uCell.x - .5, (vC.y - y0) / uCell.y); if (uShift > .5) g.x -= mod(floor(g.y + .5), 2.) * .5; vec2 f = (fract(g + .5) - .5) * uCell;
  vec3 N = normalize(vec3(-vD.yz * uDepth, 1.)), V = normalize(uCam - vW), R = reflect(-V, N); vec2 e = R.xy / (1.02 + R.z); vec3 c = hue(vC, line);
  // woven threads, the shadow of the leaf above, and the coloured light the leaves throw on the cloth
  vec2 t = vC / uPitch * 6.2831853 * 3.5; float weave = .72 + .28 * (sin(t.x) * sin(t.y)); vec2 q = abs(f - vec2(.10, .16) * uPitch) / uHalf; float sh = smoothstep(1.25, .80, pow(pow(q.x, 3.) + pow(q.y, 3.), 1. / 3.));
  vec3 col = (vec3(.0050, .0052, .0085) * (1. + 1.3 * max(0., N.x * .6 + N.y)) * uAmb * weave) * uBase; col += c * big(e, 1.) * .09 * (.6 + .4 * weave); col += c * .006 * uAmb;
  col *= 1. - .72 * uShade * sh; col *= mix(1., .55 + .45 * smoothstep(-1.2, .9, vD.x / max(uAmp, .05)), uShade); oC = vec4(col * uStrength * uExpo, 1.);
}`;
const FULL = /* glsl */`precision highp float; in vec3 position; out vec2 vUV; void main(){ vUV = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }`;
const COPY = /* glsl */`precision highp float; precision highp sampler2D; in vec2 vUV; out vec4 oC; uniform sampler2D uA; uniform float uW; void main(){ vec3 c = max(texture(uA, vUV).rgb, 0.); float m = max(c.r, max(c.g, c.b)); // light rolls off softly; colours keep their hue and only the very bright go to white
  float t = m <= .62 ? m : .62 + .38 * (1. - exp(-(m - .62) / .38)); c *= t / max(m, 1e-5); c = mix(c, vec3(t), .24 * smoothstep(1.3, 4.0, m)); oC = vec4(c * uW, uW); }`;
const BLUR = /* glsl */`precision highp float; precision highp sampler2D; in vec2 vUV; out vec4 oC; uniform sampler2D uA; uniform vec2 uD; uniform float uCut; void main(){ vec3 s = vec3(0.); float n = 0.; for (int i = -9; i <= 9; i++) { float w = exp(-float(i * i) / 26.); vec3 c = texture(uA, vUV + uD * float(i)).rgb; c = max(c - uCut, 0.); s += c * w; n += w; } oC = vec4(s / n, 1.); }`;
const COMP = /* glsl */`precision highp float; precision highp int; precision highp sampler2D; in vec2 vUV; out vec4 oC; uniform float uFlip;
uniform sampler2D uA, uG, uMask, uSdf, uPlain; uniform vec2 uOut; uniform float uGlow, uSeam, uClear, uSS; uniform vec3 uBg; uniform vec4 uRows[8]; uniform int uNR; uniform float uShade;
${WAVE}${LIGHT}
vec3 enc(vec3 c){ return mix(c * 12.92, 1.055 * pow(max(c, 1e-6), vec3(1. / 2.4)) - .055, step(.0031308, c)); }
void main(){
  vec2 v = vec2(vUV.x, uFlip > .5 ? 1. - vUV.y : vUV.y), px = 1. / uOut; vec3 c = vec3(0.); int n = int(uSS + .5); for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) c += texture(uA, v + px * ((vec2(x, y) + .5) / float(n) - .5)).rgb; c /= float(n * n);
  vec2 m = vec2(v.x, 1. - v.y), P = m * uSize; float cut = texture(uMask, m).a; c += texture(uG, v).rgb * uGlow;
  // the seam: the cloth is folded over at the outline, a thin round hem that also catches the lamps
  float sd = texture(uSdf, m).r, hw = .20 * uPitch; if (uSeam > 0. && sd < hw * 1.6 && cut > 0.) {
    vec2 q = 1.5 / uSize; vec2 gr = vec2(texture(uSdf, m + vec2(q.x, 0.)).r - texture(uSdf, m - vec2(q.x, 0.)).r, texture(uSdf, m + vec2(0., q.y)).r - texture(uSdf, m - vec2(0., q.y)).r); gr /= max(length(gr), 1e-3);
    float line = 0., best = 1e9; for (int i = 0; i < 8; i++) { if (i >= uNR) break; float o = max(max(uRows[i].x - P.y, P.y - uRows[i].y), 0.); if (o < best) { best = o; line = float(i); } }
    vec3 w = clothD(P / uPitch, uT); float r = clamp(sd / hw, 0., 1.); vec2 e = -w.yz * uDepth * .55 - gr * (1. - r) * .55; e.y = -e.y; vec3 h = hue(P, line);
    float k = (.10 + .75 * big(e, .8) + .22 * back(e, .8)) ; vec3 s = h * k * .85 + white(e, .5) * .5 + vec3(.012) * uAmb; c = mix(c, s, uSeam * smoothstep(hw * 1.35, hw * .75, sd)); c *= 1. - .35 * uShade * exp(-pow((sd - hw * 1.35) / (hw * .5), 2.)); }
  vec4 t = texture(uPlain, m); vec3 b = uBg * (1. - .25 * length(v - .5)); float n1 = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - .5;
  float A = cut + t.a * (1. - cut); if (uClear > .5) { vec3 o = (enc(c) * cut + t.rgb * (1. - cut)); oC = vec4(o / max(A, 1e-4), A); return; }
  oC = vec4(enc(mix(b, c, cut)) * (1. - t.a) + t.rgb + n1 / 255., 1.);
}`;

export class WaveFabric {
  constructor(canvas) {
    this.r = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: true, premultipliedAlpha: false, powerPreference: "high-performance", preserveDrawingBuffer: true }); this.r.autoClear = false; this.r.outputColorSpace = THREE.LinearSRGBColorSpace; this.r.toneMapping = THREE.NoToneMapping;
    this.r.extensions.get("OES_texture_float_linear"); this.r.extensions.get("EXT_color_buffer_float"); this.S = structuredClone(DEFAULTS); this.W = 1080; this.H = 1920; this.ss = 1;
    this.scene = new THREE.Scene(); this.cam = new THREE.PerspectiveCamera(20, 1, 10, 60000); this.flat = new THREE.Scene(); this.fcam = new THREE.Camera(); const tri = new THREE.BufferGeometry(); tri.setAttribute("position", new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); this.fq = new THREE.Mesh(tri); this.fq.frustumCulled = false; this.flat.add(this.fq);
    const v = x => ({ value: x }), V2 = () => new THREE.Vector2(), V3 = () => new THREE.Vector3(); this.u = { uT: v(0), uLoop: v(15), uLoop2: v(15), uPitch: v(14), uAmp: v(1), uFreq: v(1), uDir: v(8), uSpeed: v(1), uCplx: v(1), uRip: v(1), uDepth: v(1), uPal: v(null), uWho: v(null), uLines: v(1), uColT: v(0), uColDir: v(70), uSpread: v(.5), uRough: v(.2), uStrength: v(1), uHi: v(1), uAmb: v(1), uCover: v(1), uSize: v(V2()), uSize0: v(V2()), uCam: v(V3()), uHalf: v(V2()), uTilt: v(1), uTurn: v(1), uCurve: v(1), uShape: v(1), uMetal: v(.7), uShade: v(1), uExpo: v(1), uRefl: v(1), uCell: v(V2()), uBase: v(1), uShift: v(0), uRows: v(Array.from({ length: 8 }, () => new THREE.Vector4())), uNR: v(1) };
    const m = (vs, fs, o = {}) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: vs, fragmentShader: fs, uniforms: { ...this.u, ...(o.uniforms || {}) }, depthTest: false, depthWrite: false, side: THREE.DoubleSide, ...o.set });
    this.mSeq = m(VERT, FRAG, { set: { transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor } }); this.mCloth = m(CVERT, CFRAG);
    this.mCopy = m(FULL, COPY, { uniforms: { uA: v(null), uW: v(1) }, set: { transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor } }); this.mBlur = m(FULL, BLUR, { uniforms: { uA: v(null), uD: v(V2()), uCut: v(0) } });
    this.mComp = m(FULL, COMP, { uniforms: { uA: v(null), uG: v(null), uMask: v(null), uSdf: v(null), uPlain: v(null), uOut: v(V2()), uGlow: v(.5), uSeam: v(1), uClear: v(0), uSS: v(1), uBg: v(V3()), uFlip: v(0) } });
    this.key = ""; this.seq = this.cloth = null;
  }
  size(W, H, ss = 1) { this.W = W; this.H = H; this.ss = ss; this.r.setPixelRatio(1); this.r.setSize(W, H, false); for (const k of ["rt", "acc", "g1", "g2", "out"]) this[k]?.dispose(); const o = { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }; this.rt = new THREE.WebGLRenderTarget(W * ss, H * ss, o); this.acc = new THREE.WebGLRenderTarget(W * ss, H * ss, o); this.g1 = new THREE.WebGLRenderTarget(W >> 2, H >> 2, o); this.g2 = new THREE.WebGLRenderTarget(W >> 2, H >> 2, o); this.out = null; this.key = ""; }
  set(P) { this.S = merge(this.S, P); return this.build(); }
  /** the parts that need new letters or a new grid are only made again when they change */
  build() {
    const { S, W, H, u } = this, T = S.text, F = S.fabric, key = JSON.stringify([W, H, T, F.pitch, F.density, F.aspect, F.shift]); u.uSize.value.set(W, H);
    if (key != this.key) {
      this.key = key; const m = .04 * W, box = T.box ? { x0: T.box[0] * W, y0: T.box[1] * H, x1: T.box[2] * W, y1: T.box[3] * H } : { x0: m, x1: W - m, y0: .06 * H, y1: H * ((T.plain || []).some(p => p.text) ? .82 : .94) }, L = layout(W, H, { ...T, box }), rows = this.rows = L.rows, q = Math.min(T.maskQuality, 8192 / Math.max(W, H));
      const big = draw(W, H, T, rows, q), one = q == 1 ? big : draw(W, H, T, rows, 1), px = one.getContext("2d", { willReadFrequently: true }).getImageData(0, 0, W, H).data, sd = this.sd = sdf(px, W, H), thick = this.thick = stroke(sd, W, H);
      const pitch = this.pitch = F.pitch > 0 ? F.pitch * Math.min(W, H) / 1080 : Math.max(F.least ?? 5, Math.min(thick / F.density, Math.min(W, H) / 40)), cx = pitch * F.aspect, cy = pitch * 1.04; u.uPitch.value = pitch; u.uCell.value.set(cx, cy); u.uShift.value = +F.shift;
      const tex = (c, srgb) => { const t = new THREE.CanvasTexture(c); t.flipY = false; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.LinearFilter; t.premultiplyAlpha = true; t.colorSpace = THREE.NoColorSpace; return t; }, U = this.mComp.uniforms; for (const k of ["uMask", "uSdf", "uPlain"]) U[k].value?.dispose();
      U.uMask.value = tex(big); U.uPlain.value = tex(plain(W, H, T, q)); const t = new THREE.DataTexture(sd, W, H, THREE.RedFormat, THREE.FloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; U.uSdf.value = t;
      const cells = this.cells = grid(sd, W, H, rows, cx, cy, F.shift), n = cells.length, a = new Float32Array(n * 4), b = new Float32Array(n * 4); cells.forEach((c, i) => { a.set([c[0], c[1], c[2], 0], i * 4); b.set(c.slice(3), i * 4); });
      const N = 8, v = [], f = []; for (let j = 0; j <= N; j++) for (let i = 0; i <= N; i++) v.push((i / N * 2 - 1) * 1.03, (j / N * 2 - 1) * 1.03, 0); for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const k = j * (N + 1) + i; f.push(k, k + 1, k + N + 2, k, k + N + 2, k + N + 1); }
      const g = new THREE.InstancedBufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(v, 3)); g.setIndex(f); g.setAttribute("aPlace", new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute("aRnd", new THREE.InstancedBufferAttribute(b, 4)); g.instanceCount = n; if (this.seq) { this.scene.remove(this.seq, this.cloth); this.seq.geometry.dispose(); this.cloth.geometry.dispose(); }
      this.seq = new THREE.Mesh(g, this.mSeq); this.seq.frustumCulled = false; this.seq.renderOrder = 2; const st = Math.max(pitch * .5, Math.max(W, H) / 420), nx = Math.ceil(W / st), ny = Math.ceil(H / st), pg = new THREE.PlaneGeometry(W * 1.06, H * 1.06, nx, ny); pg.translate(W / 2, H / 2, 0); this.cloth = new THREE.Mesh(pg, this.mCloth); this.cloth.frustumCulled = false; this.cloth.renderOrder = 1; this.scene.add(this.cloth, this.seq);
      u.uNR.value = rows.length; rows.forEach((r, i) => { const k = Math.ceil((r.y1 - r.y0 + 2 * cy) / cy); u.uRows.value[i].set(r.y0, r.y1, (r.y0 + r.y1) / 2 - (k - 1) / 2 * cy, 0); });
      // y runs down like in the picture; the eye stands far enough away that the letters stay where the mask is
      const D = 3.4 * Math.max(W, H); this.cam.fov = 2 * Math.atan(H / 2 / D) * 180 / Math.PI; this.cam.aspect = W / H; this.cam.near = D * .5; this.cam.far = D * 1.6; this.cam.position.set(W / 2, H / 2, D); this.cam.updateProjectionMatrix(); this.cam.projectionMatrix.elements[5] *= -1; this.cam.lookAt(W / 2, H / 2, 0); this.cam.updateMatrixWorld(); u.uCam.value.copy(this.cam.position);
    }
    // 'most': real cloth cannot fold steeper than this; without the limit no leaf would face a lamp
    const w = S.wave, c = S.colour, l = S.light, half = this.pitch * .5; const steep = w.amplitude * w.intensity * w.frequency * Math.max(F.depth, .05), most = steep <= 1.3 ? 1 : (1.3 + .7 * (1 - Math.exp((1.3 - steep) / .7))) / steep; u.uAmp.value = w.amplitude * w.intensity * most; u.uFreq.value = w.frequency; u.uDir.value = w.direction; u.uSpeed.value = w.speed; u.uCplx.value = w.complexity; u.uRip.value = w.ripple; u.uTurn.value = w.turn; u.uDepth.value = F.depth; u.uLoop.value = S.seconds; u.uCurve.value = F.curve; u.uRefl.value = F.reflection;
    u.uHalf.value.set(half * F.size * F.aspect, half * F.size * 1.04 * (F.shape == "long" ? .72 : 1)); u.uShape.value = { circle: 0, square: 1, long: 2 }[F.shape] ?? 1; u.uColDir.value = c.direction; u.uSpread.value = c.spread; u.uBase.value = c.base; u.uHi.value = c.highlight; u.uRough.value = l.roughness; u.uMetal.value = l.metallic; u.uShade.value = l.shadow; u.uAmb.value = l.ambient; u.uExpo.value = l.exposure; u.uStrength.value = l.strength; u.uCover.value = l.coverage;
    // colours: a word's own, else the line's own, else the common ones
    const common = c.colours.slice(0, c.count), sets = [], who = new Float32Array(1024 * 8), give = l => sets.push((l?.length ? l : common).map(lin)) - 1;
    this.rows.forEach((r, i) => { const own = r.wordColours?.length > 1 && r.ends?.length == r.wordColours.length, n = own ? r.wordColours.map(give) : [give(r.wordColours?.[0] || r.colours)]; for (let x = 0; x < 1024; x++) { let k = 0; while (own && k < n.length - 1 && (x + .5) / 1024 * W > r.ends[k]) k++; who[i * 1024 + x] = n[k]; } });
    this.who?.dispose(); this.who = new THREE.DataTexture(who, 1024, 8, THREE.RedFormat, THREE.FloatType); this.who.minFilter = this.who.magFilter = THREE.NearestFilter; this.who.needsUpdate = true; u.uWho.value = this.who;
    const pw = 256, d = new Float32Array(pw * Math.max(1, sets.length) * 4); sets.forEach((s, j) => { for (let i = 0; i < pw; i++) { const f = i / pw * s.length, a = s[Math.floor(f) % s.length], b = s[(Math.floor(f) + 1) % s.length], q = f % 1, k = q * q * (3 - 2 * q), o = (j * pw + i) * 4; for (const [n, ax] of ["x", "y", "z"].entries()) d[o + n] = (Math.cbrt(a[ax]) * (1 - k) + Math.cbrt(b[ax]) * k) ** 3; d[o + 3] = 1; } });
    this.pal?.dispose(); this.pal = new THREE.DataTexture(d, pw, Math.max(1, sets.length), THREE.RGBAFormat, THREE.FloatType); this.pal.wrapS = THREE.RepeatWrapping; this.pal.minFilter = this.pal.magFilter = THREE.LinearFilter; this.pal.needsUpdate = true; u.uPal.value = this.pal; u.uLines.value = Math.max(1, sets.length);
    const U = this.mComp.uniforms; U.uGlow.value = S.scene.glow; U.uSeam.value = S.scene.seam; U.uClear.value = +S.scene.transparent; U.uBg.value = lin(S.scene.background); U.uOut.value.set(W, H); U.uSS.value = this.ss; return this;
  }
  pass(m, to) { this.fq.material = m; this.r.setRenderTarget(to); this.r.render(this.flat, this.fcam); }
  /** one picture at t seconds; blur = pictures inside one shutter time */
  render(t, blur = 1, to = null) {
    if (!this.rows.length) { this.r.setRenderTarget(to); this.r.setClearColor(0, +!this.S.scene.transparent); this.r.clear(); return; }
    const { u, S } = this, sh = .5 / S.fps, r = this.r; r.setClearColor(0x000000, 0); r.setRenderTarget(this.acc); r.clear();
    for (let k = 0; k < blur; k++) { const q = t + (blur > 1 ? (k + .5) / blur - .5 : 0) * sh; u.uT.value = q; u.uColT.value = q * Math.round(S.colour.speed * S.seconds / 15 * 2) / S.seconds; r.setRenderTarget(this.rt); r.clear(); r.render(this.scene, this.cam); this.mCopy.uniforms.uA.value = this.rt.texture; this.mCopy.uniforms.uW.value = 1 / blur; this.pass(this.mCopy, this.acc); }
    u.uT.value = t; const B = this.mBlur.uniforms, g = .0011 * Math.min(this.W, this.H); B.uA.value = this.acc.texture; B.uCut.value = .30; B.uD.value.set(g / this.W, 0); this.pass(this.mBlur, this.g1); B.uA.value = this.g1.texture; B.uCut.value = 0; B.uD.value.set(0, g / this.H); this.pass(this.mBlur, this.g2);
    const C = this.mComp.uniforms; C.uA.value = this.acc.texture; C.uG.value = this.g2.texture; this.pass(this.mComp, to); r.setRenderTarget(null);
  }
  pixels(t, blur) {                                                           // for the film: exact bytes, top row first
    this.out ??= new THREE.WebGLRenderTarget(this.W, this.H, { type: THREE.UnsignedByteType, depthBuffer: false }); this.mComp.uniforms.uFlip.value = 1; this.render(t, blur, this.out); this.mComp.uniforms.uFlip.value = 0; this.buf ??= new Uint8Array(0); const n = this.W * this.H * 4; if (this.buf.length != n) this.buf = new Uint8Array(n); this.r.readRenderTargetPixels(this.out, 0, 0, this.W, this.H, this.buf); return this.buf;
  }
}
