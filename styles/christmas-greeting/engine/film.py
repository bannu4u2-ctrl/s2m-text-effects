"""The Christmas film: scene, movement, light. blender -b assets.blend -P film.py -- title.json words.json fall.npz OUTDIR [frames a,b,c | start:end:step]
Environment: SPP, SCALE (percent), NOBLUR=1"""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.environ["S2M_CORE"]]; sys.dont_write_bytecode = True
import bpy, json, math, time, numpy as np
from mathutils import Matrix, Vector
import in_blender
from kit import *; from place import places, titles
A = sys.argv[sys.argv.index("--") + 1:]; T, WD, FALL, OUT = json.load(open(A[0], encoding="utf8")), json.load(open(A[1])), np.load(A[2]), A[3]
OUT = os.path.abspath(OUT); W = titles(places(T["size"]), WD); FPS = 30; NF = int(round(T["seconds"] * FPS)); K = T["seconds"] / 15; LAND = W["name"] == "land"; sc = bpy.context.scene; D = bpy.data; rng = np.random.default_rng(12); t00 = time.time()
E = lambda a, b, x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))     # soft start and stop
def key(o, f, **k):
    for a, v in k.items(): setattr(o, a, v); o.keyframe_insert(a, frame=f)

# ---------- people and tree
def stand(name, x, y, turn, s=1): o = D.objects[name]; o.location, o.rotation_euler, o.scale = (x, y, 0), (0, 0, math.radians(turn)), (s,) * 3; return o
santa, snowm = stand("santa", *W["santa"]), stand("snowman", *W["snowman"]); tx, ty, ts = W["tree"]; tree = stand("tree", tx, ty, 20, ts)
for i, (x, y, tn, k, s) in enumerate(W["houses"]): h = D.objects["house%d" % k]; h.location, h.rotation_euler, h.scale = (x, y, 0), (0, 0, math.radians(tn)), (s,) * 3
used = {k for *_, k, _ in W["houses"]}; [setattr(D.objects["house%d" % k], "location", (0, -80, -20)) for k in range(4) if k not in used]
post = D.objects["post0"]
for i, (x, y) in enumerate(W["posts"]):
    o = post if i == 0 else D.objects.new("post", post.data); o.location = (x, y, -.02)
    if i: sc.collection.objects.link(o)
    l = D.lights.new("pl", "POINT"); l.energy, l.color, l.shadow_soft_size = 70, (1, .56, .22), .09; q = D.objects.new("pl", l); sc.collection.objects.link(q); q.location = (x, y - .16, 2.36)
# forest
def copy_tree(par, loc, s, rot):
    m = Matrix.Translation(loc) @ Matrix.Rotation(rot, 4, "Z") @ Matrix.Diagonal((s, s, s * rng.uniform(.95, 1.2), 1))
    for c in par.children: o = D.objects.new("forest", c.data); sc.collection.objects.link(o); o.matrix_world = m
spots = []
for i in range(400):
    x, y = rng.uniform(-13, 13), rng.uniform(5, 19)
    if len(spots) > 42: break
    if abs(x) < (4.6 if LAND else 3.0) + .10 * y and y < 14: continue
    if any((x - a) ** 2 + (y - b) ** 2 < 2.4 for a, b in spots) or any((x - h[0]) ** 2 + (y - h[1]) ** 2 < 6.5 for h in W["houses"]) or any((x - p[0]) ** 2 + (y - p[1]) ** 2 < 2 for p in W["posts"]): continue
    spots.append((x, y)); copy_tree(D.objects["forest%d" % (i % 2)], (x, y, .10 * max(0, y - 6) - .1), rng.uniform(.7, 1.25), rng.uniform(0, 6.3))
for k in range(2):
    for c in D.objects["forest%d" % k].children: c.hide_render = True
