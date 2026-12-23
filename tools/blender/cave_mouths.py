"""Sculpts the cave mouths that tools/cave_mouths.py puts on the maps: rock with a deep, dark, arched opening.
  blender.exe -b --factory-startup --threads 4 -P tools/blender/cave_mouths.py -- OUTDIR [shape ...]
Writes OUTDIR/<shape>.npz: P (corner positions, x east, y up, z away from the camera), N, UV (metres), S (0 rock, 1 throat), D (0 at
the mouth .. 1 deep inside; throat only). Front = -z, the ground = y 0, the opening's middle = x 0, its face z ~ 0."""
import sys
from math import cos, pi, sin

import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise

OUT = sys.argv[sys.argv.index("--") + 1]
WANT = sys.argv[sys.argv.index("--") + 2:]

# opening: half width, straight side, arch rise; depth of the throat and how far it bends; blobs = (centre, radii)
SHAPES = {
    # a crag of its own at the end of a road (or in front of a hillside)
    "crag": dict(half=1.85, side=1.55, rise=1.60, deep=6.0, bend=.5, seed=3, tris=5200, blobs=[
        ((0, 4.6, 1.0), (4.3, 3.7, 4.9)), ((-3.6, 2.9, .3), (2.3, 2.5, 4.3)), ((3.7, 3.2, .2), (2.5, 2.6, 3.6)),
        ((0, 1.9, 4.15), (2.9, 1.5, .95)), ((-2.95, 1.0, .5), (1.15, 1.2, 2.9)), ((2.95, 1.0, .4), (1.15, 1.2, 2.6)),
        ((-5.3, 3.4, .0), (1.6, 1.9, 2.1)), ((5.5, 3.9, .0), (1.7, 2.0, 1.9)), ((1.7, 5.6, 3.9), (2.5, 2.2, 2.4)),
        ((-1.9, 5.0, 4.2), (2.0, 2.0, 1.9)), ((-4.6, 1.3, .0), (1.0, 1.0, 1.1)), ((4.7, 1.8, .0), (1.1, 1.0, 1.0))]),
    # only the frame of an opening, to set into a rock wall that is already there
    "frame": dict(half=1.70, side=1.35, rise=1.45, deep=4.6, bend=.25, seed=23, tris=3000, blobs=[
        ((0, 2.7, 1.0), (3.0, 1.9, 3.7)), ((-2.6, 1.2, .4), (1.1, 1.3, 2.9)), ((2.6, 1.3, .3), (1.1, 1.35, 2.7)),
        ((0, 1.7, 3.6), (2.6, 1.3, .85)), ((-3.3, .9, .0), (.8, .8, .9)), ((3.3, .8, .0), (.8, .7, 1.1))]),
    # one low stone jamb with rubble at its foot (both sides of a cut that runs out of the picture)
    "jamb": dict(seed=31, tris=900, blobs=[
        ((0, 0, .1), (.95, 1.15, 1.75)), ((.25, -1.0, .0), (.75, .8, 1.0)), ((-.2, 1.0, .0), (.85, .9, 1.25))]),
}


def clear():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def modifier(ob, kind, **kw):
    m = ob.modifiers.new("m", kind)
    for k, v in kw.items():
        setattr(m, k, v)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=m.name)


def tunnel(s):
    """the opening as a closed solid: an arch that runs in, narrows a little and bends away"""
    n, steps = 26, 16
    ring = [(-1., 0.)] + [(-cos(pi * i / n), sin(pi * i / n)) for i in range(n + 1)] + [(1., 0.)]
    bm = bmesh.new()
    rows = []
    for k in range(steps + 1):
        t = k / steps
        y = -3.2 + (s["deep"] + 3.2) * t
        inside = max(0., y) / s["deep"]
        fat = 1. + .10 * max(0., -y) / 3.2 - .16 * inside
        row = []
        for i, (a, b) in enumerate(ring):
            wob = 1. + .07 * noise.noise(Vector((a * 1.7 + s["seed"], y * .55, b * 1.9)))
            z = -.9 if i in (0, len(ring) - 1) else s["side"] + s["rise"] * b * wob * fat
            row.append(bm.verts.new((s["half"] * a * wob * fat + s["bend"] * inside ** 2 * s["deep"] * .45, y, z)))
        rows.append(row)
    m = len(ring)
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("tunnel")
    bm.to_mesh(me)
    ob = bpy.data.objects.new("tunnel", me)
    bpy.context.collection.objects.link(ob)
    return ob


