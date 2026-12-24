"""Metal Spin, colour blocks. Letters come to our eyes one by one and go home; every block turns only in its own place. The camera stands still.
The turning is drawn inside each block's sides: two faces share the square, their edge travels, and each mirrors the studio like a turned face would.
blender -b --factory-startup -P scene.py -- SPEC.json OUTFOLDER STARS.json     (FRAMES=1,2,3 for single pictures, PLAN=1 only checks)"""
import bpy, sys, math, os, json, numpy as np
from mathutils import Vector
sys.dont_write_bytecode = True; sys.path.insert(0, os.environ["S2M_CORE"]); import in_blender
SPEC, OUT, STARS = (os.path.abspath(v) for v in sys.argv[-3:])
spec = json.load(open(SPEC, encoding="utf-8")); (W, H), TM, B, FPS = spec["size"], spec["time"], spec["B"], 30
ENV, ENGINE, SPP, STUDIO = "white", "cycles", os.environ.get("SPP", "10"), bool(spec.get("studio"))
lin = lambda h: np.array([(lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)])
ROWS = [r["text"] for r in spec["rows"]]; NUM = len(ROWS)                            # NUM: the row of the phone number, below all others
HIGH, GAP_ROWS, DEPTH = [r["high"] for r in spec["rows"]], 2.6, 3
KX, KY = 36 / 42 * min(1, W / H), 36 / 42 * min(1, H / W)                              # width and height the camera sees, for every unit of distance
rng = np.random.default_rng(5)
ss = lambda a: (lambda x: x * x * (3 - 2 * x))(np.clip(a, 0, 1))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
link = lambda o: (sc.collection.objects.link(o), o)[1]

pos, row, letter_all, word_all, LET = [], [], [], [], []                                 # LET: (row, letter in the row)
for r, R in enumerate(spec["rows"]):
    base = len(LET); LET += [(r, k) for k in range(len(R["word"]))]
    for d in range(DEPTH):
        for x, y, k in R["cells"]:
            pos.append((x + .5 - R["wide"] / 2, d, sum(HIGH[r + 1:]) + (len(ROWS) - 1 - r) * GAP_ROWS + y + .5)); row.append(r); letter_all.append(base + k); word_all.append(R["word"][k])
pos, row, letter_all, word_all = np.array(pos), np.array(row), np.array(letter_all), np.array(word_all)
N, front, NL = len(pos), pos[:, 1] == 0, len(LET)
pos[:, 2] -= (pos[:, 2].max() + .5) / 2
wide_t = np.ptp(pos[:, 0]) + 1; wide = 76.0                                             # wide: the measure the studio and the camera were built for
n_title = N; T_TOP, T_LOW = pos[:, 2].max() + .5, pos[:, 2].min() - .5
NUMBER = spec["number"]["text"] if spec["number"] else ""; dig_ = np.zeros((0, 2), int)
# drawn by hand, 7 x 10 blocks, strokes two blocks thick, so no digit can be taken for another
DIG = {"0": ".XXXXX. XXXXXXX XX...XX XX...XX XX...XX XX...XX XX...XX XX...XX XXXXXXX .XXXXX.", "9": ".XXXXX. XXXXXXX XX...XX XX...XX XXXXXXX .XXXXXX .....XX .....XX .XXXXXX .XXXXX.",
       "6": ".XXXXX. XXXXXX. XX..... XX..... XXXXXX. XXXXXXX XX...XX XX...XX XXXXXXX .XXXXX.", "5": "XXXXXXX XXXXXXX XX..... XX..... XXXXXX. XXXXXXX .....XX .....XX XXXXXXX XXXXXX.",
       "3": "XXXXXX. XXXXXXX .....XX .....XX ..XXXXX ..XXXXX .....XX .....XX XXXXXXX XXXXXX.", "7": "XXXXXXX XXXXXXX .....XX ....XX. ....XX. ...XX.. ...XX.. ..XX... ..XX... ..XX...",
       "4": "....XX. ...XXX. ..XXXX. .XX.XX. XX..XX. XXXXXXX XXXXXXX ....XX. ....XX. ....XX.", "8": ".XXXXX. XXXXXXX XX...XX XX...XX .XXXXX. .XXXXX. XX...XX XX...XX XXXXXXX .XXXXX.",
       "2": ".XXXXX. XXXXXXX XX...XX .....XX ....XXX ...XXX. ..XXX.. .XXX... XXXXXXX XXXXXXX", "1": "...XX.. ..XXX.. .XXXX.. .XXXX.. ...XX.. ...XX.. ...XX.. ...XX.. .XXXXXX .XXXXXX",
       "+": "....... ....... ...XX.. ...XX.. .XXXXXX .XXXXXX ...XX.. ...XX.. ....... .......", "-": "....... ....... ....... ....... .XXXXX. .XXXXX. ....... ....... ....... ......."}
NS, SIDE_K, NZ, ND, NUMX = .46, .80, 0, 0, []                                           # block size under the title; beside the title everything is SIDE_K of that
if NUMBER:
    x_c = 0.0
    for c in NUMBER:                                                                     # a space is half a digit wide
        if c == " ": x_c += 4.6
        else: NUMX.append(x_c); x_c += 9.2
    ND = len(NUMX); mid_c = (NUMX[0] + NUMX[-1]) / 2; NUMX = [v - mid_c for v in NUMX]; NS = min(.46 * min(max(1 / B, 1), 1.5), .95 * wide_t / (NUMX[-1] - NUMX[0] + 9.2)) if wide_t > 40 else .46
    NZ = T_LOW - 1.7 - 5 * NS; add_, dl_ = [], []
    for q_, ch in enumerate(NUMBER.replace(" ", "")):
        for d in (0, 1):
            for y_, line in enumerate(DIG[ch].split()):
                for x_, c in enumerate(line):
                    if c == "X": add_.append(((NUMX[q_] + x_ - 3) * NS, d * NS, NZ + (4.5 - y_) * NS)); dl_.append((q_, d))
    pos = np.vstack([pos, add_]); row = np.concatenate([row, np.full(len(add_), NUM)]); dig_ = np.array(dl_); front = np.concatenate([front, dig_[:, 1] == 0])
    letter_all = np.concatenate([letter_all, NL + dig_[:, 0]]); word_all = np.concatenate([word_all, np.zeros(len(add_), int)]); N = len(pos)
