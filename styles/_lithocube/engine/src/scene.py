# 3D studio title: solid gradient letters that turn into lithophane cubes glowing like fireflies.
# blender -b --factory-startup -P intro3d.py -- <outdir> [frame,frame,...]
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
ONLY = [int(x) for x in argv[1].split(",")] if len(argv) > 1 else None
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clock
import moves
import letters as letters16
import fx
import json
SRC = os.path.dirname(os.path.abspath(__file__))
FULL = json.load(open(os.environ["TITLE"], encoding="utf-8"))
FONT, SHAPES, PARAMS, LOOK = FULL["font"], FULL.get("shapes", {}), FULL.get("params", {}), FULL.get("look", "contrast")
RES = FULL["size"]
PITCH = 0.066                     # cube size
LAYERS = 6
DEPTH = LAYERS * PITCH             # letters are five true cubes deep

def lin(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

TITLE = FULL["lines"]
ROWS = len(TITLE)
KIND, MOVE = clock.KIND, clock.MOVE                       # light: 0 fireflies, 1 lightning, 2 water. MOVE: how the letters travel
TOP, BOTTOM = "#ffffff", "#f1f1f4"

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
font = bpy.data.fonts.load(FONT)

def link(obj):
    sc.collection.objects.link(obj)
    return obj

def text_curve(name, body, size, extrude, bevel, track=1.0):
    if body in SHAPES:                                     # traced outline: scripts the font engine cannot shape
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions, cu.fill_mode = "2D", "BOTH"
        for loop in SHAPES[body]:
            sp = cu.splines.new("POLY")
            sp.points.add(len(loop) - 1)
            sp.points.foreach_set("co", [c for x, y in loop for c in (x * size, y * size, 0, 1)])
            sp.use_cyclic_u = True
    else:
        cu = bpy.data.curves.new(name, "FONT")
        cu.body, cu.font, cu.size = body, font, size
        cu.space_character = track
        cu.align_x = "CENTER"
    cu.extrude, cu.bevel_depth, cu.bevel_resolution = extrude, bevel, 3
    return link(bpy.data.objects.new(name, cu))

def flat_mesh(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    co = np.array([v.co[:] for v in me.vertices])
    return me, co

def node(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        setattr(n, k, v)
    return n

wipe_nodes = []

def solid_material(name, top, bottom, z0, z1, along=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.surface_render_method = "DITHERED"
    nt = m.node_tree
    nt.nodes.clear()
    geo = node(nt, "ShaderNodeNewGeometry")
    sep = node(nt, "ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    mr = node(nt, "ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = z0, z1
    if along is None:
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    else:                                                  # left (top colour) to right (bottom colour), in the word's own space
        tc = node(nt, "ShaderNodeTexCoord")
        so = node(nt, "ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], so.inputs[0])
        nt.links.new(so.outputs["X"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = along[1], along[0]
    ramp = node(nt, "ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*lin(bottom), 1)
    ramp.color_ramp.elements[1].color = (*lin(top), 1)
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    if False:                             # three stops: green (left), cream, warm yellow (right)
        ramp.color_ramp.elements[0].color = (*lin(bottom), 1)
        ramp.color_ramp.elements[1].color = (*lin(top), 1)
        ramp.color_ramp.elements.new(0.45).color = (*lin("#fff0b8"), 1)
    bsdf = node(nt, "ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Metallic"].default_value = 0.15
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.32
    # everything left of the wipe position has already turned into cubes
    wipe = node(nt, "ShaderNodeValue")
    wipe.outputs[0].default_value = -100
    wipe_nodes.append(wipe)
    gt = node(nt, "ShaderNodeMath", operation="GREATER_THAN")
    nt.links.new(sep.outputs["X"], gt.inputs[0])
    nt.links.new(wipe.outputs[0], gt.inputs[1])
    clear = node(nt, "ShaderNodeBsdfTransparent")
    mix = node(nt, "ShaderNodeMixShader")
    nt.links.new(gt.outputs[0], mix.inputs["Fac"])
    nt.links.new(clear.outputs[0], mix.inputs[1])
    nt.links.new(bsdf.outputs[0], mix.inputs[2])
    out = node(nt, "ShaderNodeOutputMaterial")
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m

def cube_template():
    """One cell: bulged front face (toward -Y), straight sides, flat back. Unit size. Returns verts, faces, bulge."""
    n = 6
    g = np.linspace(-1, 1, n + 1)
    h = 0.93                                            # small gap between neighbours
    V, B, F = [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            u, v = g[i], g[j]
            rc = min((u ** 4 + v ** 4) ** 0.25, 1.0)
            b = math.sqrt(max(1 - 0.92 * rc ** 2.4, 0.04))
            V.append((0.5 * h * u, -0.5 - 0.30 * b, 0.5 * h * v))
            B.append(b)
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            F.append((a, a + 1, a + n + 2, a + n + 1))
    ring = ([i for i in range(n + 1)] + [j * (n + 1) + n for j in range(1, n + 1)]
            + [n * (n + 1) + i for i in range(n - 1, -1, -1)] + [j * (n + 1) for j in range(n - 1, 0, -1)])
    start = len(V)
    for k in ring:
        V.append((V[k][0], 0.5, V[k][2]))
        B.append(0.30)
    L = len(ring)
    for q in range(L):
        F.append((ring[(q + 1) % L], ring[q], start + q, start + (q + 1) % L))
    F.append(tuple(range(start, start + L)))
    return np.array(V), F, np.array(B)

# ---------------- words: editorial lockup ----------------
WIDTH = [float(l["width"]) for l in TITLE]
TRACK = [(1.06, 1.07, 1.10)[k] for k in KIND]
LEFT = ROWS == 3 and WIDTH[0] >= WIDTH[2] - 0.8 and WIDTH[0] - WIDTH[1] > 1.0           # room for the line beside the middle row
FINAL_X = [-(WIDTH[0] - WIDTH[1]) / 2 if LEFT and j == 1 else 0.0 for j in range(ROWS)]

def measured(j):
    o = text_curve("m", TITLE[j]["text"], 1.0, 0, 0, TRACK[j])
    me, co = flat_mesh(o)
    k = WIDTH[j] / (co[:, 0].max() - co[:, 0].min())
    out = (k, co[:, 1].min() * k, co[:, 1].max() * k, (co[:, 0].max() + co[:, 0].min()) / 2 * k)
    bpy.data.objects.remove(o)
    return out

def pieces(me, co):
    """letters of a flat text: connected pieces, with dots and signs above or below joined to their letter. Returns one number per polygon."""
    parent = list(range(len(co)))
    def root(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for p in me.polygons:
        for q in p.vertices[1:]:
            parent[root(q)] = root(p.vertices[0])
    roots = np.array([root(a) for a in range(len(co))])
    used = sorted({root(p.vertices[0]) for p in me.polygons})
    span = {r_: [co[roots == r_, 0].min(), co[roots == r_, 0].max()] for r_ in used}
    group = {r_: r_ for r_ in used}
    for a in sorted(used, key=lambda r_: span[r_][0] - span[r_][1]):          # widest first
        for b in used:
            if group[b] == b and group[a] == a and a != b and span[b][1] - span[b][0] <= span[a][1] - span[a][0]:
                shared = min(span[a][1], span[b][1]) - max(span[a][0], span[b][0])
                if shared > 0.6 * (span[b][1] - span[b][0]):
                    group = {k: (a if g == b else g) for k, g in group.items()}
    order = sorted(set(group.values()), key=lambda g: np.mean([co[v_, 0] for v_ in range(len(co)) if roots[v_] in group and group[roots[v_]] == g]))
    return [order.index(group[root(p.vertices[0])]) for p in me.polygons], len(order)

def letters_by_place(body, j, k, me, co, poly_letter, count):
    """how many letters each word has, from where the words stand in the line; counting pieces fails with rough or broken letter shapes"""
    wide = []
    for w_ in body.split():
        o = text_curve("m", w_, k, 0, 0, TRACK[j])
        c_ = flat_mesh(o)[1]
        wide.append(float(np.ptp(c_[:, 0])))
        bpy.data.objects.remove(o)
    if len(wide) == 1:
        return [count]
    left_ = float(co[:, 0].min())
    space = (float(np.ptp(co[:, 0])) - sum(wide)) / (len(wide) - 1)
    ends = left_ + np.cumsum(wide) + space * (np.arange(len(wide)) + 0.5)        # the middle of the space after each word
    lo, hi = np.full(count, np.inf), np.full(count, -np.inf)
    for p, n_ in zip(me.polygons, poly_letter):
        x_ = co[list(p.vertices), 0]
        lo[n_], hi[n_] = min(lo[n_], x_.min()), max(hi[n_], x_.max())
    word = np.maximum.accumulate(np.searchsorted(ends[:-1], (lo + hi) / 2))
    return [int((word == i).sum()) for i in range(len(wide))]

sizes = [measured(j) for j in range(ROWS)]
heights = [y1 - y0 for _, y0, y1, _ in sizes]
big = max(1.0, float(np.mean(heights)) / 1.15)
z = 0.75
base = [0.0] * ROWS
for j in reversed(range(ROWS)):
    base[j] = z - sizes[j][1]
    z += heights[j] + (0.0 if j == 0 else (0.42 if j == ROWS - 1 else 0.34) * big)
block_mid = (0.75 + z) / 2
BLOCK = z - 0.75
ASPECT = RES[0] / RES[1]
ZOOM = max(1.0, BLOCK / (0.66 * 12.96 / ASPECT))            # step back when the title is tall for this frame
W_PITCH = [max((0.050, 0.056, 0.050)[k], h / 21) for k, h in zip(KIND, heights)]
W_COUNTS = [[] for _ in TITLE]
COUNTS = []

tv, tf, tb = cube_template()
centres, cols, patches = [], [], []
DIRS = [((0, -1, 0), (1, 0, 0), (0, 0, 1), (0, 0, -1)), ((0, 1, 0), (0, 0, 1), (1, 0, 0), (0, 0, 1)),
        ((-1, 0, 0), (0, 0, 1), (0, 1, 0), (-1, 0, 0)), ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)),
        ((0, 0, 1), (1, 0, 0), (0, 1, 0), (0, 1, 0)), ((0, 0, -1), (0, 1, 0), (1, 0, 0), (0, -1, 0))]
voxel_word, word_info, voxel_letter = [], [], []
LETTER_BASE = []
for idx, body in enumerate(l["text"] for l in TITLE):
    top, bot = TOP, BOTTOM
    k, y0, y1, xc = sizes[idx]
    zb = base[idx]
    P = W_PITCH[idx]
    D = LAYERS * P
    flat = text_curve("m", body, k, 0, 0, TRACK[idx])
    me, co = flat_mesh(flat)
    tree = BVHTree.FromPolygons([Vector(v) for v in co], [list(p.vertices) for p in me.polygons])
    bpy.data.objects.remove(flat)
    poly_letter, count = pieces(me, co)
    W_COUNTS[idx] = letters_by_place(body, idx, k, me, co, poly_letter, count)
    print("letters:", body, W_COUNTS[idx], flush=True)
    LETTER_BASE.append(sum(COUNTS))
    COUNTS.append(count)
    cell_letter = {}
    ctop, cbot = lin(top), lin(bot)
    cells = {}
    for iy, y in enumerate(np.arange(y0 + P / 2, y1, P)):
        for ix, x in enumerate(np.arange(co[:, 0].min() + P / 2, co[:, 0].max(), P)):
            hits = sum(tree.ray_cast(Vector((x + dx * P, y + dy * P, 1)), Vector((0, 0, -1)))[0] is not None
                       for dx, dy in ((0, 0), (.3, .3), (-.3, .3), (.3, -.3), (-.3, -.3)))
            if hits >= 3:
                for dx, dy in ((0, 0), (.3, .3), (-.3, .3), (.3, -.3), (-.3, -.3)):
                    hit = tree.ray_cast(Vector((x + dx * P, y + dy * P, 1)), Vector((0, 0, -1)))
                    if hit[0] is not None:
                        cell_letter[(ix, iy)] = poly_letter[hit[2]]
                        break
                cells[(ix, iy)] = (x - xc, zb + y, (y - y0) / (y1 - y0))
    for (ix, iy), (x, zz, f) in cells.items():
        for ly in range(LAYERS):
            exposed = [d for d, (_, _, _, (sx, sy, sk)) in enumerate(DIRS)
                       if not (0 <= ly + sk < LAYERS and cell_letter.get((ix + sx, iy + sy)) == cell_letter[(ix, iy)])]
            if exposed:
                patches += [(len(centres), d) for d in exposed]
                centres.append((x, -D / 2 + (ly + 0.5) * P, zz))
                cols.append(cbot * (1 - f) + ctop * f)
                voxel_letter.append(LETTER_BASE[idx] + cell_letter[(ix, iy)])
                voxel_word.append(idx)
    word_info.append(dict(centre=np.array([0.0, 0.0, zb + (y0 + y1) / 2]), pitch=P, width=WIDTH[idx],
                          final_x=FINAL_X[idx], origin=np.array([-xc, 0.0, zb]), height=y1 - y0))
    solid = text_curve("s_%d" % idx, body, k, D / 2, 0.25 * P, TRACK[idx])
    word_info[idx]["solid"] = solid
    solid.rotation_euler.x = math.radians(90)
    solid.location = (-xc, 0, zb)
    solid.data.materials.append(solid_material("solid_" + body, top, bot, zb + y0, zb + y1,
                                              None if KIND[idx] == 0 else (xc - WIDTH[idx] / 2, xc + WIDTH[idx] / 2)))

C = np.array(centres)
letters16.configure(COUNTS, MOVE)
COL = np.array(cols)
N = len(C)
print("cubes:", N)

rng = np.random.default_rng(11)
COL = np.clip(COL * rng.uniform(0.88, 1.12, (N, 1)), 0, 1)
n = 4
g = np.linspace(-1, 1, n + 1)
rim = math.sqrt(1 - 0.92)
tile = [(u, v, math.sqrt(max(1 - 0.92 * min((u ** 4 + v ** 4) ** 0.25, 1.0) ** 2.4, 0.04))) for v in g for u in g]
quads = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i)
         for j in range(n) for i in range(n)]
nv = len(tile)
shapes = np.array([[(np.array(N_) * (0.5 + 0.24 * (b - rim)) + np.array(T1) * 0.5 * u + np.array(T2) * 0.5 * v) * PITCH
                    for u, v, b in tile] for N_, T1, T2, _ in DIRS])
tb = np.array([b for _, _, b in tile])
pv = np.array([p[0] for p in patches])                   # voxel of each tile
pd = np.array([p[1] for p in patches])                   # direction of each tile
NP = len(patches)
vw = np.array(voxel_word)
pw = vw[pv]                                              # row of each tile
pk = np.array(KIND)[pw]                                  # effect of each tile
vpitch = np.array([w["pitch"] for w in word_info])[pw] / PITCH
shape_t = shapes[pd] * vpitch[:, None, None]
print("tiles:", NP)
verts0 = (C[pv][:, None, :] + shape_t).reshape(-1, 3)
faces = [tuple(i * nv + a for a in q) for i in range(NP) for q in quads]
cme = bpy.data.meshes.new("cubes")
cme.from_pydata(verts0.tolist(), [], faces)
cme.update()
emi = cme.color_attributes.new("emi", "FLOAT_COLOR", "POINT")
alb = cme.color_attributes.new("alb", "FLOAT_COLOR", "POINT")
albv = np.ones((NP * nv, 4), np.float32)
albv[:, :3] = np.repeat(COL[pv] * np.array([0.62, 0.46, 0.74])[pk][:, None], nv, 0)
alb.data.foreach_set("color", albv.ravel())
cubes = link(bpy.data.objects.new("cubes", cme))

m = bpy.data.materials.new("litho")
m.use_nodes = True
nt = m.node_tree
bsdf = nt.nodes["Principled BSDF"]
for name, sock in (("alb", "Base Color"), ("emi", "Emission Color")):
    at = node(nt, "ShaderNodeAttribute", attribute_name=name)
    nt.links.new(at.outputs["Color"], bsdf.inputs[sock])
bsdf.inputs["Emission Strength"].default_value = 1.0
bsdf.inputs["Roughness"].default_value = 0.22
bsdf.inputs["Coat Weight"].default_value = 0.3
cme.materials.append(m)

# lithophane: thin bulged centre passes the most light, thick rim passes less and more deeply coloured
B = tb[None, :, None]                                   # 1 x nv x 1
def per_tile(key):
    out = []
    for l, counts in zip(TITLE, W_COUNTS):
        for wi, n_ in enumerate(counts):
            out += [lin(l[key][min(wi, len(l[key]) - 1)])] * n_
    return np.array(out)[np.array(voxel_letter)][pv]          # tiles x rgb
GLOW_GAIN = float(PARAMS.get("glow", 1.0))
if LOOK == "contrast":
    BODY, GLOW = per_tile("body"), per_tile("glow")
    VARY = rng.uniform(0.90, 1.08, N)[pv][:, None]
else:
    LIGHT = per_tile("lights")
    WHITE = 0.92 * rng.uniform(0.93, 1.05, N)[pv]
tint = np.power(np.clip(COL[:, None, :], 0.004, 1), 1.75 - 0.85 * B) * (0.10 + 1.05 * B ** 2.2)

half_w = np.array([w["width"] / 2 for w in word_info])
xn = (C[:, 0] + half_w[vw]) / (2 * half_w[vw])
appear = 2.3 + 1.7 * xn + rng.uniform(0, 0.25, N)
period, phase = rng.uniform(4.5, 8.0, N), rng.random(N)
rise, hold, fall = rng.uniform(0.7, 1.2, N), rng.uniform(0.15, 0.5, N), rng.uniform(1.6, 2.8, N)
peak = rng.uniform(1.6, 2.5, N)
emiv = np.ones((NP * nv, 4), np.float32)
ttint = tint[pv]

def smooth(a):
    a = np.clip(a, 0, 1)
    return a * a * (3 - 2 * a)

# ---------------- studio ----------------
def mat(name, color, rough, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m

def plane(name, size, loc, rot, material):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    o = link(bpy.data.objects.new(name, me))
    o.location, o.rotation_euler = loc, [math.radians(a) for a in rot]
    return o

def sweep(material, radius=30.0, back=75.0):
    prof = [(-60.0, 0.0)] + [(back - radius + radius * math.sin(q), radius - radius * math.cos(q))
                             for q in np.linspace(0, math.pi / 2, 24)] + [(back, 45.0)]
    V = [(x, y, z) for y, z in prof for x in (-220.0, 220.0)]
    F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)]
    me = bpy.data.meshes.new("sweep")
    me.from_pydata(V, [], F)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(material)
    return link(bpy.data.objects.new("sweep", me))

grey = mat("studio", (0.72, 0.72, 0.73), 0.92)
g = grey.node_tree.nodes["Principled BSDF"]
g.inputs["Emission Color"].default_value = (1.0, 1.0, 1.0, 1)
g.inputs["Emission Strength"].default_value = 0.05
g.inputs["Specular IOR Level"].default_value = 0.05
sc_film = True                                  # no studio floor: the background photo is added afterwards

def area(name, loc, energy, color, size, size_y, target=(0, 0, 0)):
    l = bpy.data.lights.new(name, "AREA")
    l.energy, l.color, l.shape, l.size, l.size_y = energy, color, "RECTANGLE", size, size_y
    o = link(bpy.data.objects.new(name, l))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o

up_ = max(0.0, block_mid - 3.0)                 # a taller title takes its lights up with it
mid = (0, 0, block_mid)
key = area("key", (-15, -2.5, 8.0 + up_), 2900, (1.0, 0.95, 0.88), 1.6, 1.6, mid)       # one hard side light
fill = area("fill", (12, -10, 3 + up_), 70, (0.80, 0.86, 1.0), 6, 6, mid)
rim = area("rim", (11, 6, 8 + up_), 900, (0.85, 0.90, 1.0), 1.0, 5, mid)
pool = area("pool", (-16, 14, 18 + up_), 4200, (1.0, 0.97, 0.93), 6, 6, (-4, 18, 0))    # bright side of the studio
LIGHTS = [(l, l.data.energy) for l in (key, fill, rim, pool)]

world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.10, 0.10, 0.11, 1)

cam_data = bpy.data.cameras.new("cam")
cam_data.lens, cam_data.sensor_width, cam_data.sensor_fit = 50, 36, "HORIZONTAL"
cam = link(bpy.data.objects.new("cam", cam_data))
sc.camera = cam
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 0.35

sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 32 if clock.STEP == 1 else 8
sc.eevee.use_raytracing = True
sc.eevee.light_threshold = 0.0005
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.image_settings.file_format = "PNG"
sc.render.film_transparent = True
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"

pivot = link(bpy.data.objects.new("pivot", None))
bpy.context.view_layer.update()
for o in list(sc.collection.objects):
    if o == cubes or o.name.startswith("s_"):
        o.parent = pivot

v_info = word_info[1 if LEFT else 0]
rx0 = v_info["final_x"] + v_info["width"] / 2 + 0.35
rx1 = WIDTH[0] / 2
rm = mat("rule", tuple(lin("#f4f4f2")), 0.35)
rm.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*lin("#f4f4f2"), 1)
rm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.35
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.translate(bm, verts=bm.verts, vec=(0.5, 0, 0))          # grows from its left end
rme = bpy.data.meshes.new("rule")
bm.to_mesh(rme)
bm.free()
rme.materials.append(rm)
rule = link(bpy.data.objects.new("rule", rme))
rule.location = (rx0, 0, v_info["centre"][2])

# loose starting places; each word glides into the lockup while it spins
LOOSE = [np.array([-0.5, -0.9, 0.0]), np.array([0.9, 0.9, 0.0]), np.array([-0.3, -0.3, 0.0])]
STEP = min(0.25, 0.75 / max(ROWS - 1, 1))

def punch(idx):
    """1 = the full move toward the camera; less when the word would touch the frame edge at the closest camera"""
    near, wide = 18.0 * ZOOM, word_info[idx]["width"] + 0.3
    for k in np.linspace(1, 0, 21):
        if wide * (1 + 0.10 * k) <= 0.95 * 0.72 * (near - 2.2 * k):
            return float(k)
    return 0.0

def word_state(idx, t):
    q = float(smooth((t - 2.6 - STEP * idx) / 2.0))
    arrive = 1 - (1 - min(max((t - STEP * idx) / 2.0, 0.0), 1.0)) ** 3
    final = np.array([word_info[idx]["final_x"], 0.0, 0.0])
    off = LOOSE[KIND[idx]] * (1 - q) + final * q + np.array([0.0, 40.0 * (1 - arrive), 0.0])
    ox, oy, oz, rx, ry, rz, skew, scale = moves.state(MOVE[idx], clock.move_time(t) + 0.5 * min(MOVE[:idx].count(MOVE[idx]), 1), punch(idx))
    off = off + np.array([ox, oy, oz])
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    R = (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
         @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]))
    M = R @ np.array([[1, 0, 0.0 * skew], [0, 1, 0], [0, 0, 1]]) * scale          # skew keeps the letters upright in height
    return M, off, (0.0, 0.0, 0.0)

# ---------------- light: fireflies (row 1), lightning (row 2), water ripples (row 3) ----------------
grng = np.random.default_rng(23)
px, pz = C[:, 0], C[:, 2]

def soft(u, up_s, down_s):
    return smooth(u / up_s) * (1 - np.clip((u - up_s - 0.2) / down_s, 0, 1)) ** 2.0

twice = grng.random(N) < 0.33                                   

def word_box(j):
    k = vw == j
    return px[k].min(), np.ptp(px[k]), pz[k].min(), np.ptp(pz[k])

# VISUAL: thin branching lines, measured at every point of the cube surfaces, so they can be finer than a cube
vis = np.where(pk == 1)[0]
PTS = verts0.reshape(NP, nv, 3)[vis][:, :, [0, 2]].reshape(-1, 2)
order = np.argsort(PTS[:, 0])
sx_ = PTS[order, 0]
STRIKES = []
for row in [j for j in range(ROWS) if KIND[j] == 1]:
    x0, wd, z0, ht = word_box(row)
    g_ = W_PITCH[row] / 0.056                              # bolts keep their look on larger letters
    late = clock.late(KIND, row, 0.35)
    for bo in fx.thin_bolts_10(W=float(wd / g_), H=float(ht / g_)):
        w_, ta, kk = np.zeros(len(PTS)), np.zeros(len(PTS)), np.full(len(PTS), 0.55)
        firsts = sorted((L_[1][0], n_) for n_, L_ in enumerate(bo["lines"]) if L_[2] == 0.0075)
        rank = {n_: r_ for r_, (_, n_) in enumerate(firsts)}
        delay = 0.0
        for li, (pts, frac, thick, strength) in enumerate(bo["lines"]):
            P_ = np.array(pts) * g_ + np.array([x0, z0])
            thick *= g_
            main = li == 0
            if li in rank:
                delay = 0.10 + 0.085 * rank[li]                  # main branches light one by one along the path
                fade_k = 1.0 - 0.055 * rank[li]
            elif not main:
                delay_here = delay + 0.09                        # their twigs a moment later
            dl = 0.0 if main else (delay if li in rank else delay_here)
            local = (frac - frac[0]) / (np.ptp(frac) + 1e-9)
            for n_, (p0, p1) in enumerate(zip(P_, P_[1:])):
                lo, hi = np.searchsorted(sx_, [min(p0[0], p1[0]) - 0.09 * g_, max(p0[0], p1[0]) + 0.09 * g_])
                idx = order[lo:hi]
                if not len(idx):
                    continue
                d = p1 - p0
                q = np.clip((PTS[idx] - p0) @ d / (d @ d + 1e-12), 0, 1)
                dist = np.hypot(*(PTS[idx] - p0 - q[:, None] * d).T)
                f = frac[n_] + q * (frac[n_ + 1] - frac[n_])
                if main:
                    th = thick * np.clip(1.85 - 1.15 * f, 0.75, 1.85)
                    lv = np.clip(1.3 - 1.0 * f, 0.36, 1.0)
                    when = 0.55 * f
                else:
                    l_ = local[n_] + q * (local[n_ + 1] - local[n_])
                    th = thick * (1.5 - 0.7 * l_)
                    lv = np.clip(1.2 - 0.45 * frac[0], 0.65, 1.0) * fade_k * (1 - 0.42 * l_)
                    when = 0.55 * frac[0] + dl + 0.12 * l_
                val = lv * (np.clip(1.5 - dist / th, 0, 1) + 0.10 * np.exp(-(dist / (0.045 * g_)) ** 2))
                better = val > w_[idx]
                w_[idx[better]] = val[better]
                ta[idx[better]] = late + bo["t"] + (when[better] if np.ndim(when) else when)
                kk[idx[better]] = 0.55 if main else 0.30
        start = np.array(bo["lines"][0][0][0]) * g_ + np.array([x0, z0])          # soft flare where it begins
        flare = 0.55 * np.exp(-(np.hypot(*(PTS - start).T) / (0.13 * g_)) ** 2)
        ta = np.where(flare > w_, late + bo["t"], ta)
        w_ = np.maximum(w_, flare)
        keep = np.where(w_ > 0.02)[0]
        STRIKES.append((keep, w_[keep], ta[keep], kk[keep]))
        print("strike", bo["t"], "points", len(keep))

def lightning(t):
    return np.max([lightning_once(t - k * clock.STRIKE_LAP) for k in range(clock.STRIKE_LAPS + 1)], axis=0)

def lightning_once(t):
    best = np.zeros(len(PTS))
    for keep, w_, ta, kk in STRIKES:
        tau = t - ta
        env = np.where(tau >= 0, np.clip(tau / 0.03, 0, 1) * np.exp(-np.maximum(tau - 0.07, 0) / kk), 0.0)
        best[keep] = np.maximum(best[keep], w_ * env)
    return best.reshape(len(vis), nv)

# CREATIONS: every cube's distance from every dropped stone
DROPS = {}
for row in [j for j in range(ROWS) if KIND[j] == 2]:
    x0c, wdc, z0c, htc = word_box(row)
    g_ = W_PITCH[row] / 0.050
    DROPS[row] = [(d["t"], np.hypot(px - (x0c + d["u"] * wdc), pz - (z0c + d["w"] * htc)) / g_, d["speed"]) for d in fx.drops(t1=max(14.0, clock.END))]

# six faces, six behaviours: own delay, strength, fill direction and resting shimmer
FACE_DELAY = np.array([0.0, 0.42, 0.16, 0.27, 0.09, 0.55])
FACE_GAIN = np.array([1.0, 0.80, 0.88, 0.96, 1.12, 0.70])
delay = FACE_DELAY[pd] * grng.uniform(0.6, 1.5, NP) * (pk != 1) + FACE_DELAY[pd] * 0.3 * (pk == 1)
face_gain = FACE_GAIN[pd]
sh_per = grng.uniform(2.6, 6.5, NP)
sh_ph = grng.uniform(0, 2 * math.pi, NP)

tu = np.array([u for u, v, b in tile])
tv_ = np.array([v for u, v, b in tile])
fills = np.array([np.maximum(np.abs(tu), np.abs(tv_)), np.abs(np.hypot(tu, tv_) - 0.75),
                  (tu + 1) / 2, (1 - tu) / 2, (tv_ + 1) / 2, (tu + tv_ + 2) / 4])
fill_d = fills[pd]                                              # tiles x verts

# per cube: 0 the light passes from face to face, 1 every face on its own clock, 2 faces nearly together
mode = grng.choice(3, N, p=[0.4, 0.4, 0.2])[pv]
rank = np.argsort(grng.random((N, 6)), axis=1)[pv, pd]
own_per = grng.uniform(4.0, 9.0, NP)
own_ph = grng.random(NP)
f_per = np.where(mode == 1, own_per, period[pv])
f_off = np.where(mode == 1, own_ph * own_per, phase[pv] * period[pv] - np.where(mode == 0, rank * 0.38, rank * 0.04))

def fireflies(t):
    u = (t + f_off) % f_per
    one = soft(u, rise[pv], fall[pv])
    two = np.maximum(soft(u, 0.4, 0.55), soft(np.maximum(u - 1.1, 0), 0.4, 1.3) * (u >= 1.1))
    return np.where(twice[pv], two, one)

def levels(t):
    """light (0..1) and white-hot part for every face, each face at its own time"""
    tt = t - delay
    v, hot = np.zeros(NP), np.zeros(NP)
    k = pk == 0
    v[k] = fireflies(t)[k]
    for row in DROPS:
        k = pw == row
        i, tk = pv[k], tt[k]
        total, crest_hot = np.zeros(len(i)), np.zeros(len(i))
        for t0, dist, speed in DROPS[row]:
            tau = tk - t0
            behind = speed * tau - dist[i]                          # how far the front has passed this cube
            ring = np.where((tau > 0) & (behind > -0.05) & (behind < 0.95),
                            (0.5 + 0.5 * np.cos(2 * math.pi * behind / 0.34)) ** 4 * np.clip(1 - behind / 0.95, 0, 1), 0.0)
            ring *= np.exp(-dist[i] / 3.0)
            total += ring
            crest_hot = np.maximum(crest_hot, np.clip((ring - 0.4) / 0.5, 0, 1))
        v[k] = np.minimum(total * 1.3, 1.0)
        hot[k] = crest_hot
    return v, hot

# colour temperatures in linear light, then coloured by the material of each cube
K3500, K4000, K5200 = np.array([1.0, 0.55, 0.25]), np.array([1.0, 0.64, 0.37]), np.array([1.0, 0.81, 0.66])
hue = COL[pv] / COL[pv].max(axis=1, keepdims=True)
WARM_REST = K3500 * (0.30 + 0.70 * hue)
WARM_WAVE = K4000 * (0.30 + 0.70 * hue)
WARM_BOLT = K5200 * (0.78 + 0.22 * hue)

# ---- custom light colours per word (or part of a word), read from light_colours.json ----
CUSTOM = json.load(open(os.path.join(SRC, "light_colours.json"), encoding="utf-8"))
word_ids = {"line1": 0, "line2": 1, "line3": 2}
BOLT_RGB = np.tile(K5200, (len(vis), 1))
BOLT_CUSTOM = np.zeros(len(vis), bool)
for name, c in CUSTOM.items():
    if name.startswith("_"):
        continue
    for j in [r_ for r_ in range(ROWS) if KIND[r_] == word_ids[name]]:
        x_, w_, _, _ = word_box(j)
        u_ = (px[pv] - x_) / w_
        lo, hi = c.get("area", [0.0, 1.0])
        zone = (pw == j) & (u_ >= lo - 0.01) & (u_ <= hi + 0.01)
        if "light" in c:
            col = lin(c["light"]) * c.get("strength", 1.0)
            for arr in (WARM_REST, WARM_WAVE, WARM_BOLT):
                arr[zone] = col * (0.55 + 0.45 * hue[zone])
        if "bolt" in c:
            BOLT_RGB[zone[vis]] = lin(c["bolt"])
            BOLT_CUSTOM[zone[vis]] = True

vl = np.array(voxel_letter)
tile_letter = vl[pv]
LETTERS = []
for j in range(ROWS):
    for k_ in range(COUNTS[j]):
        L = LETTER_BASE[j] + k_
        c_ = C[vl == L]
        if not len(c_):                                 # a speck smaller than one cube
            continue
        LETTERS.append((j, k_, np.where(tile_letter == L)[0],
                        np.array([(c_[:, 0].min() + c_[:, 0].max()) / 2, 0.0, (c_[:, 2].min() + c_[:, 2].max()) / 2])))

def rodrigues(axis, a):
    x_, y_, z_ = axis
    K = np.array([[0, -z_, y_], [z_, 0, -x_], [-y_, x_, 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * (K @ K)

def set_frame(i):
    t = i / clock.FPS * clock.SPEED
    s = smooth((t - appear) / 0.55)                      # cubes grow in just behind the wipe
    verts = C[pv][:, None, :] + shape_t * s[pv][:, None, None]
    states = [word_state(j, t) for j in range(ROWS)]
    for j, k_, sel_l, c_l in LETTERS:
        axis, ang, off_l = letters16.state(j, k_, clock.move_time(t))
        if ang or any(off_l):
            verts[sel_l] = (verts[sel_l] - c_l) @ rodrigues(axis, ang).T + c_l + np.array(off_l)
    for j, (R, off, eul) in enumerate(states):
        sel = pw == j
        c = word_info[j]["centre"]
        verts[sel] = (verts[sel] - c) @ R.T + c + off
    cme.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    v, hot = levels(t)
    flash = np.exp(-((t - appear - 0.35) / 0.45) ** 2)   # soft birth light as the letter changes
    # white cubes; a lit cell lets its word's colour through (and its white surface gives way to it)
    breathe = 0.04 * np.sin(2 * math.pi * t / sh_per + sh_ph)
    glow = fireflies(t) * face_gain
    spread = np.clip((v[:, None] * 1.7 - fill_d) / 0.7, 0, 1)
    ripple = np.clip(1.15 - 0.45 * fill_d, 0, 1)
    p_ = pk[:, None]
    if LOOK == "contrast":
        lvl = np.where(p_ == 0, (1.25 * v * face_gain)[:, None] * (0.45 + 0.55 * spread),
              np.where(p_ == 1, (0.66 * glow)[:, None], (0.95 * glow)[:, None] + 0.95 * v[:, None] * ripple))
        lvl = np.clip(lvl + breathe[:, None] + 0.35 * flash[pv][:, None], 0, 1.15) * GLOW_GAIN * s[pv][:, None]
        # lithophane: the thin centre lets the white light through, the thick rim keeps the body colour
        centre = B[..., 0] ** 2.2                                  # 1 x nv
        core = np.clip(1.25 * lvl * (0.25 + 0.95 * centre), 0, 1) ** 1.5
        self_ = (0.07 + 0.05 * centre) * s[pv][:, None]            # unlit cells stay deep, never black
        rgb = BODY[:, None, :] * (self_ + 0.85 * lvl * (1 - core))[:, :, None] + GLOW[:, None, :] * (1.08 * core)[:, :, None]
        albv[:, :3] = np.repeat(BODY * VARY * (0.80 * (1 - 0.45 * np.clip(lvl.mean(1), 0, 1)))[:, None], nv, 0)
    else:
        lvl = np.where(p_ == 0, 0.12 + (0.95 * v * face_gain)[:, None] * (0.3 + 0.7 * spread),
              np.where(p_ == 1, (0.44 + 0.55 * glow)[:, None],
                       0.14 + (0.62 * glow)[:, None] + 0.9 * v[:, None] * ripple))
        lvl = (lvl + breathe[:, None] + 0.35 * flash[pv][:, None]) * GLOW_GAIN * s[pv][:, None]
        rgb = LIGHT[:, None, :] * (lvl * (0.45 + 0.75 * B[..., 0] ** 1.6))[:, :, None]
        top_ch = rgb.max(axis=2, keepdims=True)
        squeezed = np.where(top_ch > 0.75, 0.75 + 0.3 * (1 - np.exp(-(top_ch - 0.75) / 0.3)), top_ch)
        rgb = rgb * squeezed / np.maximum(top_ch, 1e-6)
        rgb = rgb + (0.30 * np.clip(1 - lvl * 1.35, 0, 1) * (0.55 + 0.45 * B[..., 0]) * s[pv][:, None])[:, :, None]   # unlit cells read white
        albv[:, :3] = np.repeat((WHITE[:, None] * (1 - 0.80 * np.clip(lvl.mean(1) * 1.25, 0, 1))[:, None])[:, None, :], nv, 1).reshape(-1, 1)
    alb.data.foreach_set("color", albv.ravel())
    bolt = lightning(t) * s[pv][vis][:, None]
    a_ = np.clip(bolt * 1.6, 0, 1)[:, :, None]
    own = BOLT_CUSTOM[:, None, None]
    lit = rgb[vis]
    # a coloured bolt replaces what is under it, so its own colour stays pure; the warm white one is added
    rgb[vis] = np.where(own, lit * (1 - a_) + a_ * 1.9 * BOLT_RGB[:, None, :],
                        lit * (1 - 0.25 * a_) + 1.75 * bolt[:, :, None] * BOLT_RGB[:, None, :])
    emiv[:, :3] = rgb.reshape(-1, 3)
    emi.data.foreach_set("color", emiv.ravel())
    cme.update()
    for j, (R, off, eul) in enumerate(states):
        w = word_info[j]
        solid = w["solid"]
        pos = R @ (w["origin"] - w["centre"]) + w["centre"] + off
        solid.location = tuple(pos)
        solid.rotation_euler = (math.radians(90) + eul[0], 0, eul[2])
        solid.hide_render = t >= 4.45
        edge = off[0] - w["width"] / 2 - 0.2 + (w["width"] + 0.4) * np.clip((t - 2.45) / 1.7, -0.1, 1.1)
        wipe_nodes[j].outputs[0].default_value = float(edge) if t > 2.3 else -100.0
    grow = float(smooth((t - 4.8) / 0.8))
    rule.hide_render = grow <= 0.001 or not LEFT
    rule.scale = (max((rx1 - rx0) * grow, 0.001), 0.07, 0.07)
    up = 0.12 + 0.88 * float(smooth((t - 0.2) / 2.0))
    for l, e_ in LIGHTS:
        l.data.energy = e_ * up
    # slow camera move: from a three-quarter view to nearly front, gently pushing in
    a = float(smooth(t / clock.END))
    turn = float(smooth((t - 4.5) / 5.0))
    pivot.rotation_euler.z = 0.0                      # no group turn: each word moves on its own
    for o in pivot.children:
        if o.name.startswith("s_"):
            o.hide_render = t >= 4.45                      # the solid letters are gone once the change is done
    yaw = math.radians(-16 * math.sin(math.pi * float(smooth((t - 1.2) / 3.3)))
                       + 5 * math.sin(2 * math.pi * t / 14) * float(smooth((t - 5) / 3)) * (1 - float(smooth((t - 7.6) / 1.6))))
    dist = (19.8 - 1.8 * a) * ZOOM
    target = Vector((0, 0, block_mid - 0.15))
    lift = 0.9 - 0.5 * a
    cam.location = target + Vector((math.sin(yaw) * dist, -math.cos(yaw) * dist, lift))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.dof.focus_distance = (target + Vector((0, float(states[0][1][1]) * 0.55, 0)) - cam.location).length

os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
json.dump(dict(half=BLOCK / 2 / (12.96 * ZOOM / ASPECT)), open(os.path.join(OUT, "block.json"), "w"))       # half the title height, as part of the frame
todo = ONLY if ONLY is not None else list(range(0, clock.FRAMES, clock.STEP))
for i in todo:
    set_frame(i)
    sc.render.filepath = os.path.join(OUT, "frames", "new.png")
    bpy.ops.render.render(write_still=True)
    os.replace(sc.render.filepath, os.path.join(OUT, "frames", f"f_{i:04d}.png"))         # a half-written picture never carries the real name
    print("frame", i, flush=True)
