"""Small modelling kit for headless Blender: smooth clay shapes from distance fields, fur, materials."""
import bpy, math, numpy as np, openvdb
from mathutils import Matrix, Vector

def lin(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)

# ---------- distance fields: P is (...,3)
V = lambda *a: np.array(a, float)
def ball(p, c, r): return np.linalg.norm(p - V(*c), axis=-1) - r
def egg(p, c, r):
    q = (p - V(*c)) / V(*r); k = np.linalg.norm(q, axis=-1); g = np.linalg.norm(q / V(*r), axis=-1)
    return k * (k - 1) / np.maximum(g, 1e-6)
def limb(p, a, b, ra, rb):
    a, b = V(*a), V(*b); d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
def ring(p, c, R, r, axis=(0, 0, 1), squash=1.0):
    n = V(*axis) / np.linalg.norm(axis); q = p - V(*c); h = q @ n; w = np.linalg.norm(q - h[..., None] * n, axis=-1)
    return np.hypot(w - R, h / squash) - r
def box(p, c, s, r=.02):
    q = np.abs(p - V(*c)) - V(*s) + r; return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def join(k, *d):
    o = d[0]
    for e in d[1:]:
        h = np.clip(.5 + .5 * (e - o) / k, 0, 1); o = e * (1 - h) + o * h - k * h * (1 - h)
    return o
def cut(k, a, b): return -join(k, -a, b)
def chain(p, pts, radii, k=.03): return join(k, *[limb(p, pts[i], pts[i + 1], radii[i], radii[i + 1]) for i in range(len(pts) - 1)])

def wob(p, f, s=0):
    """cheap smooth noise, about -1..1"""
    x, y, z = p[..., 0] * f + s, p[..., 1] * f + 1.7 * s, p[..., 2] * f - s
    return (np.sin(x * 1.3 + 2.1 * np.sin(y * .7 + s)) + np.sin(y * 1.7 + 1.9 * np.sin(z * .9)) + np.sin(z * 1.5 + 2.3 * np.sin(x * .8))) / 3

def clay(name, f, lo, hi, step, mat, coll=None, smooth=True, adapt=0.0):
    """a mesh from a distance field"""
    lo, hi = V(*lo), V(*hi); n = np.ceil((hi - lo) / step).astype(int) + 1
    d = np.empty(n, np.float32)
    ys, zs = lo[1] + np.arange(n[1]) * step, lo[2] + np.arange(n[2]) * step
    for a in range(0, n[0], 24):
        xs = lo[0] + np.arange(a, min(a + 24, n[0])) * step
        d[a:a + 24] = f(np.stack(np.meshgrid(xs, ys, zs, indexing="ij"), -1))
    band = 3 * step; g = openvdb.FloatGrid(band); g.copyFromArray(np.clip(d, -band, band), tolerance=0)
    pts, tri, quad = g.convertToPolygons(0.0, adapt)
    faces = [tuple(q[::-1]) for q in quad.tolist()] + [tuple(q[::-1]) for q in tri.tolist()]
    me = bpy.data.meshes.new(name); me.from_pydata((pts * step + lo).tolist(), [], faces); me.update()
    return put(name, me, mat, coll, smooth)

def put(name, me, mat=None, coll=None, smooth=True):
    o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o)
    if mat: me.materials.append(mat)
    if smooth: me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    return o

def mesh(name, v, f, mat=None, coll=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in v], [], [tuple(x) for x in f]); me.update(); return put(name, me, mat, coll, smooth)

def lathe(name, prof, mat, coll=None, n=48, smooth=True):
    """a turned shape round the z axis; prof = [(radius, height)...]"""
    v, f = [], []; m = len(prof)
    for i in range(n):
        a = 2 * math.pi * i / n; v += [(r * math.cos(a), r * math.sin(a), z) for r, z in prof]
    for i in range(n):
        for j in range(m - 1):
            a, b = i * m + j, (i + 1) % n * m + j; f.append((a, b, b + 1, a + 1))
    return mesh(name, v, f, mat, coll, smooth)

