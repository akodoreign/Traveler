"""Export the companions' authored celebrations: one motion bank per weapon group, and the hand-held props.

tools/celebrations.py holds the choreography. Run through tools/chara3d_celebrate_all.py.
"""
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import chara3d as c
import chara3d_native as native
from chara3d_native import save_piece
from chara3d_victory import bank
import celebrations as show

SG = {"N": 1., "F": -1.}
NUMBERS = ("lean", "twist", "bend", "head", "yaw", "bank", "turn")


def mix(a, b, w):
    return tuple(float(x) * (1 - w) + float(y) * w for x, y in zip(a, b))


def unit_mix(a, b, w):
    a, b = c.unit(np.asarray(a, float)), c.unit(np.asarray(b, float))
    v = c.unit(a * (1 - w) + b * w)
    return tuple(v)


def target(spec, side):
    """A hand target as chara3d wants it."""
    if isinstance(spec[0], str):
        kind, forward, up, out = spec
        if kind == "at":
            return {"at": (forward, up, out * SG[side])}
        return {"face": (forward, up, out * SG[side])}
    return tuple(spec)


def weapon_dir(pose, group):
    d = pose["wdir"]
    return (d[0], d[1], d[2] * SG[show.HAND[group]])


def controls(pose, group):
    """One authored pose -> chara3d's pose controls (the weapon in hand unless stowed, dropped or unarmed)."""
    hand, free = show.HAND[group], show.free_side(group)
    feet = {s: (v[0], v[1], v[2] * SG[s], v[3] * SG[s], v[4]) for s, v in pose["feet"].items()}
    out = dict(root=list(pose["root"]), lean=pose["lean"], twist=pose["twist"], bend=pose["bend"], head=pose["head"],
               head_yaw=pose["yaw"], head_bank=pose["bank"], tip=0., feet=feet, poles={}, kick={}, elbows={},
               arms={hand: target(pose["w"], hand) if isinstance(pose["w"], tuple) else pose["w"],
                     free: target(pose["x"], free) if isinstance(pose["x"], tuple) else pose["x"]},
               weapon=None, carry=False, iai=0., saya_pull=0.)
    for side, key in ((hand, "welbow"), (free, "xelbow")):
        if pose[key] is not None:
            out["elbows"][side] = pose[key]
    if group != "empty" and not pose["stow"] and pose["wfree"] is None:
        out["weapon"] = dict(hand=hand, dir=weapon_dir(pose, group), shift=0)
        if group == "bow":
            out["weapon"]["roll"] = 69
    return out


def grips(pose, group):
    J, *_ = c.solve(controls(pose, group))
    return {"w": tuple(J["grip" + show.HAND[group]]), "x": tuple(J["grip" + show.free_side(group)])}


def between(a, b, w, group):
    """The pose a fraction w of the way from key a to key b."""
    out = dict(a)
    for name in NUMBERS:
        out[name] = a[name] * (1 - w) + b[name] * w
    out["root"] = mix(a["root"], b["root"], w)
    out["feet"] = {s: mix(a["feet"][s], b["feet"][s], w) for s in "NF"}
    for arm in ("w", "x"):
        p, q = a[arm], b[arm]
        if p == q:
            continue
        if isinstance(p[0], str) or isinstance(q[0], str):            # a world or face target: blend hand positions
            ga, gb = grips(a, group)[arm], grips(b, group)[arm]
            side = show.HAND[group] if arm == "w" else show.free_side(group)
            out[arm] = {"at": mix(ga, gb, w)}
        else:
            out[arm] = mix(p, q, w)
    out["wdir"] = unit_mix(a["wdir"], b["wdir"], w)
    for key in ("welbow", "xelbow"):
        out[key] = mix(a[key], b[key], w) if a[key] and b[key] else (b[key] if w > .5 else a[key])
    out["stow"] = a["stow"] if w < .999 else b["stow"]
    out["wfree"] = None
    if b["wfree"] is not None:                                        # falling: from the hand, or from mid-air
        if a["wfree"] is None:
            held = grips(a, group)["w"], weapon_dir(a, group)
        else:
            held = a["wfree"]
        out["wfree"] = (mix(held[0], b["wfree"][0], w), unit_mix(held[1], b["wfree"][1], w))
    elif a["wfree"] is not None:                                      # picked up: it follows the hand again
        if w == 0:
            out["wfree"] = a["wfree"]
        else:
            sg = SG[show.HAND[group]]
            d = a["wfree"][1]
            out["wdir"] = unit_mix((d[0], d[1], d[2] * sg), b["wdir"], w)
    return out


