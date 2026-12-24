"""Santa and the snowman."""
from kit import *

def stripes(m, a, b, scale, axis="Z", soft=.02):
    t, bs = nodes(m); c = N(t, "ShaderNodeTexCoord"); s = N(t, "ShaderNodeSeparateXYZ"); t.links.new(c.outputs["Object"], s.inputs[0])
    w = N(t, "ShaderNodeMath", operation="MULTIPLY"); w.inputs[1].default_value = scale; t.links.new(s.outputs[axis], w.inputs[0])
    f = N(t, "ShaderNodeMath", operation="PINGPONG"); f.inputs[1].default_value = 1; t.links.new(w.outputs[0], f.inputs[0])
    r = N(t, "ShaderNodeMapRange"); r.inputs[1].default_value, r.inputs[2].default_value = .5 - soft, .5 + soft; t.links.new(f.outputs[0], r.inputs[0])
    x = N(t, "ShaderNodeMix", data_type="RGBA"); x.inputs["A"].default_value, x.inputs["B"].default_value = (*lin(a), 1), (*lin(b), 1); t.links.new(r.outputs[0], x.inputs["Factor"]); t.links.new(x.outputs["Result"], bs.inputs["Base Color"]); return m

SWIRL = lambda r: np.stack([.9 * wob(r, 15, 1), .9 * wob(r, 15, 4), .7 * wob(r, 13, 7) - .55], -1)