def tube(name, pts, r, mat, coll=None, n=10, closed=False):
    """a round string through points; r a number or one per point"""
    pts = np.array(pts, float); m = len(pts); r = np.broadcast_to(r, m)
    T = np.roll(pts, -1, 0) - np.roll(pts, 1, 0) if closed else np.gradient(pts, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    up = V(0, 0, 1) if abs(T[0][2]) < .9 else V(1, 0, 0); N = np.cross(T[0], up); N /= np.linalg.norm(N); v = []
    for i in range(m):
        N = N - T[i] * (N @ T[i]); N /= np.linalg.norm(N) + 1e-9; B = np.cross(T[i], N)
        v += [pts[i] + r[i] * (math.cos(2 * math.pi * k / n) * N + math.sin(2 * math.pi * k / n) * B) for k in range(n)]
    f = [(i * n + k, i * n + (k + 1) % n, (i + 1) % m * n + (k + 1) % n, (i + 1) % m * n + k) for i in range(m if closed else m - 1) for k in range(n)]
    if not closed: f += [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]
    return mesh(name, v, f, mat, coll)

# ---------- materials
def mat(name, col="#ffffff", rough=.5, metal=0, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(col), 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    for a, v in k.items():
        s = b.inputs[a.replace("_", " ")]; s.default_value = (*lin(v), 1) if isinstance(v, str) else v
    return m
def nodes(m): return m.node_tree, m.node_tree.nodes["Principled BSDF"]
def N(t, kind, **k):
    n = t.nodes.new(kind)
    for a, v in k.items(): setattr(n, a, v)
    return n
def bump(m, scale=40, strength=.3, dist=.01, kind="ShaderNodeTexNoise", detail=6):
    t, b = nodes(m); x = N(t, kind); x.inputs["Scale"].default_value = scale
    if "Detail" in x.inputs: x.inputs["Detail"].default_value = detail
    c = N(t, "ShaderNodeTexCoord"); t.links.new(c.outputs["Object"], x.inputs["Vector"])
    u = N(t, "ShaderNodeBump"); u.inputs["Strength"].default_value, u.inputs["Distance"].default_value = strength, dist
    t.links.new(x.outputs[0], u.inputs["Height"]); t.links.new(u.outputs[0], b.inputs["Normal"]); return m
def glow(name, col, power):
    m = bpy.data.materials.new(name); m.use_nodes = True; t, b = nodes(m)
    b.inputs["Base Color"].default_value = (*lin(col), 1); b.inputs["Emission Color"].default_value = (*lin(col), 1); b.inputs["Emission Strength"].default_value = power; return m

# ---------- fur: real hair curves standing on a surface
def fur(name, ob, count, length, radius, mat, comb=(0, 0, 0), curl=.25, seed=1, keep=None, clump=0, seg=5, taper=.25, coll=None, lift=1.0):
    rng = np.random.default_rng(seed); me = ob.data; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); nr = np.empty(len(co) * 3); me.vertices.foreach_get("normal", nr); nr = nr.reshape(-1, 3)
    A, B, C = co[T[:, 0]], co[T[:, 1]], co[T[:, 2]]; area = np.linalg.norm(np.cross(B - A, C - A), axis=1)
    if keep is not None: area = area * keep((A + B + C) / 3, (nr[T[:, 0]] + nr[T[:, 1]] + nr[T[:, 2]]) / 3)
    t = rng.choice(len(T), count, p=area / area.sum()); u, v = rng.random(count), rng.random(count); s = u + v > 1; u[s], v[s] = 1 - u[s], 1 - v[s]
    w = np.stack([1 - u - v, u, v], 1)[..., None]; root = (np.stack([A[t], B[t], C[t]], 1) * w).sum(1); n = (np.stack([nr[T[t, k]] for k in range(3)], 1) * w).sum(1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    L = (length(root) if callable(length) else length) * rng.uniform(.65, 1.15, count)[:, None]
    c = comb(root) if callable(comb) else np.broadcast_to(V(*comb), root.shape); d0 = n * lift + rng.normal(0, .18, n.shape); c = c - n * np.minimum((c * n).sum(1), 0)[:, None]; side = rng.normal(0, 1, n.shape); x = np.linspace(0, 1, seg)[None, :, None]
    P = root[:, None] - n[:, None] * .004 + L[:, None] * (x * d0[:, None] + x ** 1.6 * c[:, None] + curl * x ** 1.5 * np.stack([np.sin(side[:, 0:1] * 3 + x[0, :, 0] * 4), np.cos(side[:, 1:2] * 3 + x[0, :, 0] * 3.3), np.sin(side[:, 2:3] * 3 + x[0, :, 0] * 3.7)], -1))
    P += n[:, None] * (np.linalg.norm(c, axis=1)[:, None, None] * L[:, None] * .10 * x ** 2)          # never into the surface that bulges below
    if clump:                                                 # locks: tips lean to the nearest guide
        g = rng.choice(count, max(1, count // clump), replace=False); near = np.empty(count, int)
        for a in range(0, count, 4000): near[a:a + 4000] = g[np.argmin(((root[a:a + 4000, None] - root[g][None]) ** 2).sum(-1), 1)]
        P += (P[near] - P) * (x ** 1.3) * .75
    h = bpy.data.hair_curves.new(name); h.add_curves([seg] * count); h.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel())
    r = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); r.data.foreach_set("value", np.tile(radius * np.linspace(1, taper, seg), count).astype(np.float32))
    h.materials.append(mat); o = bpy.data.objects.new(name, h); (coll or bpy.context.scene.collection).objects.link(o); o.parent = ob; return o

def furmat(name, col, rough=.45, glowk=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*lin(col), 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = .3; b.inputs["Sheen Weight"].default_value = .4; return m

def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); o.location = loc; o.parent = parent; return o
def attach(o, parent):
    """keeps its place, moves with the parent"""
    bpy.context.view_layer.update(); o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted(); return o