# ---------- ground
gx, gy = np.meshgrid(np.linspace(-15, 15, 301), np.concatenate([np.linspace(-9, 6, 226), np.linspace(6.1, 24, 90)])); P = np.stack([gx, gy, gx * 0], -1)
road = np.abs(gx - .35 * np.sin(gy * .35) * np.clip((gy - 1) / 6, 0, 1)) ; rw = (1.9 if LAND else 1.25) + .15 * gy.clip(0, 5) * .2; edge = E(rw - .15, rw + .65, road)
calm = 1 - np.exp(-((gx - W["santa"][0]) ** 2 + (gy - W["santa"][1]) ** 2) / .5) - np.exp(-((gx - W["snowman"][0]) ** 2 + (gy - W["snowman"][1]) ** 2) / .5); far = E(2.0, 9, gy)
z = .012 * wob(P, 3.1) + edge * (.035 + .05 * (wob(P, 1.1, 3) + 1) * calm.clip(0, 1)) + far * (.35 * edge * (wob(P, .5, 9) + 1.1)) + .10 * np.maximum(0, gy - 6) * E(1.5, 5, np.abs(gx) - .06 * gy) + .9 * E(13, 24, gy) * 2
z -= .02
nyy, nxx = gx.shape; g = mesh("ground", np.stack([gx, gy, z], -1).reshape(-1, 3), [(j * nxx + i, j * nxx + i + 1, (j + 1) * nxx + i + 1, (j + 1) * nxx + i) for j in range(nyy - 1) for i in range(nxx - 1)])
g.data.attributes.new("road", "FLOAT", "POINT").data.foreach_set("value", (1 - edge).ravel().astype(np.float32))
gm = mat("groundm", "#eef4ff", .6, Subsurface_Weight=.15, Subsurface_Scale=.08); t, b = nodes(gm); g.data.materials.append(gm)
co = N(t, "ShaderNodeTexCoord"); at = N(t, "ShaderNodeAttribute"); at.attribute_name = "road"; ns = N(t, "ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 1.7, 8; t.links.new(co.outputs["Object"], ns.inputs["Vector"])
su = N(t, "ShaderNodeMath", operation="MULTIPLY_ADD"); su.inputs[1].default_value = 1.0; t.links.new(at.outputs["Fac"], su.inputs[0]); t.links.new(ns.outputs[0], su.inputs[2]); mr = N(t, "ShaderNodeMapRange"); mr.inputs[1].default_value, mr.inputs[2].default_value = 1.40, 1.56; t.links.new(su.outputs[0], mr.inputs[0])      # bare stones show through here
vo = N(t, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); vo.inputs["Scale"].default_value = 5.4; vo.inputs["Randomness"].default_value = .55; t.links.new(co.outputs["Object"], vo.inputs["Vector"]); st = N(t, "ShaderNodeMapRange"); st.inputs[2].default_value = .10; t.links.new(vo.outputs[0], st.inputs[0])
vc = N(t, "ShaderNodeTexVoronoi"); vc.inputs["Scale"].default_value, vc.inputs["Randomness"].default_value = 5.4, .55; t.links.new(co.outputs["Object"], vc.inputs["Vector"]); cr = N(t, "ShaderNodeValToRGB"); cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (.028, .030, .040, 1), (.085, .080, .085, 1); t.links.new(vc.outputs["Color"], cr.inputs[0])
mx = N(t, "ShaderNodeMix", data_type="RGBA"); mx.inputs["A"].default_value = (.84, .90, 1, 1); t.links.new(mr.outputs[0], mx.inputs["Factor"]); t.links.new(cr.outputs[0], mx.inputs["B"]); t.links.new(mx.outputs["Result"], b.inputs["Base Color"])
rr = N(t, "ShaderNodeMapRange"); rr.inputs[3].default_value, rr.inputs[4].default_value = .62, .16; t.links.new(mr.outputs[0], rr.inputs[0]); t.links.new(rr.outputs[0], b.inputs["Roughness"])
fn = N(t, "ShaderNodeTexNoise"); fn.inputs["Scale"].default_value, fn.inputs["Detail"].default_value = 16, 9; t.links.new(co.outputs["Object"], fn.inputs["Vector"]); hm = N(t, "ShaderNodeMix"); t.links.new(mr.outputs[0], hm.inputs["Factor"]); t.links.new(fn.outputs[0], hm.inputs["A"]); t.links.new(st.outputs[0], hm.inputs["B"])
bu = N(t, "ShaderNodeBump"); bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .55, .035; t.links.new(hm.outputs["Result"], bu.inputs["Height"]); t.links.new(bu.outputs[0], b.inputs["Normal"])
# ---------- sky: blue night, stars, northern lights
H_, W_ = 1024, 2048; el = (np.arange(H_) + .5) / H_ * math.pi - math.pi / 2; az = (np.arange(W_) + .5) / W_ * 2 * math.pi - math.pi; AZ, EL = np.meshgrid(az, el); up = np.clip(np.sin(EL), 0, 1)[..., None]
sky = (1 - up ** .42) * np.array([.045, .070, .190]) + up ** .42 * np.array([.004, .009, .040]); sky += np.exp(-np.abs(EL)[..., None] / .13) * np.array([.085, .040, .060])
c0 = AZ                                          # 0 = straight ahead, see the mapping below
for h0, w0, col, s_, ph in ((.175, .11, (.02, .30, .16), 1.0, 0), (.245, .13, (.14, .05, .34), .8, 2.1)):
    cen = h0 + .07 * np.sin(c0 * 3.1 + ph) + .035 * np.sin(c0 * 7.7 + 2 * ph); u = (EL - cen) / w0; ray = .55 + .45 * np.sin(c0 * 46 + 5 * np.sin(c0 * 5 + ph)) * np.sin(c0 * 17 + ph); sky += (np.where(u < 0, np.exp(-(u / .22) ** 2), np.exp(-u / .55)) * ray * np.exp(-((c0 - .15 * ph) / 1.0) ** 2) * s_)[..., None] * np.array(col) * .62
r2 = np.random.default_rng(4)
for i in range(2600):
    a, q = r2.integers(W_), int((np.arcsin(r2.uniform(.03, 1)) / math.pi + .5) * H_); m_ = r2.random() ** 7 * 4 + .25; sky[min(q, H_ - 1), a] += m_ * np.array([.9, .95, 1.1])
import OpenImageIO as oiio
sky_file = os.path.join(os.path.dirname(OUT), "sky_%s_%d.exr" % (W["name"], os.getpid())); q_ = oiio.ImageOutput.create(sky_file); q_.open(sky_file, oiio.ImageSpec(W_, H_, 3, "half")); q_.write_image(np.ascontiguousarray(sky[::-1].astype(np.float32))); q_.close()      # the first line of a file is the top
im = D.images.load(sky_file); im.colorspace_settings.name = "Linear Rec.709"; im.pack(); os.remove(sky_file)
w = D.worlds.new("night"); sc.world = w; wt = w.node_tree; bg = wt.nodes["Background"]; en = N(wt, "ShaderNodeTexEnvironment", image=im, interpolation="Cubic"); tc = N(wt, "ShaderNodeTexCoord"); mp = N(wt, "ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = math.radians(-90)
wt.links.new(tc.outputs["Generated"], mp.inputs[0]); wt.links.new(mp.outputs[0], en.inputs[0]); wt.links.new(en.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
# ---------- a string of warm lights along every roof
hl = []
for x, y, tn, k, s_ in W["houses"]:
    w0, d0, h0 = ((2.6, 2.2, 1.5), (2.2, 2.2, 1.9), (3.0, 2.4, 1.6), (2.4, 2.0, 1.4))[k]; a, r0 = w0 / 2, h0 * .72; M_ = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(tn), 4, "Z") @ Matrix.Scale(s_, 4)
    for sg in (-1, 1):
        for q in np.linspace(0, 1, 13): hl.append(np.array(M_ @ Vector((sg * (a + .16) * q, -d0 / 2 - .26, h0 + r0 - (r0 + .09) * q - .03 - .03 * math.sin(q * math.pi * 6) ** 2))))
hl = np.array(hl); hv, hf = [], []
for i, p in enumerate(hl):
    for a in np.linspace(0, math.pi, 6):
        for b_ in range(8): hv.append(p + .036 * V(math.sin(a) * math.cos(b_ * math.pi / 4), math.sin(a) * math.sin(b_ * math.pi / 4), math.cos(a)))
    hf += [(i * 48 + j_ * 8 + b_, i * 48 + j_ * 8 + (b_ + 1) % 8, i * 48 + (j_ + 1) * 8 + (b_ + 1) % 8, i * 48 + (j_ + 1) * 8 + b_) for j_ in range(5) for b_ in range(8)]
mesh("roofbulbs", hv, hf, glow("roofbulb", "#ffb648", 7))
# ---------- cold air: far things sink into blue
def fog(m, d0, d1, k=.80, col=(.022, .036, .105)):
    if m.name in FOGGED or not m.use_nodes: return
    FOGGED.add(m.name); t = m.node_tree; o = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); s = o.inputs["Surface"].links[0].from_socket; c = N(t, "ShaderNodeCameraData"); r = N(t, "ShaderNodeMapRange"); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[4].default_value = d0, d1, k; t.links.new(c.outputs["View Distance"], r.inputs[0])
    e = N(t, "ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); x = N(t, "ShaderNodeMixShader"); t.links.new(r.outputs[0], x.inputs[0]); t.links.new(s, x.inputs[1]); t.links.new(e.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs["Surface"])
FOGGED = set(); dist = W["width" if LAND else "height"] * W["lens"] / 36
for o in D.objects:
    if o.name.split(".")[0] in ("forest", "ground", "house0", "house1", "house2", "house3"):
        for m in o.data.materials: fog(m, dist + 3, dist + 17, .86 if o.name[:5] != "house" else .66)
# ---------- lights
def area(name, loc, to, size, watt, col): l = D.lights.new(name, "AREA"); l.size, l.energy, l.color = size, watt, col; o = D.objects.new(name, l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
sx, sy = W["santa"][:2]; nx, ny = W["snowman"][:2]
area("key", (-3.6 if LAND else -2.6, -5.2, 3.6), (0, 0, .9), 1.8, 250 if LAND else 170, (1, .80, .60)); area("cool", (4.2 if LAND else 3.0, -3.6, 3.4), (.4, 0, .9), 1.6, 120 if LAND else 80, (.50, .66, 1)); area("rim", (.2, 4.2, 4.6), (0, 0, 1.0), 2.4, 330, (.55, .70, 1))
for n_ in ("key", "cool"): D.objects[n_].visible_glossy = False                    # soft light for the people, no white glare in the metal
wishlight = area("wishlight", (0, -1.0, W["wish_a"][-1][1] - .5), (0, -.8, 0), 2.2, 0, (1, .55, .35)); yearlight = area("yearlight", (0, -2.6, W["year"][-1][1] + 1.3), (0, 0, W["year"][-1][1] - .2), 2.0, 0, (1, .74, .42))
yearlight.visible_glossy = wishlight.visible_glossy = False
# metal wants something bright to mirror: two large soft cards, unseen by the camera
card = glow("card", "#ffd9a0", 2.5); card2 = glow("card2", "#b9ccff", 1.7)
for m, x, zz in ((card, -4.2, 5.4), (card2, 4.6, 4.6)): o = mesh("card", [(x - 2.6, -7.5, zz - 3.4), (x + 2.6, -7.5, zz - 3.4), (x + 2.6, -5.6, zz + 1.8), (x - 2.6, -5.6, zz + 1.8)], [(0, 1, 2, 3)], m); o.visible_camera = o.visible_diffuse = o.visible_shadow = False

gleam = mesh("gleam", [(-.22, 0, -3), (.22, 0, -3), (.22, 0, 3), (-.22, 0, 3)], [(0, 1, 2, 3)], glow("gleamm", "#fff0d0", 16)); gleam.visible_camera = gleam.visible_diffuse = gleam.visible_shadow = False      # a narrow light that walks past the metal
# ---------- the blocks of the letters
def block(r=.13):
    """a cube with soft edges: 24 points, each belongs to one side"""
    v, s, f = [], [], []; ax = [(0, 1, 2), (1, 2, 0), (2, 0, 1)]
    for a, (i, j, k) in enumerate(ax):
        for sg in (-1, 1):
            n = len(v)
            for u, w_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)): p = [0, 0, 0]; p[i] = sg * .5; p[j] = u * (.5 - r); p[k] = w_ * (.5 - r); v.append(p); s.append(a * 2 + (sg > 0))
            f.append((n, n + 1, n + 2, n + 3) if sg > 0 else (n + 3, n + 2, n + 1, n))
    v = np.array(v); near = lambda d: [i for i in range(24) if all(v[i][k] * d[k] > .5 - r - 1e-6 for k in range(3) if d[k])]
    from itertools import product
    for d in product((-1, 0, 1), repeat=3):
        z_ = sum(map(abs, d))
        if z_ < 2: continue
        ids = near(d); c = v[ids].mean(0); n = V(*d) / math.sqrt(z_); a = np.cross(n, V(0, 0, 1) if abs(n[2]) < .9 else V(1, 0, 0)); a /= np.linalg.norm(a); b_ = np.cross(n, a); f.append(tuple(i for _, i in sorted((math.atan2((v[i] - c) @ b_, (v[i] - c) @ a), i) for i in ids)))
    return v, np.array(s), f
BV, BS, BF = block(); NV = len(BV)
class Blocks:
    def __init__(s, name, rows, depth, m):
        s.C, s.L, s.row, s.q = [], [], [], []; s.home = []; n = 0; s.sizes = []
        for r, (row, (x, zc, cap)) in enumerate(rows):
            R = 12 if name == "wish" else 13 if len(row["text"]) < 6 else 11; q = cap / R
            for l in row["letters"]:
                lx = (l["x"] + l["w"] / 2 - row["width"] / 2); s.home.append((x + lx * q, 0, zc, q, r, lx, l["ch"])); s.sizes.append(q)
                for c, k in l["cells"]:
                    for y in range(depth): s.C.append((c + .5 - l["w"] / 2, y - (depth - 1) / 2, k + .5 - R / 2)); s.L.append(n); s.row.append(r)
                n += 1
        s.C, s.L, s.row = np.array(s.C, float), np.array(s.L), np.array(s.row); s.n = len(s.C); s.nl = n; s.home = [h for h in s.home]
        s.rnd = rng.random((s.n, 8)); F = [tuple(i * NV + a for a in q) for i in range(s.n) for q in BF]; me = D.meshes.new(name); me.from_pydata(np.zeros((s.n * NV, 3)).tolist(), [], F); me.update(); s.o = put(name, me, m, None, False)
        s.me = me; s.col = me.attributes.new("tint", "FLOAT_COLOR", "POINT"); s.lit = me.attributes.new("lit", "FLOAT", "POINT"); s.vel = me.attributes.new("velocity", "FLOAT_VECTOR", "POINT"); s.o.visible_shadow = True
    def put(s, pos, rot, scale):
        """pos (n,3), rot (n,3,3), scale (n,)"""
        return (np.einsum("nij,vj->nvi", rot, BV) * scale[:, None, None] + pos[:, None]).reshape(-1, 3)
    def show(s, now, nxt):
        s.me.vertices.foreach_set("co", now.astype(np.float32).ravel()); v = (nxt - now) * FPS; v[np.linalg.norm(v, axis=1) > 14] = 0; s.vel.data.foreach_set("vector", v.astype(np.float32).ravel()); s.me.update()
def turn(ax, a):
    """rotation matrices round one axis (0 x, 1 y, 2 z), a (n,)"""
    c, s_, o, i = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a)
    return np.stack({0: [i, o, o, o, c, -s_, o, s_, c], 1: [c, o, s_, o, i, o, -s_, o, c], 2: [c, -s_, o, s_, c, o, o, o, i]}[ax], -1).reshape(-1, 3, 3)
