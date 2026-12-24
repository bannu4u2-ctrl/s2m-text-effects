"""Metal Spin, reveal. The letters of the first word come one by one, each with one turn round the upright axis, right up to our eyes (the first one down to a
single block), and go back to their places with another turn. The second word comes as a whole, the third comes half way and its letters revolve. Close = slow motion.
blender -b --factory-startup -P scene.py -- OUT WIDTH HEIGHT FIRST LAST STEP
environment: ENV, SPP, LIGHT, GLOW, FILM (0..1 rainbow on white), BLUR (shutter, 0 = off), PLAN=1 (only count, no pictures), FRAMES=1,2,3"""
import time, bpy, sys, math, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode = True; sys.path.insert(0, os.environ["S2M_CORE"]); import in_blender
OUT, W, H, F0, F1, ST = os.path.abspath(sys.argv[-6]), *map(int, sys.argv[-5:])
FPS = 30
VIEW, ENV, ENGINE, SPP = (os.environ.get(k, d) for k, d in (("VIEW", "mix"), ("ENV", "white"), ("ENGINE", "cycles"), ("SPP", "48")))
lin = lambda h: np.array([(lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)])
import json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import timeline
CFG = json.load(open(os.environ["TITLE"], encoding="utf8")); FONT, STUDIO = CFG["font"], bool(CFG.get("studio"))
ROWS = [(w_["text"].upper().replace(" ", ""), w_["colour"], w_["sides"]) for w_ in CFG["words"]]
if len(ROWS) != 3 or len(ROWS[0][0]) < 2: sys.exit("needs three words, the first with two letters or more")
HIGH, GAP_ROWS, DEPTH = [13, 12, 9], 2.6, 3
rng = np.random.default_rng(5)
ss = lambda a: (lambda x: x * x * (3 - 2 * x))(np.clip(a, 0, 1))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
font = bpy.data.fonts.load(FONT)
link = lambda o: (sc.collection.objects.link(o), o)[1]

def cells(text, CELLS_HIGH):
    """grid cells covered by the letters, one cell = 1 unit"""
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.font, cu.size, cu.space_character = text, font, 1, 1.04
    o = link(bpy.data.objects.new("t", cu))
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    co = np.array([v.co[:] for v in me.vertices])
    k = CELLS_HIGH / np.ptp(co[:, 1])
    co = (co - co.min(0)) * k
    tree = BVHTree.FromPolygons([Vector(v) for v in co], [list(p.vertices) for p in me.polygons])
    bpy.data.objects.remove(o)
    n = np.linspace(-.4, .4, 5)
    got = [(x, y) for y in range(CELLS_HIGH) for x in range(int(math.ceil(co[:, 0].max())))
           if sum(tree.ray_cast(Vector((x + .5 + a, y + .5 + b, 1)), Vector((0, 0, -1)))[0] is not None for a in n for b in n) >= 12]
    return np.array(got, float), co[:, 0].max()

pos, row, cxs = [], [], []
for r, (t, _, _) in enumerate(ROWS):
    g, w = cells(t, HIGH[r])
    print(t, len(g), "cells, width", round(w, 1), flush=True)
    for d in range(DEPTH):
        for x, y in g:
            pos.append((x + .5 - w / 2, d, sum(HIGH[r + 1:]) + (len(ROWS) - 1 - r) * GAP_ROWS + y + .5))
            row.append(r)
pos, row = np.array(pos), np.array(row)
N, front = len(pos), pos[:, 1] == 0
mid = (pos[:, 2].max() + .5) / 2
pos[:, 2] -= mid
wide = np.ptp(pos[:, 0]) + 1; tall = np.ptp(pos[:, 2]) + 1; fit = max(wide, tall * float(os.environ.get("TALL", "1.93")))      # a title of short words is tall: step back until it fits
print("blocks", N, "wide", wide, "tall", tall, "fit", fit, flush=True)

# one block: solid, wide round corners, flat brushed sides; each side knows its number
import bmesh
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=0.95)
bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.13, segments=6, profile=0.5, affect="EDGES")
side = bm.faces.layers.int.new("side")
for f in bm.faces:
    f.smooth = True
    n = f.normal
    a = max(range(3), key=lambda i: abs(n[i]))
    f[side] = {(1, 0): 0, (0, 1): 1, (1, 1): 2, (0, 0): 3, (2, 1): 4, (2, 0): 5}[(a, int(n[a] > 0))]    # front, right, back, left, top, bottom
