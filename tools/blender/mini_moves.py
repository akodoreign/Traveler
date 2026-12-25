"""People's moves for the 3D mini-games (user 2026-12-22: "3d quality them up ... and upgrade their play"): riding in
step with tools/blender/mini_horse.py's canter and gallop, the bow on foot and from the saddle, a cheer in the saddle,
and the small gestures at a table (a stone placed, a brush stroke, a card turned, a ring touched).
One bank every native human can play. Prints the clip table that RokuganStage3D.sk mirrors.
Run: blender -b --factory-startup --python tools/blender/mini_moves.py -- <out_dir> [frames.json]
"""
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np

TOOLS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TOOLS / "blender"), str(TOOLS)]

import chara3d as c                                                        # noqa: E402
from chara3d_victory import bank                                           # noqa: E402
from natsuko_dance import ease, mix, pulse                                 # noqa: E402
import mini_horse as horse                                                 # noqa: E402

TAU = 2 * math.pi
RATIO = .0155 / .01125                                    # a horse unit in human units (RokuganStage3D.sk's scales)
SEAT = 61.                                                # the saddle, in horse units above the ground
PIVOT = np.array((-14 * RATIO, 60. - (SEAT - 40) * RATIO, 0.))             # what the horse pitches about, seen by the rider
ASTRIDE = {"N": (.12, .40, .34, 14, 8), "F": (.12, .40, -.34, -14, 8)}
KNEE = {"N": (1., .35, .75), "F": (1., .35, -.75)}
REINS = {"N": (.62, -.42, -.10), "F": (.62, -.42, -.10)}


def seat(lean=6., arms=REINS, weapon=None, up=0.):
    f = c.poses.controls("idle8", 0, 1, "bow")
    f["feet"], f["poles"], f["arms"] = dict(ASTRIDE), dict(KNEE), dict(arms)
    f["root"] = [0., up, 0.]
    f["lean"], f["head"], f["twist"], f["bend"] = lean, -lean * .85, 0., 0.
    f["weapon"] = weapon
    return f


def strung(F, back):
    """The bow's string side looks along back, away from the shot. (chara3d takes the turn from a line nearly parallel to
    the bow, so it came out anywhere: user 2026-12-22, "hiruma is holding that bow backwards")"""
    if F.get("weapon"):
        at, y = F["weapon"][0], np.asarray(F["weapon"][2], float)
        F["weapon"] = c.frame(at, at + y, np.asarray(back, float))
    return F


def carried(f, gait, t):
    """Everything moves with the horse's back."""
    p = gait(t)
    dx, dy, pitch = p["root"]
    F = strung(c.pose_frames(f), (0., 0., -1.))                            # (from the saddle the shot goes out to the N side)
    T, move = c.rz(pitch), np.array((dx * RATIO, dy * RATIO, 0.))
    return {n: (PIVOT + T @ (b[0] - PIVOT) + move, T @ b[1], T @ b[2], T @ b[3]) if b else None for n, b in F.items()}


def ride_stand(t):
    f = seat()
    f["twist"] = 4 * math.sin(TAU * t)
    f["head_yaw"] = 10 * math.sin(TAU * t + .6)
    return carried(f, horse.stand, t)


def post(f, gait, t, soft):
    """the rider gives with the back: the hips stay down, the chest stays level"""
    _, dy, pitch = gait(t)["root"]
    f["lean"] += pitch * .8 + 2. * math.sin(TAU * t + 1.2)
    f["head"] -= pitch * .5
    f["root"][1] += soft * math.sin(TAU * t + 2.2)
    f["hair_follow"] = (-.30 + .10 * math.sin(TAU * t), .08 * math.sin(TAU * t + 1))
    for s in ("N", "F"):
        x, y, z = f["arms"][s]
        f["arms"][s] = (x + .05 * math.sin(TAU * t + 2.6), y + .03 * math.sin(TAU * t), z)
    return carried(f, gait, t)


def ride_canter(t):
    return post(seat(10.), horse.canter, t, .02)


def ride_gallop(t):
    return post(seat(30., {"N": (.72, -.42, -.12), "F": (.72, -.42, -.12)}, up=.05), horse.gallop, t, .035)