def rock(s):
    """broken stone: each blob is a cluster of angular blocks (convex hulls), melted together just enough to be one rock"""
    rng = np.random.default_rng(s["seed"])
    for c, r in s["blobs"]:
        c, r = np.array(c, float), np.array(r, float)
        big = r.max() > 1.5
        for k in range(9 if big else 3):
            d = rng.normal(size=3)
            d /= np.linalg.norm(d)
            at = c + (d * r * rng.uniform(.30, .52) if k else 0)
            size = r * (rng.uniform(.52, .72) if k else .86)
            q = rng.normal(size=(15, 3))
            q /= np.linalg.norm(q, axis=1)[:, None]
            q = np.sign(q) * np.abs(q) ** .72                                             # squarer than a ball
            t = rng.uniform(-.35, .35)                                                    # beds dip a little
            pts = q * size + at
            pts[:, 2] += (pts[:, 0] - at[0]) * t * .5
            bm = bmesh.new()
            for p in pts:
                bm.verts.new(p)
            bmesh.ops.convex_hull(bm, input=bm.verts[:])
            me = bpy.data.meshes.new("b")
            bm.to_mesh(me)
            bm.free()
            bpy.context.collection.objects.link(bpy.data.objects.new("b", me))
    if "half" in s:                                                                        # enough stone round the throat everywhere
        for y in np.arange(1.1, s["deep"] + .6, .8):
            bend = s["bend"] * (min(y, s["deep"]) / s["deep"]) ** 2 * s["deep"] * .45
            bm = bmesh.new()
            for yy in (y - .5, y + .5):
                for i in range(13):
                    a = pi * i / 12
                    j = .75 + .25 * noise.noise(Vector((i * .9, yy * 1.3, s["seed"])))
                    bm.verts.new((bend - cos(a) * (s["half"] + j), yy, s["side"] + sin(a) * (s["rise"] + j)))
                for a in (-1, 1):
                    bm.verts.new((bend + a * (s["half"] + .75), yy, -.8))
            bmesh.ops.convex_hull(bm, input=bm.verts[:])
            me = bpy.data.meshes.new("b")
            bm.to_mesh(me)
            bm.free()
            bpy.context.collection.objects.link(bpy.data.objects.new("b", me))
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
    bpy.ops.object.join()
    ob = bpy.context.object
    modifier(ob, "REMESH", mode="VOXEL", voxel_size=.085, use_smooth_shade=True)
    q = Vector((s["seed"] * 7.1, s["seed"] * 3.3, s["seed"] * 1.7))
    co, no = [v.co.copy() for v in ob.data.vertices], [v.normal.copy() for v in ob.data.vertices]
    for v, p, n in zip(ob.data.vertices, co, no):
        lay = p.z * 1.7 + .10 * p.x + .5 * noise.noise(p * .4 + q)                        # beds of stone
        step = lay - np.floor(lay)
        up = max(0., 1. - abs(n.z) * 1.3)
        v.co = p + n * (.20 * noise.noise(p * .55 + q) + .07 * noise.noise(p * 1.9 + q) - .11 * up * (step < .16))
    ob.data.update()
    modifier(ob, "REMESH", mode="VOXEL", voxel_size=.085, use_smooth_shade=True)          # (no folds left)
    return ob


def build(name):
    clear()
    s = SHAPES[name]
    ob = rock(s)
    for m in ("rock", "throat"):
        ob.data.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    modifier(ob, "DECIMATE", ratio=min(1., s["tris"] * 1.35 / max(1, sum(len(p.vertices) - 2 for p in ob.data.polygons))))
    if "half" in s:
        cut = tunnel(s)
        cut.data.materials.append(bpy.data.materials["rock"])
        cut.data.materials.append(bpy.data.materials["throat"])
        for p in cut.data.polygons:
            p.material_index = 1
        modifier(ob, "BOOLEAN", object=cut, operation="DIFFERENCE", solver="EXACT", material_mode="INDEX")
        bpy.data.objects.remove(cut)
    # below the ground nothing is ever seen
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, -.55), plane_no=(0, 0, 1), clear_inner=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    me = ob.data
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=.50)
    P, N, UV, S, D = [], [], [], [], []
    deep = s.get("deep", 1.)
    for p in me.polygons:
        th = p.material_index == 1
        if th and p.center.y > deep - .02:                                                # the far end: never a visible wall
            pass
        ax = max(range(3), key=lambda i: abs(p.normal[i]))
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            n = me.corner_normals[li].vector
            P.append((c.x, c.z, c.y)); N.append((n.x, n.z, n.y))
            UV.append((c.y, c.z) if ax == 0 else (c.x, c.z) if ax == 1 else (c.x, c.y))
            S.append(1 if th else 0); D.append(min(1., max(0., c.y / deep)) if th else 0.)
    np.savez_compressed(OUT + "/" + name + ".npz", P=np.array(P, "f4"), N=np.array(N, "f4"), UV=np.array(UV, "f4"), S=np.array(S, "u1"), D=np.array(D, "f4"))
    a = np.array(P)
    print("CAVE", name, len(P) // 3, "triangles", int(np.sum(S)) // 3, "in the throat", a.min(0).round(2), a.max(0).round(2))


for shape in WANT or SHAPES:
    build(shape)
