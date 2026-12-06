"""Author ambient gestures and a hand-bound folding fan for field NPCs."""

import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import chara3d as c
from chara3d_native import save_piece
from chara3d_victory import bank
from combat_fidgets import ease, pulse, touch


FPS = 24
FRAMES = 72
GESTURES = ("look", "shoulders", "sleeve", "hands", "belt", "fan_up", "fan_hold", "fan_down")


def controls(gesture, frame):
    t = frame / FRAMES
    form = c.poses.controls("idle8", 0, 1, "fist")
    amount = pulse(t, .05, .28, .68, .98)
    if gesture == "look":
        form["head_yaw"] = 18 * amount
        form["head_bank"] = -3 * amount
        form["twist"] = 4 * amount
    elif gesture == "shoulders":
        form["lean"] = -5 * amount
        form["bend"] = 3 * amount
        form["collar"] = {"N": (2 * amount, 2 * amount, 0), "F": (-2 * amount, 2 * amount, 0)}
    elif gesture == "sleeve":
        touch(form, "fist", "N", {"face": (8., -28., -6.)}, amount)
        form["head"] = 5 * amount
    elif gesture == "hands":
        touch(form, "fist", "N", {"face": (12., -35., 4.)}, amount)
        touch(form, "fist", "F", {"face": (12., -35., -4.)}, amount)
        form["head"] = 4 * amount
    elif gesture == "belt":
        touch(form, "fist", "N", (.05, -.87, -.16), amount)
        form["head"] = 4 * amount
    else:
        amount = ease(t, .05, .95) if gesture == "fan_up" else (
            1.0 - ease(t, .05, .95) if gesture == "fan_down" else 1.0)
        touch(form, "fist", "N", {"face": (12., -9., 7.)}, amount)
    return form


def fan(rig, scene, output):
    posed = c.pose_frames(controls("fan_hold", 0))["handN"]
    bind = c.rest_frames()["handN"]
    transform = c.matrix(bind) @ c.matrix(posed).inverted()

    def at(point):
        x, y, z, _ = transform @ Vector((*c.blender(point), 1.0))
        return (x, z, -y)

    hinge = (11., 99., 5.)
    vertices = [at(hinge)]
    for i in range(17):
        angle = math.radians(12 + i * 156 / 16)
        vertices.append(at((11., 99. + 10 * math.sin(angle), 5. + 10 * math.cos(angle))))
    faces = [(0, i, i + 1) for i in range(1, 17)]
    faces += [tuple(reversed(face)) for face in faces]
    skin = c.Skin()
    colors = [(227, 205, 176) if i % 2 else (207, 183, 154) for i in range(16)] * 2
    skin.add((vertices, faces), (221, 193, 157), {"handN": 1.}, smooth=False, colours=colors)
    for i in range(17):
        angle = math.radians(12 + i * 156 / 16)
        dy, dz = math.sin(angle), math.cos(angle)
        for side in (-1, 1):
            x = 11. + .05 * side
            points = [at((x, 99. + radius * dy + width * dz,
                          5. + radius * dz - width * dy))
                      for radius, width in ((.5, -.11), (10., -.11), (10., .11), (.5, .11))]
            skin.add((points, [(0, 1, 2, 3), (3, 2, 1, 0)]), (114, 75, 51),
                     {"handN": 1.}, smooth=False)
    save_piece(scene, output, rig, "fan", skin)


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    rig = c.make_armature(c.rest_frames())

    def frames():
        for gesture in GESTURES:
            yield None
            for frame in range(FRAMES + 1):
                yield c.pose_frames(controls(gesture, frame))

    bank(rig, frames(), output / "field.mot")
    fan(rig, scene, output)
    clips = {name: {"st": i * (FRAMES + 1), "en": i * (FRAMES + 1) + FRAMES, "spd": FPS}
             for i, name in enumerate(GESTURES)}
    (output / "index.json").write_text(json.dumps({"clips": clips}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