def ease(w, kind):
    if kind == "lin":
        return w
    if kind == "in":
        return w * w
    if kind == "out":
        return 1 - (1 - w) ** 2
    return w * w * (3 - 2 * w)


def pose_at(clip, ms, group):
    keys = clip.keys
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if ms <= t1:
            if t1 - t0 <= 20:                                          # a cut (a full turn reset to zero)
                return b
            if ms <= t0:
                return a
            return between(a, b, ease((ms - t0) / (t1 - t0), b["ease"]), group)
    return keys[-1][1]


def turned(frames, degrees):
    if not degrees:
        return frames
    a = math.radians(degrees)
    T = np.array(((math.cos(a), 0, math.sin(a)), (0, 1, 0), (-math.sin(a), 0, math.cos(a))))
    return {n: (T @ f[0], T @ f[1], T @ f[2], T @ f[3]) if f else None for n, f in frames.items()}


def frames_of(pose, group):
    """Bone frames for one authored pose."""
    ctl = controls(pose, group)
    F = c.pose_frames(ctl)
    if ctl["weapon"] is None:
        F["weapon"] = None
    if pose["wfree"] is not None and group != "empty":
        at, d = np.asarray(pose["wfree"][0], float), c.unit(np.asarray(pose["wfree"][1], float))
        F["weapon"] = c.frame(at, at + d, c.EY + c.EX * .01)
        F["sheathed"] = None
    return turned(F, pose["turn"])


def clip_poses(clip, group):
    for i in range(show.frame_count(clip)):
        yield pose_at(clip, i * 1000 / show.FPS, group)


def same(a, b):
    """Two poses that look alike (a full turn is no turn)."""
    for name in a:
        if name == "ease":
            continue
        if name == "turn":
            if abs((a[name] - b[name] + 180) % 360 - 180) > .01:
                return False
        elif a[name] != b[name]:
            return False
    return True


def check(actor, group, clips, variants, problems):
    """Segments must join up, and no weapon may go through the floor or out of the picture."""
    for name, (_, chain) in variants.items():
        for one, two in zip(chain, chain[1:]):
            if not same(clips[one].last, clips[two].keys[0][1]):
                diff = [k for k in clips[one].last
                        if k != "ease" and clips[one].last[k] != clips[two].keys[0][1][k]]
                problems.append(f"{actor} {group} {name}: {one} does not lead into {two} ({diff})")
    for name, clip in clips.items():
        if (name in show.HOLDS or name.startswith("f_")) and not same(clip.keys[0][1], clip.last):
            problems.append(f"{actor} {group} {name}: does not return to its first pose")
    kinds = [k for k, g in show.KINDS.items() if g == group]
    for name, clip in clips.items():
        worst = {}
        for i, pose in enumerate(clip_poses(clip, group)):
            F = frames_of(pose, group)
            if not F["weapon"]:
                continue
            at, _, along, _ = F["weapon"]
            for kind in kinds:
                if group == "empty":
                    continue
                for reach in show.EXTENT[kind]:
                    p = at + along * reach
                    if p[1] < -1.5:
                        worst[kind, "floor"] = min(worst.get((kind, "floor"), (0, 0))[0], p[1]), i
                    if abs(p[2]) > 100 or abs(p[0]) > 110 or p[1] > 215:
                        worst[kind, "frame"] = tuple(np.round(p)), i
        for (kind, what), value in worst.items():
            problems.append(f"{actor} {name} {kind}: weapon leaves the {what} {value}")


def bank_frames(group):
    for actor in show.CAST:
        for clip in show.segments(actor, group).values():
            yield None
            for pose in clip_poses(clip, group):
                yield frames_of(pose, group)


# ------------------------------------------------------------------------------------------------ props
def prism(points, centre, depth):
    """A flat shape facing forward: points are (up, side) around the centre."""
    n = len(points)
    verts = [np.asarray(centre, float) + (x, up, side) for x in (-depth, depth) for up, side in points]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return verts, faces


def ball(skin, centre, radii, colour, bone, n=10, m=6):
    skin.add(c.ellipsoid(tuple(centre), radii, n, m), colour, {bone: 1.})


def rod(skin, a, b, ra, rb, colour, bone, n=8):
    skin.add(c.tube([(tuple(a), ra, ra), (tuple(b), rb, rb)], n), colour, {bone: 1.})


