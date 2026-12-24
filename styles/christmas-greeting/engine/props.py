"""The Christmas tree, gifts, sweets, houses, lamps and the snowy ground."""
from kit import *
rng0 = np.random.default_rng(2027)

def hidden(name):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); bpy.context.view_layer.layer_collection.children[name].exclude = True; return c

def twig(name, coll, green, brown, needles, L=1.0, seed=0, snow=.45):
    """one fir branch of length 1 along +x, needles as thin blades; snow lies on what looks up"""
    rng = np.random.default_rng(seed); v, f = [], []
    arms = [(V(0, 0, 0), V(1, 0, 0), 1.0)] + [(V(x, 0, 0), V(math.cos(a), s * math.sin(a), -.05) , (1 - x) * .62 + .10) for x in np.linspace(.12, .86, 8) for s, a in ((1, rng.uniform(.65, .95)), (-1, rng.uniform(.65, .95)))]
    tot = sum(l for *_, l in arms)
    for o, d, l in arms:
        n = int(needles * l / tot); d = d / np.linalg.norm(d)
        t = np.sort(rng.random(n)) * l; a = rng.uniform(0, 2 * math.pi, n); up = V(0, 0, 1); s1 = np.cross(d, up); s1 /= np.linalg.norm(s1); s2 = np.cross(s1, d)
        out = np.cos(a)[:, None] * s1 + np.sin(a)[:, None] * s2 * .75; di = out * .8 + d * .75 + rng.normal(0, .12, (n, 3)); di /= np.linalg.norm(di, axis=1)[:, None]
        ln = rng.uniform(.075, .125, n) * (1 - .35 * t / l); p = o + t[:, None] * d; w = np.cross(di, rng.normal(0, 1, (n, 3))); w /= np.linalg.norm(w, axis=1)[:, None]; w *= .0055
        for k in range(n):
            b = len(v); q = p[k] + di[k] * ln[k]; m = p[k] + di[k] * ln[k] * .55; v += [p[k] - w[k] * .5, p[k] + w[k] * .5, m + w[k], q, m - w[k]]; f.append((b, b + 1, b + 2, b + 3, b + 4))
    o = mesh(name, v, f, green, coll, smooth=False); st = []
    for a, d, l in arms: d = d / np.linalg.norm(d); st.append((a, a + d * l * .96))
    bv, bf = [], []
    for a, b in st:
        d = (b - a) / np.linalg.norm(b - a); x = np.cross(d, V(0, 0, 1)); x /= np.linalg.norm(x); y = np.cross(d, x); k0 = len(bv)
        for p, r in ((a, .012), (b, .004)): bv += [p + r * (x * math.cos(t) + y * math.sin(t)) for t in (0, 2.1, 4.2)]
        bf += [(k0, k0 + 1, k0 + 4, k0 + 3), (k0 + 1, k0 + 2, k0 + 5, k0 + 4), (k0 + 2, k0, k0 + 3, k0 + 5)]
    s = mesh(name + "_wood", bv, bf, brown, coll, smooth=False); s.parent = o
    # clumps of snow lying along the branch
    if snow:
        sm = bpy.data.materials.get("snowlump") or mat("snowlump", "#f2f7ff", .65, Subsurface_Weight=.3, Subsurface_Scale=.03); pts = []
        for a, b in st[:1] + [x for x in st[1:] if rng.random() < snow]:
            d = b - a; pts += [(a + d * t + V(0, 0, .035), .030 + .022 * rng.random()) for t in np.linspace(.3, .92, max(2, int(np.linalg.norm(d) * 9)))]
        P0 = np.array([p for p, _ in pts])
        def lump(p):
            d = np.full(p.shape[:-1], 9.0)
            for c, r in pts: d = join(.03, d, egg(p, c, (r * 1.3, r * 1.2, r * .62)))
            return d
        q = clay(name + "_snow", lump, P0.min(0) - .09, P0.max(0) + .09, .016, sm, coll); q.parent = o
    return o