def santa(fine=1.0, hair=1.0):
    S = .011 / fine; H = lambda n: int(n * hair)
    red = bump(mat("velvet", "#a00812", .75, Sheen_Weight=.7, Sheen_Roughness=.35, Sheen_Tint="#ff8a80"), 90, .25, .004)
    skin = mat("skin", "#eda583", .5, Subsurface_Weight=.25, Subsurface_Scale=.03, Specular_IOR_Level=.4); skin.node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (1, .35, .2)
    rosy = mat("rosy", "#e8836f", .4, Subsurface_Weight=.3, Subsurface_Scale=.03)
    black = bump(mat("leather", "#0c0b0c", .28, Coat_Weight=.5, Coat_Roughness=.12), 60, .12, .003); gold = mat("gold", "#ffc24a", .18, 1)
    glove = bump(mat("glove", "#f4f1ea", .8, Sheen_Weight=.4), 120, .3, .003); under = mat("under", "#e9e5dc", .9); white = furmat("whitefur", "#fffaf2"); beardm = furmat("beardhair", "#f7f3ec", .38)
    root = empty("santa"); hip = empty("santa_body", (0, 0, .45), root); head = empty("santa_head", (0, 0, 1.13), hip)
    bpy.context.view_layer.update(); body, onhead = [], []
    # legs and boots stay on the ground
    leg = clay("legs", lambda p: join(.05, *[limb(p, (s * .15, .02, .30), (s * .15, .02, .55), .105, .175) for s in (-1, 1)]), (-.4, -.25, .12), (.4, .3, .7), S, red)
    boot = clay("boots", lambda p: np.minimum(*[cut(.02, join(.10, limb(p, (s * .155, .03, .12), (s * .155, .03, .29), .098, .125), egg(p, (s * .168, -.10, .080), (.108, .19, .088))), p[..., 2] - .02) for s in (-1, 1)]), (-.35, -.33, -.02), (.35, .22, .42), S * .8, black)
    for s in (-1, 1):
        c = clay("bootcuff", lambda p: ring(p, (s * .155, .03, .315), .118, .034, squash=1.3), (s * .155 - .2, -.17, .2), (s * .155 + .2, .23, .4), S, under); attach(c, root); fur("f", c, H(14000), .048, .0010, white, seed=3 + s, clump=22, comb=SWIRL, lift=.6, seg=6)
    for o in (leg, boot): attach(o, root)
    # coat
    coat = lambda p: cut(.03, join(.09, egg(p, (0, 0, .80), (.415, .365, .40)), egg(p, (0, .0, .56), (.425, .385, .22)), egg(p, (0, .01, 1.05), (.31, .24, .16))), p[..., 2] - .43)
    body.append(clay("coat", lambda p: coat(p) + .006 * wob(p, 9, 2) + .004 * np.sin(np.arctan2(p[..., 1], p[..., 0]) * 14) * np.clip((.68 - p[..., 2]) * 5, 0, 1), (-.52, -.48, .36), (.52, .46, 1.28), S, red))
    hem = clay("hem", lambda p: np.abs(coat(p + V(0, 0, 0)) - .0) * .0 + np.hypot(np.minimum(0, 0) + coat(np.stack([p[..., 0], p[..., 1], np.full(p.shape[:-1], .50)], -1)), (p[..., 2] - .46) / 1.25) - .052, (-.56, -.52, .34), (.56, .5, .58), S, under); body.append(hem); fur("f", hem, H(60000), .058, .0011, white, seed=5, clump=22, comb=SWIRL, lift=.6, seg=6)
    strip = clay("strip", lambda p: np.maximum(np.abs(coat(p)) - .032, np.maximum(np.abs(p[..., 0]) - .05, p[..., 1])) - .012, (-.12, -.5, .45), (.12, -.1, 1.2), S * .8, under); body.append(strip); fur("f", strip, H(26000), .030, .0010, white, seed=6, clump=22, comb=SWIRL, lift=.6, seg=6)
    belt = clay("belt", lambda p: np.maximum(np.abs(coat(p) - .012) - .016, np.abs(p[..., 2] - .74) - .05) - .008, (-.52, -.48, .66), (.52, .46, .82), S * .8, black); body.append(belt)
    y0 = -.40; bk = clay("buckle", lambda p: np.maximum(box(p, (0, y0, .74), (.095, .022, .075), .015), -box(p, (0, y0, .74), (.062, .2, .043), .01)), (-.13, -.46, .64), (.13, -.34, .84), .005, gold); body.append(bk)
    body.append(clay("prong", lambda p: limb(p, (-.08, y0 - .012, .74), (.03, y0 - .02, .74), .010, .010), (-.11, -.45, .71), (.06, -.38, .77), .004, gold))
    collar = clay("collar", lambda p: ring(p, (0, -.01, 1.15), .20, .055, (0, -.18, 1)), (-.32, -.32, 1.02), (.32, .3, 1.28), S, under); body.append(collar); fur("f", collar, H(26000), .058, .0010, white, seed=8, clump=22, comb=SWIRL, lift=.6, seg=6)
    # head
    face = lambda p: join(.035, egg(p, (0, -.03, 1.33), (.205, .195, .235)), egg(p, (.105, -.165, 1.300), (.070, .060, .058)), egg(p, (-.105, -.165, 1.300), (.070, .060, .058)), egg(p, (.21, .0, 1.33), (.03, .035, .05)), egg(p, (-.21, .0, 1.33), (.03, .035, .05)))
    sock = lambda p: cut(.02, cut(.02, face(p), ball(p, (.080, -.214, 1.383), .046)), ball(p, (-.080, -.214, 1.383), .046))
    onhead.append(clay("face", sock, (-.28, -.28, 1.08), (.28, .2, 1.58), .0055, skin))
    onhead.append(clay("nose", lambda p: join(.02, egg(p, (0, -.262, 1.322), (.044, .042, .040)), ball(p, (.03, -.24, 1.312), .022), ball(p, (-.03, -.24, 1.312), .022)), (-.08, -.33, 1.26), (.08, -.19, 1.38), .004, rosy))
    for s in (-1, 1):
        c = (s * .080, -.189, 1.383); eye = empty("eye", c); bpy.context.view_layer.update(); attach(eye, head)
        w = lathe("white", [(.048 * math.sin(a), .048 * math.cos(a)) for a in np.linspace(0, math.pi, 25)], mat("sclera", "#f6f3ee", .12, Coat_Weight=1)); w.location = c; attach(w, eye)
        for nm, r0, off, col in (("iris", .0265, .0012, "#2f7fc4"), ("pupil", .0155, .0020, "#050505")):
            q = lathe(nm, [(r0 * k, -math.sqrt(max((.048 + off) ** 2 - (r0 * k) ** 2, 0))) for k in np.linspace(0, 1, 8)], mat(nm, col, .08, Coat_Weight=1)); q.location = c; q.rotation_euler.x = math.radians(-84); attach(q, eye)
        spark = lathe("spark", [(.0056 * math.sin(a), .0056 * math.cos(a)) for a in np.linspace(0, math.pi, 9)], glow("spark", "#ffffff", 3)); spark.location = (c[0] - .011, c[1] - .0478, c[2] + .013); attach(spark, eye)
        lid = lathe("lid", [(.0512 * math.sin(a), .0512 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 14)], skin); lid.location = c; lid.rotation_euler.x = math.radians(-34); bpy.context.view_layer.update(); attach(lid, head); lid.name = "santa_lid"
        low = lathe("lowlid", [(.0505 * math.sin(a), -.0505 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 14)], skin); low.location = c; low.rotation_euler = (math.radians(33), math.radians(-9 * s), 0); bpy.context.view_layer.update(); attach(low, head)
        brow = clay("brow", lambda p: chain(p, [(s * .034, -.226, 1.494), (s * .088, -.226, 1.512), (s * .152, -.186, 1.462)], [.010, .015, .007]), (min(0, s * .18), -.28, 1.42), (max(0, s * .18), -.13, 1.53), .004, under); onhead.append(brow)
        fur("f", brow, H(3500), .026, .0009, beardm, comb=(s * .9, 0, .15), seed=11 + s, curl=.1)
    wav = lambda p: .010 * np.sin(np.arctan2(p[..., 0], -p[..., 1] - .02) * 15 + 5 * wob(p, 6, 1) + p[..., 2] * 16)
    beard = clay("beard", lambda p: cut(.03, join(.05, limb(p, (-.165, -.10, 1.27), (-.10, -.20, 1.12), .062, .085), limb(p, (.165, -.10, 1.27), (.10, -.20, 1.12), .062, .085), egg(p, (0, -.215, 1.13), (.165, .11, .105)), limb(p, (0, -.25, 1.06), (.01, -.36, .87), .125, .03)), egg(p, (0, -.285, 1.240), (.082, .06, .040))) + wav(p), (-.32, -.48, .78), (.32, .02, 1.40), .006, under)
    onhead.append(beard)
    fur("beardfur", beard, H(70000), lambda r: (.075 + .065 * np.clip((1.2 - r[:, 2:3]) * 3, 0, 1)) * (1 - .72 * np.clip((1.04 - r[:, 2:3]) * 8, 0, 1)), .0010, beardm, comb=lambda r: np.stack([-r[:, 0] * 1.5 + .35 * np.sin(r[:, 0] * 38 + r[:, 2] * 22), np.full(len(r), -.15), np.full(len(r), -1.5)], -1), seed=21, clump=60, curl=.16, seg=8, lift=.45, keep=lambda c, n: (np.abs(c[:, 0]) > .076) | (c[:, 2] < 1.195) | (c[:, 2] > 1.27))
    onhead.append(clay("mouth", lambda p: egg(p, (0, -.232, 1.240), (.080, .030, .040)), (-.1, -.29, 1.17), (.1, -.18, 1.30), .004, mat("mouth", "#5c0f12", .35)))
    onhead.append(clay("tongue", lambda p: egg(p, (0, -.250, 1.212), (.040, .024, .013)), (-.06, -.29, 1.19), (.06, -.21, 1.24), .003, mat("tongue", "#d4554f", .3)))
    onhead.append(clay("teeth", lambda p: np.maximum(egg(p, (0, -.240, 1.244), (.066, .030, .030)), 1.236 - p[..., 2]), (-.09, -.29, 1.2), (.09, -.19, 1.29), .003, mat("teeth", "#f8f4ea", .2, Coat_Weight=.6)))
    for s in (-1, 1):
        mo = clay("moust", lambda p: chain(p, [(s * .012, -.268, 1.278), (s * .070, -.268, 1.262), (s * .130, -.232, 1.264), (s * .178, -.188, 1.306)], [.024, .030, .020, .006], .02) + wav(p) * .25, (min(0, s * .22), -.33, 1.2), (max(-.0, s * .22) + (.02 if s < 0 else 0), -.14, 1.33), .004, under); onhead.append(mo)
        fur("moustfur", mo, H(14000), .062, .0010, beardm, comb=lambda r: np.stack([np.full(len(r), s * 1.1), np.full(len(r), .05), -.45 + 5 * np.clip(np.abs(r[:, 0]) - .1, 0, .2)], -1), seed=31 + s, clump=40, curl=.10, seg=7, lift=.35)
    hatp = [(0, .03, 1.51), (.01, .05, 1.64), (.06, .06, 1.77), (.16, .04, 1.83), (.26, -.02, 1.77), (.305, -.06, 1.66)]
    onhead.append(clay("hat", lambda p: cut(.01, chain(p, hatp, [.205, .165, .110, .070, .045, .030], .05), p[..., 2] + .42 * p[..., 1] - 1.515) + .006 * wob(p, 13, 4), (-.27, -.26, 1.42), (.42, .32, 1.98), .009, red))
    brim = clay("brim", lambda p: ring(p, (0, .005, 1.530), .198, .038, (0, .42, 1), 1.25), (-.30, -.30, 1.34), (.30, .31, 1.72), .009, under); onhead.append(brim); fur("f", brim, H(46000), .054, .0010, white, seed=41, clump=22, comb=SWIRL, lift=.6, seg=6)
    pom = clay("pom", lambda p: ball(p, (.312, -.068, 1.615), .046), (.24, -.14, 1.54), (.39, .01, 1.69), .008, under); onhead.append(pom); fur("f", pom, H(18000), .066, .0010, white, seed=42, clump=22, comb=SWIRL, lift=.6, seg=6)
    for o in body: attach(o, hip)
    for o in onhead: attach(o, head)
    # arms
    def arm(s, E, W, up, name, point=None, splay=1.55):
        Sh = (s * .29, .0, 1.05); a = empty(name + "_up", Sh, None); b = empty(name + "_low", E, None); bpy.context.view_layer.update(); attach(a, hip); attach(b, a)
        lo = np.minimum(np.minimum(Sh, E), W) - .2; hi = np.maximum(np.maximum(Sh, E), W) + .2
        u = clay("upper", lambda p: limb(p, Sh, E, .135, .108) + .005 * wob(p, 16, s), lo, hi, S, red); attach(u, a)
        d = V(*W) - V(*E); L = np.linalg.norm(d); d /= L; f = clay("fore", lambda p: limb(p, E, V(*W) - d * .02, .108, .088) + .005 * wob(p, 18, s + 2), lo, hi, S, red); attach(f, b)
        cu = clay("cuff", lambda p: ring(p, W, .070, .042, d, 1.25), V(*W) - .17, V(*W) + .17, S * .9, under); attach(cu, b); fur("f", cu, H(26000), .050, .0010, white, seed=51 + s, clump=22, comb=SWIRL, lift=.6, seg=6)
        z = d if point is None else V(*point) / np.linalg.norm(point); x = V(*up); x = x - z * (x @ z); x /= np.linalg.norm(x); y = np.cross(z, x); M = np.stack([x, y, z], 1)      # hand space: z along the fingers, x to the thumb, y out of the palm
        def hand(p):
            q = (p - V(*W)) @ M; fs = [limb(q, (k, 0, .13), (k * splay, -.006 * abs(i - 1.5), .13 + l), .025, .021) for i, (k, l) in enumerate(((.052, .085), (.018, .105), (-.017, .098), (-.050, .072)))]
            return join(.018, join(.03, egg(q, (0, 0, .085), (.078, .045, .085)), limb(q, (0, 0, -.01), (0, 0, .05), .05, .05)), limb(q, (.055, 0, .06), (.118, -.012, .125), .029, .023), *fs)
        c = V(*W) + z * .12; h = clay("hand", hand, c - .22, c + .22, .0065, glove); attach(h, b); return a, b
    wave = arm(-1, (-.50, -.03, 1.10), (-.57, -.09, 1.36), (1, 0, 0), "wave")
    hold = arm(1, (.50, -.12, .88), (.335, -.335, .90), (0, -.25, 1), "hold", (-1, -.42, .05), 1.1)
    return dict(root=root, hip=hip, head=head, wave=wave, hold=hold, lids=[o for o in bpy.data.objects if o.name.startswith("santa_lid")])