LOOKZ = ((T_TOP + (NZ - 5 * NS if NUMBER else T_LOW)) / 2 - 1.05) * B                   # the middle of everything, a breath higher than the picture's middle
pos, T_TOP, T_LOW, NZ = pos * B, T_TOP * B, T_LOW * B, NZ * B; NS *= B; wide_t *= B     # one common measure: small blocks for a long title, large for a short one
print("blocks", N, "size", B, "in the number", len(dig_), flush=True)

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
# ---- the drawn turn, only on the front side. turn = (angle, direction x, direction z); tilt = (lean x, lean z, light of the letter's own edge)
tv = node(nt, "ShaderNodeSeparateXYZ"); L(inst("turn")["Vector"], tv.inputs[0]); th_, dx_, dz_ = tv.outputs
tl = node(nt, "ShaderNodeSeparateXYZ"); L(inst("tilt")["Vector"], tl.inputs[0]); tx_, tz_, lg_ = tl.outputs
s0 = node(nt, "ShaderNodeSeparateXYZ"); L(node(nt, "ShaderNodeAttribute", attribute_name="spot", attribute_type="GEOMETRY").outputs["Vector"], s0.inputs[0]); px_, _, pz_ = s0.outputs
A_ = lambda a, b_: math_("ADD", a, b_)
M_ = lambda a, b_: math_("MULTIPLY", a, b_)
S_ = lambda a, b_: math_("SUBTRACT", a, b_)
c_ = lambda i: math_("COMPARE", at, i, .1)
f_, r_, k_, l_, t_, o_ = (c_(i) for i in range(6)); lat = S_(1, A_(t_, o_)); fb, rl, ud = S_(f_, k_), S_(r_, l_), S_(t_, o_)      # front, right, back, left, top, bottom
ps_x, ps_y, ps_z = px_, s0.outputs[1], pz_
px_ = A_(A_(M_(ps_x, A_(fb, A_(t_, o_))), M_(ps_y, rl)), 0); pz_ = A_(M_(ps_z, lat), M_(ps_y, ud)); isf = 1.0; isfront = f_
ext = M_(.95, A_(math_("ABSOLUTE", dx_), math_("ABSOLUTE", dz_)))
s_ = A_(math_("DIVIDE", A_(M_(px_, dx_), M_(pz_, dz_)), ext), .5)                       # 0..1 across the block, the way it turns
sn, cs_ = math_("SINE", th_), math_("COSINE", th_)
w_ = math_("DIVIDE", sn, A_(sn, cs_))                                                    # share of the square the arriving face has
open_ = math_("SQRT", math_("MAXIMUM", M_(2, M_(sn, cs_)), 0))                           # 0 when a face stands straight, 1 half way
def step_(e0, e1, v):
    n = node(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); L(v, n.inputs["Value"])
    for q, x in (("From Min", e0), ("From Max", e1)):
        if isinstance(x, (int, float)): n.inputs[q].default_value = x
        else: L(x, n.inputs[q])
    return n.outputs["Result"]
