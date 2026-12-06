"""Render the courtroom credibility lanterns as transparent UI assets."""
import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "_tools", "rpgcobo-tool", "project", "resource", "efx", "battleui")
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)


def material(name, color, metallic=0, emission=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = 0.35 if metallic else 0.75
    shader.inputs["Emission Color"].default_value = (*color, 1)
    shader.inputs["Emission Strength"].default_value = emission
    return mat


bronze = material("aged bronze", (0.25, 0.11, 0.045), 0.7)
paper = material("washi", (0.95, 0.64, 0.28), emission=0.6)


def cylinder(name, radius, depth, z, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius, depth=depth, location=(0, 0, z))
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    bevel = obj.modifiers.new("soft edges", "BEVEL")
    bevel.width = 0.025
    bevel.segments = 3
    obj.modifiers.new("weighted normals", "WEIGHTED_NORMAL")
    return obj


cylinder("warm paper", 0.43, 1.15, 0, paper)
for z, radius, depth in [(-0.63, 0.47, 0.12), (0.63, 0.47, 0.12), (0.72, 0.24, 0.09),
                         (-0.72, 0.22, 0.07)]:
    cylinder("bronze cap", radius, depth, z, bronze)
for z in (-0.42, -0.21, 0, 0.21, 0.42):
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=12, location=(0, 0, z),
                                    major_radius=0.432, minor_radius=0.012)
    bpy.context.object.data.materials.append(bronze)
bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=12, location=(0, 0, 0.87),
                                major_radius=0.12, minor_radius=0.025, rotation=(math.pi / 2, 0, 0))
bpy.context.object.data.materials.append(bronze)

bpy.ops.object.camera_add(location=(3.0, -6.0, 2.4))
camera = bpy.context.object
camera.rotation_euler = (Vector((0, 0, 0.05)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = 2.2
scene = bpy.context.scene
scene.camera = camera
for location, energy, size in [((2, -4, 5), 500, 4), ((-3, -1, 2), 180, 3)]:
    bpy.ops.object.light_add(type="AREA", location=location)
    lamp = bpy.context.object
    lamp.data.energy = energy
    lamp.data.shape = "DISK"
    lamp.data.size = size
    lamp.rotation_euler = (-lamp.location).to_track_quat("-Z", "Y").to_euler()
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.render.resolution_x = 192
scene.render.resolution_y = 192
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.world.color = (0.12, 0.12, 0.12)
os.makedirs(OUT, exist_ok=True)
for name, color, strength in [("trial_lantern_on", (0.95, 0.64, 0.28), 1.6),
                              ("trial_lantern_off", (0.22, 0.20, 0.18), 0)]:
    shader = paper.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Emission Color"].default_value = (*color, 1)
    shader.inputs["Emission Strength"].default_value = strength
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
