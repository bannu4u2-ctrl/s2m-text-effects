"""Fur words on a wall: thick letters covered with real hair. Every lock is a chain of points with weight, stiffness and air drag, so the fur lags, swings and settles when a letter pops up, and bends when the wind passes.
Called by build.py: blender -b --factory-startup -P film.py -- spec.json OUT_DIR 40,130      environment: SPP (samples), HAIR (hairs of a big letter)"""
import bpy, sys, os, math, time, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.environ["S2M_CORE"]]; sys.dont_write_bytecode = True
bpy.ops.wm.read_factory_settings(use_empty=True)
from kit import *
from mathutils.bvhtree import BVHTree
import in_blender
A = sys.argv[sys.argv.index("--") + 1:]; T_ = json.load(open(A[0], encoding="utf8")); ROWS = T_["rows"]; STUDIO = T_["studio"]; FONT = bpy.data.fonts.load(T_["font"], check_existing=True); OUT = os.path.abspath(A[1]); os.makedirs(OUT, exist_ok=True); FPS, NF = 30, round(T_["seconds"] * 30); HAIR0 = int(os.environ.get("HAIR", 28000)); S = 7; sc = bpy.context.scene; C = sc.collection; rng = np.random.default_rng(4); WALL = .27
E = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
def outline(g, q):
    """a letter of the font, or a traced syllable, as a flat curve; q = 1: capitals are .87 high"""
    if "ch" in g:
        cu = bpy.data.curves.new("letter", "FONT"); cu.body = g["ch"]; cu.font = FONT; cu.align_x = "CENTER"; cu.size = FSIZE * q; return cu
    cu = bpy.data.curves.new("letter", "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"
    for c in g["shape"]:
        s = cu.splines.new("POLY"); s.points.add(len(c) - 1); s.use_cyclic_u = True
        for p, (x, y) in zip(s.points, c): p.co = (x * q, y * q, 0, 1)
    return cu
def width(g):
    ob = bpy.data.objects.new("w", outline(g, 1)); C.objects.link(ob); bpy.context.view_layer.update(); d = ob.dimensions.copy(); cu = ob.data; bpy.data.objects.remove(ob); bpy.data.curves.remove(cu); return d
FSIZE = 1.75; FSIZE = 1.75 * .87 / max(width(dict(ch="H")).y, .1); hairs = lambda cap: float(np.interp(cap, (.3, .6), (.34, 1)))      # every font: capitals of the same height
class Letter:
    def __init__(s, gl, i, cap, col, go):
        s.go = go; q_ = cap / .87; HAIR = int(HAIR0 * MANY * hairs(cap)); LOCK = max(260, HAIR // 24)
        cu = outline(gl, q_); ch = "letter"; cu.extrude = .12 * q_; cu.bevel_depth = .06 * q_; cu.bevel_resolution = 4; cu.offset = -.062 * q_; o = bpy.data.objects.new(ch, cu); C.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); co = np.stack([co[:, 0] - (co[:, 0].max() + co[:, 0].min()) / 2, -co[:, 2], co[:, 1] - (cap / 2 if "ch" in gl else 0)], 1); me.vertices.foreach_set("co", co.ravel()); me.update(); s.w = np.ptp(co[:, 0]); s.h = np.ptp(co[:, 2]); s.i = i; s.q = q_
        me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3); a, b, c = co[T[:, 0]], co[T[:, 1]], co[T[:, 2]]; n = np.cross(b - a, c - a); ar = np.linalg.norm(n, axis=1); n /= ar[:, None] + 1e-12
        cen = (a + b + c) / 3; ar = ar * np.where(n[:, 1] > .7, .05, 1.0)                  # few hairs behind, where nobody looks
        t = rng.choice(len(T), HAIR, p=ar / ar.sum()); u, v = rng.random(HAIR), rng.random(HAIR); q = u + v > 1; u[q], v[q] = 1 - u[q], 1 - v[q]; root = a[t] + (b - a)[t] * u[:, None] + (c - a)[t] * v[:, None]; nr = n[t]; nt = n[t]
        # normals rounded near the edges, so the fur opens like on a cushion
        k = np.array([0, .05 * q_, 0]); out = (root - k) / q_; out[:, 1] *= 2.2; out[:, 0] *= .8; out /= np.linalg.norm(out, axis=1)[:, None]; nr = nr + .35 * out + rng.normal(0, .10, nr.shape); nr /= np.linalg.norm(nr, axis=1)[:, None]
        flow = np.stack([wob(root / q_, 2.3, 1 + i), .25 * wob(root / q_, 2.0, 7 + i), -.35 + .75 * wob(root / q_, 2.1, 4 + i)], 1); flow -= nr * (flow * nr).sum(1)[:, None]
        side = np.clip(1 - np.abs(nt[:, 1]) * 1.3, 0, 1)          # hairs on the sides make the outline: shorter, so every letter can be read
        g = rng.choice(HAIR, LOCK, replace=False); near = np.empty(HAIR, int)
        for z in range(0, HAIR, 4000): dd = ((root[z:z + 4000, None] - root[g][None]) ** 2).sum(-1) + .02 * q_ * q_ * (1 - nt[z:z + 4000] @ nt[g].T); near[z:z + 4000] = np.argmin(dd, 1)
        bv = BVHTree.FromPolygons([tuple(p) for p in co], [tuple(map(int, p)) for p in T]); free = np.array([(lambda h: h[3] if h[0] is not None else 9)(bv.ray_cast(Vector(root[j] + nt[j] * .004 * q_), Vector(nt[j]))) for j in g])[near] / q_     # room to the next wall: inside A, R, O the fur is short
        # front hairs close to an edge must not lean over a hole
        L = T_["hair"] * q_ * np.minimum((.195 - .070 * side) * rng.uniform(.62, 1.12, HAIR) * (1 + .22 * wob(root / q_, 3.1, 9)), np.maximum(.045, .30 * free) * rng.uniform(.8, 1.1, HAIR)); x = np.linspace(0, 1, S)[None, :, None]; d0 = nr * .86 + .42 * flow
        rest = L[:, None, None] * (x * d0[:, None] + .62 * x ** 2 * flow[:, None]) 
        ph = rng.uniform(0, 6.28, (HAIR, 1, 3)); curl = L[:, None, None] * .10 * x ** 1.4 * np.sin(ph + x * rng.uniform(3, 7, (HAIR, 1, 1)))
        s.root, s.g, s.near = root, g, near; s.R0 = rest[g]; s.gr = root[g]; s.gn = nr[g]; s.seg = np.linalg.norm(np.diff(s.R0, axis=1), axis=2)
        s.detail = rest + curl - s.R0[near]; s.pull = (x ** 1.4) * rng.uniform(.30, .72, (HAIR, 1, 1)); s.off = (root - root[g][near])[:, None]; s.P = s.V = None
        dk = mat("skin%d" % i, col[0], .8); me.materials.append(dk); s.body = bpy.data.objects.new("body%d" % i, me); C.objects.link(s.body)
        m = furmat("fur%d" % i, "#ffffff", .5); t_, b_ = nodes(m); hi = N(t_, "ShaderNodeHairInfo"); r = N(t_, "ShaderNodeValToRGB"); e = r.color_ramp.elements; c0, c1 = (lin(z) for z in col); e[0].position, e[0].color = .0, (*(c0 * .55), 1); e[1].position, e[1].color = 1, (*c1, 1); q = e.new(.45); q.color = (*(c0 * .9 + c1 * .1), 1); hs = N(t_, "ShaderNodeHueSaturation"); mr = N(t_, "ShaderNodeMapRange"); mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = .72, 1.22; mh = N(t_, "ShaderNodeMapRange"); mh.inputs["To Min"].default_value, mh.inputs["To Max"].default_value = .485, .515
        t_.links.new(hi.outputs["Intercept"], r.inputs["Fac"]); t_.links.new(r.outputs["Color"], hs.inputs["Color"]); t_.links.new(hi.outputs["Random"], mr.inputs["Value"]); t_.links.new(mr.outputs["Result"], hs.inputs["Value"]); t_.links.new(hi.outputs["Random"], mh.inputs["Value"]); t_.links.new(mh.outputs["Result"], hs.inputs["Hue"]); t_.links.new(hs.outputs["Color"], b_.inputs["Base Color"]); b_.inputs["Sheen Weight"].default_value = .25
        h = bpy.data.hair_curves.new("fur%d" % i); h.add_curves([S] * HAIR); h.materials.append(m); rad = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); rad.data.foreach_set("value", np.tile(.0023 * q_ ** .7 * np.array([1, 1, .95, .86, .70, .46, .16]), HAIR).astype(np.float32)); s.fur = bpy.data.objects.new("fur%d" % i, h); C.objects.link(s.fur)
    def pose(s, t):
        """a letter pops up: it grows with a springy overshoot and a small twist, then rests"""
        u = max(0, t - s.go); c = max(.001, 1 - math.exp(-6.2 * u) * math.cos(10.5 * u)); w = math.exp(-3.4 * u); a = (-1) ** s.i * .55 * w * math.cos(7 * u); b = .7 * w * math.cos(6 * u)
        R = np.array(Matrix.Rotation(a, 3, "Y") @ Matrix.Rotation(b, 3, "Z")); return R, V(s.x, -.9 * w * abs(math.cos(5 * u)), s.z), c
    def step(s, t, dt, wind):
        """one small time step for all locks"""
        R, p, c = s.pose(t)
        if t < s.go: s.P = None; s.R, s.p, s.c = R, p, 0; return
        root = s.gr @ R.T * c + p; n = s.gn @ R.T; goal = root[:, None] + s.R0 @ R.T * c
        if s.P is None: s.P = goal.copy(); s.V = np.zeros_like(goal)
        x = np.linspace(0, 1, S)[None, :, None]; k = 330 * (1 - .80 * x); seg = s.seg * c              # stiff at the root, soft at the tip
        a = k * (goal - s.P) - 7.5 * (s.V - wind(s.P, t)) + V(0, 0, -5.5) * s.q; s.V += a * dt; q = s.P + s.V * dt; q[:, 0] = root
        def hold(q):
            for j in range(1, S): d = q[:, j] - q[:, j - 1]; l = np.linalg.norm(d, axis=1)[:, None] + 1e-9; q[:, j] = q[:, j - 1] + d / l * seg[:, j - 1:j]        # a hair does not stretch
        hold(q); dep = ((q - root[:, None]) * n[:, None]).sum(-1, keepdims=True); q += n[:, None] * np.maximum(0, .035 * s.q * c * x - dep); q[..., 1] = np.minimum(q[..., 1], WALL - .012); hold(q)   # not into the letter, not into the wall
        s.V = (q - s.P) / dt; v = np.linalg.norm(s.V, axis=2, keepdims=True); s.V *= np.minimum(1, 14 / (v + 1e-9)); s.P = q; s.R, s.p, s.c = R, p, c
    def show(s):
        s.fur.hide_render = s.body.hide_render = s.c < .02
        if s.c < .02: return
        c = s.c; g = s.P - (s.gr @ s.R.T * c + s.p)[:, None]; lock = g[s.near]; de = s.detail @ s.R.T * c; q = (s.root @ s.R.T * c + s.p)[:, None] + lock + de; q -= (s.off @ s.R.T * c + de * .6) * s.pull; q[..., 1] = np.minimum(q[..., 1], WALL - .004)
        s.fur.data.attributes["position"].data.foreach_set("vector", q.astype(np.float32).ravel()); s.fur.data.update_tag(); M = Matrix.Identity(4); [M.__setitem__(j, (*(s.R[j] * c), s.p[j])) for j in range(3)]; s.body.matrix_world = M
