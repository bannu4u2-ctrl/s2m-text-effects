// Text -> exact mask, distance to the outline, and the places of the sequins. The browser draws the glyphs, so every font, Telugu and Hindi too, keeps its own shape.
// edt1, edt and sdf are adapted from tiny-sdf, Copyright (c) 2016-2024 Mapbox, Inc., BSD 2-Clause: see vendor/LICENSE-tiny-sdf.txt
const INF = 1e20;
function edt1(f, n, d, v, z) {                      // exact distance transform, one line (Felzenszwalb and Huttenlocher)
  let k = 0; v[0] = 0; z[0] = -INF; z[1] = INF;
  for (let q = 1; q < n; q++) {
    let s; do { const r = v[k]; s = (f[q] - f[r] + q * q - r * r) / (q - r) / 2; } while (s <= z[k] && --k > -1);
    k++; v[k] = q; z[k] = s; z[k + 1] = INF;
  }
  for (let q = 0, i = 0; q < n; q++) { while (z[i + 1] < q) i++; const r = v[i]; d[q] = f[r] + (q - r) * (q - r); }
}
function edt(g, w, h) {
  const m = Math.max(w, h), f = new Float64Array(m), d = new Float64Array(m), v = new Uint32Array(m), z = new Float64Array(m + 1);
  for (let x = 0; x < w; x++) { for (let y = 0; y < h; y++) f[y] = g[y * w + x]; edt1(f, h, d, v, z); for (let y = 0; y < h; y++) g[y * w + x] = d[y]; }
  for (let y = 0; y < h; y++) { for (let x = 0; x < w; x++) f[x] = g[y * w + x]; edt1(f, w, d, v, z); for (let x = 0; x < w; x++) g[y * w + x] = Math.sqrt(d[x]); }
}
export function sdf(alpha, w, h) {                  // alpha 0..255 -> distance in pixels, plus = inside
  const o = new Float64Array(w * h), i = new Float64Array(w * h), out = new Float32Array(w * h);
  for (let k = 0; k < w * h; k++) { const a = alpha[k * 4 + 3] / 255; if (a >= 1) { o[k] = 0; i[k] = INF; } else if (a <= 0) { o[k] = INF; i[k] = 0; } else { const d = .5 - a; o[k] = d > 0 ? d * d : 0; i[k] = d < 0 ? d * d : 0; } }
  edt(o, w, h); edt(i, w, h); for (let k = 0; k < w * h; k++) out[k] = i[k] - o[k]; return out;
}
const cv = (w, h) => { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; };
const fontOf = (S, px) => `${S.italic ? "italic " : ""}${S.weight} ${px}px ${S.family.split(",").map(f => /[" ]/.test(f.trim()) && !f.includes('"') ? `"${f.trim()}"` : f.trim()).join(",")}`;
function ink(ctx, S, text, px) {                    // the true ink box of a line
  ctx.font = fontOf(S, px); ctx.letterSpacing = (S.spacing * px) + "px"; const m = ctx.measureText(text); return { l: m.actualBoundingBoxLeft, r: m.actualBoundingBoxRight - S.spacing * px, a: m.actualBoundingBoxAscent, d: m.actualBoundingBoxDescent };
}
/** S: lines [{text}], family, weight, spacing (em), align left|center|right|fill, size (part of the picture's width), gap, box {x0,y0,x1,y1} in pixels, plain [{text,y,size,colour,spacing}] */
export function layout(W, H, S) {
  const ctx = cv(8, 8).getContext("2d"), B = S.box, bw = (B.x1 - B.x0) * S.size, bh = B.y1 - B.y0, L = S.lines.filter(l => l.text.trim()), Q = 200;
  let rows = L.map(l => { const i = ink(ctx, S, l.text, Q); return { ...l, w: (i.l + i.r) / Q, a: i.a / Q, d: i.d / Q }; }); if (!rows.length) return { rows: [] };
  const same = bw / Math.max(...rows.map(r => r.w)); rows.forEach(r => r.px = S.align == "fill" ? Math.min(bw / r.w, same * 2.2) : same);
  const cap = Math.max(...rows.map(r => (r.a + r.d) * r.px)), gapOf = () => S.gap * rows.reduce((s, r) => s + (r.a + r.d) * r.px, 0) / rows.length;
  let tall = rows.reduce((s, r) => s + (r.a + r.d) * r.px, 0) + gapOf() * (rows.length - 1); if (tall > bh) { rows.forEach(r => r.px *= bh / tall); tall = bh; }
  let y = B.y0 + (bh - tall) / 2; const g = gapOf(), mid = (B.x0 + B.x1) / 2;
  rows.forEach(r => { const w = r.w * r.px, x = S.align == "left" ? mid - bw / 2 : S.align == "right" ? mid + bw / 2 - w : mid - w / 2; ctx.font = fontOf(S, r.px); ctx.letterSpacing = (S.spacing * r.px) + "px"; const cut = r.text.split(" "), at = n => ctx.measureText(cut.slice(0, n).join(" ")).width, il = ink(ctx, S, r.text, r.px).l, ends = cut.slice(0, -1).map((_, n) => x + il + at(n + 1) + (ctx.measureText(" ").width) / 2);   // where one word's colours end
    Object.assign(r, { ends: [...ends, 1e9], x, y0: y, y1: y + (r.a + r.d) * r.px, base: y + r.a * r.px, wpx: w }); y = r.y1 + g; });
  return { rows, cap };
}
export function draw(W, H, S, rows, q) {            // the glyphs in white, q times the size
  const c = cv(Math.round(W * q), Math.round(H * q)), x = c.getContext("2d", { willReadFrequently: true }); x.scale(q, q); x.fillStyle = "#fff"; x.textBaseline = "alphabetic";
  for (const r of rows) { const i = ink(x, S, r.text, r.px); x.fillText(r.text, r.x + i.l, r.base); if (S.embolden > 0) { x.strokeStyle = "#fff"; x.lineJoin = "round"; x.lineWidth = S.embolden * r.px; x.strokeText(r.text, r.x + i.l, r.base); } }
  return c;
}
export function plain(W, H, S, q) {                 // normal lines without any effect
  const c = cv(Math.round(W * q), Math.round(H * q)), x = c.getContext("2d"); x.scale(q, q);
  for (const p of S.plain || []) {
    if (!p.text) continue; const px = p.size * Math.min(W, H), T = { ...S, weight: p.weight || S.weight, spacing: p.spacing ?? .12, family: p.family || S.family }; const i = ink(x, T, p.text, px), w = i.l + i.r, k = Math.min(1, W * .9 / w), j = k < 1 ? ink(x, T, p.text, px * k) : i;
    x.fillStyle = p.colour || "#f3efe6"; x.fillText(p.text, (W - (j.l + j.r)) / 2 + j.l, p.y * H);
  }
  return c;
}
/** stroke thickness: the middle value of the ridge of the distance field */
export function stroke(sd, w, h) {
  const r = []; for (let y = 2; y < h - 2; y += 2) for (let x = 2; x < w - 2; x += 2) { const k = y * w + x, v = sd[k]; if (v > 1.5 && v >= sd[k - 1] && v >= sd[k + 1] && v >= sd[k - w] && v >= sd[k + w]) r.push(v); }
  r.sort((a, b) => a - b); return r.length ? 2 * r[r.length >> 1] : 10;
}
/** sequin centres: one even grid, only where a sequin touches the letters */
export function grid(sd, w, h, rows, px, py, shift) {
  const out = []; let seed = 7; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648, reach = .75 * Math.max(px, py), near = (x, y) => { for (let k = -2; k <= 2; k++) { const a = Math.round(x + k * .85 * px), b = Math.round(y); if (a >= 0 && b >= 0 && a < w && b < h && sd[b * w + a] > -reach) return true; } return false; };      // the cloth sways, so leaves just outside may come in
  rows.forEach((r, li) => {
    const pad = py * 1.2, n = Math.ceil((r.y1 - r.y0 + 2 * pad) / py), y0 = (r.y0 + r.y1) / 2 - (n - 1) / 2 * py;
    for (let j = 0; j < n; j++) for (let i = Math.floor((r.x - 2.5 * px) / px); i * px < r.x + r.wpx + 2.5 * px; i++) {
      const x = (i + .5 + (shift && j % 2 ? .5 : 0)) * px, y = y0 + j * py, q = [rnd(), rnd(), rnd(), rnd()]; if (!near(x, y)) continue; out.push([x, y, li, ...q]);
    }
  });
  return out;
}