LIT = ["#ff1c12", "#ffa400", "#0fbf3e", "#1767ff", "#c822ff", "#ff5a00", "#00b7c8", "#ff1f7a"]
wm = D.materials.new("wishm"); wm.use_nodes = True; t, b = nodes(wm); a1, a2 = N(t, "ShaderNodeAttribute"), N(t, "ShaderNodeAttribute"); a1.attribute_name, a2.attribute_name = "tint", "lit"; t.links.new(a1.outputs["Color"], b.inputs["Base Color"]); t.links.new(a1.outputs["Color"], b.inputs["Emission Color"]); t.links.new(a2.outputs["Fac"], b.inputs["Emission Strength"])
b.inputs["Roughness"].default_value = .22; b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .25, .10
ym = D.materials.new("yearm"); ym.use_nodes = True; t, b = nodes(ym); a1, a2 = N(t, "ShaderNodeAttribute"), N(t, "ShaderNodeAttribute"); a1.attribute_name, a2.attribute_name = "tint", "lit"; t.links.new(a1.outputs["Color"], b.inputs["Base Color"]); t.links.new(a1.outputs["Color"], b.inputs["Emission Color"]); t.links.new(a2.outputs["Fac"], b.inputs["Emission Strength"]); b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 1, .26
b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .0, .03
wish = Blocks("wish", list(zip(WD["wish"], W["wish_a"])), 3, wm); year = Blocks("year", list(zip(WD["year"], W["year"])), 3, ym)
# second place of the wish: smaller, higher
if len(W["wish_b"]) == 3 and not isinstance(W["wish_b"][0], tuple):
    x, zc, cap = W["wish_b"]; q = cap / 12; full = sum(r["width"] for r in WD["wish"]) + 10 * (len(WD["wish"]) - 1); s0 = [sum(r["width"] + 10 for r in WD["wish"][:i]) for i in range(len(WD["wish"]))]; second = [(x + (s0[h[4]] + WD["wish"][h[4]]["width"] / 2 + h[5] - full / 2) * q, 0, zc, q) for h in wish.home]