def build_prop(name, skin, bone, J, frames):
    """Geometry in the reference pose's world space; J holds its joints, G the gripping hand."""
    v = np.asarray
    G = J.get("G")
    X, Y, Z = c.EX, c.EY, c.EZ
    face = J["neck"] + Y * 11
    if name == "sake":
        a = c.unit(face + v((7, -4, 0)) - G)
        ball(skin, G - a * 5.5, (6.6, 6.6, 6.6), (176, 126, 66), bone)
        ball(skin, G + a * 3.6, (4.1, 4.1, 4.1), (176, 126, 66), bone)
        rod(skin, G - a * 1, G + a * 1.4, 2.7, 2.5, (164, 42, 40), bone)
        rod(skin, G + a * 6, G + a * 10.5, 1.5, 1.3, (176, 126, 66), bone)
        rod(skin, G + a * 10.5, G + a * 12.5, 1.9, 1.9, (84, 56, 36), bone)
    elif name == "onigiri":
        at = G + Y * 4 + X * 2
        outline = [(8.5, 0), (7, 3.2), (-2, 8.6), (-5, 7), (-5, -7), (-2, -8.6), (7, -3.2)]
        skin.add(prism(outline, at, 3.4), (238, 238, 228), {bone: 1.}, smooth=False)
        skin.add(c.box(tuple(at + v((0, -2.4, 0))), (3.9, 3.2, 3.8)), (38, 58, 40), {bone: 1.}, smooth=False)
    elif name == "daikon":
        mid = G + Y * 5
        sg = 1. if J["side"] == "N" else -1.
        root, crown = mid + Z * 24 * sg, mid - Z * 20 * sg
        rod(skin, crown, mid, 6.6, 6.2, (236, 236, 224), bone, 10)
        rod(skin, mid, mid + (root - mid) * .7, 6.2, 4.2, (236, 236, 224), bone, 10)
        rod(skin, mid + (root - mid) * .7, root, 4.2, .6, (236, 236, 224), bone, 10)
        ball(skin, crown, (6.6, 6.6, 6.6), (206, 224, 170), bone)
        for up, side in ((14, -6), (9, -13), (0, -16), (-8, -11), (15, 3)):
            tip = crown + Y * up + Z * side * sg
            rod(skin, crown - Z * 2 * sg, tip, 1.3, 1., (92, 140, 64), bone, 5)
            ball(skin, tip, (3., 3.6, 4.2), (86, 148, 62), bone, 8, 5)
    elif name == "fan":
        pts = [(0., 0.)] + [(17 * math.cos(t), 17 * math.sin(t)) for t in np.linspace(-1.2, 1.2, 9)]
        skin.add(prism(pts, G + X * 1.2, .45), (232, 236, 240), {bone: 1.}, smooth=False)
        rim = [(9 * math.cos(t), 9 * math.sin(t)) for t in np.linspace(-1.2, 1.2, 9)]
        band = [(14 * math.cos(t), 14 * math.sin(t)) for t in np.linspace(1.2, -1.2, 9)]
        skin.add(prism(rim + band, G + X * 1.9, .4), (84, 140, 190), {bone: 1.}, smooth=False)
        for t in np.linspace(-1.2, 1.2, 5):
            rod(skin, G + X * 2, G + X * 2 + Y * 17 * math.cos(t) + Z * 17 * math.sin(t), .45, .35, (70, 46, 34),
                bone, 4)
    elif name == "book":
        for sg in (1, -1):
            skin.add(c.box(tuple(G + v((0, 3.5, 5.2 * sg))), (1.0, 6.5, 5.2)), (110, 62, 46), {bone: 1.}, smooth=False)
            skin.add(c.box(tuple(G + v((-1.3, 3.8, 4.9 * sg))), (.5, 5.8, 4.6)), (232, 224, 200), {bone: 1.},
                     smooth=False)
    elif name == "stone":
        ball(skin, G + Y * 1.5 + X * 2.5, (2.8, 2.2, 2.8), (24, 24, 28), bone)
    elif name.startswith("motes"):
        colours = ((206, 160, 70), (206, 244, 232), (246, 96, 44), (68, 146, 236), (162, 92, 214), (250, 226, 90))
        for i in range(int(name[5:])):
            a = math.radians(-70 + 35 * i) if i < 5 else math.radians(0)
            at = G + Y * (13 + 12 * math.cos(a) + (9 if i == 5 else 0)) + Z * 21 * math.sin(a) + X * 3
            ball(skin, at, (4.1, 4.1, 4.1), colours[i], bone, 8, 5)
    elif name == "mask":
        at = face + v((13.5, -1.5, 0))
        ball(skin, at, (2.6, 11, 8.4), (244, 240, 228), bone, 14, 10)
        for sg in (1, -1):
            skin.add(c.box(tuple(at + v((2.5, 2.2, 3.3 * sg))), (.5, .8, 2.0)), (30, 24, 28), {bone: 1.})
            skin.add(c.box(tuple(at + v((2.3, 6.4, 3.4 * sg))), (.5, .6, 1.5)), (60, 44, 46), {bone: 1.})
            ball(skin, at + v((2.0, -2.0, 4.6 * sg)), (.9, 1.5, 1.6), (224, 120, 118), bone, 6, 4)
        skin.add(c.box(tuple(at + v((2.6, -4.6, 0))), (.5, 1.0, 2.0)), (184, 36, 44), {bone: 1.})
    elif name == "pouch":
        ball(skin, G - Y * 4, (5.4, 5.8, 6.2), (150, 92, 48), bone)
        rod(skin, G - Y * .5, G + Y * 2.5, 1.6, 3.2, (150, 92, 48), bone)
        rod(skin, G - Y * .2, G + Y * .9, 2.4, 2.4, (214, 176, 70), bone)
        for up, side in ((3.8, 1.8), (4.6, -1.6), (3.2, -.2)):
            ball(skin, G + Y * up + Z * side, (1.6, 1.6, 1.6), (240, 204, 76), bone, 8, 4)
    elif name == "herb":
        tip = G + Y * 11 + X * 1.5
        rod(skin, G - Y * 3, tip, .6, .45, (84, 128, 56), bone, 5)
        for up, side in ((3, 3.4), (5, -3.6), (7.5, 2.8), (9, -2.4)):
            ball(skin, G + Y * up + Z * side + X, (1.2, 1.6, 2.8), (96, 164, 70), bone, 8, 4)
        ball(skin, tip + Y * 1.2, (2.2, 2.2, 2.2), (244, 240, 250), bone, 8, 5)
    elif name in ("bang", "bang_up"):
        # a lock of her cropped hair, over one eye (and then blown up out of the way)
        root = J["neck"] + Y * 25 + X * 11.5
        strands = (((15.5, 9.0, 1.5), 3.3), ((15.0, 6.5, 5.6), 2.8), ((15.0, 10.0, -2.8), 2.5)) if name == "bang" \
            else (((15, 39, 3), 3.0), ((21, 34, 9), 2.5), ((14, 40, -4), 2.3))
        for (fx, up, side), r in strands:
            end = J["neck"] + v((fx, up, side))
            middle = (root + end) / 2 + X * 3.5
            colour = (48, 24, 18)
            rod(skin, root + Z * side * .4, middle, r, r * .85, colour, bone, 6)
            rod(skin, middle, end, r * .85, .25, colour, bone, 6)
    elif name == "puff":
        mouth = J["neck"] + v((13, 8, 0))
        for side in (-4.5, 0, 4.5):
            a = mouth + v((3, 3, side * .5))
            rod(skin, a, a + v((3, 10, side * 1.3)), 1.5, .5, (242, 248, 252), bone, 5)
            ball(skin, a + v((4, 14, side * 1.8)), (2.1, 2.1, 2.1), (242, 248, 252), bone, 6, 4)
    elif name in ("board", "board_stone"):
        at = v((34., 0., 0.))
        if name == "board":
            skin.add(c.box(tuple(at + Y * 10.5), (11, 3.2, 12)), (206, 160, 88), {bone: 1.}, smooth=False)
            for x in (-7.5, 7.5):
                for z in (-8.5, 8.5):
                    skin.add(c.box(tuple(at + v((x, 3.7, z))), (1.9, 3.7, 1.9)), (120, 84, 44), {bone: 1.},
                             smooth=False)
            for i in range(-3, 4):
                skin.add(c.box(tuple(at + v((i * 2.9, 13.8, 0))), (.22, .14, 10.6)), (60, 42, 26), {bone: 1.})
                skin.add(c.box(tuple(at + v((0, 13.8, i * 3.2))), (9.6, .14, .22)), (60, 42, 26), {bone: 1.})
            for x, z, dark in ((3, 6, False), (6, -3, True), (-3, -6, False), (5, 8, True)):
                ball(skin, at + v((x, 14.4, z)), (1.7, 1.0, 1.7), (30, 30, 34) if dark else (240, 240, 236), bone, 8, 4)
        else:
            ball(skin, at + v((-4, 14.8, 0)), (2.3, 1.3, 2.3), (24, 24, 28), bone, 10, 4)
    else:
        raise ValueError(f"No prop {name}")