block = bpy.data.meshes.new("block")
bm.to_mesh(block)
# flat sides stay truly flat, the corner alone is round
nr_ = [None] * len(block.vertices)
half = .95 / 2 - .13
block.normals_split_custom_set_from_vertices([tuple(Vector([v.co[i] - max(-half, min(half, v.co[i])) for i in range(3)]).normalized()) for v in block.vertices])
block.attributes.new("spot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array([v.co[:] for v in block.vertices], np.float32).ravel())
bo = link(bpy.data.objects.new("block", block))
bo.hide_render = True
bo.location.z = 500

m = bpy.data.materials.new("metal")
m.use_nodes = True
nt = m.node_tree
L = nt.links.new
def node(tree, kind, **k):
    n = tree.nodes.new(kind)
    for a, v in k.items():
        setattr(n, a, v)
    return n
def math_(op, a, b=None, c=None):
    n = node(nt, "ShaderNodeMath", operation=op)
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: L(v, n.inputs[i])
    return n.outputs[0]
inst = lambda name: node(nt, "ShaderNodeAttribute", attribute_name=name, attribute_type="INSTANCER").outputs
b = nt.nodes["Principled BSDF"]
b.inputs["Metallic"].default_value = 1
at = node(nt, "ShaderNodeAttribute", attribute_name="side", attribute_type="GEOMETRY").outputs["Fac"]
last = inst("c0")["Color"]
for i in range(1, 6):
    mx = node(nt, "ShaderNodeMix", data_type="RGBA")
    L(math_("COMPARE", at, i, .1), mx.inputs["Factor"]); L(last, mx.inputs["A"]); L(inst("c%d" % i)["Color"], mx.inputs["B"])
    last = mx.outputs["Result"]
# brushing: hair-fine lines running round the block; every block has its own
sp = node(nt, "ShaderNodeSeparateXYZ"); L(node(nt, "ShaderNodeAttribute", attribute_name="spot", attribute_type="GEOMETRY").outputs["Vector"], sp.inputs[0])
x_, y_, z_ = sp.outputs
ends = math_("GREATER_THAN", at, 3.5)
along = math_("ADD", x_, math_("MULTIPLY", y_, math_("SUBTRACT", 1, ends)))
across = math_("ADD", math_("MULTIPLY", z_, math_("SUBTRACT", 1, ends)), math_("MULTIPLY", y_, ends))
def lines(fine, long_, detail):
    v = node(nt, "ShaderNodeCombineXYZ")
    L(math_("MULTIPLY", along, long_), v.inputs[0]); L(math_("MULTIPLY", across, fine), v.inputs[1]); L(math_("ADD", math_("MULTIPLY", inst("seed")["Fac"], 97), at), v.inputs[2])
    n = node(nt, "ShaderNodeTexNoise"); n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1, detail
    L(v.outputs[0], n.inputs["Vector"])
    return n.outputs["Fac"]
near_ = inst("near")["Fac"]
def mixf(k, a, b):
    n = node(nt, "ShaderNodeMix", data_type="FLOAT")
    for q, v in ((0, k), (2, a), (3, b)):
        if isinstance(v, (int, float)): n.inputs[q].default_value = v
        else: L(v, n.inputs[q])
    return n.outputs[0]
fine, broad = mixf(near_, lines(26, .8, 1.5), lines(95, 1.6, 3)), mixf(near_, lines(9, .5, 1), lines(16, .7, 2))
bump = node(nt, "ShaderNodeBump"); L(mixf(near_, .07, .20), bump.inputs["Strength"]); L(mixf(near_, .02, .012), bump.inputs["Distance"])
L(fine, bump.inputs["Height"]); L(bump.outputs[0], b.inputs["Normal"])
L(math_("ADD", .13, math_("MULTIPLY", broad, .20)), b.inputs["Roughness"])
sh = node(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); sh.inputs["Factor"].default_value = 1
g_ = math_("ADD", .80, math_("MULTIPLY", fine, .40)); cc = node(nt, "ShaderNodeCombineColor")
for i in range(3): L(g_, cc.inputs[i])
# rainbow film: only where the metal is white or silver; its thickness runs in uneven waves over the whole letter
FILM = float(os.environ.get("FILM", "1"))
hs = node(nt, "ShaderNodeSeparateColor", mode="HSV"); L(last, hs.inputs[0])
white_ = math_("SUBTRACT", 1, math_("MULTIPLY", math_("SUBTRACT", hs.outputs[1], .16), 6)); white_.node.use_clamp = True
vm = node(nt, "ShaderNodeVectorMath", operation="ADD"); L(inst("home")["Vector"], vm.inputs[0]); L(node(nt, "ShaderNodeAttribute", attribute_name="spot", attribute_type="GEOMETRY").outputs["Vector"], vm.inputs[1])
wv = node(nt, "ShaderNodeTexNoise"); L(vm.outputs[0], wv.inputs["Vector"])
wv.inputs["Scale"].default_value, wv.inputs["Detail"].default_value, wv.inputs["Distortion"].default_value = .16, 1.2, 1.6
wave_ = math_("ADD", wv.outputs["Fac"], math_("MULTIPLY", math_("SUBTRACT", inst("seed")["Fac"], .5), .10))
TH0, TH1, TIOR, DARK = (float(v) for v in os.environ.get("THIN", "200,560,1.75,.87").split(","))
L(math_("MULTIPLY", math_("ADD", TH0, math_("MULTIPLY", wave_, TH1 - TH0)), math_("MULTIPLY", white_, 1.0 if FILM > 0 else 0.0)), b.inputs["Thin Film Thickness"])
b.inputs["Thin Film IOR"].default_value = TIOR
dk = node(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); L(math_("MULTIPLY", white_, FILM), dk.inputs["Factor"]); L(last, dk.inputs["A"]); dk.inputs["B"].default_value = (DARK, DARK, DARK, 1)
L(dk.outputs["Result"], sh.inputs["A"]); L(cc.outputs[0], sh.inputs["B"]); L(sh.outputs["Result"], b.inputs["Base Color"])
b.inputs["Anisotropic"].default_value = .75
tg = node(nt, "ShaderNodeTangent", direction_type="RADIAL", axis="Z"); L(tg.outputs[0], b.inputs["Tangent"])
b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .22, .05       # a thin clear polish over the brushing: the crisp studio lights
block.materials.append(m)

# points carry the blocks: place, turn, size and four colours each
pm = bpy.data.meshes.new("points")
pm.from_pydata(pos.tolist(), [], [])
po = link(bpy.data.objects.new("points", pm))
W_ = np.array([lin(w_) for _, w_, _ in ROWS])[row]
ACC = [np.array([lin(c) for c in cs]) for _, _, cs in ROWS]
for i in range(6):
    pm.color_attributes.new("c%d" % i, "FLOAT_COLOR", "POINT")
pm.attributes.new("seed", "FLOAT", "POINT").data.foreach_set("value", rng.random(N).astype(np.float32))
pm.attributes.new("home", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", pos.astype(np.float32).ravel())
for n_, t_ in (("rotA", "FLOAT_VECTOR"), ("rotB", "FLOAT_VECTOR"), ("go", "FLOAT_VECTOR"), ("size", "FLOAT"), ("near", "FLOAT")):
    pm.attributes.new(n_, t_, "POINT")
ng = bpy.data.node_groups.new("inst", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gi, go = node(ng, "NodeGroupInput"), node(ng, "NodeGroupOutput")
ip, oi = node(ng, "GeometryNodeInstanceOnPoints"), node(ng, "GeometryNodeObjectInfo")
oi.inputs["Object"].default_value = bo
BLUR = float(os.environ.get("BLUR", ".45"))
att = lambda n, t="FLOAT_VECTOR": (lambda q: (setattr(q.inputs[0], "default_value", n), q.outputs[0])[1])(node(ng, "GeometryNodeInputNamedAttribute", data_type=t))
def mth(op, a, b_):
    n = node(ng, "ShaderNodeMath", operation=op)
    for q, v in enumerate((a, b_)):
        if isinstance(v, (int, float)): n.inputs[q].default_value = v
        else: ng.links.new(v, n.inputs[q])
    return n.outputs[0]
fr_ = node(ng, "GeometryNodeInputSceneTime").outputs["Frame"]
part = mth("DIVIDE", mth("SUBTRACT", fr_, mth("ROUND", fr_, 0)), max(BLUR, 1e-3))      # -.5 .. .5 while the shutter is open
mv = node(ng, "ShaderNodeVectorMath", operation="SCALE"); ng.links.new(att("go"), mv.inputs[0]); ng.links.new(part, mv.inputs["Scale"])
sp_ = node(ng, "GeometryNodeSetPosition"); ng.links.new(gi.outputs[0], sp_.inputs["Geometry"]); ng.links.new(mv.outputs[0], sp_.inputs["Offset"])
ea, eb, rm = node(ng, "FunctionNodeEulerToRotation"), node(ng, "FunctionNodeEulerToRotation"), node(ng, "ShaderNodeMix", data_type="ROTATION")
ng.links.new(att("rotA"), ea.inputs[0]); ng.links.new(att("rotB"), eb.inputs[0]); ng.links.new(mth("ADD", part, .5), rm.inputs[0])
ng.links.new(ea.outputs[0], next(q for q in rm.inputs if q.name == "A" and q.type == "ROTATION")); ng.links.new(eb.outputs[0], next(q for q in rm.inputs if q.name == "B" and q.type == "ROTATION"))
for a, b_ in ((sp_.outputs[0], ip.inputs["Points"]), (oi.outputs["Geometry"], ip.inputs["Instance"]), (next(q for q in rm.outputs if q.type == "ROTATION"), ip.inputs["Rotation"]), (att("size", "FLOAT"), ip.inputs["Scale"]), (ip.outputs[0], go.inputs[0])):
    ng.links.new(a, b_)
po.modifiers.new("inst", "NODES").node_group = ng

GLOW = float(os.environ.get("GLOW", ".18"))
# the studio: one seamless grey sweep, floor into wall
low = pos[:, 2].min() - .5 - .9
BACK = float(os.environ.get("BACK", "75")) if ENV == "white" else 26
prof = [(-140, low)] + [(BACK + 40 * math.sin(a), low + 40 - 40 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 24)] + [(BACK + 40, low + 220)]
sm = bpy.data.meshes.new("sweep")
sm.from_pydata([(x, y, z) for x in (-330, 330) for y, z in prof], [], [(i, i + 1, i + 1 + len(prof), i + len(prof)) for i in range(len(prof) - 1)])
for p_ in sm.polygons: p_.use_smooth = True
fm = bpy.data.materials.new("sweep"); fm.use_nodes = True
fb = fm.node_tree.nodes["Principled BSDF"]
WHITEROOM = ENV == "white"
fb.inputs["Base Color"].default_value, fb.inputs["Roughness"].default_value = ((.78, .78, .79, 1), .6) if WHITEROOM else ((.030, .033, .040, 1), .42)
if WHITEROOM:
    fb.inputs["Specular IOR Level"].default_value, fb.inputs["Roughness"].default_value = .5, float(os.environ.get("FLOOR", ".20"))
    fb.inputs["Emission Color"].default_value, fb.inputs["Emission Strength"].default_value = (1, 1, 1, 1), GLOW
ge = fm.node_tree.nodes.new("ShaderNodeNewGeometry"); sx = fm.node_tree.nodes.new("ShaderNodeSeparateXYZ"); pw = fm.node_tree.nodes.new("ShaderNodeMath")
pw.operation, pw.inputs[1].default_value = "POWER", 6; ab = fm.node_tree.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; ml = fm.node_tree.nodes.new("ShaderNodeMath"); ml.operation, ml.inputs[1].default_value = "MULTIPLY", .5
for a_, b__ in ((ge.outputs["Normal"], sx.inputs[0]), (sx.outputs[2], ab.inputs[0]), (ab.outputs[0], pw.inputs[0]), (pw.outputs[0], ml.inputs[0]), (ml.outputs[0], fb.inputs["Specular IOR Level"])): fm.node_tree.links.new(a_, b__)   # only the floor is polished, not the wall
sm.materials.append(fm)
if ENV in ("white", "dark"):
    link(bpy.data.objects.new("sweep", sm)).visible_camera = STUDIO      # without background the room is only seen in the metal
LIGHT = float(os.environ.get("LIGHT", ".33"))
def soft(name, at_, aim, w, h, watt, colour=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA"); l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", w, h, watt * LIGHT, colour
    o = link(bpy.data.objects.new(name, l)); o.location = at_
    o.rotation_euler = (Vector(aim) - Vector(at_)).to_track_quat("-Z", "Y").to_euler()
    return o
wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True
wt = wo.node_tree; bg = wt.nodes["Background"]
if ENV in ("white", "dark"):
    bg.inputs[0].default_value = (.20, .205, .215, 1) if WHITEROOM else (.03, .032, .038, 1)
    U = wide / 80
    lamps = [soft("key", (-62 * U, -70 * U, 48 * U), (0, 0, 0), 34 * U, 60 * U, 150000 * U * U),
             soft("fill", (75 * U, -80 * U, 20 * U), (0, 0, 0), 22 * U, 70 * U, 60000 * U * U),
             soft("strip", (6 * U, -105 * U, 34 * U), (0, 0, 0), 110 * U, 9 * U, 60000 * U * U),
             soft("strip2", (-14 * U, -110 * U, 0), (0, 0, 0), 7 * U, 60 * U, 26000 * U * U),
             soft("top", (0, -6 * U, 70 * U), (0, 0, 0), 120 * U, 26 * U, 110000 * U * U),
             soft("back", (0, 25 * U, 62 * U), (0, 40, 8), 130 * U, 12 * U, 42000 * U * U)]
    KEY = float(os.environ.get("KEY", "1.8")); lamps[0].data.energy *= KEY; lamps[0].data.size *= .6; lamps[0].data.size_y *= .6
    lamps[1].data.energy *= .7
    eye = soft("eye", (0, -100, 20), (0, 0, 0), 46, 20, 1)      # a softbox over our shoulder, only while something is close to us
    lamps.append(eye)
    for l in lamps: l.visible_camera = False
    if WHITEROOM:                                              # black cards beside the camera: metal needs something dark to mirror in a white room
        km = bpy.data.materials.new("card"); km.use_nodes = True; kb = km.node_tree.nodes["Principled BSDF"]
        kb.inputs["Base Color"].default_value, kb.inputs["Specular IOR Level"].default_value = (.10, .10, .11, 1), 0
        for x_c, w_c in ((-90, 10), (-34, 8), (26, 10), (58, 9)):
            bpy.ops.mesh.primitive_plane_add(size=1, location=(x_c * U, -112 * U, 0), rotation=(math.pi / 2, 0, 0))
            o_ = bpy.context.object; o_.scale = (w_c * U, 90 * U, 1); o_.data.materials.append(km); o_.visible_camera = False; o_.visible_shadow = False
else:
    env = node(wt, "ShaderNodeTexEnvironment", image=bpy.data.images.load(os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "studiolights", "world", ENV + ".exr")))
    wt.links.new(env.outputs[0], bg.inputs[0])

ca = bpy.data.cameras.new("cam")
ca.lens, ca.sensor_width = 50, 36
cam = link(bpy.data.objects.new("cam", ca))
sc.camera = cam
if ENGINE == "cycles":
    sc.render.engine = "CYCLES"
    c_ = sc.cycles; gpu = in_blender.use_gpu(sc)
    c_.samples, c_.use_adaptive_sampling, c_.adaptive_threshold, c_.use_denoising = int(SPP), True, .03, True
    c_.denoiser = "OPENIMAGEDENOISE"; c_.denoising_use_gpu = gpu and W * H < 4e6
    c_.max_bounces, c_.glossy_bounces, c_.diffuse_bounces, c_.sample_clamp_indirect = 3, 3, 1, 3
    c_.denoising_prefilter, c_.adaptive_threshold = os.environ.get("PRE", "ACCURATE"), float(os.environ.get("ADAPT", ".03"))
    c_.denoising_input_passes = os.environ.get("DPASS", "RGB_ALBEDO_NORMAL")
    c_.adaptive_min_samples = int(os.environ.get("MINS", "0"))
    sc.render.use_persistent_data = False      # kept data made blocks at rest black
else:
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = int(SPP)
sc.eevee.use_raytracing = True
sc.eevee.ray_tracing_options.resolution_scale = "1"
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.render.image_settings.file_format = "PNG"
if not STUDIO: in_blender.no_background(sc)

# ---- movement plan, seconds
TL = timeline(len(ROWS[0][0])); END = TL["end"]
OUTS, SIDE, HOLD = .32, .78, .18                               # one block: slide out or home, one turn, rest on the side between
VISIT = 2 * SIDE + HOLD + 2 * OUTS - .3
soft5 = lambda a: (lambda x: x ** 3 * (10 - 15 * x + 6 * x * x))(np.clip(a, 0, 1))
soft3 = lambda a: (lambda x: x * x * (3 - 2 * x))(np.clip(a, 0, 1))
def about(ax, a):
    c, s_ = math.cos(a), math.sin(a)
    return np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]]) if ax == 0 else np.array([[1, 0, 0], [0, c, -s_], [0, s_, c]])