def scatter(name, coll_src, parts, M, coll=None):
    """places copies: parts = objects to copy together, M = list of 4x4 matrices. All geometry is shared."""
    out = []
    for i, m in enumerate(M):
        for p in parts:
            o = bpy.data.objects.new(name, p.data); (coll or bpy.context.scene.collection).objects.link(o); o.matrix_world = m; out.append(o)
    return out

def fir(name, height, radius, twigs, tiers, seed, coll=None, trunk=None):
    """a fir of copied branches; returns the branch ends for the ornaments"""
    rng = np.random.default_rng(seed); M = [[] for _ in twigs]; ends = []
    for i in range(tiers):
        k = i / (tiers - 1); z = height * (.10 + .86 * k); r = radius * (1 - k) ** .85 + .06 * height * (1 - k) * .3 + .05; n = max(5, int(15 * (1 - k) ** .7 + 4))
        for j in range(n):
            a = 2 * math.pi * (j + .5 * (i % 2) + rng.uniform(-.2, .2)) / n; L = r * rng.uniform(.88, 1.08); tilt = math.radians(-16 + 44 * k + rng.uniform(-5, 5))
            m = Matrix.Translation((0, 0, z + rng.uniform(-.02, .02) * height)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(-tilt, 4, "Y") @ Matrix.Rotation(rng.uniform(-.3, .3), 4, "X") @ Matrix.Diagonal((L, L * 1.05, L, 1)); M[rng.integers(len(twigs))].append(m); ends.append((np.array(m @ Vector((.93, 0, 0))), a, k))
    obs = []
    for t, ms in zip(twigs, M): obs += scatter(name, None, [t] + list(t.children), ms, coll)
    if trunk: o = lathe(name + "_trunk", [(.045 * height * .6, 0), (.04 * height * .6, .1 * height), (.004, height * .97)], trunk, coll, 16); obs.append(o)
    return obs, ends

def needlemat(name, a, b, snow):
    m = mat(name, a, .55); t, bs = nodes(m); i = N(t, "ShaderNodeObjectInfo"); x = N(t, "ShaderNodeMix", data_type="RGBA"); x.inputs["A"].default_value, x.inputs["B"].default_value = (*lin(a), 1), (*lin(b), 1); t.links.new(i.outputs["Random"], x.inputs["Factor"])
    c = N(t, "ShaderNodeTexCoord"); q = N(t, "ShaderNodeTexNoise"); q.inputs["Scale"].default_value = 7; t.links.new(c.outputs["Object"], q.inputs["Vector"])
    r = N(t, "ShaderNodeMapRange"); r.inputs[1].default_value, r.inputs[2].default_value = .62 - .25 * snow, .72; t.links.new(q.outputs[0], r.inputs[0]); y = N(t, "ShaderNodeMix", data_type="RGBA"); y.inputs["B"].default_value = (.86, .92, 1, 1)
    t.links.new(r.outputs[0], y.inputs["Factor"]); t.links.new(x.outputs["Result"], y.inputs["A"]); t.links.new(y.outputs["Result"], bs.inputs["Base Color"]); return m

def star(coll=None, R=.17, r=.075, d=.05):
    v, f = [(0, -d, 0), (0, d, 0)], []
    for k in range(10): a = math.pi / 2 + k * math.pi / 5; q = R if k % 2 == 0 else r; v.append((q * math.cos(a), 0, q * math.sin(a)))
    for k in range(10): a, b = 2 + k, 2 + (k + 1) % 10; f += [(0, a, b), (1, b, a)]
    m = glow("starlight", "#ffb52e", .55); m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1; m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .15; return mesh("treestar", v, f, m, coll, smooth=False)

BALLS = ("#c8101e", "#e8a81c", "#1c57c9", "#0e8f57", "#b9308f", "#d9dfe8")
LAMPS = ("#ff9a12", "#ff1a10", "#1470ff", "#10d050", "#ff28b8")
def tree(height=3.5, radius=1.12, needles=900):
    src = hidden("twigs"); g = needlemat("needle", "#0b3d1f", "#14572c", .25); br = mat("wood", "#3a2416", .9); tw = [twig("tw%d" % k, src, g, br, needles, seed=k, snow=.35) for k in range(4)]
    root = empty("tree"); obs, ends = fir("fir", height, radius, tw, 23, 5, trunk=br); rng = np.random.default_rng(9)
    for o in obs: o.parent = root
    st = star(); st.location = (0, 0, height * 1.03); st.parent = root
    # glass balls hang from branch ends
    b0 = lathe("ball", [(math.sin(a), math.cos(a)) for a in np.linspace(0, math.pi, 25)], None, src, 32); cap = lathe("cap", [(0, .16), (.2, .16), (.22, .12), (.22, -.06)], mat("capm", "#e8c15a", .25, 1), src, 16)
    cols = [mat("glass%d" % k, c, .06 if k % 2 == 0 else .22, .85, Coat_Weight=1, Coat_Roughness=.03) for k, c in enumerate(BALLS)]; datas = []
    for c in cols: d = b0.data.copy(); d.materials.clear(); d.materials.append(c); datas.append(d)
    pick = [e for e in ends if e[2] < .93]; rng.shuffle(pick)
    for i, (p, a, k) in enumerate(pick[:96]):
        r = rng.uniform(.045, .068) * (1.15 - .45 * k); o = bpy.data.objects.new("bauble", datas[i % len(datas)]); bpy.context.scene.collection.objects.link(o); o.scale = (r,) * 3; q = p * V(.99, .99, 1) - V(0, 0, r * 1.15); o.location = q; o.parent = root
        c = bpy.data.objects.new("cap", cap.data); bpy.context.scene.collection.objects.link(c); c.scale = (r,) * 3; c.location = q + V(0, 0, r * .98); c.parent = root
    # a string of small lights winding round, five colours, each with its own twinkle group
    bulb = lathe("bulb", [(0, -.022), (.007, -.018), (.011, -.004), (.009, .008), (.005, .014), (0, .015)], None, src, 10); groups = []
    for k, c in enumerate(LAMPS): m = glow("lamp%d" % k, c, 4.5); d = bulb.data.copy(); d.materials.clear(); d.materials.append(m); groups.append((d, m))
    turns, n = 9.5, 330; wire = []
    for i in range(n):
        k = i / n; a = k * turns * 2 * math.pi; z = height * (.10 + .84 * k); r = radius * (1 - k) ** .85 * .93 + .06; p = V(r * math.cos(a), r * math.sin(a), z + .03 * math.sin(a * 5)); wire.append(p + V(0, 0, .016))
        o = bpy.data.objects.new("bulb", groups[i % 5][0]); bpy.context.scene.collection.objects.link(o); o.location = p; o.rotation_euler = (rng.uniform(-.6, .6), rng.uniform(-.6, .6), 0); o.scale = (1.25,) * 3; o.parent = root
    w = tube("wire", wire, .0025, mat("wirem", "#0a2212", .6), n=5); w.parent = root
    # golden beads
    bead = lathe("bead", [(.013 * math.sin(a), .013 * math.cos(a)) for a in np.linspace(0, math.pi, 9)], mat("beadm", "#ffce5e", .12, 1), src, 12); turns, n = 5.5, 620
    for i in range(n):
        k = i / n; a = -k * turns * 2 * math.pi + 1; z = height * (.13 + .80 * k) - .035 * abs(math.sin(a * 3.5)); r = radius * (1 - k) ** .85 * .97 + .07; o = bpy.data.objects.new("bead", bead.data); bpy.context.scene.collection.objects.link(o); o.location = (r * math.cos(a), r * math.sin(a), z); o.parent = root
    return dict(root=root, lamps=[m for _, m in groups], star=st, twigs=tw, wood=br)

# ---------- gifts and sweets
PAPER = (("#b80f1c", "#ffd36b", "plain"), ("#0d6b3a", "#f4f0e6", "dots"), ("#f3ece0", "#c4121f", "stripes"), ("#143f9c", "#e9eef7", "stars"), ("#d99a1c", "#a30d18", "plain"), ("#6d2a9c", "#ffd36b", "dots"), ("#0f8f8a", "#fff1d0", "stripes"), ("#c42a78", "#fff0f4", "plain"))
def papermat(k):
    a, b, how = PAPER[k % len(PAPER)]; m = mat("paper%d" % k, a, .32, .15, Coat_Weight=.5, Coat_Roughness=.15)
    if how == "plain": return m
    t, bs = nodes(m); c = N(t, "ShaderNodeTexCoord"); x = N(t, "ShaderNodeMix", data_type="RGBA"); x.inputs["A"].default_value, x.inputs["B"].default_value = (*lin(a), 1), (*lin(b), 1)
    if how == "stripes":
        w = N(t, "ShaderNodeTexWave", bands_direction="DIAGONAL"); w.inputs["Scale"].default_value = 2.6; r = N(t, "ShaderNodeMapRange"); r.inputs[1].default_value, r.inputs[2].default_value = .60, .64; t.links.new(c.outputs["Object"], w.inputs["Vector"]); t.links.new(w.outputs[1], r.inputs[0]); t.links.new(r.outputs[0], x.inputs["Factor"])
    else:
        w = N(t, "ShaderNodeTexVoronoi"); w.inputs["Scale"].default_value = 13; w.inputs["Randomness"].default_value = .0 if how == "dots" else .55; r = N(t, "ShaderNodeMapRange"); r.inputs[1].default_value, r.inputs[2].default_value = .27, .24; t.links.new(c.outputs["Object"], w.inputs["Vector"]); t.links.new(w.outputs["Distance"], r.inputs[0]); t.links.new(r.outputs[0], x.inputs["Factor"])
    t.links.new(x.outputs["Result"], bs.inputs["Base Color"]); return m

def gift(k, size, name="gift"):
    """box with lid, ribbon and a full bow, all joined in one mesh; origin in the middle"""
    a, b, h = (s / 2 for s in size); pm = papermat(k); rm = mat("ribbon%d" % k, PAPER[k % len(PAPER)][1], .25, .35, Coat_Weight=.6, Sheen_Weight=.3); step = min(size) / 22; w = .11 * min(size[0], size[1])
    lo, hi = V(-a, -b, -h) - .03, V(a, b, h) + .03
    bx = clay(name, lambda p: box(p, (0, 0, 0), (a, b, h), .012), lo, hi, step, pm); lid = clay("lid", lambda p: box(p, (0, 0, h * .80), (a * 1.045, b * 1.045, h * .20), .012), lo - .02, hi + .02, step, pm)
    rb = clay("rib", lambda p: np.maximum(box(p, (0, 0, h * .0), (a * 1.075, b * 1.075, h * 1.03), .014), np.minimum(np.abs(p[..., 0]), np.abs(p[..., 1])) - w), lo - .03, hi + .03, step * .8, rm)
    s = min(size[0], size[1]) * .42; pts, parts = [], [bx, lid, rb]
    for q in range(6):
        t = q * math.pi / 3 + .2; L = s * (1 if q % 2 == 0 else .82); loop = []
        for u in np.linspace(0, 1, 13): e = math.sin(u * math.pi); loop.append(V(L * e * math.cos(t) , L * e * math.sin(t), h * 1.03 + s * (.10 + .62 * math.sin(u * math.pi * .5 if u < .5 else math.pi * .5 - (u - .5) * math.pi * .72) ** 1.3 * (u > .02))))
        loop = np.array(loop); side = V(-math.sin(t), math.cos(t), 0) * s * .24; v = np.concatenate([loop - side * np.sin(np.linspace(.25, math.pi - .25, 13))[:, None], loop + side * np.sin(np.linspace(.25, math.pi - .25, 13))[:, None]]); parts.append(mesh("bow", v, [(i, i + 1, i + 14, i + 13) for i in range(12)], rm))
    parts.append(clay("knot", lambda p: egg(p, (0, 0, h * 1.03 + s * .13), (s * .22, s * .22, s * .17)), V(-s, -s, h) * .4 + V(0, 0, h * .55), V(s, s, 0) * .4 + V(0, 0, h * 1.03 + s * .5), s / 14, rm))
    return fuse(parts, name)

def fuse(parts, name):
    bpy.context.view_layer.update()
    with bpy.context.temp_override(active_object=parts[0], object=parts[0], selected_objects=parts, selected_editable_objects=parts): bpy.ops.object.join()
    parts[0].name = name; return parts[0]

def sweet(k):
    """a wrapped chocolate: round middle, twisted ends"""
    c = ("#d9141f", "#f0b429", "#1f9e58", "#7a35c9", "#e55b13", "#1d6fd6")[k % 6]; m = mat("foil%d" % k, c, .2, .9, Coat_Weight=.6); bump(m, 26, .5, .006, "ShaderNodeTexVoronoi")
    prof = [(0, -.115), (.050, -.112), (.042, -.090), (.012, -.066), (.028, -.052), (.041, -.028), (.045, 0), (.041, .028), (.028, .052), (.012, .066), (.042, .090), (.050, .112), (0, .115)]; o = lathe("sweet", prof, m, n=26)
    v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); a = np.arctan2(v[:, 1], v[:, 0]); e = np.clip((np.abs(v[:, 2]) - .06) / .05, 0, 1); f = 1 + .28 * e * np.sin(a * 9); v[:, :2] *= f[:, None]; v = v[:, [2, 1, 0]]; o.data.vertices.foreach_set("co", v.ravel()); o.data.update(); return o
