// The app's title (lines, a colour for every word, settings) -> the values of the cloth. The preview in the app and the film both come through here, so they always agree.
import { layout } from "./glyphs.js";
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255), hex = c => "#" + c.map(v => Math.round(Math.max(0, Math.min(1, v)) * 255).toString(16).padStart(2, "0")).join("");
function hsl([r, g, b]) { const x = Math.max(r, g, b), n = Math.min(r, g, b), l = (x + n) / 2, d = x - n; if (!d) return [0, 0, l]; return [60 * (x == r ? ((g - b) / d + 6) % 6 : x == g ? (b - r) / d + 2 : (r - g) / d + 4), d / (1 - Math.abs(2 * l - 1)), l]; }
function back(h, s, l) { const f = n => { const k = (n + h / 30 + 120) % 12; return l - s * Math.min(l, 1 - l) * Math.max(-1, Math.min(k - 3, 9 - k, 1)); }; return [f(0), f(8), f(4)]; }
/** one picked colour -> the picked colour and three close shades, so the light has something to play with */
export function shades(c, k = 1) { const [h, s, l] = hsl(rgb(c)), v = (dh, dl) => hex(back(h + dh * k, s, Math.max(.02, Math.min(.96, l * (1 + dl * k))))), gold = h > 32 && h < 80; return [c, v(-8, -.12), v(gold ? -5 : 4, .16), v(gold ? -11 : -3, gold ? -.18 : -.24)]; }          // a darker yellow would look olive, so gold only leans towards orange
/** a line with more words may be broken when the letters get clearly bigger; at most eight rows */
function breaks(lines, W, H, S) {
  const size = L => { const r = layout(W, H, { ...S, lines: L }).rows; return Math.min(...r.map(q => q.px)); }, split = (l, m) => { const w = l.text.split(" "), out = [[]]; w.forEach((t, i) => { out.at(-1).push(i); if (i < w.length - 1 && m >> i & 1) out.push([]); }); return out.map(g => ({ text: g.map(i => w[i]).join(" "), wordColours: g.map(i => l.wordColours[i]) })); };
  let best = lines, top = size(lines);
  for (let go = 0; go < 4; go++) {                                           // the longest line first, again as long as it helps
    let found = null; best.forEach((l, k) => { const n = l.text.split(" ").length; if (n < 2) return; for (let m = 1; m < Math.min(1 << (n - 1), 256); m++) { const t = [...best.slice(0, k), ...split(l, m), ...best.slice(k + 1)]; if (t.length > 8) continue; const v = size(t); if (v > top * 1.12 && (!found || v > found.v)) found = { v, t }; } });
    if (!found) break; best = found.t; top = found.v;
  }
  return best;
}
/** title: {size, seconds, speed, lines:[{text, lights:[colour per word]}], settings:{"wave.amplitude": 1, ...}}; W, H: the size of this picture */
export function lookOf(title, W, H, family) {
  const s = title.settings || {}, get = (k, d) => s[k] ?? d, speed = title.speed || 1, short = Math.min(W, H), tall = H / W > 1.3, own = get("colour.mode", "word") == "word", k = get("colour.shades", 1);
  const small = String(get("text.small", "")).split("\n").map(t => t.trim()).filter(Boolean).slice(0, 3), px = get("text.smallsize", 1) * .043, low = H - (tall ? .13 : .065) * short, y1 = low - (small.length - 1) * 1.6 * px * short;
  const plain = small.map((text, i) => ({ text, size: px, spacing: .14, y: (y1 + i * 1.6 * px * short) / H, colour: get(i ? "text.colour2" : "text.colour1", i ? "#ffb02e" : "#f3efe6") }));
  const box = [.06, tall ? .075 : .07, .94, small.length ? (y1 - 2.4 * px * short) / H : tall ? .925 : .93], text = { family, weight: 800, spacing: get("text.spacing", .01), align: get("text.align", "fill"), size: get("text.size", 1), gap: get("text.gap", .26), embolden: get("text.bold", 0), maskQuality: 2, plain, box };
  let lines = title.lines.filter(l => l.text.trim()).map(l => ({ text: l.text.trim().replace(/\s+/g, " "), wordColours: l.text.trim().split(/\s+/).map((_, i) => own ? shades(l.lights?.[i] || "#12d6b0", k) : null) }));
  if (!own) lines.forEach(l => l.wordColours = null);
  if (get("text.breaks", true) && lines.length) lines = breaks(lines.map(l => ({ ...l, wordColours: l.wordColours || l.text.split(" ").map(() => null) })), W, H, { ...text, box: { x0: box[0] * W, y0: box[1] * H, x1: box[2] * W, y1: box[3] * H } });
  lines = lines.map(l => own ? l : { text: l.text }); text.lines = lines;
  const all = title.lines.flatMap(l => l.text.trim().split(/\s+/).map((_, i) => l.lights?.[i])).filter(Boolean), one = [...new Set(all)], colours = one.length > 1 ? one.slice(0, 12) : shades(one[0] || "#12d6b0", k), look = { text, fabric: { least: 5 * short / 1080 }, wave: {}, colour: { colours, count: colours.length }, light: {}, scene: { transparent: !!title.overlay }, seconds: title.seconds || 15, fps: 30 };
  for (const [name, v] of Object.entries(s)) { const [a, b] = name.split("."); if (["fabric", "wave", "colour", "light", "scene"].includes(a) && !["mode", "shades"].includes(b)) look[a][b] = v; }
  look.wave.speed = (look.wave.speed ?? 1) * speed; look.colour.speed = (look.colour.speed ?? 1) * speed; return look;
}