else: second = [(W["wish_b"][h[4]][0] + h[5] * W["wish_b"][h[4]][2] / 12, 0, W["wish_b"][h[4]][1], W["wish_b"][h[4]][2] / 12) for h in wish.home]
H1, H2 = np.array([h[:4] for h in wish.home], float), np.array(second); HY = np.array([h[:4] for h in year.home], float)
lc = np.array([lin(LIT[(i * 3 + (0 if i < 5 else 1)) % 8]) for i in range(wish.nl)]); j = (1 + .28 * (wish.rnd[:, 0] - .5))[:, None]; mixc = lc[wish.L] * j
other = np.array([lin(c) for c in LIT])[(wish.rnd[:, 1] * 8).astype(int)]; odd = wish.rnd[:, 2] < .10; mixc[odd] = other[odd]; tint = np.ones((wish.n, 4)); tint[:, :3] = np.clip(mixc, .003, 1) ** 1.18; wish.col.data.foreach_set("color", np.repeat(tint, NV, 0).astype(np.float32).ravel())
# metal: the front is the word's metal, the other sides carry the six bright colours
SIX = np.array([lin(c) for c in ("#e3202a", "#0fa04c", "#1b57f2", "#8a2be2", "#eef0f4", "#ffc21f")]); FRONT = [V(1, .50, .06), V(1, .50, .06), V(1, .50, .06)]; LAST = len(WD["year"]) - 1
num = [lin(c) for c in ("#f01a14", "#ff9a08", "#1f6cff", "#0aa848")]; base = np.array([num[(i - min(k for k in range(year.nl) if year.home[k][4] == LAST)) % 4] if year.home[i][4] == LAST else FRONT[0] for i in range(year.nl)])[year.L]
side = np.zeros((year.n, 6, 4)); side[..., 3] = 1
for k in range(6): side[:, k, :3] = SIX[((year.rnd[:, 3] * 6).astype(int) + k) % 6]
side[:, 2, :3] = base * (1 + .16 * (year.rnd[:, 0:1] - .5)); year.col.data.foreach_set("color", side[:, BS].reshape(-1, 4).clip(0, 1).astype(np.float32).ravel())      # side 2 looks to the camera (-y)
wrank = np.array([h[5] for h in wish.home]); wstart = np.array([1.15 + .15 * sum(1 for q in range(i)) for i in range(wish.nl)]) * K; WD_ = 1.25 * K; hand = V(sx - .55, sy - .12, 1.55)
ystart = np.array([7.75 + (.09 * i if year.home[i][4] < LAST else .09 * i + .25) for i in range(year.nl)]) * K; YD = 1.15 * K; MOVE = 6.7 * K; HIT = float(ystart.max() + YD)
def wish_at(ts_):
    u = np.clip((ts_ - wstart[wish.L] - .45 * wish.rnd[:, 3] * K) / WD_, 0, 1); e = 1 - (1 - u) ** 3; k = E(0, 1, (ts_ - MOVE - .035 * wish.L) / (1.0 * K)); H = H1[wish.L] * (1 - k[:, None]) + H2[wish.L] * k[:, None]; H[:, 1] -= .5 * np.sin(k * math.pi); q = H[:, 3]
    bob = .018 * np.sin(ts_ * 1.6 + wish.L * .55); goal = H[:, :3] + wish.C * q[:, None]; goal[:, 2] += bob * E(0, 1, u); r = wish.rnd; st = hand + (r[:, 4:7] - .5) * V(.5, .5, .5); an = r[:, 7] * 6.28 + e * 7; sw = np.sin(e * math.pi) * (.35 + .9 * r[:, 6]); p = st + (goal - st) * e[:, None]
    p[:, 0] += np.cos(an) * sw * .8; p[:, 1] += np.sin(an) * sw * .6 - .7 * np.sin(e * math.pi); p[:, 2] += np.sin(an * .8 + 1) * sw * .7 + .5 * np.sin(e * math.pi); R = turn(2, (1 - e) * 9 * (r[:, 4] - .3)) @ turn(0, (1 - e) * 9 * (r[:, 5] - .3)); s_ = q * .95 * (.15 + .85 * e) * (u > 0) * np.minimum(1, u * 9 + .0)
    return wish.put(p, R, s_), u