def whip(t):
    """a tap on the haunch, one gallop stride long"""
    f = seat(30., {"N": (.72, -.42, -.12), "F": (.72, -.42, -.12)}, up=.05)
    f["arms"]["F"] = mix(f["arms"]["F"], (-.62, -.10, .30), pulse(t, .05, .35, .45, .95))
    f["twist"] = -14 * pulse(t, .05, .35, .5, .95)
    return post(f, horse.gallop, t, .035)


BOW = dict(hand="N", dir=(.05, .99, -.06))


def side_bow(draw, high=0., gait=horse.gallop, t=0., kick=0.):
    """Bow out to the N side over the target rail, body turned in the saddle."""
    f = seat(8., weapon=dict(BOW, dir=(.10 - .1 * high, .99, .04)), up=.05)
    # Heading left on the track, the boards are on local +Z. ry(+90)
    # turns the gaze from +X onto that rail. Arm goals are chest-relative.
    f["twist"] = 14. + 14. * draw
    f["head"] = -9.
    f["head_yaw"] = 29. + 33. * draw
    f["arms"]["N"] = mix((.60, -.30, .36), (.66, .34 + high, .68), draw)
    anchor = mix((18., -18., 5.), (6., -4., 2.), draw)
    f["arms"]["F"] = {"face": mix(anchor, (1., -5., -12.), kick)}
    f["elbows"]["F"] = (-.15, .18, .95)
    _, _, pitch = gait(t)["root"]
    f["lean"] += pitch * .8
    return carried(f, gait, t)


SIDE = -1.                                                 # away from the N side (on foot)


def ride_ready(t):
    return side_bow(.12, t=t)


def ride_aim(t):
    return side_bow(1., t=t)


def ride_track(t, degrees):
    """Turn about the seat. Keep the legs and pelvis in the gallop cycle."""
    pose = ride_aim(t)
    pivot, turn = pose["pelvis"][0], c.ry(degrees)
    for name, frame in pose.items():
        if frame is None or name.startswith(("pelvis", "thigh", "shin", "foot")):
            continue
        origin, x, y, z = frame
        pose[name] = (pivot + turn @ (origin - pivot), turn @ x, turn @ y, turn @ z)
    return pose


def ride_loose(t):
    return side_bow(1. - .6 * ease(t, .5, 1.), t=t, kick=ease(t, .0, .22) * (1 - .5 * ease(t, .6, 1.)))


def ride_cheer(t):
    f = seat(2., {"N": (.15, .93, .20), "F": (.60, -.42, -.10)}, up=.06)
    f["arms"]["N"] = (.15 + .12 * math.sin(2 * TAU * t), .93, .20)
    return post(f, horse.canter, t, .03)


def ride_jump(t):
    f = seat(16., {"N": (.80, -.40, -.12), "F": (.80, -.40, -.12)}, up=.07)
    f["lean"] += 10. * math.sin(math.pi * t)
    f["head"] -= 6. * math.sin(math.pi * t)
    return carried(f, horse.jump, t)


def ride_rear(t):
    f = seat(4., {"N": (.15, .93, .20), "F": (.72, -.30, -.10)}, up=.04)
    w = pulse(t, .08, .4, .6, .95)
    f["arms"]["N"] = mix(REINS["N"], (.15, .93, .20), w)
    f["lean"] += 26. * w
    f["head"] -= 14. * w
    return carried(f, horse.rear, t)


# --- on foot, over the rail: side-on like an archer, shooting along +x
STANCE = {"N": (.24, 0., .02, 55, 0), "F": (-.26, 0., -.02, 75, 0)}


def shot(draw, breath=0., high=0., kick=0.):
    f = c.poses.controls("idle8", 0, 1, "bow")
    f["feet"], f["poles"] = dict(STANCE), {"N": (.5, .1, .9), "F": (.3, .1, 1.)}
    f["root"] = [0., -.02 - .012 * draw - .004 * breath, 0.]
    f["twist"] = -SIDE * 24. * draw
    f["head_yaw"] = SIDE * 24. * draw
    f["lean"], f["head"] = -2. * draw, 2. * draw
    f["arms"]["N"] = mix((.55, -.42, .06), (.95, .02 + high, .16), draw)
    f["weapon"] = dict(BOW, dir=(.06, .99, -.05))
    a, b, rel = (16., -22., 0.), (5., -7., -7.), (-3., -7., -17.)
    p = tuple(x * (1 - draw) + y * draw for x, y in zip(a, b))
    f["arms"]["F"] = {"face": tuple(x * (1 - kick) + y * kick for x, y in zip(p, rel))}
    return f


