"""Builds every 3D model once and keeps them in one file. blender -b --factory-startup -P assets.py -- OUT.blend"""
import sys, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.environ["S2M_CORE"]]; sys.dont_write_bytecode = True
import bpy, time; bpy.ops.wm.read_factory_settings(use_empty=True)
from kit import *; import folk, props
OUT = sys.argv[sys.argv.index("--") + 1]; t0 = time.time()
folk.santa(); folk.snowman(); T = props.tree(3.5, 1.12, 900)
by = {}
for o in list(bpy.data.objects):
    n = o.name.split(".")[0]
    if n in ("bead", "cap") and o.parent: by.setdefault(n, []).append(o)
    if n == "bulb" and o.parent: by.setdefault("bulb" + o.data.materials[0].name, []).append(o)
for n, l in by.items(): props.weld(n, l)
print("folk and tree", round(time.time() - t0, 1), flush=True)
# firs of the forest: two shapes, light, one mesh each
src = props.hidden("forest_src"); g = props.needlemat("needle_far", "#0a2f1c", "#103f26", .5); br = bpy.data.materials["wood"]
for k in range(2):
    tw = [props.twig("ftw%d%d" % (k, i), src, g, br, 230, seed=20 + i + 5 * k, snow=.8) for i in range(2)]; obs, _ = props.fir("ff", 4.2, 1.25 + .15 * k, tw, 17, 30 + k, trunk=br)
    mats = {}
    for o in obs: mats.setdefault(o.data.materials[0].name, []).append(o)
    par = empty("forest%d" % k)
    for n, l in mats.items(): attach(props.weld("forest_%d_%s" % (k, n), l), par)
sizes = [(.34, .34, .30), (.44, .30, .22), (.26, .26, .36), (.38, .38, .18), (.30, .30, .30), (.24, .34, .26), (.40, .28, .30), (.22, .22, .22)]
for k in range(8): props.gift(k, sizes[k], "gift%d" % k)
for k in range(6): props.sweet(k).name = "sweet%d" % k
props.cane().name = "cane0"; props.coin().name = "coin0"
for k, (w, d, h, c) in enumerate(((2.6, 2.2, 1.5, "#8c3b2a"), (2.2, 2.2, 1.9, "#6b3568"), (3.0, 2.4, 1.6, "#3f6076"), (2.4, 2.0, 1.4, "#a9a196"))): props.house("house%d" % k, w, d, h, c, k + 1)
props.streetlamp("post0")
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=False); print("saved", len(bpy.data.objects), "objects", round(time.time() - t0, 1), flush=True)