def cane():
    m = mat("cane", "#ffffff", .15, 0, Coat_Weight=1); t, b = nodes(m); a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = "u"; f = N(t, "ShaderNodeMath", operation="PINGPONG"); f.inputs[1].default_value = 1; r = N(t, "ShaderNodeMapRange"); r.inputs[1].default_value, r.inputs[2].default_value = .47, .53; x = N(t, "ShaderNodeMix", data_type="RGBA"); x.inputs["A"].default_value, x.inputs["B"].default_value = (.93, .92, .9, 1), (*lin("#c40d18"), 1)
    t.links.new(a.outputs["Fac"], f.inputs[0]); t.links.new(f.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], x.inputs["Factor"]); t.links.new(x.outputs["Result"], b.inputs["Base Color"])
    p = [(-.045, 0, z) for z in np.linspace(-.13, .08, 16)] + [(-.045 * math.cos(q), 0, .08 + .045 * math.sin(q)) for q in np.linspace(.2, math.pi, 12)] + [(.045, 0, .055)]; o = tube("cane", p, .0135, m, n=14); n = len(p); u = np.array([i / n * 13 + k / 14 * 2 for i in range(n) for k in range(14)], np.float32); o.data.attributes.new("u", "FLOAT", "POINT").data.foreach_set("value", u); return o