def pose_in(actor, group, segment, fraction):
    clip = show.segments(actor, group)[segment]
    return pose_at(clip, clip.now * fraction, group)


def key_pose(actor, group, segment, match):
    """The first key of a segment that satisfies match (a reference pose for a prop)."""
    for _, pose in show.segments(actor, group)[segment].keys:
        if match(pose):
            return pose
    raise ValueError(f"No reference pose in {actor} {segment}")


# prop -> (actor, segment, which key). The prop is modelled as it should look at that moment.
REFERENCE = {
    "sake": ("side_sachiko", "toast", lambda p: p["head"] == -10 and p["x"] == show.Face(13, -8, 3)),
    "onigiri": ("side_yosai", "offer", lambda p: True),
    "daikon": ("side_yosai", "daikon", lambda p: p["x"] == (.20, .92, .12)),
    "fan": ("trav_rensei", "fan", lambda p: p["x"] == (.62, -.30, -.12)),
    "book": ("trav_gendo", "solve", lambda p: p["x"] == (.58, -.34, -.22)),
    "stone": ("trav_shizue", "f_place", lambda p: p["head"] == 6),
    "motes1": ("trav_haruki", "five", lambda p: p["x"] == (.50, .06, .46)),
    "mask": ("trav_mitsue", "curtain", lambda p: p["x"] == show.Face(15, -5, 6)),
    "pouch": ("trav_tamotsu", "hold", lambda p: True),
    "herb": ("trav_sayo", "f_sniff", lambda p: p["x"] == show.Face(14, -8, 2)),
    "bang": ("trav_natsuko", "bangs", lambda p: p["head"] == 9),
    "bang_up": ("trav_natsuko", "bangs", lambda p: p["head"] == -20),
    "puff": ("trav_natsuko", "bangs", lambda p: p["head"] == -20),
    "board": ("trav_shizue", "hold", lambda p: True),
    "board_stone": ("trav_shizue", "hold", lambda p: True),
}


