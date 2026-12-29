"""Light copies of the project's own trees and rocks for the land beyond the maps: the same picture, about a sixth of the faces.
Run by Blender:  blender -b --factory-startup -P tools/borders/lighten.py -- IN.npz OUT.npz TRIANGLES  (build_borders.py --lighten does it for all)"""
import sys

import bmesh
import bpy
import numpy as np

src, out, want = sys.argv[sys.argv.index("--") + 1:][:3]
d = np.load(src)
pos, uv, tri = d["pos"], d["uv"], d["tri"]
key, back = np.unique(np.round(pos, 4), axis=0, return_inverse=True)
back = back.reshape(-1)
t = back[tri]
ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
t, tri = t[ok], tri[ok]
_, first = np.unique(np.sort(t, 1), axis=0, return_index=True)              # (a face given twice would stop the mesh from being valid)
t, tri = t[np.sort(first)], tri[np.sort(first)]
me = bpy.data.meshes.new("m")
me.from_pydata(key.tolist(), [], t.tolist())
me.uv_layers.new(name="uv").data.foreach_set("uv", uv[tri.reshape(-1)].astype("f4").reshape(-1))
ob = bpy.data.objects.new("m", me)
bpy.context.scene.collection.objects.link(ob)
m = ob.modifiers.new("d", "DECIMATE")
m.ratio = min(1., float(want) / len(t))
m.use_collapse_triangulate = True
e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
e.calc_loop_triangles()
v = np.empty(len(e.vertices) * 3, "f4")
e.vertices.foreach_get("co", v)
n = np.empty(len(e.vertices) * 3, "f4")
e.vertices.foreach_get("normal", n)
u = np.empty(len(e.loops) * 2, "f4")
e.uv_layers[0].data.foreach_get("uv", u)
lv = np.empty(len(e.loops), "i4")
e.loops.foreach_get("vertex_index", lv)
lt = np.empty(len(e.loop_triangles) * 3, "i4")
e.loop_triangles.foreach_get("loops", lt)
v, n, u = v.reshape(-1, 3)[lv], n.reshape(-1, 3)[lv], u.reshape(-1, 2)
c = np.concatenate((v, n, u), 1)[lt]
c, i = np.unique(np.round(c, 5), axis=0, return_inverse=True)
np.savez(out, pos=c[:, :3], nor=c[:, 3:6], uv=c[:, 6:], tri=i.reshape(-1, 3))
print("LIGHT", len(t), "->", len(i.reshape(-1)) // 3, "corners", len(c))