def snowman(fine=1.0):
    snow = bump(mat("packed", "#eef4fb", .62, Subsurface_Weight=.35, Subsurface_Scale=.05, Sheen_Weight=.2), 38, .55, .012); snow.node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (.5, .8, 1)
    coal = bump(mat("coal", "#0a0a0c", .4), 60, .8, .01); root = empty("snowman"); head = empty("snow_head", (0, 0, 1.06), root); bpy.context.view_layer.update()
    b = clay("snowbody", lambda p: cut(.02, join(.05, ball(p, (0, 0, .37), .43), ball(p, (0, -.01, .87), .305)), p[..., 2]) + .012 * wob(p, 7) + .005 * wob(p, 21, 3), (-.5, -.5, -.03), (.5, .5, 1.22), .013 / fine, snow); attach(b, root)
    h = clay("snowhead", lambda p: ball(p, (0, -.02, 1.27), .215) + .007 * wob(p, 9, 5) + .003 * wob(p, 26, 1), (-.27, -.29, 1.02), (.27, .25, 1.53), .010 / fine, snow); attach(h, head)
    def stone(c, r, par): q = clay("coal", lambda p: ball(p, c, r) + r * .16 * wob(p, 60, c[0] * 9), V(*c) - r * 1.5, V(*c) + r * 1.5, r / 6, coal); attach(q, par)
    for s in (-1, 1): stone((s * .078, -.218, 1.325), .027, head)
    for k in range(-3, 4): a = k * .40; x, z = .118 * math.sin(a), 1.268 - .092 * math.cos(a); stone((x, -.024 - math.sqrt(.215 ** 2 - x * x - (z - 1.27) ** 2), z), .0135, head)
    for z, y in ((.99, -.292), (.86, -.318), (.73, -.300)): stone((0, y, z), .025, root)
    car = mat("carrot", "#f26a12", .5); bump(car, 30, .5, .006); c = clay("carrot", lambda p: limb(p, (0, -.21, 1.285), (.015, -.43, 1.262), .036, .008) + .0025 * np.sin(p[..., 1] * 140), (-.07, -.47, 1.21), (.08, -.17, 1.34), .005, car); attach(c, head)
    wool = stripes(mat("scarf", "#c4141c", .9, Sheen_Weight=.5), "#c8141d", "#0f7a3d", 11, "X", .06); bump(wool, 70, .7, .008, "ShaderNodeTexVoronoi")
    sc = clay("scarf", lambda p: join(.03, ring(p, (0, -.01, 1.085), .205, .052, (0, -.10, 1), 1.15), box(p, (.12, -.262, .93), (.052, .024, .15), .02), box(p, (.20, -.235, .97), (.048, .022, .12), .02), ball(p, (.14, -.24, 1.07), .055)) + .0015 * np.sin(p[..., 2] * 260), (-.32, -.34, .74), (.32, .3, 1.2), .009, wool); attach(sc, root)
    felt = bump(mat("felt", "#17161c", .7, Sheen_Weight=.5), 80, .3, .004)
    hat = lathe("tophat", [(0, .30), (.135, .30), (.150, .29), (.140, .15), (.142, .03), (.235, .012), (.250, 0), (.235, -.008), (.0, -.008)], felt, n=64); hat.location = (.015, .0, 1.448); hat.rotation_euler = (math.radians(-4), math.radians(8), 0); bpy.context.view_layer.update()
    band = lathe("hatband", [(.1435, .035), (.147, .04), (.146, .095), (.1425, .10)], mat("bandm", "#c4141c", .5, Sheen_Weight=.4), n=64); band.location = hat.location; band.rotation_euler = hat.rotation_euler
    bpy.context.view_layer.update(); attach(hat, head); attach(band, head)
    leaf, berry = mat("holly", "#0d6b2f", .3, Coat_Weight=.4), mat("berry", "#d3101c", .15, Coat_Weight=1)
    for k, (dx, dz, r_) in enumerate(((-.05, .01, 25), (.05, .0, -30))):
        q = clay("leaf", lambda p: np.maximum(egg(p, (0, 0, 0), (.055, .012, .026)) + .006 * np.cos(p[..., 0] * 190), np.abs(p[..., 1]) - .004), (-.08, -.02, -.05), (.08, .02, .05), .0035, leaf); q.location = (.02 + dx, -.158, 1.525 + dz); q.rotation_euler = (0, math.radians(r_), 0); bpy.context.view_layer.update(); attach(q, head)
    for dx, dz in ((-.012, .005), (.016, .008), (.002, -.016)): c = (.02 + dx, -.166, 1.528 + dz); q = clay("berry", lambda p: ball(p, c, .0145), V(*c) - .02, V(*c) + .02, .003, berry); attach(q, head)
    bark = bump(mat("bark", "#4a2f1c", .85), 45, .9, .01); arms = []
    for s in (-1, 1):
        S0 = V(s * .25, -.02, .95); piv = empty("stick", S0); bpy.context.view_layer.update(); attach(piv, root); arms.append(piv); e = V(s * .56, -.07, 1.17 if s < 0 else 1.10)
        o = clay("stick", lambda p: join(.012, limb(p, S0, e, .021, .013), limb(p, e, e + V(s * .10, -.02, .10), .012, .006), limb(p, e, e + V(s * .13, .0, .02), .011, .005), limb(p, e, e + V(s * .035, -.01, .14), .011, .005), limb(p, (S0 + e) / 2, (S0 + e) / 2 + V(s * .05, 0, .09), .010, .005)) + .002 * wob(p, 70), np.minimum(S0, e) - .17, np.maximum(S0, e) + .17, .005, bark); attach(o, piv)
    return dict(root=root, head=head, arms=arms)