cell = {(row[i], round(pos[i, 0], 2), round(pos[i, 2], 2)): i for i in np.where(front)[0]}
beside = lambda i, dx, dz: cell.get((row[i], round(pos[i, 0] + dx, 2), round(pos[i, 2] + dz, 2)))
letter = np.full(N, -1); n_l = 0; col_ = {}
for i in range(N): col_.setdefault((row[i], round(pos[i, 0], 2), round(pos[i, 2], 2)), []).append(i)
for k0 in sorted(col_):
    if letter[col_[k0][0]] >= 0: continue
    todo = [k0]
    while todo:
        k = todo.pop()
        if k not in col_ or letter[col_[k][0]] >= 0: continue
        letter[col_[k]] = n_l
        todo += [(k[0], round(k[1] + a, 2), round(k[2] + b_, 2)) for a in (-1, 0, 1) for b_ in (-1, 0, 1)]
    n_l += 1
lrow = np.array([row[letter == l][0] for l in range(n_l)])
hub = np.array([[(pos[letter == l, 0].min() + pos[letter == l, 0].max()) / 2, 1.0, (pos[letter == l, 2].min() + pos[letter == l, 2].max()) / 2] for l in range(n_l)])
order = np.array([sum(1 for m_ in range(n_l) if lrow[m_] == lrow[l] and hub[m_, 0] < hub[l, 0]) for l in range(n_l)])
hub_w = np.array([[0, 1.0, (pos[row == r, 2].min() + pos[row == r, 2].max()) / 2] for r in range(3)])
print("letters", [int((lrow == r).sum()) for r in range(3)], flush=True)