t0 = time.time()
WID = [[width(g).x if g else .62 for g in r["glyphs"]] for r in ROWS]; GAP = .40; full = T_["wide"]; need = [sum(w) + GAP * (len(w) - 1) for w in WID]; big = full / max(n for n, r in zip(need, ROWS) if not r["small"])
def heights(big): caps = [.87 * (full / n if r["small"] else big) for n, r in zip(need, ROWS)]; return caps, sum(caps) + .60 * big * (len(caps) - 1)
while heights(big)[1] > T_["high"]: big *= .98
caps, tall = heights(big); z = tall / 2; LT = []; n_ = 0; MANY = min(1, 600000 / sum(HAIR0 * hairs(c) * sum(g is not None for g in r["glyphs"]) for c, r in zip(caps, ROWS)))      # a small graphics card holds about 600 000 hairs
for k, r_ in enumerate(ROWS):
    q = min(caps[k] / .87, full / need[k]); x = -need[k] * q / 2; z -= caps[k] / 2
    for i, g in enumerate(r_["glyphs"]):
        if g: l = Letter(g, n_, caps[k], g["hair"], g["go"]); l.x, l.z = x + WID[k][i] * q / 2, z; LT.append(l); n_ += 1
        x += (WID[k][i] + GAP) * q
    z -= caps[k] / 2 + .60 * big