def year_at(ts_):
    u = np.clip((ts_ - ystart[year.L] - .30 * K * (year.C[:, 2] / 13 + .5)) / YD, 0, 1); e = 1 - (1 - u) ** 3; H = HY[year.L]; q = H[:, 3]; goal = H[:, :3] + year.C * q[:, None]; goal[:, 2] += .014 * np.sin(ts_ * 1.5 + year.L * .5 + 2) * e; r = year.rnd; p = goal.copy(); p[:, 2] += (1 - e) * (2.6 + 1.3 * r[:, 4]); p[:, 1] -= .9 * np.sin(e * math.pi) + (1 - e) * 1.2; p[:, 0] += (1 - e) * (r[:, 5] - .5) * 1.6
    a = 2 * math.pi * 2 * (1 - e); w1 = E(0, 1, (ts_ - (HIT + .45 * K) - .045 * (goal[:, 0] - W["year"][0][0] + 3) * 5 * K) / (.9 * K)); w2 = E(0, 1, (ts_ - (HIT + 2.35 * K) - .30 * (goal[:, 2].max() - goal[:, 2]) * K - .05 * r[:, 6]) / (.9 * K)); R = turn(2, a + w1 * 2 * math.pi + .11 * (r[:, 0] - .5)) @ turn(0, w2 * 2 * math.pi + .11 * (r[:, 1] - .5))
    return year.put(p, R, q * .955 * (u > 0) * np.minimum(1, u * 6)), u, w1, w2