def coin():
    m = mat("coin", "#f5b52a", .2, 1); return lathe("coin", [(0, .010), (.040, .010), (.043, .014), (.050, .014), (.052, .008), (.052, -.008), (.050, -.014), (.043, -.014), (.040, -.010), (0, -.010)], m, n=40)

# ---------- village
def house(name, w, d, h, wall, seed, warm="#ffb45a"):
    rng = np.random.default_rng(seed); wm = bump(mat(name + "w", wall, .85), 14, .4, .02); tr = mat(name + "t", "#e9e2d4", .7); wood = bump(mat(name + "d", "#4b2a18", .7), 20, .5, .01); lit = glow(name + "g", warm, 5.0); sn = bpy.data.materials.get("roofsnow") or bump(mat("roofsnow", "#eef4ff", .7, Subsurface_Weight=.2, Subsurface_Scale=.1), 6, .5, .05)
    P = []; r = h * .72; a, b = w / 2, d / 2; P.append(mesh(name, [(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0), (-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h), (0, -b, h + r), (0, b, h + r)], [(0, 1, 5, 8, 4), (2, 3, 7, 9, 6), (1, 2, 6, 5), (3, 0, 4, 7)], wm, smooth=False))
    sl = math.atan2(r, a); Lr = math.hypot(r, a)
    P.append(clay(name + "roof", lambda p: join(.10, *[box((p - V(s * (a / 2 + .06), 0, h + r / 2)) @ np.array([[math.cos(sl), 0, -s * math.sin(sl)], [0, 1, 0], [s * math.sin(sl), 0, math.cos(sl)]]).T, (0, 0, .07), (Lr / 2 + .16, b + .20, .055), .05) for s in (1, -1)]) + .02 * wob(p, 3.4, seed), (-a - .5, -b - .45, h - .35), (a + .5, b + .45, h + r + .4), .045, sn))
    def win(x, z, ww, hh, y=-b):
        P.append(mesh("lit", [(x - ww, y - .012, z - hh), (x + ww, y - .012, z - hh), (x + ww, y - .012, z + hh), (x - ww, y - .012, z + hh)], [(0, 1, 2, 3)], lit, smooth=False))
        for c, s in (((x, z - hh), (ww + .05, .03)), ((x, z + hh), (ww + .05, .03)), ((x - ww, z), (.03, hh)), ((x + ww, z), (.03, hh)), ((x, z), (.014, hh)), ((x, z), (ww, .014))): P.append(cube(tr, (c[0], y - .02, c[1]), (s[0], .022, s[1])))
        P.append(clay("sill", lambda p: egg(p, (x, y - .05, z - hh + .045), (ww + .06, .06, .035)), (x - ww - .1, y - .13, z - hh - .02), (x + ww + .1, y + .03, z - hh + .11), .02, sn))
    win(-w * .27, h * .55, w * .10, h * .19); win(w * .27, h * .55, w * .10, h * .19); win(0, h + r * .38, w * .07, h * .13); P.append(cube(wood, (0, -b - .02, h * .33), (w * .085, .03, h * .33))); P.append(cube(tr, (0, -b - .015, h * .67), (w * .11, .03, .03)))
    P.append(cube(wm, (w * .28, b * .2, h + r * .72), (.12, .12, r * .42))); P.append(clay("chs", lambda p: egg(p, (w * .28, b * .2, h + r * 1.15), (.17, .17, .07)), (w * .28 - .22, b * .2 - .22, h + r * 1.15 - .1), (w * .28 + .22, b * .2 + .22, h + r * 1.15 + .1), .025, sn))
    return fuse(P, name)