def yumi_ready(t):
    return shot(.0, math.sin(TAU * t))


def yumi_draw(t):
    return shot(ease(t, 0., 1.))


def yumi_aim(t):
    return shot(1., .5 * math.sin(TAU * t))


def yumi_loose(t):
    return shot(1. - ease(t, .55, 1.), kick=ease(t, 0., .16) * (1 - ease(t, .6, 1.)))


# --- seated on the heels at a low table
def table(arm=0., reach=(.62, -.36, .02), nod=0.):
    f = c.poses.controls("idle8", 0, 1, "fist")
    f["weapon"] = None
    f["feet"] = {"N": (-.42, .02, .10, 0, 80), "F": (-.42, .02, -.10, 0, 80)}
    f["poles"] = {"N": (1, -.3, .2), "F": (1, -.3, -.2)}
    f["root"] = [-.02, -.70, 0.]
    f["lean"], f["head"], f["twist"], f["bend"] = 8. + 13 * arm, 8. + 5 * nod - 4 * arm, 10. * arm * SIDE, 0.
    f["arms"] = {"N": mix((.34, -.66, -.02), reach, arm), "F": (.34, -.66, -.02)}
    return f


def sit_table(t):
    f = table(0., nod=.4 * math.sin(TAU * t))
    f["root"][1] -= .006 * math.sin(TAU * t)
    return f


def place_stone(t):
    f = table(pulse(t, .05, .42, .55, .95), nod=pulse(t, .1, .4, .6, .9))
    f["arms"]["N"] = (f["arms"]["N"][0], f["arms"]["N"][1] + .16 * pulse(t, .1, .28, .3, .44), f["arms"]["N"][2])
    return f


def brush(t):
    w = pulse(t, .03, .22, .8, .97)
    return table(w, (.60 + .10 * math.sin(TAU * t), -.42, .16 * math.cos(TAU * t)), nod=w)


def ponder(t):
    f = table(0., nod=.8)
    f["arms"]["N"] = {"face": (8., -14. + .8 * math.sin(TAU * t), 1.)}
    return f


def touch(t):
    """standing: a hand laid on a ring of stone"""
    f = c.poses.controls("idle8", 0, 1, "fist")
    f["weapon"] = None
    w = pulse(t, .05, .4, .6, .95)
    f["lean"], f["twist"] = 6. * w, SIDE * -14. * w
    f["arms"]["N"] = mix(f["arms"]["N"], (.88, .02, .04), w)
    return f


CLIPS = (("ride_stand", 60, True, ride_stand), ("ride_canter", 18, True, ride_canter), ("ride_gallop", 14, True, ride_gallop),
         ("ride_whip", 14, False, whip), ("ride_ready", 14, True, ride_ready), ("ride_aim", 14, True, ride_aim),
         ("ride_loose", 14, False, ride_loose), ("ride_cheer", 18, True, ride_cheer),
         ("ride_jump", 30, False, ride_jump), ("ride_rear", 48, False, ride_rear),
         ("yumi_ready", 40, True, yumi_ready), ("yumi_draw", 12, False, yumi_draw), ("yumi_aim", 40, True, yumi_aim),
         ("yumi_loose", 16, False, yumi_loose), ("sit_table", 60, True, sit_table), ("place_stone", 26, False, place_stone),
         ("brush", 26, False, brush), ("ponder", 50, True, ponder), ("touch", 26, False, touch))


def frames(table_, dump):
    at = 0
    for name, count, loop, fn in CLIPS:
        n = count if loop else count + 1
        table_.append((name, at, n, loop))
        yield None
        for i in range(n):
            pose = fn(i / count)
            if "root" in pose:
                pose = strung(c.pose_frames(pose), (-1., 0., 0.)) if name.startswith("yumi") else c.pose_frames(pose)
            dump.setdefault(name, []).append({k: [round(float(v), 1) for v in p[0]] for k, p in pose.items() if p})
            yield pose
        at += n


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    out = Path(args[0]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    table_, dump = [], {}
    bank(c.make_armature(c.rest_frames()), frames(table_, dump), out / "mini.mot")
    if len(args) > 1:
        json.dump(dump, open(args[1], "w"))
    for name, at, n, loop in table_:
        print("CLIP %s %d %d %s" % (name, at, n, "loop" if loop else "once"))