# ---------- sparkles that travel with the blocks, snow, fireworks: one mesh of tiny balls each
def ico():
    p = (1 + 5 ** .5) / 2; v = V(*[(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)]) / math.sqrt(1 + p * p)
    return v, [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
IV, IF = ico()
class Dots:
    def __init__(s, name, n, m, col=None):
        s.n = n; me = D.meshes.new(name); me.from_pydata(np.zeros((n * 12, 3)).tolist(), [], [tuple(i * 12 + a for a in f) for i in range(n) for f in IF]); me.update(); s.o = put(name, me, m); s.me = me; s.vel = me.attributes.new("velocity", "FLOAT_VECTOR", "POINT"); s.lit = me.attributes.new("lit", "FLOAT", "POINT"); s.o.visible_shadow = False
        if col is not None: me.attributes.new("tint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.repeat(np.concatenate([col, np.ones((n, 1))], 1), 12, 0).astype(np.float32).ravel())
    def show(s, p, r, v, lit=None):
        s.me.vertices.foreach_set("co", (p[:, None] + IV[None] * r[:, None, None]).astype(np.float32).ravel()); s.vel.data.foreach_set("vector", np.repeat(v, 12, 0).astype(np.float32).ravel())
        if lit is not None: s.lit.data.foreach_set("value", np.repeat(lit, 12).astype(np.float32))
        s.me.update()
def dotmat(name):
    m = D.materials.new(name); m.use_nodes = True; t, b = nodes(m); a1, a2 = N(t, "ShaderNodeAttribute"), N(t, "ShaderNodeAttribute"); a1.attribute_name, a2.attribute_name = "tint", "lit"; b.inputs["Base Color"].default_value = (0, 0, 0, 1); t.links.new(a1.outputs["Color"], b.inputs["Emission Color"]); t.links.new(a2.outputs["Fac"], b.inputs["Emission Strength"]); return m
NS = 3400; sp = rng.random((NS, 8)); sm = mat("flake", "#ffffff", .8, Emission_Color="#cfe0ff", Emission_Strength=.35); snow = Dots("snowfall", NS, sm); BX = (9.0 if LAND else 5.0); BY0 = -dist + .7
def snow_at(t_):
    y = BY0 + (14 + dist) * sp[:, 1] ** 1.0; wd = BX + np.maximum(0, y) * .75; v = .55 + .5 * sp[:, 2]; z_ = 9.5 * ((sp[:, 3] - t_ * v / 9.5) % 1) - .3; x = (sp[:, 0] - .5) * 2 * wd * .62 + .28 * np.sin(t_ * (.6 + sp[:, 4]) + sp[:, 5] * 6.3) + .10 * t_; y = y + .2 * np.cos(t_ * (.5 + sp[:, 6]) + sp[:, 7] * 6.3); return np.stack([x, y, z_], -1)
SR = (.0065 + .0085 * sp[:, 4] ** 2) * np.where(rng.random(NS) < .0, 1, 1)
NM = 520; mr_ = rng.random((NM, 6)); magic = Dots("magic", NM, dotmat("magicm"), np.array([lin(c) for c in ("#ffc24a", "#ffe9b0", "#ff8a3a", "#ffffff")])[(mr_[:, 0] * 4).astype(int)]); mt = .75 * K + mr_[:, 1] * 3.3 * K; goalm = np.stack([(H1[:, 0].min() + mr_[:, 2] * np.ptp(H1[:, 0])), -.5 + mr_[:, 3] * .8, H1[:, 2].min() - .5 + mr_[:, 4] * (np.ptp(H1[:, 2]) + 1.0)], -1)
def magic_at(t_):
    u = (t_ - mt) / (1.5 * K); e = 1 - (1 - np.clip(u, 0, 1)) ** 2.2; an = mr_[:, 5] * 6.28 + e * 8; p = hand + (goalm - hand) * e[:, None]; s_ = np.sin(e * math.pi) * .6; p[:, 0] += np.cos(an) * s_; p[:, 2] += np.sin(an) * s_ * .7 - .25 * np.clip(u, 0, 2) ** 2; p[:, 1] -= .5 * np.sin(e * math.pi); return p, (u > 0) * (u < 1.5) * np.clip(1.5 - u, 0, 1) * (.55 + .45 * np.sin(t_ * 25 + mr_[:, 5] * 40))
BUR = [(HIT + a * K, x if LAND else math.copysign(3.3 + .12 * abs(x), x), 12, z_ if LAND else z_ + 3.6, s_ if LAND else s_ * .8, c) for a, x, z_, s_, c in ((-.15, -7.0, 7.7, 1.7, "#ffc24a"), (.35, 6.6, 7.6, 1.9, "#ff3a5c"), (.95, -6.2, 7.4, 1.8, "#4aa0ff"), (1.5, 1.4, 8.3, 1.7, "#5cff9a"), (2.05, 5.6, 8.4, 1.8, "#ffd98a"), (2.6, -4.8, 8.2, 2.0, "#ff6ae0"), (3.2, 4.4, 8.2, 1.9, "#ffb03a"))]; NP_, TR = 96, 5
fcol = np.concatenate([np.tile(np.where(np.random.default_rng(i).random((NP_, 1)) < .25, 1.0, lin(b_[5])), (TR, 1)) for i, b_ in enumerate(BUR)]); fire = Dots("fireworks", len(fcol), dotmat("firem"), fcol); fd = rng.normal(size=(len(BUR), NP_, 3)); fd /= np.linalg.norm(fd, axis=-1)[..., None]; fd *= rng.uniform(.75, 1.0, (len(BUR), NP_, 1))
flash = []
for t0_, x, y, z_, s_, c in BUR: l = D.lights.new("flash", "POINT"); l.color, l.shadow_soft_size, l.energy = tuple(lin(c)), .5, 0; o = D.objects.new("flash", l); sc.collection.objects.link(o); o.location = (x, y - 1.5, z_); flash.append(l)
def fire_at(t_):
    P_, R_, L_ = [], [], []
    for i, (t0_, x, y, z_, s_, c) in enumerate(BUR):
        for k in range(TR): a = t_ - t0_ - .045 * k; g_ = np.clip(a, 0, 9); P_.append(V(x, y, z_) + fd[i] * s_ * (1 - math.exp(-2.6 * g_)) - V(0, 0, .28 * g_ ** 2)); life = max(0, 1 - g_ / 1.7) * (a > 0); R_.append(np.full(NP_, .036 * (1 - .15 * k) * (life > 0))); L_.append(np.full(NP_, 26 * life ** 1.5 * (.62 ** k)) * (.65 + .35 * np.sin(t_ * 30 + np.arange(NP_) * 1.7)))
    return np.concatenate(P_), np.concatenate(R_), np.concatenate(L_)
# ---------- gifts: the fall that was worked out before
FM, FK, FS = FALL["M"], FALL["kind"], FALL["size"]; gifts = []
for i, k in enumerate(FK): o = D.objects.new("fallen", D.objects[str(k)].data); sc.collection.objects.link(o); o.rotation_mode = "QUATERNION"; gifts.append(o)
for n in [o for o in D.objects if o.name.rstrip("0123456789") in ("gift", "sweet", "cane", "coin")]: n.hide_render = True
q0 = [None] * len(gifts)
for f in range(min(NF, len(FM)) + 1):
    m_ = FM[min(f, len(FM) - 1)]
    for i, o in enumerate(gifts):
        M_ = Matrix(m_[i].tolist()); l, q, _ = M_.decompose()
        if q0[i] is not None and q0[i].dot(q) < 0: q.negate()
        still = f > 2 and f < NF - 1 and np.abs(m_[i] - FM[max(f - 1, 0)][i]).max() < 1e-5
        if not still: key(o, f, location=l, rotation_quaternion=q)
        q0[i] = q
for i, o in enumerate(gifts): o.scale = (float(FS[i]),) * 3
# presents that already lie under the tree
for i, (a, d, k, s) in enumerate(((200, 1.05, 3, 1.2), (232, 1.15, 0, 1.35), (262, 1.2, 5, 1.1), (290, 1.1, 2, 1.25), (318, 1.05, 6, 1.0), (246, 1.65, 7, 1.0))):
    a = math.radians(a); o = D.objects.new("under", D.objects["gift%d" % k].data); sc.collection.objects.link(o); hh = [.30, .22, .36, .18, .30, .26, .30, .22][k] * s / 2; o.location = (tx + d * ts * .9 * math.cos(a), ty + d * ts * .9 * math.sin(a), hh + .02); o.rotation_euler.z = i * 1.3; o.scale = (s,) * 3
# ---------- movement of the people: keys on every second frame
O = D.objects; up_, low_ = O["wave_up"], O["wave_low"]; hip, head = O["santa_body"], O["santa_head"]; lids = [o for o in O if o.name.startswith("santa_lid")]; sh = O["snow_head"]; sticks = [o for o in O if o.name.startswith("stick") and o.type == "EMPTY"]; hx, lx_ = hip.location.copy(), [o.rotation_euler.x for o in lids]; hold = O["hold_up"]
for f in range(0, NF + 2, 2):
    s_ = f / FPS / K; on = E(.35, .9, s_) * (1 - .55 * E(6.0, 6.8, s_) + .55 * E(9.4, 10.2, s_)); w_ = math.sin(s_ * 2 * math.pi * 1.15); laugh = math.sin(s_ * 2 * math.pi * 2.3) * (E(4.2, 4.8, s_) * (1 - E(6.2, 6.8, s_)) + E(10.2, 10.7, s_) * (1 - E(12.6, 13.2, s_)))
    key(low_, f, rotation_euler=(0, on * (.38 * w_ + .06) - (1 - on) * .25, 0)); key(up_, f, rotation_euler=(0, on * .07 * w_ + (1 - on) * -.30, 0)); key(hip, f, location=(hx.x, hx.y, hx.z + .010 * math.sin(s_ * 3.4) + .012 * laugh), rotation_euler=(.012 * laugh, .022 * math.sin(s_ * 2 * math.pi * .575), .03 * math.sin(s_ * 1.3)))
    look = E(1.2, 2.2, s_) * (1 - E(4.0, 5.0, s_)) + E(7.4, 8.2, s_) * (1 - E(9.6, 10.4, s_)); key(head, f, rotation_euler=(-.10 * look + .03 * laugh, .05 * math.sin(s_ * 2 * math.pi * .575 + .6), (.34 if LAND else .22) * look - .10 * (1 - look))); key(hold, f, rotation_euler=(.03 * laugh, 0, .02 * math.sin(s_ * 3.4)))
    key(sh, f, rotation_euler=(-.05 * look, .06 * math.sin(s_ * 2 * math.pi * .575 + 2), -.30 * look + .05 * math.sin(s_ * 1.7)))
    for i, o in enumerate(sticks): key(o, f, rotation_euler=(0, (.10 * math.sin(s_ * 2 * math.pi * .575 + i) + (.22 * math.sin(s_ * 2 * math.pi * 1.15 + 1) * E(5, 5.6, s_) if i == 1 else 0)), 0))
for f in range(NF + 1):
    s_ = f / FPS / K; bl = max([math.exp(-((s_ - a) / .055) ** 2) for a in (.55, 3.35, 5.1, 7.2, 9.15, 11.3, 13.4)])
    for i, o in enumerate(lids): o.rotation_euler.x = lx_[i] + (math.radians(78)) * bl; o.keyframe_insert("rotation_euler", index=0, frame=f)
# ---------- camera
cd = D.cameras.new("cam"); cam = D.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens = W["lens"]; cd.dof.use_dof = True; cd.dof.aperture_fstop = .28 if LAND else .30; long_ = max(W["width"], W["height"]); rest = long_ * W["lens"] / 36
for f in range(0, NF + 2, 2):
    s_ = f / FPS / K; a, b_ = float(E(-1.0, 6.5, s_)), float(E(6.0, 13.5, s_)); d = rest * (1.12 - .10 * a - .02 * b_); x = -.55 + .75 * a + .15 * b_ if LAND else -.20 + .28 * a + .06 * b_; z_ = W["eye"] - .45 + .35 * a + .10 * b_
    key(cam, f, location=(x, -d, z_), rotation_euler=(math.pi / 2, 0, math.atan2(x, d) * .82)); cd.shift_y = (W["mid"] - z_) / long_ * (rest / d); cd.keyframe_insert("shift_y", frame=f); cd.dof.focus_distance = d - .15; cd.dof.keyframe_insert("focus_distance", frame=f)
# ---------- every picture
LM = [D.materials["lamp%d" % k].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"] for k in range(5)]; SL = D.materials["starlight"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; pulse = 1.6 + 2.2 * wish.rnd[:, 1]; phase = wish.rnd[:, 6]
from bpy_extras.object_utils import world_to_camera_view
sparkW, sparkY = np.random.default_rng(5).choice(wish.n, 90, replace=False), np.random.default_rng(6).choice(year.n, 150, replace=False)
def sparks(t_, wp, yp, u, w1, w2):
    """star flashes: where a letter just arrived, and where the turning wave passes over the metal"""
    o = []; c0 = wp.reshape(-1, NV, 3).mean(1); c1 = yp.reshape(-1, NV, 3).mean(1); aw = t_ - (wstart[wish.L] + .45 * wish.rnd[:, 3] * K + WD_)
    for i in sparkW:
        g_ = math.exp(-((aw[i] - .10 - .35 * wish.rnd[i, 5]) / .075) ** 2)
        if g_ > .15: o.append((c0[i], max(.13, g_ * .8), wish.home[wish.L[i]][3], tint[i, :3]))
    for i in sparkY:
        g_ = max(math.exp(-((u[i] - .985) / .02) ** 2) if u[i] < 1 else 0, 1 - abs(2 * w1[i] - 1) * 2.2, 1 - abs(2 * w2[i] - 1) * 2.2, .55 * max(0, math.sin(t_ * 2.1 + i)) ** 40 * (t_ > HIT))
        if g_ > .15: o.append((c1[i], min(1, g_), year.home[year.L[i]][3], base[i]))
    out = []
    for p, g_, q, c_ in o:
        v = world_to_camera_view(sc, cam, Vector(p + V(0, -1.5 * q, 0)))
        if 0 < v.x < 1 and 0 < v.y < 1: out.append([round(v.x, 5), round(1 - v.y, 5), round(float(g_), 3), round(q * 1.7 / W["width"], 5), *[round(float(z_), 3) for z_ in c_]])
    return out
def dress(f):
    t_ = f / FPS; gx_ = -7 + 14 * (((t_ - HIT) / (2.6 * K)) % 1); gleam.location = (gx_, -7.2, 3.4); n1, u = wish_at(t_); n2, _ = wish_at(t_ + 1 / FPS); wish.show(n1, n2); fly = np.exp(-((u - .97) / .10) ** 2) * (u < 1) + np.exp(-np.maximum(0, t_ - wstart[wish.L] - WD_ - .45 * wish.rnd[:, 3] * K) / .35) * (u >= 1); g_ = np.maximum(0, np.sin(2 * math.pi * (t_ / pulse + phase))) ** 3; band_ = np.exp(-(((n1.reshape(-1, NV, 3)[:, 0, 0] - H1[:, 0].min()) / 5 - ((t_ - 4.4 * K) / (1.6 * K)) % 2.2) / .10) ** 2) * (t_ > 4.4 * K)
    lit = np.where(u >= 1, .22 + 1.0 * g_ + .8 * band_, .8) + 1.9 * fly; wish.lit.data.foreach_set("value", np.repeat(lit, NV).astype(np.float32)); D.lights["wishlight"].energy = float(26 * (lit * (u > 0)).mean())
    y1, u, w1, w2 = year_at(t_); y2, *_ = year_at(t_ + 1 / FPS); year.show(y1, y2); year.lit.data.foreach_set("value", np.repeat(.24 + .5 * np.exp(-((u - .98) / .06) ** 2) * (u < 1), NV).astype(np.float32)); D.lights["yearlight"].energy = float(34 * u.mean()); json.dump(sparks(t_, n1, y1, u, w1, w2), open(os.path.join(OUT, "stars_%04d.json" % f), "w"))
    p, p2 = snow_at(t_), snow_at(t_ + 1 / FPS); v = (p2 - p) * FPS; v[np.abs(v[:, 2]) > 5] = 0; snow.show(p, SR, v); m1, r1 = magic_at(t_); m2, _ = magic_at(t_ + 1 / FPS); magic.show(m1, .013 * np.sqrt(np.clip(r1, 0, 1)), (m2 - m1) * FPS, 14 * r1); p, r, l = fire_at(t_); p2, *_ = fire_at(t_ + 1 / FPS); fire.show(p, r, (p2 - p) * FPS, l)
    for L_, (t0_, *_) in zip(flash, BUR): a = t_ - t0_; L_.energy = 2600 * math.exp(-a * 3.2) if a > 0 else 0
    on = [float(E(.10 + .16 * k, .35 + .16 * k, t_ / K)) for k in range(5)]
    for k, s in enumerate(LM): s.default_value = on[k] * (3.1 + 2.0 * math.sin(2 * math.pi * (t_ * .62 + k / 5)))
    SL.default_value = float(E(.7, 1.1, t_ / K)) * (.55 + .12 * math.sin(t_ * 4))
# ---------- renderer
r = sc.render; r.engine = "CYCLES"; GPU = in_blender.use_gpu(sc); c = sc.cycles
c.samples = int(os.environ.get("SPP", 40)); c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = GPU; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 5, 2, 3, 3; c.sample_clamp_indirect, c.sample_clamp_direct = 4, 0; c.caustics_reflective = c.caustics_refractive = False; c.blur_glossy = .5; c.use_light_tree = True; c.seed = 0; c.use_animated_seed = True
r.use_persistent_data = bool(os.environ.get("KEEP")); r.use_motion_blur = not os.environ.get("NOBLUR"); r.motion_blur_shutter = .45; r.fps = FPS; r.resolution_x, r.resolution_y = T["size"]; r.resolution_percentage = int(os.environ.get("SCALE", 100)); r.image_settings.file_format = "PNG"; r.image_settings.compression = 20; sc.view_settings.view_transform = os.environ.get("VIEW", "Khronos PBR Neutral"); sc.view_settings.exposure = float(os.environ.get("EXPO", T.get("exposure", 0)))
if os.environ.get("FAST", "1") == "1":                                      # fewer bounces and no light soaking into snow: hardly seen, twice as quick
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.adaptive_threshold, c.adaptive_min_samples = 3, 1, 2, 2, .06, 6
    for m in D.materials:
        if m.use_nodes and m.node_tree.nodes.get("Principled BSDF") and m.name not in ("skin", "rosy"): m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0
if not T.get("studio"):                                                    # no background: the village, the road and the sky are not seen, they only give light
    in_blender.no_background(sc)
    def unseen(o):
        o.visible_camera = False
        for c_ in o.children: unseen(c_)
    for o in D.objects:
        if o.name.split(".")[0].rstrip("0123456789") in ("forest", "house", "roofbulbs", "post", "ground"): unseen(o)
    if T["settings"].get("snow") is False: snow.o.hide_render = True
# shining small things are seen, but the lamps do the lighting: far quicker and without grain
for m in D.materials:
    if m.name.split(".")[0] in ("wishm", "yearm", "magicm", "firem", "flake", "roofbulb", "starlight", "gleamm", "spark", "flame", "lampglass", "card", "card2") or m.name.startswith("lamp") or (m.name.startswith("house") and m.name.endswith("g")): m.cycles.emission_sampling = "NONE"
os.makedirs(OUT, exist_ok=True); a = A[4] if len(A) > 4 else "0:%d:1" % NF; frames = [int(x) for x in a.split(",")] if ":" not in a else list(range(*[int(x) for x in a.split(":")])); print("ready", len(D.objects), "objects,", wish.n, "+", year.n, "blocks, last block lands at %.2f s" % HIT, round(time.time() - t00, 1), "s", flush=True)
for f in frames:
    p = os.path.join(OUT, "f_%04d.png" % f)
    if os.path.exists(p) and os.path.getsize(p) > 1000 and not os.environ.get("AGAIN"): continue
    t1 = time.time(); sc.frame_set(f); dress(f); r.filepath = p[:-4] + "_new.png"; bpy.ops.render.render(write_still=True); os.replace(r.filepath, p); print("frame", f, round(time.time() - t1, 1), flush=True)
