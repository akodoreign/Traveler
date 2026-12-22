"""A riding horse for the mini-games (user 2026-12-22: the mini games are "very flat 2d and simple, 3d quality them up").
The onikage's own body, fed: ribs and hollows filled out, a living coat, mane and tail kept, a clan saddle cloth and
girth painted on, two-part legs, and its own clips: stand, walk, canter, gallop, rear, jump.

Run: blender -b --factory-startup --python tools/blender/mini_horse.py -- <onikage.glb> <out_dir> [--preview png]
Writes horse_<coat>.pm/.mdl for every COATS entry, one horse.mot, and prints the clip table RokuganRide.sk mirrors.
"""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import chara3d as c                                                                          # noqa: E402
from chara3d_native import clearCaches, convertToPM, saveModelData, saveMotionData, savePolygonMesh   # noqa: E402
from hunyuan_foe import distances                                                            # noqa: E402

TAU = 2 * math.pi
HEIGHT = 80.                             # the onikage's; the plugin scales the horse to a rider
# coat, points (legs' lower half, muzzle), mane and tail, saddle cloth, its trim, a blaze on the face
COATS = {
    "bay": ((150, 84, 42), (44, 28, 22), (36, 24, 22), (36, 66, 132), (232, 196, 96), True),
    "gold": ((206, 158, 88), (226, 208, 176), (240, 226, 190), (196, 140, 24), (120, 28, 24), True),
    "dun": ((192, 152, 104), (70, 50, 38), (52, 38, 32), (112, 44, 150), (240, 232, 214), False),
}
#        name        from            to              radius parent
BONES = {
    "root": ((-17, 50, 0), (16, 52, 0), 19, None),
    "neck": ((22, 55, 0), (38, 68, 0), 11, "root"),
    "head": ((38, 70, 0), (52, 62, 0), 9, "neck"),
    "tail0": ((-28, 57, 0), (-41, 53, 0), 8, "root"),
    "tail1": ((-41, 53, 0), (-52, 13, 0), 8, "tail0"),
}
for s, n in ((-1, "r"), (1, "l")):
    BONES["fu" + n] = ((24, 46, 9 * s), (26, 28, 12 * s), 8, "root")
    BONES["fl" + n] = ((26, 27, 12 * s), (27, 2, 13 * s), 6.5, "fu" + n)
    BONES["ru" + n] = ((-16, 47, 9 * s), (-21, 27, 12 * s), 9, "root")
    BONES["rl" + n] = ((-22, 26, 12 * s), (-23, 2, 13 * s), 6.5, "ru" + n)


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    obj, = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    obj.data.transform(Matrix.Rotation(math.pi, 4, "Z") @ obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    v = np.array([list(p.co) for p in obj.data.vertices])
    lo, hi = v.min(0), v.max(0)
    mid = (lo + hi) / 2
    mid[2] = lo[2]
    obj.data.transform(Matrix.Scale(HEIGHT / (hi[2] - lo[2]), 4) @ Matrix.Translation([-x for x in mid]))
    return obj


def game(obj):
    """vertices as (depth, height, width)"""
    v = np.array([list(p.co) for p in obj.data.vertices])
    return np.column_stack([v[:, 0], v[:, 2], -v[:, 1]])


def smoothstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def feed(obj):
    """Fill the ribs and hollows: smooth the trunk hard, then push it out to a barrel; legs a little stouter."""
    me = obj.data
    whole = game(obj)                                                     # the glTF splits the skin along paint seams: join it
    _, first, join = np.unique(np.round(whole, 3), axis=0, return_index=True, return_inverse=True)
    join = join.ravel()
    p = whole[first]
    e = join[np.array([list(x.vertices) for x in me.edges])]
    e = np.unique(np.sort(e[e[:, 0] != e[:, 1]], axis=1), axis=0)
    n = len(p)
    cnt = np.bincount(e.ravel(), minlength=n).astype(float)
    trunk = smoothstep(p[:, 0], -33, -26) * (1 - smoothstep(p[:, 0], 27, 37)) * smoothstep(p[:, 1], 33, 41)
    # the mane and the tail are thin tufts: they stand away from the smoothed body and keep their own shape
    q = p.copy()
    for _ in range(60):
        s = np.zeros_like(q)
        np.add.at(s, e[:, 0], q[e[:, 1]])
        np.add.at(s, e[:, 1], q[e[:, 0]])
        q += .6 * (s / np.maximum(cnt, 1)[:, None] - q)
    off = np.linalg.norm(p - q, axis=1)
    crest = (p[:, 0] > 14) & (p[:, 1] > 62 + (p[:, 0] - 13) * .5)         # the mane; every other tuft on the trunk is a rib
    hair = (off > 4.2) & (crest | (p[:, 0] < -33))
    w = (trunk * np.where(crest, 1 - smoothstep(off, 3., 5.), 1.))[:, None]
    p2 = p * (1 - w) + q * w
    # the barrel: at each depth the trunk is at least this wide and this deep about its axis
    axis_y = 51. + .04 * p2[:, 0]
    dy, dz = p2[:, 1] - axis_y, p2[:, 2]
    r = np.sqrt((dy / 13.5) ** 2 + (dz / 12.5) ** 2) + 1e-6
    belly = 1. - .10 * np.abs(p2[:, 0] / 28.) ** 2
    grow = np.maximum(1., belly / r)
    ww = w[:, 0] * smoothstep(r, .25, .6)
    p2[:, 1] = axis_y + dy * (1 + (grow - 1) * ww)
    p2[:, 2] = dz * (1 + (grow - 1) * ww)
    # legs: thicker about their own bones, most of all the thighs
    for name, (a, b, rad, _) in BONES.items():
        if len(name) != 3:
            continue
        a, b = np.array(a, float), np.array(b, float)
        t = np.clip((p2 - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        near = a + t[:, None] * (b - a)
        d = np.linalg.norm(p2 - near, axis=1)
        k = np.exp(-(d / (rad * 1.1)) ** 4) * (1 - w[:, 0])
        gain = (.34 * (1 - t) + .16) if name[1] == "u" else .22
        p2 += (p2 - near) * (gain * k * smoothstep(p2[:, 1], 3, 9))[:, None]
    print("joined", len(whole), "to", n, "| hair", int(hair.sum()))
    for i, v in enumerate(me.vertices):
        k = join[i]
        v.co = (p2[k, 0], -p2[k, 2], p2[k, 1])
    me.update()
    return hair[join]


def texel_map(obj, size=1024):
    me = obj.data
    me.calc_loop_triangles()
    uv = np.array([list(l.uv) for l in me.uv_layers.active.data])
    p = game(obj)
    nrm = np.array([list(v.normal) for v in me.vertices])
    pos = np.full((size, size, 3), np.nan)
    hair = np.zeros((size, size))
    vh = obj["hair"]
    for tri in me.loop_triangles:
        t = uv[list(tri.loops)] * size - .5
        lo = np.floor(t.min(0) - 1).astype(int)
        hi = np.ceil(t.max(0) + 1).astype(int)
        xs, ys = np.meshgrid(np.arange(max(lo[0], 0), min(hi[0], size - 1) + 1), np.arange(max(lo[1], 0), min(hi[1], size - 1) + 1))
        a, b, d = t
        den = (b[0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (b[1] - a[1])
        if abs(den) < 1e-9 or not xs.size:
            continue
        u = ((xs - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (ys - a[1])) / den
        v = ((b[0] - a[0]) * (ys - a[1]) - (xs - a[0]) * (b[1] - a[1])) / den
        ids = list(tri.vertices)
        q = p[ids]
        w = np.stack([1 - u - v, u, v], -1)
        inside = (u > -.001) & (v > -.001) & (u + v < 1.001)
        rim = ~inside & np.isnan(pos[ys, xs, 0])                          # (a texel or two of bleed, never over a neighbour)
        c2 = np.clip(w, 0, 1)
        c2 /= c2.sum(-1, keepdims=True)
        h3 = np.array([vh[k] for k in ids], float)
        for ok, ww in ((rim, c2), (inside, w)):
            pos[ys[ok], xs[ok]] = ww[ok] @ q
            hair[ys[ok], xs[ok]] = ww[ok] @ h3
    return pos, hair


def coat_texture(obj, base, maps, coat, path):
    body, points, mane, cloth, trim = [np.array(x, float) for x in coat[:5]]
    pos, hair = maps
    h = pos.shape[0]
    old = np.array(base.pixels[:], dtype=float).reshape(base.size[1], base.size[0], -1)[..., :3]
    k = base.size[0] / h
    old = old[(np.arange(h) * k).astype(int)][:, (np.arange(h) * k).astype(int)]
    lum = old @ (.3, .55, .15)
    x, y, z = np.nan_to_num(pos, nan=-999.).transpose(2, 0, 1)
    trunk = (x > -30) & (x < 30) & (y > 36)
    ref = np.median(lum[np.isfinite(pos[..., 0])])
    shade = np.clip(.80 + .9 * (lum - ref), .62, 1.18)
    shade = np.where(trunk, .7 * 1. + .3 * shade, shade)
    shade *= .90 + .14 * np.clip((y - 30) / 40, 0, 1)                    # a paler back, a darker belly
    img = np.broadcast_to(body, (h, h, 3)).copy()
    low = np.clip((24 - y) / 8, 0, 1)[..., None]
    img = img * (1 - low) + points * low
    muzzle = np.clip((x - 47) / 5, 0, 1)[..., None] * (hair < .5)[..., None]
    img = img * (1 - muzzle) + points * muzzle
    if coat[5]:
        b = ((x > 38) & (np.abs(z) < 1.9) & (y > 62) & (hair < .5))[..., None]
        img = np.where(b, (244, 238, 226), img)
    tuft = (hair > .5) | (x < -31) & (y > 5) & (np.abs(z) < 9) & ((y < 24) | (x < -34))
    fall = 65 + (x - 13) * .5 - 8.5 - 2.6 * np.sin(x * .9) - 1.4 * np.sin(x * 2.3 + 1)      # locks lying down the neck
    tuft |= (x > 13) & (x < 41.5) & (y > fall)
    tuft |= (x >= 41.5) & (x < 46) & (y > 77.5)
    img = np.where(tuft[..., None], mane * (1 + .35 * np.sin(x * 2.1 + y * .7) * (hair < .5))[..., None], img)
    hoof = (y < 4.6)[..., None]
    img = np.where(hoof, (58, 48, 42), img)
    # tack: the cloth with a trim, a saddle pad, the girth, a bridle strap
    on = (x > -13) & (x < 12) & (y > 45) & (hair < .5)
    edge = on & ((x < -11) | (x > 10) | (y < 47.5))
    pad = (x > -7) & (x < 7) & (y > 60) & (hair < .5)
    girth = (np.abs(x - 9) < 1.4) & (y > 34) & (y <= 47.5) & (np.abs(z) < 16) & trunk
    strap = ((np.abs((x - 44) + (y - 66) * .5) < .8) | (np.abs((x - 49) + (y - 63) * .5) < .7)) & (x > 36) & (y > 54) & (hair < .5)
    flat = on | pad | girth | strap
    img = np.where(on[..., None], cloth, img)
    img = np.where(edge[..., None], trim, img)
    img = np.where((pad | girth | strap)[..., None], (92, 44, 26), img)
    img = img * np.where(flat, .55 + .45 * shade, shade)[..., None]
    out = np.ones((h, h, 4))
    out[..., :3] = np.clip(img, 0, 255) / 255.
    im = bpy.data.images.new(path.stem, h, h)
    im.pixels[:] = out.ravel().tolist()
    im.filepath_raw = str(path)
    im.file_format = "PNG"
    im.save()
    im.filepath = str(path)
    return im


def weights(obj):
    p = game(obj)
    names = list(BONES)
    d = np.column_stack([distances(p, a, b) / r for a, b, r, _ in BONES.values()])
    side = np.array([0 if len(n) != 3 else (1 if n[2] == "l" else -1) for n in names])
    for j, s in enumerate(side):                                          # a leg never drags its neighbour
        if s:
            d[(p[:, 2] * s < -1.5) & (p[:, 1] < 44), j] = 99
    st = np.exp(-3.2 * (d ** 2 - (d ** 2).min(1, keepdims=True)))
    groups = [obj.vertex_groups.new(name=n) for n in names]
    for i, w in enumerate(st):
        near = np.argsort(w)[-4:]
        sel = [j for j in near if w[j] > w.max() * .03]
        t = sum(w[j] for j in sel)
        for j in sel:
            groups[j].add([i], w[j] / t, "REPLACE")


# --- the clips. A pose: root (dx, dy, pitch), neck, head, tail angles, and per leg (upper, lower) in degrees, + forward
def leg(phase, up, fold, back=0.):
    """one stride: the hoof on the ground sweeps back, then folds and reaches forward"""
    a = math.sin(TAU * phase)
    lift = max(0., math.cos(TAU * phase))
    return up * a + back, -fold * lift ** 1.3


def stand(t):
    b = math.sin(TAU * t)
    shift = max(0., math.sin(TAU * t - 1.2)) ** 8
    return dict(root=(0, .35 * b, 0), neck=3 * b, head=-4 * b - 6 * max(0, math.sin(TAU * 2 * t)) ** 6, tail=(5 * b, 10 * math.sin(TAU * t + 1)),
                legs=dict(fr=(0, 0), fl=(0, 0), rr=(-3 * shift, -14 * shift), rl=(0, 0)))


def walk(t):
    return dict(root=(0, .7 * math.sin(2 * TAU * t), 0), neck=5 * math.sin(2 * TAU * t), head=-3 * math.sin(2 * TAU * t), tail=(6 * math.sin(TAU * t), 8),
                legs=dict(fr=leg(t, 19, 34), rl=leg(t + .25, 17, 30), fl=leg(t + .5, 19, 34), rr=leg(t + .75, 17, 30)))


def gallop(t):
    g = math.sin(TAU * t)
    return dict(root=(0, 4.6 * math.sin(TAU * t + .5), 6.5 * math.sin(TAU * t - .9)), neck=-10 + 9 * math.sin(TAU * t + 2.6), head=8 - 5 * g, tail=(-28 + 6 * g, -18 + 10 * math.sin(TAU * t + 1)),
                legs=dict(rr=leg(t, 36, 58, -2), rl=leg(t + .09, 36, 58, -2), fr=leg(t + .46, 40, 78, 4), fl=leg(t + .58, 40, 78, 4)))


def canter(t):
    g = math.sin(TAU * t)
    return dict(root=(0, 2.6 * math.sin(TAU * t + .5), 4 * math.sin(TAU * t - .9)), neck=-3 + 6 * math.sin(TAU * t + 2.6), head=4 - 4 * g, tail=(-14 + 6 * g, -6 + 8 * math.sin(TAU * t + 1)),
                legs=dict(rr=leg(t, 25, 44), rl=leg(t + .2, 25, 44), fr=leg(t + .3, 28, 58, 2), fl=leg(t + .56, 28, 58, 2)))


def bump(t, a, b, d, e):
    return float(smoothstep(np.array(t), a, b) * (1 - smoothstep(np.array(t), d, e)))


def rear(t):
    w = bump(t, .05, .36, .62, .95)
    paw = math.sin(TAU * 4 * t) * w
    return dict(root=(-9 * w, 11 * w, 44 * w), neck=-16 * w, head=20 * w, tail=(16 * w, 8 * w),
                legs=dict(fr=(46 * w + 18 * paw, -78 * w), fl=(46 * w - 18 * paw, -78 * w), rr=(-44 * w, 6 * w), rl=(-38 * w, 4 * w)))


def jump(t):
    up = bump(t, .12, .42, .52, .88)
    tip = 20 * bump(t, .02, .2, .3, .5) - 17 * bump(t, .48, .66, .74, .98)
    return dict(root=(0, 30 * up, tip), neck=-12 * up, head=10 * up, tail=(-30 * up, -20 * up),
                legs=dict(fr=(50 * up, -88 * up), fl=(46 * up, -84 * up), rr=(-52 * up, -30 * up), rl=(-48 * up, -28 * up)))


CLIPS = (("stand", 60, True, stand), ("walk", 30, True, walk), ("canter", 18, True, canter), ("gallop", 14, True, gallop),
         ("rear", 48, False, rear), ("jump", 30, False, jump))


def animate(rig, scene):
    rests = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    table, at = [], 0

    def spin(pivot, deg):                                                # + lifts the front / swings a leg forward
        m = Matrix.Translation(pivot)
        return m @ Matrix.Rotation(math.radians(-deg), 4, "Y") @ m.inverted()

    def yaw(pivot, deg):
        m = Matrix.Translation(pivot)
        return m @ Matrix.Rotation(math.radians(deg), 4, "Z") @ m.inverted()

    for name, count, loop, fn in CLIPS:
        n = count if loop else count + 1
        table.append((name, at, n, loop))
        for i in range(n):
            p = fn(i / count)
            dx, dy, pitch = p["root"]
            root = Matrix.Translation((dx, 0, dy)) @ spin((-14, 0, 40), pitch)
            world = {"root": root}
            angle = {"neck": p["neck"], "head": p["head"]}
            for k in ("fr", "fl", "rr", "rl"):
                angle[k[0] + "u" + k[1]], angle[k[0] + "l" + k[1]] = p["legs"][k]
            for bone, (a, _, _, parent) in BONES.items():
                if bone == "root":
                    continue
                pivot = c.blender(a)
                if bone.startswith("tail"):
                    lift, sway = p["tail"][0] if bone == "tail0" else p["tail"][0] * .7, p["tail"][1]
                    local = spin(pivot, lift) @ yaw(pivot, sway * .6)
                else:
                    local = spin(pivot, angle[bone])
                world[bone] = world[parent] @ local
            for b in rig.pose.bones:
                rest = rests[b.name]
                b.matrix_basis = rest.inverted() @ world[b.name] @ rest
                for path in ("location", "rotation_quaternion", "scale"):
                    b.keyframe_insert(path, frame=at + i, group=b.name)
        at += n
    scene.frame_start, scene.frame_end = 0, at - 1
    scene.frame_set(0)
    return table


def sheet(obj, scene, table, path):
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 165
    cam.data.clip_end = 2000
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "TEXTURE"
    scene.display.shading.light = "FLAT" if "--flat" in sys.argv else "STUDIO"
    scene.render.resolution_x, scene.render.resolution_y = 420, 330
    shots = [("stand", 0, 35), ("stand", 0, 90), ("walk", .1, 90), ("walk", .6, 90), ("canter", .1, 90), ("canter", .5, 90)]
    shots += [("gallop", k / 6, 90) for k in range(6)] + [("rear", .5, 70), ("jump", .25, 90), ("jump", .47, 90), ("gallop", .3, 35), ("stand", 0, 150), ("gallop", .7, 0)]
    for i, (name, t, a) in enumerate(shots):
        _, at, n, _ = next(x for x in table if x[0] == name)
        scene.frame_set(at + int(t * (n - 1)))
        r = math.radians(a - 90)
        cam.location = (400 * math.sin(r) * -1 if a != 90 else 0, -400 * math.cos(r), 95)
        cam.rotation_euler = (math.radians(83), 0, -r if a != 90 else 0)
        scene.render.filepath = str(path.with_name("%s_%02d.png" % (path.stem, i)))
        bpy.ops.render.render(write_still=True)


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    preview = Path(a[a.index("--preview") + 1]).resolve() if "--preview" in a else None
    out = Path(a[1]).resolve()
    (out / "tex").mkdir(parents=True, exist_ok=True)
    obj = load(a[0])
    scene = bpy.context.scene
    obj["hair"] = [float(x) for x in feed(obj)]
    maps = texel_map(obj)
    del obj["hair"]                                                       # (the exporter reads custom properties)
    weights(obj)
    rig = c.make_armature({n: c.frame(p, c.np.asarray(p) + c.EY, c.EX) for n, (p, _, _, _) in BONES.items()})
    table = animate(rig, scene)
    obj.parent = rig
    obj.modifiers.new("skin", "ARMATURE").object = rig
    mat = obj.data.materials[0]
    nodes = mat.node_tree.nodes
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    tex = shader.inputs["Base Color"].links[0].from_node
    base = tex.image
    for s in ("Metallic", "Normal"):
        for l in list(shader.inputs[s].links):
            mat.node_tree.links.remove(l)
    shader.inputs["Metallic"].default_value = 0
    for l in list(shader.inputs["Roughness"].links):
        mat.node_tree.links.remove(l)
    shader.inputs["Roughness"].default_value = .75
    flat = bpy.data.images.new("horse_flat", 4, 4, alpha=False)
    flat.colorspace_settings.name = "Non-Color"
    flat.pixels[:] = [.5, .5, 1., 1.] * 16
    flat.filepath_raw = str(out / "tex/horse_flat_normal.png")
    flat.save()
    nm, nt = nodes.new("ShaderNodeNormalMap"), nodes.new("ShaderNodeTexImage")
    nt.image = flat
    mat.node_tree.links.new(nt.outputs["Color"], nm.inputs["Color"])
    mat.node_tree.links.new(nm.outputs["Normal"], shader.inputs["Normal"])
    for name, coat in COATS.items():
        tex.image = coat_texture(obj, base, maps, coat, out / f"tex/horse_{name}.png")
        if preview:
            sheet(obj, scene, table, preview.with_name(preview.stem + "_" + name + ".png"))
            break
        clearCaches()
        data = convertToPM(scene, obj, {"export_mesh": True, "export_anime": True})
        if set(data.wmapname) != set(BONES):
            raise SystemExit("weights missing: %s" % data.wmapname)
        data.aabb = [-70, -5, -30, 70, 120, 30]
        saveModelData(data, str(out / f"horse_{name}.mdl"))
        if name == "bay":
            saveMotionData(data.mot, str(out / "horse.mot"))
        savePolygonMesh(data, str(out / f"horse_{name}.pm"), f"horse_{name}", "horse", None)
        text = (out / f"horse_{name}.pm").read_text(encoding="utf8")
        want = f"horse_{name}_srgb.png"
        if want in text:
            (out / f"tex/horse_{name}.png").replace(out / "tex" / want)
    for t in table:
        print("CLIP %s %d %d %s" % (t[0], t[1], t[2], "loop" if t[3] else "once"))


if __name__ == "__main__":
    main()