# who comes when: start, reached our eyes, leaves, home again | distance to our eyes: on arrival and on leaving | speed of its blocks while close
class G: pass
groups, g_of = [], np.zeros(n_l, int)
def group(name, letters, h, a, near, leave, home, d0, d1, slow):
    g = G(); g.name, g.h, g.a, g.near, g.leave, g.home, g.d0, g.d1, g.slow, g.aim, g.now = name, np.array(h, float), a, near, leave, home, d0, d1, slow, np.zeros(3), 0
    for l in letters: g_of[l] = len(groups)
    # clock of its blocks: slow while close to us, normal after
    x = np.arange(-3, END + 1, 1 / 240)
    rate = 1 - (1 - slow) * soft3((x - a) / .3) * (1 - soft3((x - leave - .1) / max(home - leave - .1, .1)))
    tau = np.cumsum(rate) / 240; g.x, g.tau = x, tau - tau[-1] + x[-1]
    g.clock = lambda t, g=g: float(np.interp(t, g.x, g.tau))
    groups.append(g)
first_ = sorted(np.where(lrow == 0)[0], key=lambda l: order[l])
if len(first_) != len(TL["first"]): sys.exit("a letter of the first word is made of separate pieces; choose other letters or another font")
for q, (l, v) in enumerate(zip(first_, TL["first"])):
    group(ROWS[0][0][q] + str(q), [l], hub[l], *v, 5.2 if q == 0 else 6.5, 19, .40)