soft_ = A_(M_(open_, .075), .0005)
old_ = step_(S_(w_, soft_), A_(w_, soft_), s_); new_ = S_(1, old_)                       # leaving face, arriving face
LEAN = .74                                                                               # how far a drawn face leans, against a real one
tA, tB = M_(th_, LEAN), M_(S_(th_, math.pi / 2), LEAN)
side_n = A_(M_(old_, math_("SINE", tA)), M_(new_, math_("SINE", tB))); face_n = A_(M_(old_, math_("COSINE", tA)), M_(new_, math_("COSINE", tB)))
gn = node(nt, "ShaderNodeNewGeometry"); w2o = node(nt, "ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT"); L(gn.outputs["Normal"], w2o.inputs[0]); wn0 = node(nt, "ShaderNodeVectorMath", operation="NORMALIZE"); L(w2o.outputs[0], wn0.inputs[0]); g_sep = node(nt, "ShaderNodeSeparateXYZ"); L(wn0.outputs[0], g_sep.inputs[0])
nv = node(nt, "ShaderNodeCombineXYZ")
sx1, sz1, fn1 = M_(side_n, dx_), M_(side_n, dz_), S_(face_n, 1)
L(A_(g_sep.outputs[0], A_(A_(M_(sx1, A_(fb, A_(t_, o_))), M_(fn1, rl)), tx_)), nv.inputs[0]); L(A_(g_sep.outputs[1], A_(A_(M_(sx1, rl), M_(sz1, ud)), M_(fn1, M_(-1, fb)))), nv.inputs[1]); L(A_(g_sep.outputs[2], A_(A_(M_(sz1, lat), M_(fn1, ud)), tz_)), nv.inputs[2])
nrm = node(nt, "ShaderNodeVectorMath", operation="NORMALIZE"); o2w = node(nt, "ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="OBJECT", convert_to="WORLD"); L(nv.outputs[0], o2w.inputs[0]); L(o2w.outputs[0], nrm.inputs[0]); TURNED = nrm.outputs[0]
# the brushing is pressed together with its face
inA, inB = math_("DIVIDE", S_(s_, w_), math_("MAXIMUM", S_(1, w_), .02)), math_("DIVIDE", s_, math_("MAXIMUM", w_, .02))
push_ = M_(M_(S_(A_(M_(old_, inA), M_(new_, inB)), s_), ext), isf)
face_no = A_(at, M_(isf, M_(7, A_(inst("face")["Fac"], new_))))
two = node(nt, "ShaderNodeMix", data_type="RGBA"); L(new_, two.inputs["Factor"]); 
for q_, n0, n1 in (("A", "cB", "cA"), ("B", "cC", "cB")):      # the other sides are one colour ahead: they come to rest first
    z = node(nt, "ShaderNodeMix", data_type="RGBA"); L(isfront, z.inputs["Factor"]); L(inst(n0)["Color"], z.inputs["A"]); L(inst(n1)["Color"], z.inputs["B"]); L(z.outputs["Result"], two.inputs[q_])
mf = node(nt, "ShaderNodeMix", data_type="RGBA"); mf.inputs["Factor"].default_value = 1; L(last, mf.inputs["A"]); L(two.outputs["Result"], mf.inputs["B"])
dim = A_(M_(isf, A_(M_(old_, A_(.55, M_(.45, cs_))), M_(new_, A_(.55, M_(.45, sn))))), S_(1, isf))
dc = node(nt, "ShaderNodeVectorMath", operation="SCALE"); L(mf.outputs["Result"], dc.inputs[0]); L(dim, dc.inputs["Scale"]); last = dc.outputs[0]
# light on the travelling edge, and on the edge that crosses the whole letter
dist_ = math_("DIVIDE", S_(s_, w_), .085); line_ = M_(M_(math_("POWER", 2.718, M_(-1, M_(dist_, dist_))), open_), isf)
wm = node(nt, "ShaderNodeMix", data_type="RGBA"); wm.inputs["Factor"].default_value = .45; L(two.outputs["Result"], wm.inputs["A"]); wm.inputs["B"].default_value = (1, .96, .90, 1)
EM = wm.outputs["Result"]; EDGE = float(os.environ.get("EDGE", ".45")); L(A_(M_(line_, M_(EDGE, A_(.55, lg_))), M_(M_(lg_, isf), EDGE * .22)), (es := node(nt, "ShaderNodeVectorMath", operation="SCALE")).inputs["Scale"]); L(EM, es.inputs[0])
sf = node(nt, "ShaderNodeVectorMath", operation="SCALE"); L(two.outputs["Result"], sf.inputs[0]); sf.inputs["Scale"].default_value = float(os.environ.get("SELF", ".085")); ea_ = node(nt, "ShaderNodeVectorMath", operation="ADD"); L(es.outputs[0], ea_.inputs[0]); L(sf.outputs[0], ea_.inputs[1])
L(ea_.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1      # a breath of its own colour, so gold stays gold where the room is dark
# brushing: hair-fine lines running round the block; every block has its own
sp = node(nt, "ShaderNodeSeparateXYZ"); L(node(nt, "ShaderNodeAttribute", attribute_name="spot", attribute_type="GEOMETRY").outputs["Vector"], sp.inputs[0])
x_, y_, z_ = sp.outputs; x_, z_ = A_(x_, M_(push_, dx_)), A_(z_, M_(push_, dz_))
ends = math_("GREATER_THAN", at, 3.5)
along = math_("ADD", x_, math_("MULTIPLY", y_, math_("SUBTRACT", 1, ends)))
across = math_("ADD", math_("MULTIPLY", z_, math_("SUBTRACT", 1, ends)), math_("MULTIPLY", y_, ends))
def lines(fine, long_, detail):
    v = node(nt, "ShaderNodeCombineXYZ")
    L(math_("MULTIPLY", along, long_), v.inputs[0]); L(math_("MULTIPLY", across, fine), v.inputs[1]); L(math_("ADD", math_("MULTIPLY", inst("seed")["Fac"], 97), face_no), v.inputs[2])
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
L(fine, bump.inputs["Height"]); L(TURNED, bump.inputs["Normal"]); L(bump.outputs[0], b.inputs["Normal"]); L(TURNED, b.inputs["Coat Normal"])
L(math_("ADD", .07, math_("MULTIPLY", broad, .16)), b.inputs["Roughness"])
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
b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .45, .03       # a thin clear polish over the brushing: the crisp studio lights
block.materials.append(m)

# points carry the blocks: place, turn, size and four colours each
pm = bpy.data.meshes.new("points")
pm.from_pydata(pos.tolist(), [], [])
po = link(bpy.data.objects.new("points", pm))
for i in range(6):
    pm.color_attributes.new("c%d" % i, "FLOAT_COLOR", "POINT")
for q in "ABC": pm.color_attributes.new("c" + q, "FLOAT_COLOR", "POINT")
pm.attributes.new("seed", "FLOAT", "POINT").data.foreach_set("value", rng.random(N).astype(np.float32))
pm.attributes.new("home", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", pos.astype(np.float32).ravel())
for n_, t_ in (("rotA", "FLOAT_VECTOR"), ("rotB", "FLOAT_VECTOR"), ("go", "FLOAT_VECTOR"), ("size", "FLOAT"), ("near", "FLOAT"), ("turn", "FLOAT_VECTOR"), ("tilt", "FLOAT_VECTOR"), ("face", "FLOAT")):
    pm.attributes.new(n_, t_, "POINT")
ng = bpy.data.node_groups.new("inst", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gi, go = node(ng, "NodeGroupInput"), node(ng, "NodeGroupOutput")
ip, oi = node(ng, "GeometryNodeInstanceOnPoints"), node(ng, "GeometryNodeObjectInfo")
oi.inputs["Object"].default_value = bo
BLUR = float(os.environ.get("BLUR", ".30"))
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
low = pos[:, 2].min() - 1.4 * B
BACK = 75.0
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
    SUN_AT = Vector((-58 * U, -92 * U, 62 * U)); sun = soft("sun", SUN_AT, (0, 0, 0), 5 * U, 5 * U, float(os.environ.get("SUN", "42000")) * U * U, (1, .97, .92)); lamps.append(sun)      # one small hard light high on the left: the flashes come from it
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
    c_.denoiser = "OPENIMAGEDENOISE"; c_.denoising_use_gpu = gpu and W * H < 4e6      # 4K does not fit into a small graphics card with its denoiser
    c_.max_bounces, c_.glossy_bounces, c_.diffuse_bounces, c_.sample_clamp_indirect = 3, 3, 1, 3
    c_.denoising_prefilter, c_.adaptive_threshold = os.environ.get("PRE", "ACCURATE"), float(os.environ.get("ADAPT", ".05"))
    c_.denoising_input_passes = os.environ.get("DPASS", "RGB_ALBEDO")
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
END = TM["end"]; K = TM["k"]; HOME1 = TM["first"][-1][3]                      # times below are the plan's own seconds; K stretches them to the asked length
soft3 = lambda a: (lambda x: x * x * (3 - 2 * x))(np.clip(a, 0, 1))
soft5 = lambda a: (lambda x: x ** 3 * (10 - 15 * x + 6 * x * x))(np.clip(a, 0, 1))
order = list(LET)
D8 = [(1, 0), (-1, 0), (0, 1), (0, -1), (.707, .707), (-.707, .707), (.707, -.707), (-.707, -.707)]
rg = np.random.default_rng(11)
order += [(NUM, q_) for q_ in range(ND)]; size_ = np.where(row == NUM, NS, B)
is_front = front.copy(); fi = np.arange(N); nF = N; lf = letter_all; P = pos[:, [0, 2]]          # from here on every block of every layer turns
# the camera stands still, where the reveal ended
lens = 42.0; dist = wide * lens / 36 * 1.22 * 1.13; ca.sensor_fit = 'AUTO'; yaw = math.radians(-5 + 4 * math.sin(11.9 * .5)); look = np.array([0, 0, LOOKZ])
cpos = look + np.array([math.sin(yaw) * dist, -math.cos(yaw) * dist, dist * .075]); cdir = (look - cpos) / np.linalg.norm(look - cpos)
cam.location, cam.rotation_euler, ca.lens = cpos, Vector(look - cpos).to_track_quat("-Z", "Y").to_euler(), lens
# ---- who comes when: the same moments as in the reveal, so its sound fits. start, before our eyes, leaves, home | nearest distance, then the distance where the whole letter is clear
class G: pass
groups, g_of = [], np.zeros(len(order), int)
def group(name, ls, a, near, leave, home, d0, d1):
    g = G(); g.name, g.a, g.near, g.leave, g.home, g.d0, g.d1 = name, a, near, leave, home, d0, d1
    for l in ls: g_of[l] = len(groups)
    m_ = np.isin(letter_all, ls); g.num = None; g.h = (pos[m_].min(0) + pos[m_].max(0)) / 2; groups.append(g)
row_letters = lambda r: [l for l, o_ in enumerate(order) if o_[0] == r]
for k, (u_, v) in enumerate(zip(spec["units"], TM["first"])):                            # one letter, or a few together when there is little time
    base = [l for l, o_ in enumerate(order) if o_[0] == u_["row"]][0]; ls = [base + i for i in u_["letters"]]; e_ = np.ptp(pos[np.isin(letter_all, ls)], 0) + B
    D1 = max(31 * (e_[2] / 13) * (36 / 42 * 9 / 16) / KY, e_[0] / (KX * .80)); rad = math.hypot(e_[0] / 2, 1.5 * B)
    group("first%d" % k, ls, *v, max(D1 * (13 if k == 0 else 19 if k % 2 and k < len(TM["first"]) - 1 else 15) / 31, rad * 1.35 + 3 * B), D1); groups[-1].unit = True
for j, (r, v) in enumerate(zip(spec["later"], TM["rows"])):                                # the other lines as a whole
    w_ = np.ptp(pos[row == r][:, 0]) + B; D_ = max(w_ / (KX * (.7614 if j % 2 == 0 else .7451)), .75 * dist); group("row%d" % r, row_letters(r), *v, D_, D_ * (99 / 95 if j % 2 == 0 else 120 / 119)); groups[-1].unit = False; h_ = groups[-1].h[2] - LOOKZ
    groups[-1].drop = max(1.10092 * h_, HIGH[r] * B / 2 - .45 * KY * D_) if h_ < 0 else .6 * h_ if h_ > 4 * B else 0.0
if NUMBER:                                                                              # upright digits, one under the other beside the title, then under it
    half_ = KX * dist / 2; NX = min(max(wide_t / 2 + 6.4, 44.4 * KX * 42 / 36 if spec["later"] else 0), .955 * half_ - 3.5 * NS * SIDE_K); n_ = max(ND - 1, 1); up_, lo_ = T_TOP - 5 * NS * SIDE_K, NZ; pit = (up_ - lo_) / n_
    if pit < 12 * NS * SIDE_K:                                                          # a short title: smaller digits, then a longer column
        SIDE_K = max(min(SIDE_K, pit / (12 * NS)), .62); pit = max(pit, 11.6 * NS * SIDE_K); floor_, roof_ = pos[:, 2].min() - .8 * B, LOOKZ + KY * dist * .455      # between the floor and the upper edge of the picture
        room_ = lambda: roof_ - floor_ - 10 * NS * SIDE_K
        for _ in range(4): pit = min(pit, room_() / n_); SIDE_K = min(SIDE_K, pit / (11.6 * NS))
        lo_ = float(np.clip((up_ + lo_) / 2 - pit * n_ / 2, floor_ + 5 * NS * SIDE_K, max(roof_ - 5 * NS * SIDE_K - pit * n_, floor_ + 5 * NS * SIDE_K))); up_ = lo_ + pit * n_
    for k in range(ND):
        d_ = .055 * 9 / max(n_, 9) * k; group("n%d" % k, [NL + k], 0, .001, TM["number"] + d_, TM["number"] + .85 + d_, 0, 0); g = groups[-1]; g.unit = False; g.num = np.array([NX, 0, up_ - k * (up_ - lo_) / n_])
gi_ = g_of[letter_all]; HG = np.array([g.h for g in groups])[gi_]
FARD = 72 + BACK * .75 + 60
def path(g, t):
    """middle of the group, its turn round the upright axis, distance to our eyes"""
    if g.num is not None:                                                              # stands still, then one curve down and in, with one turn
        e = (t - g.leave) / (g.home - g.leave); ez, ex, e_ = float(soft5(e / .72)), float(soft5((e - .16) / .84)), float(soft3(e))
        P_ = np.array([g.num[0] + (g.h[0] - g.num[0]) * ex, g.h[1] - 5 * math.sin(math.pi * ex) ** 1.5, g.num[2] + (g.h[2] - g.num[2]) * ez]); return P_, 2 * math.pi * e_, float(np.linalg.norm(P_ - cpos))
    e_in = 1 - (1 - min(max((t - g.a) / (g.near - g.a), 0), 1)) ** 3
    e_out = float(soft5((t - g.leave) / (g.home - g.leave)))
    k = float(soft3((t - g.near + .10) / ((g.leave - g.near) * .62 + .10)))                # nearest first, then the whole letter stands clear
    D = g.d0 * (g.d1 / g.d0) ** k; lg = (FARD / D) ** (1 - e_in)
    P_ = cpos + cdir * D * lg - np.array([0, 0, -g.drop if not g.unit else 0])
    P_ = P_ * (1 - e_out) + g.h * e_out
    s_in = -2 * math.pi * (1 - float(soft3((t - g.a) / ((g.near - g.a) * .98))))           # one turn on the way in
    s_out = 2 * math.pi * float(soft3((t - g.leave - .04) / (g.home - g.leave - .08)))      # one turn on the way home
    if not g.unit: s_out = 0                                      # a word has its own full turn a little later; one is enough
    drift = math.radians(13 if g.unit else 6) * (-1 + 2 * k) * float(soft3((t - g.a) / (g.near - g.a))) * (1 - e_out)
    face_us = yaw * (1 - e_out)                                                            # square to the camera while it is out
    return P_, s_in + s_out + drift + face_us, float(np.linalg.norm(P_ - cpos))
def spin_(a): c_, s_ = math.cos(a), math.sin(a); return np.array([[c_, -s_, 0], [s_, c_, 0], [0, 0, 1]])
def pose(t):
    pl = [path(g, t) for g in groups]; RG = np.array([spin_(q[1]) for q in pl])[gi_]
    zoom = np.array([1.0 if g.num is None else SIDE_K + (1 - SIDE_K) * float(soft5((t - g.leave) / (g.home - g.leave))) for g in groups])[gi_]
    p = np.einsum("nij,nj->ni", RG, (pos - HG) * zoom[:, None]) + np.array([q[0] for q in pl])[gi_]
    a = np.array([q[1] for q in pl])[gi_]; rot = np.stack([a * 0, a * 0, a], 1)
    for j_, (r_, (t0, ln)) in enumerate(zip(spec["later"], TM["turns"])):                 # each later line turns once as a whole: round the upright axis, the next one over the level axis
        b_ = 2 * math.pi * float(soft5((t - t0) / ln))
        if b_ <= 0: continue
        m_ = row == r_; c_, s_ = math.cos(b_), math.sin(b_); W_1 = spin_(b_) if j_ % 2 == 0 else np.array([[1, 0, 0], [0, c_, -s_], [0, s_, c_]])
        p[m_] = (p[m_] - WM[r_]) @ W_1.T + WM[r_]; RG[m_] = W_1 @ RG[m_]
        if j_ % 2 == 0: rot[m_, 2] += b_
        else: rot[m_] = (b_, 0, 0)
    size_[row == NUM] = 1.03 * NS * zoom[row == NUM]; return p, rot, pl, RG
WM = [(pos[row == r].min(0) + pos[row == r].max(0)) / 2 for r in range(NUM)]

# ---- the blocks: half make one cycle, half two; some keep their word's colour, the others show six
turns = np.zeros(nF, int); way = np.zeros((nF, 2, 2)); u = np.zeros(nF); own_ = np.zeros(nF, bool); LD = []
KEEP = float(os.environ.get("KEEP", ".45"))
for l, (r, k) in enumerate(order):
    ii = np.where(lf == l)[0]; turns[ii] = np.where(rg.permutation(len(ii)) < len(ii) / 2 + (l % 2) * .5 - .25, 1, 2); own_[ii] = False
    for m_, share_ in ((is_front[ii], KEEP if r < NUM else .90), (~is_front[ii], .68 if r < NUM else .92)): jj = ii[m_]; own_[jj] = rg.permutation(len(jj)) < share_ * len(jj)      # fewer many-coloured blocks behind and inside
    d = np.array(D8[(l * 3 + r) % 8]); LD.append(d); a = P[ii] @ d; u[ii] = (a - a.min()) / max(np.ptp(a), 1)
for i in range(nF):
    j = rg.integers(0, 10); way[i] = (D8[j], D8[j]) if j < 8 else (D8[rg.integers(0, 2)], D8[rg.integers(2, 4)])
LD = np.array(LD); jit = rg.random((nF, 3))
print("front blocks", is_front.sum(), "all", nF, "one cycle %d, two cycles %d, keep their colour %d, many colours %d" % ((turns == 1).sum(), (turns == 2).sum(), own_.sum(), (~own_).sum()), flush=True)
mixc = lambda a, b_, k: lin(a) * (1 - k)[:, None] + lin(b_) * k[:, None]
# the approved metals, by the colour that is picked for the word; any other colour is used exactly as picked, with near tones of its own
GOLD = lambda k: [mixc("#ffc23a", "#ffb52c", k), mixc("#ffe190", "#ffd474", k), mixc("#de8c1a", "#cc7810", k), mixc("#ffd05a", "#ffbe3c", k)]
WHEAT = lambda k: [mixc("#dba75a", "#cf9a4c", k), mixc("#ebc78c", "#e4bc7c", k), mixc("#c18f4a", "#b58342", k), mixc("#e0b470", "#d8a962", k)]
BLUES = lambda k: [mixc("#2b70ff", "#983cf6", k), mixc("#4f8dff", "#b066ff", k), mixc("#2438b8", "#5a1fae", k), mixc("#3a76ff", "#9c48f5", k)]
FIRE = lambda k: [mixc("#ff8c1a", "#ff7a14", k), mixc("#ffad4e", "#ff9c3e", k), mixc("#d85c0a", "#c44e08", k), mixc("#ff9a30", "#ff8a24", k)]
METALS = {"#ffbe2e": GOLD, "#4a48f2": BLUES, "#f8660c": FIRE, "#dcb06a": WHEAT}
def tones(hex_, k):      # white becomes silver metal, so that it stands out from the white studio
    if hex_ in METALS: return METALS[hex_](k)
    c = lin(hex_); c = c * (.42 if c.min() > .45 else 1); o_ = np.ones((len(k), 1)); return [o_ * c, o_ * (c + (1 - c) * .22), o_ * c * .62, o_ * (c + (1 - c) * .09)]
COL = [r["colours"] for r in spec["rows"]] + ([[spec["number"]["colour"]]] if NUMBER else []); T4 = np.zeros((N, 4, 3)); hexs = np.array([COL[r][w] for r, w in zip(row, word_all)])
for r in range(len(COL)):
    for w in range(len(COL[r])):
        m_ = (row == r) & (word_all == w)
        if not m_.any(): continue
        x = pos[m_, 0]; k = (x - x.min()) / max(np.ptp(x), 1e-6)
        T4[m_] = np.stack(tones(COL[r][w], soft3(np.clip(k * .86 + .14 * (1 - (pos[m_, 2] - pos[m_, 2].min()) / max(np.ptp(pos[m_, 2]), 1e-6)), 0, 1))), 1)
SIX = np.array([lin(c) for c in ("#e3202a", "#0fa04c", "#1b57f2", "#8a2be2", "#eef0f4", "#ffc21f", "#ff7d14")])      # red green blue purple white yellow orange
OWN6 = {"#ffbe2e": (0, 1, 2, 3, 4), "#4a48f2": (0, 1, 5, 4, 6), "#f8660c": (2, 1, 3, 4, 5), "#dcb06a": (0, 1, 2, 3, 4)}      # the five besides the word's own
for h_ in set(hexs) - set(OWN6): d_ = np.linalg.norm(np.cbrt(SIX) - np.cbrt(lin(h_)), axis=1); OWN6[h_] = tuple(sorted(np.argsort(d_)[2:].tolist()))      # the two nearest to the word's colour stay out
FACE = np.zeros((nF, 11, 3))                                                              # colour of every face in the order it comes, 0 .. 8
for i in range(nF):
    w = T4[fi[i]]
    if own_[i]: seq = [w[0], w[1], w[2], w[3], w[0], w[2], w[1], w[3], w[0], w[0], w[0]]
    else: c5 = SIX[rg.permutation(OWN6[hexs[i]])]; seq = [w[0], c5[0], c5[1], c5[2], w[0], c5[3], c5[4], c5[0], w[0], w[0], w[0]]
    if turns[i] == 1: seq = seq[:4] + [w[0]] * 7
    FACE[i] = seq
one = np.ones((N, 1), np.float32)
for i in range(6): pm.attributes["c%d" % i].data.foreach_set("color", np.hstack([T4[:, 0] * (.85 if i else 1), one]).astype(np.float32).ravel())
# speed ramp: fast while a letter comes, slow while it stands before us, fast on the way home, steady after that. one curve per letter, one end per block
g_all = np.array([(g.a, g.near, g.leave, g.home) for g in groups]); XT = np.arange(-.5, END + .5, 1 / 240)
FIN = END + np.where(row == NUM, -1.45, np.where(is_front, -1.5, -2.05)) - .35 * jit[:, 1] - np.where(own_, .15, 0)      # inner and side blocks come to rest first, the many-coloured front ones last
NU = len(spec["units"]); S0 = {**{k: 0 for k in range(NU)}, **{NU + j_: 1 if j_ == 0 else 3 for j_ in range(len(spec["later"]))}}                                             # the later words are already turning when they appear
def ramp(k, fin):
    a, near, leave, home = g_all[k]; have = 8 - S0.get(k, 0)
    if groups[k].num is not None: r_ = np.where(XT < leave, .62, np.where(XT < home, 1.9, .8))
    else:
        fixed = 2.4 * (near - a) + .72 * (leave - near) + 2.6 * (home - leave); r_ = np.where(XT < near - .04, 2.4, np.where(XT < leave, .72, np.where(XT < home, 2.6, max((have - fixed) / max(fin - home, .3), .25))))
    r_ = np.where((XT < a) | (XT > fin), 0, r_); bell = np.hanning(61); r_ = np.convolve(np.pad(r_, 30, "edge"), bell / bell.sum(), "valid"); r_ = np.where((XT < a) | (XT > fin), 0, r_)
    c = np.cumsum(r_); return c / c[-1]
FQ = np.round(FIN * 20) / 20; CURVE = {(k, f_): ramp(k, f_) for k, f_ in set(zip(gi_.tolist(), FQ.tolist()))}; CK = [np.where((gi_ == k) & (FQ == f_))[0] for k, f_ in CURVE]; CV = list(CURVE.values())
s0_ = np.array([S0.get(k, 0) for k in range(len(groups))])[gi_] / 8; late_ = .10 * (u - .5) + .10 * (jit[:, 0] - .5)      # a wave through the letter, and a little chance
def state(t):
    """for every block: which face stands (0..8) and the angle of the turn that is under way"""
    S = np.empty(N)
    for ii, c in zip(CK, CV): S[ii] = np.interp(t, XT, c)
    S = s0_ + (1 - s0_) * S; S = np.clip(S + late_ * 4 * S * (1 - S), 0, 1) * turns * 4
    q = np.minimum(np.floor(S + 1e-9), turns * 4); f = np.clip(S - q, 0, 1); k = np.where((way[:, 0] != way[:, 1]).any(1) | (q >= turns * 4 - 1), 1, .55)
    return q.astype(int), ((1 - k) * f + k * soft3(f)) * math.pi / 2
def leans(t, beat=0.0):
    """the finished word turns once more, but only in how it mirrors: a lean and a line of light cross it"""
    lean, line = np.zeros(nF), np.zeros(nF); rw = row[fi]; ax = (P[:, 0] - P[:, 0].min()) / np.ptp(P[:, 0])
    for r_, t0, ln in [(r_, HOME1 + .9, 1.5) for r_ in range(NUM) if r_ not in spec["later"]] + [(r_, a_ + (.2 if j_ % 2 == 0 else .15), 1.3 if j_ % 2 == 0 else 1.1) for j_, (r_, (a_, _)) in enumerate(zip(spec["later"], TM["turns"]))]:
        y = float(np.clip((t - t0) / ln, 0, 1)); m_ = rw == r_
        lean += m_ * (.24 if r_ not in spec["later"] else 0) * math.sin(2 * math.pi * float(soft3(y))) * math.sin(math.pi * y); line += m_ * .9 * np.exp(-(((-.2 + 1.4 * float(soft3(y))) - ax) / .08) ** 2) * math.sin(math.pi * y)
    z = float(np.clip((t - (END - 1.55)) / 1.4, 0, 1)) if t < END - .05 else beat; lean += .12 * math.sin(math.pi * z) ** 2; line += .8 * np.exp(-(((-.2 + 1.4 * float(soft3(z))) - ax) / .09) ** 2) * math.sin(math.pi * z)
    d = LD[lf]; return lean * d[:, 0], lean * d[:, 1], line
def aim(v): lamps[0].location.x = (-62 - 14 * math.cos(v * .6)) * U; lamps[3].location.x = (-40 + 60 * float(soft5(v / 11))) * U; lamps[2].location.z = (30 + 8 * math.sin(v * .7)) * U
eye.location = (0, 0, 900)
def clock(f_):
    """picture number -> the plan's own seconds, and how far a later line of light has come"""
    s_ = f_ / FPS; return min(s_ / K, END), max([0.0] + [(s_ - b_) / 1.4 for b_ in spec["beats"] if 0 <= s_ - b_ < 1.4])
def frame(f_):
    t, beat = clock(f_); h = BLUR / 2 / FPS / K; q, th = state(t); p0, r0, pl, _ = pose(t - h); p1, r1 = pose(t + h)[:2]
    turn, tilt, face, cA, cB, cC = np.zeros((N, 3), np.float32), np.zeros((N, 3), np.float32), np.zeros(N, np.float32), T4[:, 0].copy(), T4[:, 0].copy(), T4[:, 0].copy()
    w = way[np.arange(nF), q % 2]; turn[:, 1] = 1; turn[fi] = np.stack([th, w[:, 0], w[:, 1]], 1); face[fi] = q % 4
    cA[fi] = FACE[np.arange(nF), q]; cB[fi] = FACE[np.arange(nF), q + 1]; cC[fi] = FACE[np.arange(nF), q + 2]; tilt[fi] = np.stack(leans(t, beat), 1)
    for n_, v in (("turn", turn), ("tilt", tilt), ("rotA", r0), ("rotB", r1), ("go", p1 - p0)): pm.attributes[n_].data.foreach_set("vector", v.astype(np.float32).ravel())
    near = np.array([1 - float(soft3((q_[2] / B / 1.5 - 20) / 28)) for q_ in pl])[gi_]
    for n_, v in (("face", face), ("near", near), ("size", (t >= np.array([g.a for g in groups])[gi_]) * size_)): pm.attributes[n_].data.foreach_set("value", v.astype(np.float32))
    for n_, c in (("cA", cA), ("cB", cB), ("cC", cC)): pm.attributes[n_].data.foreach_set("color", np.hstack([c, one]).astype(np.float32).ravel())
    pm.vertices.foreach_set("co", ((p0 + p1) / 2).astype(np.float32).ravel()); pm.update(); po.update_tag()
    aim(t)
    # sharp on the letter before us; the far ones only a little softer
    full = dist - 1; fo = full
    for g, q_ in zip(groups, pl):
        if t >= g.a and g.num is None: w_ = float(soft3((t - g.near + .25) / .25) * (1 - soft3((t - g.leave) / .4))); fo = min(fo, (q_[2] - 1) * w_ + full * (1 - w_))
    ca.dof.use_dof, ca.dof.focus_distance, ca.dof.aperture_fstop = True, fo, lens / 1000 / float(os.environ.get("IRIS", ".03"))
    close = max([0] + [float(1 - soft3((q_[2] / B / 1.5 - 22) / 26)) for g, q_ in zip(groups, pl) if t >= g.a and g.num is None]); rt = np.cross(cdir, [0, 0, 1]); up = np.cross(rt, cdir)
    at_ = cpos - cdir * 16 + up * 15 + rt * (10 - 5 * math.sin(t * 1.3)); k_ = max(close, .01)
    eye.location = at_ if close > .01 else (0, 0, 900); eye.rotation_euler = Vector(cpos + cdir * 18 - at_).to_track_quat("-Z", "Y").to_euler()
    eye.data.size, eye.data.size_y, eye.data.energy = 46 * k_, 20 * k_, float(os.environ.get("EYE", "15000")) * LIGHT * k_ * k_
# ---- flashes: where a drawn face truly mirrors the hard light into the camera. written down here, drawn afterwards by star7.py
LUCK = rg.random((nF, 9))
def flashes(t, beat=0.0):
    q, th = state(t); p, _, pl, RG = pose(t); w = way[np.arange(nF), q % 2]; lx, lz, line_l = leans(t, beat); out = []
    c0 = p[fi]; v = cpos - c0; dv = np.linalg.norm(v, axis=1); v /= dv[:, None]; l_ = np.array(SUN_AT) - c0; l_ /= np.linalg.norm(l_, axis=1)[:, None]; hv = v + l_; hv /= np.linalg.norm(hv, axis=1)[:, None]
    on = t >= np.array([g.a for g in groups])[gi_]; share = np.sin(th) / (np.sin(th) + np.cos(th)); right = np.cross(cdir, [0, 0, 1]); right /= np.linalg.norm(right); up = np.cross(right, cdir)
    far_ = np.where(dv / B > 60, .22, 0)                                                   # far away fewer of them: a sparkle, not a shower
    def put_(g, x, which):
        for i in np.where((g > .10) & on[fi])[0]:
            r_ = x[i] - cpos; D = r_ @ cdir; ray = r_ / np.linalg.norm(r_); a = p[on] - cpos; along_ = a @ ray; off = np.linalg.norm(a - np.outer(along_, ray), axis=1)
            if ((off < .47 * size_[on]) & (along_ < np.linalg.norm(r_) - 1.0 * B) & (along_ > 0)).any(): continue                      # another block stands before it
            k = lens / ca.sensor_width / D; col = FACE[i, min(q[i] + which, 8)]
            out.append([round(float(.5 + (r_ @ right) * k), 5), round(float(.5 - (r_ @ up) * k * W / H), 5), round(float(g[i]), 3), round(float(k * size_[i]), 5), *[round(float(c), 3) for c in col]])
    for which, ang, mid_ in ((0, th * .74, (1 + share) / 2), (1, (th - math.pi / 2) * .74, share / 2)):
        n_ = np.stack([np.sin(ang) * w[:, 0] + lx, -np.cos(ang), np.sin(ang) * w[:, 1] + lz], 1); n_ /= np.linalg.norm(n_, axis=1)[:, None]
        g = np.clip(np.einsum("ni,ni->n", np.einsum("nij,nj->ni", RG[fi], n_), hv), 0, 1) ** 200
        g *= np.clip((share if which else 1 - share) * 4, 0, 1) * np.clip((LUCK[np.arange(nF), np.minimum(q + which, 8)] - .30 - far_) / .3, 0, 1) * is_front
        ext_ = .95 * np.abs(w).sum(1); spot_ = np.stack([w[:, 0] * (mid_ - .5) * ext_, np.full(nF, -.5), w[:, 1] * (mid_ - .5) * ext_], 1)
        x = c0 + np.einsum("nij,nj->ni", RG[fi], spot_) * size_[:, None]
        put_(g, x, which)
    F_d = np.einsum("nji,nj->ni", RG[fi], hv); a_, b2 = -F_d[:, 1], F_d[:, 0] * w[:, 0] + F_d[:, 2] * w[:, 1]; ph = np.arctan2(b2, a_)
    in_ = (ph < th * .74) & (ph > (th - math.pi / 2) * .74); g = np.hypot(a_, b2).clip(0, 1) ** 160 * in_ * np.sqrt(np.clip(np.sin(2 * th), 0, 1)) * np.clip((LUCK[np.arange(nF), (q + 4) % 9] - .55 - far_) / .2, 0, 1) * is_front
    ext_ = .95 * np.abs(w).sum(1); spot_ = np.stack([w[:, 0] * (share - .5) * ext_, np.full(nF, -.5), w[:, 1] * (share - .5) * ext_], 1); put_(g, c0 + np.einsum("nij,nj->ni", RG[fi], spot_) * size_[:, None], 0)
    ln_ = line_l * np.clip((LUCK[:, 8] - .86) / .05, 0, 1) * is_front * (row < NUM)                             # the round corner nearest to the light sparkles when the last lines of light pass
    put_(np.clip(ln_ * 1.1, 0, 1), c0 + np.einsum("nij,nj->ni", RG[fi], np.tile([-.38, -.47, .38], (nF, 1))) * size_[:, None], 0)
    return sorted(out, key=lambda o_: -o_[2] * o_[3])
# checks
q_, th_e = state(END); todo = [int(v) for v in os.environ["FRAMES"].split(",")] if os.environ.get("FRAMES") else list(range(0, spec["frames"], 3 if spec["draft"] else 1))
near_b = min(np.linalg.norm(pose(t)[0] - cpos, axis=1).min() for t in np.arange(0, HOME1, .05)) / B; ok_ = bool((q_ == turns * 4).all() and th_e.max() < 1e-6); off_ = np.abs(pose(END)[0] - pos).max()
print("end = whole cycles:", ok_, "nearest block %.1f" % near_b, "home error %.5f" % off_, flush=True)
if not ok_ or off_ > 1e-3 or near_b < 2.6: sys.exit("the plan of the movement is not good")      # a block closer than that would cover the camera
js = {str(f): flashes(*clock(f)) for f in todo}; json.dump(js, open(STARS[:-5] + "_%04d.json" % (todo or [0])[0], "w")); print("flashes per picture: median %d highest %d" % (np.median([len(j) for j in js.values()]), max(len(j) for j in js.values())), flush=True)
if os.environ.get("PLAN"): sys.exit(0)
sc.render.use_motion_blur, sc.render.motion_blur_shutter = BLUR > 0, max(BLUR, .01); os.makedirs(OUT, exist_ok=True)
path_ = lambda f: os.path.join(OUT, "f_%04d.png" % f); left_ = [f for f in todo if not os.path.exists(path_(f))]
if len(left_) < len(todo): print("kept", len(todo) - len(left_), flush=True)
for f in left_:
    sc.frame_set(f); frame(f); sc.render.filepath = os.path.join(OUT, "new.png"); bpy.ops.render.render(write_still=True); os.replace(sc.render.filepath, path_(f)); print("frame", f, flush=True)