def cube(m, c, s):
    v = [(c[0] + x * s[0], c[1] + y * s[1], c[2] + z * s[2]) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]; return mesh("cube", v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, smooth=False)
def streetlamp(name="post", h=2.5):
    iron = mat("iron", "#15171c", .4, .7); g = glow("flame", "#ffbe6a", 16); sn = bpy.data.materials["roofsnow"]
    P = [lathe(name, [(0, 0), (.11, 0), (.10, .06), (.05, .16), (.032, .3), (.026, h * .82), (.045, h * .84), (.03, h * .86), (.085, h * .875), (0, h * .876)], iron, n=20), lathe("cage", [(.085, h * .875), (.115, h * .99), (.135, h), (.05, h * 1.06), (0, h * 1.075)], iron, n=6, smooth=False)]
    fl = lathe("fl", [(0, h * .89), (.055, h * .895), (.075, h * .97), (0, h * .985)], g, n=16); P[1].data.materials.clear(); gl = mat("lampglass", "#ffd9a0", .1, Transmission_Weight=.9); gl.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, .62, .25, 1); gl.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.5; P[1].data.materials.append(gl)
    P += [fl, lathe("top", [(.14, h * .998), (.15, h * 1.005), (.05, h * 1.07), (0, h * 1.10)], iron, n=6, smooth=False), clay("ls", lambda p: egg(p, (0, 0, h * 1.055), (.14, .14, .06)), (-.18, -.18, h * 1.0), (.18, .18, h * 1.12), .02, sn)]; return fuse(P, name)

def weld(name, obs, coll=None):
    """many small things with one material become one mesh; much quicker to render"""
    bpy.context.view_layer.update(); V_, F_, k = [], [], 0
    for o in obs:
        d = o.data; v = np.empty(len(d.vertices) * 3); d.vertices.foreach_get("co", v); M = np.array(o.matrix_world); V_.append(v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); F_ += [tuple(i + k for i in p.vertices) for p in d.polygons]; k += len(d.vertices)
    m, par = obs[0].data.materials[0], obs[0].parent; n = mesh(name, np.concatenate(V_), F_, m, coll); 
    for o in obs: bpy.data.objects.remove(o)
    if par: attach(n, par)
    return n
