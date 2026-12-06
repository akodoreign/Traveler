"""Assemble a model3d character in Blender: skinned mesh, skeleton, pixel-art material, weapon.

blender -b --factory-startup --python tools\\blender\\build_chara.py -- trav_natsuko [--render DIR] [--pose NAME]
    [--blend PATH]
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "tools" / "out" / "model3d"


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = {"key": argv[0], "render": None, "pose": None, "blend": None}
    for i in range(1, len(argv) - 1, 2):
        out[argv[i].lstrip("-")] = argv[i + 1]
    return out


def material(name, image_path, card=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(image_path), check_existing=True)
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = .9
    if card:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
    return mat


def mesh_object(name, verts, faces, uvs, mats, mat_index=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for poly, face_uv in zip(me.polygons, uvs):
        for k, loop in enumerate(poly.loop_indices):
            uv.data[loop].uv = face_uv[k]
    for m in mats:
        me.materials.append(m)
    me.shade_smooth()
    if mat_index:
        for poly, i in zip(me.polygons, mat_index):
            poly.material_index = i
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build(key):
    data = json.loads((MODELS / f"{key}.json").read_text(encoding="utf-8"))
    s = data["world"]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)

    arm = bpy.data.objects.new(f"{key}_skel", bpy.data.armatures.new(f"{key}_skel"))
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for name, b in data["bones"].items():
        e = arm.data.edit_bones.new(name)
        e.head, e.tail = Vector(b["head"]) * s, Vector(b["tail"]) * s
        eb[name] = e
    for name, b in data["bones"].items():
        if b["parent"]:
            eb[name].parent = eb[b["parent"]]
    bpy.ops.object.mode_set(mode="OBJECT")

    image = MODELS / f"{key}.png"
    obj = mesh_object(key, [Vector(v) * s for v in data["verts"]], data["faces"], data["uvs"],
                      [material(f"{key}_skin", image), material(f"{key}_hair", image, card=True)],
                      [1 if c else 0 for c in data["cards"]])
    obj.data.validate()
    for name in data["bones"]:
        obj.vertex_groups.new(name=name)
    for vi, w in enumerate(data["weights"]):
        for bone, value in w.items():
            obj.vertex_groups[bone].add([vi], value, "REPLACE")
    obj.parent = arm
    obj.modifiers.new("Armature", "ARMATURE").object = arm

    # The weapon is its own mesh on the item_R socket, so equipment swaps never touch the body.
    w = data["weapon"]
    h, top, bottom = w["half"] * s, w["top"] * s, w["bottom"] * s
    verts, faces, uvs = [], [], []
    for ax in ((1, 0), (0, 1)):
        base = len(verts)
        verts += [(dx * ax[0], dx * ax[1], z) for dx, z in ((-h, -bottom), (h, -bottom), (h, top), (-h, top))]
        faces.append((base, base + 1, base + 2, base + 3))
        uvs.append([(0, 0), (1, 0), (1, 1), (0, 1)])
    wobj = mesh_object(f"{key}_weapon", verts, faces, uvs,
                       [material(f"{key}_weapon", MODELS / w["image"], card=True)])
    bpy.context.view_layer.update()
    bone = arm.data.bones["item_R"]
    wobj.parent, wobj.parent_type, wobj.parent_bone = arm, "BONE", "item_R"
    rest = arm.matrix_world @ bone.matrix_local @ Matrix.Translation((0, bone.length, 0))
    grip = arm.matrix_world @ bone.head_local
    wobj.matrix_parent_inverse = rest.inverted()
    wobj.matrix_basis = Matrix.Translation(grip)
    return arm, obj, wobj


POSES = {
    # bone: euler degrees in bone space (bones point along their own +Y)
    "stride": {"thigh_L": (-30, 0, 0), "shin_L": (40, 0, 0), "foot_L": (-10, 0, 0),
               "thigh_R": (20, 0, 0), "shin_R": (15, 0, 0),
               "arm_L": (25, 0, 8), "forearm_L": (-30, 0, 0), "arm_R": (-30, 0, -8), "forearm_R": (-35, 0, 0),
               "waist": (0, 10, 0), "body": (5, -6, 0), "head": (-5, 6, 0), "hair": (18, 0, 0)},
}


def pose(arm, name):
    for bone, rot in POSES[name].items():
        pb = arm.pose.bones[bone]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler([math.radians(a) for a in rot])


def render(obj, out_dir, tag):
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_WORKBENCH"
    sh = scn.display.shading
    sh.light, sh.color_type, sh.show_backface_culling = "STUDIO", "TEXTURE", False
    sh.show_specular_highlight = False
    scn.render.film_transparent = True
    scn.render.resolution_x, scn.render.resolution_y = 360, 600
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    scn.collection.objects.link(cam)
    scn.camera = cam
    bpy.context.view_layer.update()
    zmax = max((obj.matrix_world @ v.co).z for v in obj.data.vertices)
    cam.data.ortho_scale = zmax * 1.15
    target = Vector((0, 0, zmax * .52))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for view, yaw in (("front", 0), ("three_quarter", 35), ("side", 90), ("back", 180)):
        a = math.radians(yaw)
        cam.location = target + Vector((-math.sin(a), -math.cos(a), .2)).normalized() * 10
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scn.render.filepath = str(out_dir / f"{tag}_{view}.png")
        bpy.ops.render.render(write_still=True)
    # head close-ups
    scn.render.resolution_x = scn.render.resolution_y = 400
    cam.data.ortho_scale = zmax * .3
    target = Vector((0, 0, zmax * .84))
    for view, yaw in (("front", 0), ("three_quarter", 35), ("side", 90), ("back", 180), ("three_quarter_r", -40)):
        a = math.radians(yaw)
        cam.location = target + Vector((-math.sin(a), -math.cos(a), .1)).normalized() * 10
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scn.render.filepath = str(out_dir / f"{tag}_head_{view}.png")
        bpy.ops.render.render(write_still=True)


def main():
    a = args()
    arm, obj, _ = build(a["key"])
    if a["pose"]:
        pose(arm, a["pose"])
    if a["render"]:
        render(obj, a["render"], a["pose"] or "rest")
    if a["blend"]:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(a["blend"]).resolve()))


main()