group("second", np.where(lrow == 1)[0], hub_w[1], *TL["second"], 43, 52, .5)
group("third", np.where(lrow == 2)[0], hub_w[2], *TL["third"], 62, 64, .8)
FIN = TL["fin"]                                                # the word's own moment: most blocks bring its colour to the front together
WORD_TURN = ((*TL["turn1"], 0, 1), (*TL["turn2"], 1, 1))       # first and second word turn once as whole words: start, length, axis, way
REV0, REV_T = TL["revolve"]                                    # letters of the third word revolve, each round its own axis

# neighbours come out to two different depths, like a chess board, so they can turn side by side without touching
DEEP = np.array([1.12, 2.30])[(np.round(pos[:, 0] - pos[:, 0].min()).astype(int) + np.round(pos[:, 2] - pos[:, 2].min()).astype(int)) % 2]
def turn_at(u):
    """two quarter turns with a rest between; each eases in and out"""
    u = u - OUTS + .15
    one = lambda x: float(soft5(x / SIDE)) * .55 + min(max(x / SIDE, 0), 1) ** 2 * (3 - 2 * min(max(x / SIDE, 0), 1)) * .45
    return (one(u) + one(u - SIDE - HOLD)) * math.pi / 2
UU = np.arange(-.02, VISIT + .06, .04)
OO = soft5(UU / OUTS) * (1 - soft5((UU - VISIT + OUTS) / OUTS)); AA = np.array([turn_at(u) for u in UU])
HALF = .475 * (np.abs(np.cos(AA)) + np.abs(np.sin(AA))) - .054 * np.abs(np.sin(2 * AA))       # half size of a round-cornered block while it turns
def clash(dt, di, dj, wi, wj):
    """do two neighbours touch? dt = start of j after i, d = how deep they come out, w = turns towards the other"""
    x = np.arange(0, VISIT, .04); x = x[(x >= dt) & (x <= dt + VISIT)]
    if not len(x): return False
    oi_, oj_ = di * np.interp(x, UU, OO), dj * np.interp(x - dt, UU, OO); hi, hj = np.interp(x, UU, HALF), np.interp(x - dt, UU, HALF)
    side_ = (hi if wi else .475) + (hj if wj else .475)
    return bool(((side_ > 1.03) & (np.abs(oi_ - oj_) < hi + hj - .03)).any())
DT = np.round(np.arange(-VISIT - .04, VISIT + .08, .04), 2)
TAB = {(a, b_, wi, wj): np.array([clash(d, a, b_, wi, wj) for d in DT]) for a in (1.12, 2.30) for b_ in (1.12, 2.30) for wi in (0, 1) for wj in (0, 1)}
# visits: (start on the block's own clock, axis). a block never turns while a neighbour that would touch it is out
visits, kinds = [[] for _ in range(N)], [[] for _ in range(N)]
def free(i, t, ax):
    if any(abs(t - t2) < VISIT + .05 for t2, _ in visits[i]): return False
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        j = beside(i, dx, dz)
        if j is None: continue
        for t2, a2 in visits[j]:
            if abs(t2 - t) >= VISIT: continue
            q = int(round((t2 - t - DT[0]) / .04)); w = (int(ax == 0), int(a2 == 0)) if dx else (int(ax == 1), int(a2 == 1))      # 0 = round the upright axis, 1 = over the level one
            if TAB[(DEEP[i], DEEP[j]) + w][max(q - 1, 0):q + 2].any(): return False
    return True
F_ = np.where(front)[0]
def book(i, lo, hi, kind, n=40):
    for q in range(n):
        t = rng.uniform(lo, hi); ax = int(rng.integers(0, 2))
        for a in (ax, 1 - ax):
            if free(i, t, a):
                visits[i].append((float(t), a)); kinds[i].append(kind); return True
    return False