tot = full; print("letters ready", len(LT), round(time.time() - t0, 1), "s, heights", [round(c, 2) for c in caps], "total", round(tall, 2), flush=True)
def wind(P, t):
    """a soft gust that walks from left to right, with little whirls"""
    g = sum(E(0, .5, u) * (1 - E(1.7, 2.9, u)) for u in [t - g0 - (P[..., 0] + tot / 2) * .10 for g0 in T_["gusts"]]); w = np.empty_like(P); f = 4.2 * g * (.75 + .35 * np.sin(6.5 * t - 2.1 * P[..., 0] + 1.3 * P[..., 2])); w[..., 0] = f; w[..., 1] = 1.1 * g * np.sin(5 * t + 3 * P[..., 2] - P[..., 0]); w[..., 2] = 1.6 * g * np.sin(4.2 * t - 3 * P[..., 0]) + .15 * np.sin(1.7 * t + P[..., 0]); return w
mesh("wall", [(-30, WALL, -20), (30, WALL, -20), (30, WALL, 20), (-30, WALL, 20)], [(0, 1, 2, 3)], mat("wall", T_["wall"], .62)).visible_camera = STUDIO      # without background it only gives its soft light back
def soft(name, loc, aim, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = power; l.color = col; o = bpy.data.objects.new(name, l); C.objects.link(o); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
soft("key", (-6.5, -7.5, 8.0), (0, 0, 0), (2.6, 2.6), 2300, (1, .96, .90)); soft("fill", (9, -9, 1), (0, 0, 0), (6, 6), 520, (.88, .86, 1)); soft("rim", (3.5, -1.6, 8.5), (0, 0, 0), (9, 1.0), 620, (1, .93, 1))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.72, .62, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .38
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); C.objects.link(cam); sc.camera = cam; cd.lens = 55; cd.dof.use_dof = True; cd.dof.aperture_fstop = 4.5
r = sc.render; r.engine = "CYCLES"; GPU = in_blender.use_gpu(sc); c = sc.cycles; c.samples = int(os.environ.get("SPP", 28)); c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = GPU; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.sample_clamp_indirect = 3; sc.cycles_curves.shape = "RIBBONS"
r.resolution_x, r.resolution_y = T_["size"]; r.resolution_percentage = int(os.environ.get("SCALE", 100)); r.fps = FPS; r.use_persistent_data = bool(os.environ.get("KEEP")); sc.view_settings.view_transform = "Khronos PBR Neutral"; r.image_settings.file_format = "PNG"
if not STUDIO: in_blender.no_background(sc)
fr = A[2] if len(A) > 2 else "0:%d:1" % NF; DRY = fr == "dry"; want = [0] if DRY else list(range(*map(int, fr.split(":")))) if ":" in fr else list(map(int, fr.split(","))); SUB = 6; dt = 1 / FPS / SUB; big = 0
for f in range(NF if DRY else max(want) + 1):
    for k in range(SUB): [l.step((f + (k + 1) / SUB) / FPS, dt, wind) for l in LT]
    if DRY:
        UP = [l for l in LT if l.P is not None]; big = max([big] + [np.abs(np.linalg.norm(np.diff(l.P, axis=1), axis=2) / (l.seg * l.c) - 1).max() for l in UP if l.c > .1]); bad = any(not np.isfinite(l.P).all() for l in UP)
        if f % 30 == 0 or bad: print("f", f, "tip away from rest %.3f" % np.mean([np.linalg.norm(l.P[:, -1] - (l.gr @ l.R.T * l.c + l.p) - l.R0[:, -1] @ l.R.T * l.c, axis=1).mean() / l.q for l in UP] or [0]), "broken" if bad else "", round(time.time() - t0, 1), flush=True)
        continue
    q = os.path.join(OUT, "f_%04d.png" % f)
    if f not in want or (os.path.exists(q) and not os.environ.get("AGAIN")): continue
    s_ = time.time(); [l.show() for l in LT]; k = f / (NF - 1); a = math.radians(6 - 11 * k); R = 16.0 - .8 * E(0, 1, k); cam.location = (R * math.sin(a), -R * math.cos(a), .9 - .6 * k); aim = Vector((0, 0, 0)); cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler(); cd.dof.focus_distance = (aim - cam.location).length - .2
    r.filepath = os.path.join(OUT, "new.png"); bpy.ops.render.render(write_still=True); os.replace(r.filepath, q); print("frame", f, round(time.time() - s_, 1), flush=True)
if DRY: print("longest stretch %.4f" % big)