def props(scene, out, rig):
    rest = c.rest_frames()
    jobs = []
    for name in show.HAND_PROPS:
        for group in ("sword", "pole"):                                # free hand N, free hand F
            jobs.append((name, group, show.free_side(group)))
    jobs += [(name, "pole", None) for name in show.BODY_PROPS]
    for name, group, side in jobs:
        actor, segment, match = REFERENCE["motes1" if name.startswith("motes") else name]
        pose = key_pose(actor, group, segment, match)
        J, *_ = c.solve(controls(pose, group))
        frames = frames_of(pose, group)
        bone = "hand" + side if side else ("footF" if name.startswith("board") else "head")
        if side:
            J["G"], J["side"] = J["grip" + side], side
        skin = c.Skin()
        build_prop(name, skin, bone, J, frames)
        back = c.matrix(rest[bone]) @ c.matrix(frames[bone]).inverted()
        moved = []
        for p in skin.verts:
            q = back @ Vector((*c.blender(p), 1.))
            moved.append(np.array((q.x, q.z, -q.y)))
        skin.verts = moved
        save_piece(scene, out, rig, f"{name}_{side}" if side else name, skin)


def main(job):
    out = Path(job["out"])
    problems = []
    for actor, (_, variants, _) in show.CAST.items():
        for group in job["groups"]:
            check(actor, group, show.segments(actor, group), variants, problems)
    for problem in problems:
        print("CHOREOGRAPHY:", problem)
    if job.get("check_only"):
        if problems:
            raise ValueError(f"{len(problems)} choreography problems")
        print(f"CHECKED {len(show.CAST)} performers across {len(job['groups'])} weapon groups")
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    native.clearCaches()
    c_rig = c.make_armature(c.rest_frames())
    for group in job["groups"]:
        print(f"BANK {group}", flush=True)
        bank(c_rig, bank_frames(group), out / f"{group}.mot")
    if job.get("props", True):
        props(bpy.context.scene, out, c_rig)
    if problems:
        raise ValueError(f"{len(problems)} choreography problems")


if __name__ == "__main__":
    main(json.loads(Path(sys.argv[-1]).read_text(encoding="utf-8")))