for l in range(n_l):
    g = groups[g_of[l]]; mine = rng.permutation([i for i in F_ if letter[i] == l]); n = len(mine)
    t_in, late = g.clock(g.near), FIN - VISIT / 2
    done = 0
    for i in mine:                                             # half of the blocks: two turns now, later two turns the other way, ending in the word's colour
        if done >= round(.52 * n): break
        if book(i, late - .4, late + .4, "home"):
            hi = min(max(g.clock(g.leave), t_in + .8), late - .4 - VISIT)
            if book(i, min(t_in - VISIT * .75, hi - 1.1), hi, "spread"): done += 1
            else: visits[i].clear(); kinds[i].clear()
    rest = [i for i in mine if not visits[i]]
    for q, i in enumerate(rest):                               # the others turn once; a few of them stay in another colour to the end
        stay = q < .13 * n
        book(i, t_in - VISIT * .75, late + .2, "spread" if stay else "pass", 60)
    for i in mine:
        o = np.argsort([v[0] for v in visits[i]]); visits[i] = [visits[i][q] for q in o]; kinds[i] = [kinds[i][q] for q in o]
nv = np.array([len(visits[i]) for i in F_])
print("front blocks", len(F_), "double %.0f%%" % (100 * (nv == 2).mean()), "single %.0f%%" % (100 * (nv == 1).mean()), "still %.0f%%" % (100 * (nv == 0).mean()), flush=True)

DIRS = np.array([[0, -1, 0], [1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1]], float)        # front right back left top bottom
side_of = lambda M, d: int(np.argmax(DIRS @ (M.T @ np.array(d, float))))
pick = lambda not_: int(rng.choice([k for k in range(4) if k not in not_]))
plan = {}
for i in F_:
    if not visits[i]: continue
    M, tab, steps, sg = np.eye(3), [-1] * 6, [], -1 if rng.random() < .5 else 1     # -1 = colour of the word, 0..3 = the other four
    for (t, ax), kind in zip(visits[i], kinds[i]):
        half_, full_ = about(ax, sg * math.pi / 2) @ M, about(ax, sg * math.pi) @ M
        f0, f1, f2 = (side_of(q, (0, -1, 0)) for q in (M, half_, full_))
        new = list(tab)
        new[f1] = -1 if kind == "home" else pick({tab[f0]})
        new[f2] = pick({new[f1], tab[f0]}) if kind == "spread" else -1
        for f_ in range(6):
            if f_ not in (f0, f1, f2) and new[f_] == -1: new[f_] = int(rng.integers(0, 4))
        steps.append((t, ax, sg, M, tab, new)); M, tab, sg = np.round(full_), new, -sg          # the next time the other way
    plan[i] = (steps, M, tab)
for i in np.where(pos[:, 1] == DEPTH - 1)[0]:                  # the back is seen when a letter turns: mixed as well
    if rng.random() < .6: plan[i] = ([], np.eye(3), [-1, -1, int(rng.integers(0, 4)), -1, -1, -1])
paint = {i: (lambda tab, i=i: np.array([W_[i] if k < 0 else ACC[row[i]][k] for k in tab])) for i in plan}
tilt = np.radians(rng.normal(0, .7, (N, 3)))
TILT = np.array([about(0, a[0]) @ about(1, a[1]) for a in tilt])
base_col = np.ones((N, 6, 4), np.float32); base_col[:, :, :3] = W_[:, None]
gi_ = g_of[letter]                                             # group of every block
def shares(t, r):
    n = k_ = 0
    for i in F_[row[F_] == r]:
        k = -1
        for (t0, ax, sg, M, tab, new) in plan.get(i, ([],))[0]:
            u = groups[gi_[i]].clock(t) - t0
            if u >= 0: k = new[side_of(about(ax, sg * turn_at(u)) @ M, (0, -1, 0))]
        n += k == -1; k_ += 1
    return n / k_
if not os.environ.get("QUIET"):
    for r in range(3): print(ROWS[r][0], "own colour %", [(t, round(100 * shares(t, r))) for t in np.round(np.linspace(1, END - .1, 12), 1).tolist()], flush=True)

# every letter of the first word: aim at the block round which most is turning while we are right in front of it
for gi, g in enumerate(groups[:-2]):
    best = None; mine = [i for i in F_ if gi_[i] == gi]; ta, tb = g.clock(g.near - .05), g.clock(g.leave)
    gain = {j: sum(turn_at(tb - t) - turn_at(ta - t) for t, _ in visits[j]) for j in mine}
    for i in mine:
        v = sum(gain[j] * math.exp(-((pos[i, 0] - pos[j, 0]) ** 2 / 6 + (pos[i, 2] - pos[j, 2]) ** 2 / 2.5)) for j in mine)
        if best is None or v > best[0]: best = (v, i)
    g.aim = pos[best[1]] - g.h; g.aim[1] = 0
    print("look at", g.name, np.round(g.aim, 1), "turning there", round(best[0], 1), flush=True)

# ---- camera: a wide lens while the letters come (strong depth), a calmer one for the whole title
def camera(t):
    k = float(soft5((t - TL['cam']) / 3.0)); lens = 28 + 14 * k
    dist = fit * lens / 36 * (1.17 + .05 * k)
    yaw = math.radians(-5 + 4 * math.sin(t * .5) + 9 * math.sin(math.pi * float(soft5((t - TL['yaw']) / 4.8))))
    look = np.array([0, 0, -.8])
    c = look + np.array([math.sin(yaw) * dist, -math.cos(yaw) * dist, dist * .075])
    d = look - c
    return c, d / np.linalg.norm(d), lens
