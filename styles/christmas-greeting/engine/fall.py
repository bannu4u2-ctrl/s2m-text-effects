"""Gifts and sweets really fall (rigid bodies). blender -b --factory-startup -P fall.py -- title.json OUT.npz"""
import sys, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.environ["S2M_CORE"]]; sys.dont_write_bytecode = True
import bpy, json, math, time, numpy as np; from place import places
T = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf8")); OUT = sys.argv[sys.argv.index("--") + 2]; W = places(T["size"]); FPS, NF = 30, int(T["seconds"] * 30); rng = np.random.default_rng(T.get("seed", 25)); t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, NF + 1; sc.gravity = (0, 0, -5.2); bpy.ops.rigidbody.world_add(); rw = sc.rigidbody_world; rw.substeps_per_frame, rw.solver_iterations = 12, 20; rw.point_cache.frame_start, rw.point_cache.frame_end = 1, NF + 1
def body(o, kind, shape, mass=1, fric=.7, bounce=.25):
    bpy.context.view_layer.objects.active = o; [x.select_set(x == o) for x in sc.objects]; bpy.ops.rigidbody.object_add(type=kind); b = o.rigid_body; b.collision_shape, b.friction, b.restitution = shape, fric, bounce
    if kind == "ACTIVE": b.mass = mass; b.linear_damping, b.angular_damping = .05, .12
    b.use_margin = True; b.collision_margin = .004; return b
def cube(name, s, loc=(0, 0, 0)): bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.name = name; o.scale = s; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return o
def cyl(r, h, loc): bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=24); return bpy.context.object
body(cube("floor", (40, 40, 1), (0, 0, -.5)), "PASSIVE", "BOX", fric=.9, bounce=.12)
for n, r in (("santa", .56), ("snowman", .52)): x, y, _ = W[n]; body(cyl(r, 120, (x, y, 60)), "PASSIVE", "CYLINDER", bounce=.3)
x, y, k = W["tree"]; body(cyl(1.0 * k, 120, (x, y, 60)), "PASSIVE", "CYLINDER")
SZ = [(.34, .34, .30), (.44, .30, .22), (.26, .26, .36), (.38, .38, .18), (.30, .30, .30), (.24, .34, .26), (.40, .28, .30), (.22, .22, .22)]
(fx0, fx1), (fy0, fy1) = W["fall"]; items = []
kinds = [("gift%d" % (i % 8), SZ[i % 8], 1.0) for i in range(W["gifts"])] + [("sweet%d" % (i % 6), (.21, .09, .09), .12) for i in range(W["sweets"])] + [("cane0", (.12, .03, .28), .12)] * 10 + [("coin0", (.104, .104, .028), .1)] * 18
order = rng.permutation(len(kinds)); top = W["mid"] + W["height"] / 2 + .4; SPEED = 3.0; spots = []
for n, i in enumerate(order):                              # everything falls at a gentle, steady speed; who starts higher comes later
    kind, s, mass = kinds[i]; g = kind.startswith("gift"); k = rng.uniform(.9, 1.2) if g else rng.uniform(1.0, 1.35); go = 2.3 + 6.9 * (n / len(kinds)) ** .9
    o = cube(kind, tuple(q * k for q in s)); size = .5 * k * float(np.linalg.norm(s))
    for _ in range(200):
        y = rng.uniform(fy0, fy1) if g or rng.random() < .8 else rng.uniform(fy0 - .9, fy0); p = np.array([rng.uniform(fx0, fx1), y, top + SPEED * go + rng.uniform(-.2, .5)])
        if all(np.linalg.norm(p - q) > size + z for q, z in spots): break
    spots.append((p, size)); o.location = p; o.rotation_euler = rng.uniform(-3, 3, 3); b = body(o, "ACTIVE", "BOX", mass, .6, .30); b.linear_damping, b.angular_damping = 1 - math.exp(-5.2 / SPEED), .25; items.append((o, kind, k, int(go * 30)))
M = np.empty((NF, len(items), 4, 4), np.float32)
for f in range(NF):
    sc.frame_set(f + 1); dg = bpy.context.evaluated_depsgraph_get()
    for i, (o, *_) in enumerate(items): M[f, i] = np.array(o.evaluated_get(dg).matrix_world)
    if f and f % 60 == 0: print("fall", f, round(time.time() - t0, 1), flush=True)
np.savez_compressed(OUT, M=M, kind=[k for _, k, _, _ in items], size=[k for _, _, k, _ in items], go=[g for *_, g in items]); P = M[-1, :, :3, 3]; print("end: x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f, still moving %.4f" % (P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(), P[:, 2].min(), P[:, 2].max(), np.abs(M[-1] - M[-15]).max()), round(time.time() - t0, 1))