FARD = 72 + BACK * .75
def path(g, t):
    """place of the middle of a group, its turn round the upright axis, and how close it is (distance)"""
    c, d, _ = camera(t); right = np.cross(d, [0, 0, 1]); right /= np.linalg.norm(right)
    e_in = 1 - (1 - min(max((t - g.a) / (g.near - g.a), 0), 1)) ** 3
    e_out = float(soft5((t - g.leave) / (g.home - g.leave)))
    k = float(soft3((t - g.near + .15) / (g.leave - g.near + .15)))
    D = g.d0 * (g.d1 / g.d0) ** k
    low = np.array([0, 0, -12.5]) if g.name == "third" else np.zeros(3)
    H_ = c + d * D - g.aim * (1 - .9 * k) + low
    far_ = c + d * FARD + np.array([0, 0, 10.0])
    # in: along the line of sight, even in the logarithm of the distance, so the size grows steadily
    lg = (FARD / D) ** (1 - e_in)
    P = H_ + d * D * (lg - 1)
    P = P * (1 - e_out) + g.h * e_out
    # one turn on the way in (finished before it is right in front of us), a slow drift while close, one turn on the way back
    spin = -2 * math.pi * (1 - soft3((t - g.a) / ((g.near - g.a) * (.90 if g.d0 < 12 else 1.12)))) + 2 * math.pi * soft3((t - g.leave - .08) / (g.home - g.leave - .08))
    drift = math.radians(16 if g.d0 < 30 else 9) * (-1 + 2 * k) * soft3((t - g.a) / (g.near - g.a)) * (1 - e_out)
    P = P + d * (float(np.interp(t, TT, g.push)) if g.now is None else g.now)
    return P, float(spin + drift), float(np.linalg.norm(P - c))
half_h = lambda g: (max(pos[gi_ == groups.index(g), 2]) - min(pos[gi_ == groups.index(g), 2])) / 2 + .5
low_floor = lambda g: low + half_h(g) + .5
def pose(t):
    B_, p = TILT.copy(), pos.copy()
    clocks = [g.clock(t) for g in groups]
    places = [path(g, t) for g in groups]
    near = np.array([1 - float(soft3((q[2] - 20) / 28)) for q in places])
    for i, (steps, M_end, tab_end) in plan.items():
        M, out, tt = (steps[0][3], 0, clocks[gi_[i]]) if steps else (M_end, 0, 0)
        for (t0, ax, sg, M0, tab0, new) in steps:
            if tt < t0: break
            u = tt - t0
            out = float(soft5(u / OUTS) * (1 - soft5((u - VISIT + OUTS) / OUTS))); M = about(ax, sg * turn_at(u)) @ M0
        B_[i] = TILT[i] @ M
        p[i, 1] -= DEEP[i] * (1 + .15 * near[gi_[i]]) * out           # close to us the blocks come out further: more depth
    RL = []
    for l in range(n_l):
        A = np.eye(3)
        if lrow[l] == 2:
            k, n = order[l], int((lrow == 2).sum()); a = 2 * math.pi * float(soft5((t - REV0 - .06 * k) / REV_T))
            A = about(k % 2, a if k % 4 < 2 else -a)
        RL.append(A)
    RL = np.array(RL)[letter]
    p = np.einsum("nij,nj->ni", RL, p - hub[letter]) + hub[letter]
    RG = np.array([about(0, q[1]) for q in places])[gi_]; PG = np.array([q[0] for q in places])[gi_]; HG = np.array([g.h for g in groups])[gi_]
    p = np.einsum("nij,nj->ni", RG, p - HG) + PG
    RW = [np.eye(3)] * 3
    for r, (t0, ln, ax, sg) in enumerate(WORD_TURN): RW[r] = about(ax, sg * 2 * math.pi * float(soft5((t - t0) / ln)))
    settle = math.radians(5) * math.sin(math.pi * float(np.clip((t - TL['settle']) / 1.5, 0, 1)))
    RW = np.array([about(0, settle * (1, -1, 1)[r]) @ RW[r] for r in range(3)])
    w = np.array([1.0 if t > groups[gi].home or r else 0.0 for gi, r in ((g, lrow[np.where(g_of == g)[0][0]]) for g in range(len(groups)))])[gi_]
    q = np.einsum("nij,nj->ni", RW[row], p - hub_w[row]) + hub_w[row]
    p = np.where((w > 0)[:, None], q, p); RWn = np.where((w > 0)[:, None, None], RW[row], np.eye(3))
    R = np.einsum("nij,njk,nkl,nlm->nim", RWn, RG, RL, B_)
    cy = np.sqrt(R[:, 0, 0] ** 2 + R[:, 1, 0] ** 2); ok = cy > 1e-5
    rot = np.stack([np.where(ok, np.arctan2(R[:, 2, 1], R[:, 2, 2]), np.arctan2(-R[:, 1, 2], R[:, 1, 1])), np.arctan2(-R[:, 2, 0], cy), np.where(ok, np.arctan2(R[:, 1, 0], R[:, 0, 0]), 0)], 1)
    return p, rot, near[gi_], places
GAP = float(os.environ.get("GAP", "2.6"))                      # no block comes nearer to the camera than this many blocks (else we fly through it and the picture goes black)
def nearest(t, push=None):
    """for each group: distance of its nearest block that we can see, with an extra push away from us"""
    for k_, g in enumerate(groups): g.now = 0 if push is None else push[k_]
    p, _, _, _ = pose(t); c, d, _ = camera(t); v = p - c; dep = v @ d; dist = np.linalg.norm(v, axis=1); side = np.linalg.norm(v - np.outer(dep, d), axis=1)
    see = (dist < GAP) | ((dep > -1) & (side < np.maximum(dep, 0) * .74 + 1.2)); out = np.full(len(groups), 99.0)
    for k_, g in enumerate(groups):
        m_ = see & (gi_ == k_)
        if t >= g.a and m_.any(): out[k_] = min(dep[m_].min(), dist[m_].min())
    for g in groups: g.now = None
    return out
TT = np.arange(0, END + .001, 1 / 60); need = np.zeros((len(TT), len(groups)))
for a_, t in enumerate(TT):
    for _ in range(12):
        short = GAP - nearest(t, need[a_])
        if (short < .02).all(): break
        need[a_] += np.maximum(short, 0) * 1.05
wide_ = lambda x, n_: np.max([np.roll(x, q, 0) for q in range(-n_, n_ + 1)], 0)
bell = np.hanning(17); bell /= bell.sum()
soft_ = np.array([np.convolve(np.pad(q, 8, "edge"), bell, "valid") for q in wide_(need, 8).T]).T      # eases in and out, never less than needed
for k_, g in enumerate(groups): g.push = soft_[:, k_]
gaps = np.array([nearest(t, [float(np.interp(t, TT, g.push)) for g in groups]).min() for t in np.arange(0, END, 1 / FPS)])
moved = np.where([max(np.interp(f_ / FPS, TT, g.push) for g in groups) > .005 for f_ in range(round(END * FPS))])[0]
print("nearest block to the camera %.2f, longest push %.1f, frames moved: %s" % (gaps.min(), soft_.max(), ",".join(map(str, moved))), flush=True)
if gaps.min() < GAP - .3: sys.exit("Error: a block flies through the camera")
def frame(f):
    t = f / FPS; h = BLUR / 2 / FPS
    p0, r0, near, places = pose(t - h)
    p1, r1 = pose(t + h)[:2] if BLUR else (p0, r0)
    C = base_col.copy()
    for i, (steps, M_end, tab_end) in plan.items():
        col = paint[i](steps[0][4] if steps else tab_end)
        for (t0, ax, sg, M0, tab0, new) in steps:
            u = groups[gi_[i]].clock(t) - t0
            if u < 0: break
            m_ = float(soft5(u / (OUTS * .6))); col = paint[i](tab0) * (1 - m_) + paint[i](new) * m_
        C[i, :, :3] = col
    for i in range(6): pm.attributes["c%d" % i].data.foreach_set("color", C[:, i].ravel())
    pm.vertices.foreach_set("co", ((p0 + p1) / 2).astype(np.float32).ravel())
    pm.attributes["go"].data.foreach_set("vector", (p1 - p0).astype(np.float32).ravel())
    pm.attributes["rotA"].data.foreach_set("vector", r0.astype(np.float32).ravel()); pm.attributes["rotB"].data.foreach_set("vector", r1.astype(np.float32).ravel())
    pm.attributes["near"].data.foreach_set("value", near.astype(np.float32))
    pm.attributes["size"].data.foreach_set("value", np.array([1.0 if t >= g.a else 0.0 for g in groups], np.float32)[gi_])
    pm.update(); po.update_tag()
    # sharp on whoever is closest to us, soft behind
    c, d, lens = camera(t); focus = np.linalg.norm(np.array([0, 0, -.8]) - c) - 1; full = focus
    for g, q in zip(groups, places):
        if t >= g.a:
            w_ = float(soft3((t - g.near + .25) / .25) * (1 - soft3((t - g.leave) / .4)))
            focus = min(focus, max(q[2] - 1.5, .5) * w_ + full * (1 - w_))
    cam.location, cam.rotation_euler, ca.lens = c, Vector(d).to_track_quat("-Z", "Y").to_euler(), lens
    ca.dof.use_dof, ca.dof.focus_distance, ca.dof.aperture_fstop = True, focus, lens / 1000 / float(os.environ.get("IRIS", ".07"))
    if ENV in ("white", "dark"):                               # the big lights drift slowly, so the shine travels over the metal
        lamps[0].location.x = (-62 - 14 * math.cos(t * .6)) * U
        lamps[3].location.x = (-40 + 60 * float(soft5(t / (END - 1)))) * U
        close = max([0] + [float(1 - soft3((q[2] - 22) / 26)) for g, q in zip(groups, places) if t >= g.a])
        up = np.cross(np.cross(d, [0, 0, 1]), d); at_ = c - d * 16 + up * 15 + np.cross(d, [0, 0, 1]) * (10 - 5 * math.sin(t * 1.3))
        eye.location = at_; eye.rotation_euler = Vector(c + d * 12 - at_).to_track_quat("-Z", "Y").to_euler(); k_ = max(close, .01)      # it shrinks instead of fading: a lamp that is off would be mirrored as a black board
        eye.data.size, eye.data.size_y, eye.data.energy = 46 * k_, 20 * k_, float(os.environ.get("EYE", "15000")) * LIGHT * k_ * k_
        if close < .01: eye.location = (0, 0, 900)
        lamps[2].location.z = (30 + 8 * math.sin(t * .7)) * U
if os.environ.get("PLAN"): sys.exit(0)
sc.render.use_motion_blur, sc.render.motion_blur_shutter = BLUR > 0, max(BLUR, .01)
T0 = time.time()
os.makedirs(OUT, exist_ok=True)
for f in ([int(v) for v in os.environ["FRAMES"].split(",")] if os.environ.get("FRAMES") else range(F0, min(F1, round(END * FPS) - 1) + 1, ST)):
    p = os.path.join(OUT, "f_%04d.png" % f)
    if os.path.exists(p): continue
    sc.frame_set(f); frame(f)
    sc.render.filepath = os.path.join(OUT, "new.png"); bpy.ops.render.render(write_still=True); os.replace(sc.render.filepath, p)
    print("frame", f, round(time.time() - T0, 1), flush=True)
