"""The Ikoma Grand Sumai (user 2026-12-22: "a good brawling game (they have a famous wrestling school) ... wwe'd or
something silly like that"). One motion bank for the wrestling match (plugin RokuganSumai.sk): stance, stomp, charge,
clinch, shove, trip, block, taunts, the overhead lift with its victim, the slam, the flying backflip, the elbow drop,
lying flat, getting up, the winner's strut. Any native human can play every clip (the rig is shared).
30 fps. Prints the clip table that RokuganSumai.sk mirrors.
Run: blender -b --factory-startup --python tools/blender/sumai_moves.py -- <out_dir> [frames.json]
"""
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS / "blender"))
sys.path.insert(0, str(TOOLS))

import chara3d as c
from chara3d_victory import bank
from natsuko_dance import ease, mix, pulse

TAU = 2 * math.pi
WIDE = {"N": (.04, 0., .24, 32, 0), "F": (.04, 0., -.24, -32, 0)}          # a wrestler's wide stance
BRACE = {"N": (.26, 0., .20, 16, 0), "F": (-.24, 0., -.22, -26, 0)}        # one foot dug in behind
KNEES = {"N": (.46, -.62, .40), "F": (.46, -.62, .40)}                     # hands on the thighs
GRIP = {"N": (.90, -.02, .06), "F": (.86, -.30, .10)}                      # both hands on the other's belt
HIGH = {"N": (.10, .97, .20), "F": (.10, .97, .20)}
ALOFT = 118.                                                               # how high the lifted one lies


def base(feet=WIDE, arms=KNEES, sink=.17, lean=10.):
    f = c.poses.controls("idle8", 0, 1, "fist")
    f["weapon"] = None
    f["feet"] = dict(feet)
    f["poles"] = {"N": (1, .1, .55), "F": (1, .1, -.55)}
    f["arms"] = dict(arms)
    f["root"] = [0., -sink, 0.]
    f["lean"], f["head"], f["twist"] = lean, -lean * .8, 0.
    return f


def arms(f, to, w):
    f["arms"] = {s: mix(f["arms"][s], to[s], w) for s in ("N", "F")}


def feet(f, to, w):
    f["feet"] = {s: mix(f["feet"][s], to[s], w) for s in ("N", "F")}


def ready(t):
    f = base()
    f["root"][1] -= .015 * (.5 - .5 * math.cos(TAU * t))
    f["root"][2] = .03 * math.sin(TAU * t)
    f["twist"] = 3. * math.sin(TAU * t)
    return f


def stomp(t):
    """Shiko: one leg swung high to the side, held a beat too long, and brought down hard."""
    f = base()
    up, slam = pulse(t, .08, .38, .56, .66), pulse(t, .64, .69, .74, .95)
    x, y, z, yaw, _ = WIDE["N"]
    f["feet"]["N"] = (x, y + .62 * up, z + .52 * up, yaw + 30 * up, -30 * up)
    f["root"][2] -= .20 * up
    f["root"][1] += .11 * up - .10 * slam
    f["bend"] = 24. * up
    f["lean"] += 9. * slam - 6. * up
    f["arms"]["F"] = mix(KNEES["F"], (.20, .10, .95), up)
    return f


def crouch(t):
    f = base(sink=.33, lean=34.)
    arms(f, {"N": (.42, -.92, .10), "F": (.42, -.92, .10)}, 1.)
    f["head"] = -30.
    f["root"][1] += .006 * math.sin(TAU * 2 * t)
    return f


def charge(t):
    f = crouch(0)
    w = ease(t, .1, .7)
    g = clinch(0)
    for k in ("lean", "head"):
        f[k] = f[k] * (1 - w) + g[k] * w
    f["root"] = [a * (1 - w) + b * w for a, b in zip(f["root"], g["root"])]
    f["root"][0] += .16 * pulse(t, .1, .45, .5, 1.)
    arms(f, GRIP, w)
    feet(f, BRACE, w)
    return f


def clinch(t):
    f = base(BRACE, GRIP, .15, 26.)
    shake = math.sin(TAU * 4 * t)
    f["root"][0] = .06 + .012 * shake
    f["root"][2] = .015 * math.sin(TAU * t)
    f["twist"] = 4. * math.sin(TAU * t)
    f["head"] = -14. + 2. * shake
    return f


def shove(t):
    f = clinch(0)
    back, out = pulse(t, 0, .25, .3, .5), pulse(t, .3, .55, .7, 1.)
    f["root"][0] += -.10 * back + .20 * out
    f["root"][1] -= .05 * back
    f["lean"] += -10. * back + 14. * out
    arms(f, {"N": (.98, .12, .08), "F": (.98, .12, .08)}, out)
    f["feet"]["F"] = (BRACE["F"][0], 0., BRACE["F"][2], -26, 26 * out)
    return f


def trip(t):
    """The front leg hooks round and rips the other's foot away."""
    f = clinch(0)
    hook, rip = pulse(t, .05, .4, .5, 1.), pulse(t, .4, .6, .7, 1.)
    x, y, z, yaw, _ = BRACE["N"]
    f["feet"]["N"] = (x + .34 * hook - .46 * rip, .16 * hook, z - .12 * hook, yaw - 20 * hook, -20 * hook)
    f["twist"] = -20. * rip
    f["bend"] = 10. * hook
    f["root"][2] -= .07 * hook
    f["lean"] -= 8. * hook
    return f


def block(t):
    f = clinch(0)
    w = pulse(t, 0, .25, .7, 1.)
    f["root"][1] -= .13 * w
    f["root"][0] -= .05 * w
    f["lean"] += 8. * w
    feet(f, WIDE, w * .7)
    return f


def stagger(t):
    f = base()
    w = pulse(t, 0, .14, .62, 1.)
    wob = math.sin(TAU * 2.5 * t) * w
    f["root"][0] -= .12 * w
    f["root"][1] += .12 * w
    f["lean"] += -26. * w + 7. * wob
    f["twist"] = 18. * wob
    a = TAU * 2 * t
    arms(f, {"N": (.45 * math.cos(a), .75 * math.sin(a), .5), "F": (.45 * math.cos(a + 2), .75 * math.sin(a + 2), .5)}, w)
    x, y, z, yaw, _ = WIDE["F"]
    f["feet"]["F"] = (x - .20 * w, .12 * abs(wob), z, yaw, 10 * w)
    return f


def flex(t):
    """Left arm. Right arm. Both arms. The court is not sure where to look."""
    f = base(sink=.05, lean=-4.)
    one, two, both = pulse(t, .03, .12, .28, .34), pulse(t, .34, .42, .58, .64), pulse(t, .66, .74, .92, 1.)
    curl = (.08, .42, .62)
    f["arms"]["N"] = mix(KNEES["N"], curl, max(one, both))
    f["arms"]["F"] = mix(KNEES["F"], curl, max(two, both))
    f["twist"] = 26. * one - 26. * two
    f["head_yaw"] = 26. * one - 26. * two
    f["lean"] -= 9. * both
    f["root"][1] += .03 * max(one, two, both) + .012 * math.sin(TAU * 8 * t) * both
    return f


def brag(t):
    """A long, long story about a grandfather: one hand on the heart, the other painting it in the air."""
    f = base(sink=.02, lean=-3.)
    f["arms"]["F"] = (.44, .02, -.34)
    f["arms"]["N"] = (.62 + .16 * math.cos(TAU * t), .30 + .26 * math.sin(TAU * 2 * t), .46 + .20 * math.sin(TAU * t))
    f["head"] = -9. + 4. * math.sin(TAU * t)
    f["head_yaw"] = 20. * math.sin(TAU * t)
    f["twist"] = 6. * math.sin(TAU * t)
    return f


def lift(t):
    """The hoist: under, up with a stagger, and the other one held overhead for the whole court to see."""
    f = clinch(0)
    dip, up = pulse(t, 0, .2, .25, .5), ease(t, .25, .75)
    f["root"][1] += -.14 * dip + .13 * up
    f["root"][0] -= .06 * up
    f["lean"] += 10. * dip - 30. * up
    f["head"] += 4. * up
    arms(f, HIGH, up)
    feet(f, WIDE, up)
    f["root"][2] = .05 * math.sin(TAU * 2 * t) * up * (1 - ease(t, .8, 1.))
    return f


def hoist(t):
    f = lift(1.)
    f["root"][1] -= .02 * (.5 - .5 * math.cos(TAU * 2 * t))
    f["root"][2] = .03 * math.sin(TAU * t)
    f["twist"] = 4. * math.sin(TAU * t)
    return f


def slam(t):
    f = lift(1.)
    w, back = ease(t, .15, .42), ease(t, .7, 1.)
    down = w * (1 - back)
    f["lean"] += 58. * down
    f["root"][1] -= .30 * down + .02 * back
    arms(f, {"N": (.72, -.68, .15), "F": (.72, -.68, .15)}, w)
    arms(f, KNEES, back)
    f["head"] += -10. * down
    return f


def elbow(t):
    """The Emerald Elbow: a run on the spot, a leap, a slap of the arm, and down onto it."""
    f = base()
    run, air, land = pulse(t, 0, .06, .28, .36), pulse(t, .32, .46, .56, .68), pulse(t, .64, .70, .84, 1.)
    for s, sg in (("N", 1), ("F", -1)):
        x, y, z, yaw, _ = WIDE[s]
        k = max(0., math.sin(TAU * 3 * t) * sg) * run
        f["feet"][s] = (x + .12 * k + .16 * air, y + .30 * k + .50 * air, z, yaw, -14 * air)
    f["root"][1] += .06 * run + .52 * air - .24 * land
    f["arms"]["N"] = mix(KNEES["N"], (.06, .72, .40), max(air, run * .6))
    f["arms"]["N"] = mix(f["arms"]["N"], (.34, -.42, .50), land)
    f["arms"]["F"] = mix(KNEES["F"], (.40, .30, -.20), air)
    f["bend"] = -14. * air + 30. * land
    f["lean"] += -10. * air + 26. * land
    return f


def strut(t):
    f = base(sink=.02, lean=-6.)
    b = math.sin(TAU * 2 * t)
    f["arms"] = {"N": (.12, .93 + .05 * b, .34), "F": (.12, .93 - .05 * b, .34)}
    f["root"][1] += .035 * abs(b)
    f["twist"] = 10. * math.sin(TAU * t)
    f["head_yaw"] = -14. * math.sin(TAU * t)
    for s, sg in (("N", 1), ("F", -1)):
        x, y, z, yaw, _ = WIDE[s]
        f["feet"][s] = (x, .07 * max(0., b * sg), z * .8, yaw, 0)
    return f


# --- bodies off their feet: a pose turned about the hips -----------------------------------------------------------------
def turned(f, pitch, roll=0., high=None, floor=None, forward=0.):
    """pose_frames of f, turned about the pelvis (pitch + = onto the back). high: pelvis height; floor: rest on the ground."""
    F = c.pose_frames(f)
    hip = F["pelvis"][0].copy()
    T = c.rz(pitch) @ c.rx(roll)
    at = np.array((hip[0] + forward, hip[1] if high is None else high, hip[2]))
    G = {n: (at + T @ (p[0] - hip), *(T @ a for a in p[1:])) if p else None for n, p in F.items()}
    if floor:
        low = {"pelvis": 10.8, "head": 10.2, "footN": 5., "footF": 5., "handN": 3.2, "handF": 3.2, "spine": 10.}
        up = max(l - G[n][0][1] for n, l in low.items()) * floor
        G = {n: (p[0] + np.array((0., up, 0.)), *p[1:]) if p else None for n, p in G.items()}
    return G


def limp(kick=0., t=0.):
    f = base(sink=0., lean=0.)
    a = TAU * 2 * t
    f["head"] = 0.
    f["feet"] = {"N": (.02 + .20 * kick * math.sin(a), .03 + .10 * kick * max(0., math.cos(a)), .12, 20, 30),
                 "F": (.02 - .20 * kick * math.sin(a), .03 + .10 * kick * max(0., -math.cos(a)), -.12, -20, 30)}
    f["arms"] = {"N": (.20 + .35 * kick * math.sin(a), -.10, .90), "F": (.20 - .35 * kick * math.sin(a), -.10, .90)}
    return f


FLAT = 86.
HIP = 52.


def hip_height():
    global HIP
    HIP = float(c.pose_frames(clinch(0))["pelvis"][0][1])


def hoisted(t):
    """Being lifted: from the clinch to flat on one's back in the air, crossways, legs going."""
    w = ease(t, .25, .75)
    f, g = clinch(0), limp(1., t)
    for k in ("lean", "head"):
        f[k] = f[k] * (1 - w) + g[k] * w
    f["root"] = [a * (1 - w) + b * w for a, b in zip(f["root"], g["root"])]
    arms(f, g["arms"], w)
    feet(f, g["feet"], w)
    return turned(f, FLAT * w, 0., HIP + (ALOFT - HIP) * w)


def aloft(t):
    return turned(limp(1., t), FLAT + 5. * math.sin(TAU * t), 0., ALOFT + 1.5 * math.sin(TAU * 2 * t))


def flat(t):
    f = limp(0., 0.)
    f["head"] = 5. * math.sin(TAU * t)
    f["feet"]["N"] = (.02, .03 + .035 * max(0., math.sin(TAU * 3 * t)), .12, 20, 30)
    return turned(f, FLAT, 0., 10.8, 1.)


def slammed(t):
    fall = ease(t, .15, .42) ** 1.6
    bounce = 16. * math.sin(math.pi * min(1., max(0., (t - .42) / .25))) + 5. * math.sin(math.pi * min(1., max(0., (t - .67) / .16)))
    f = limp(1. - ease(t, .3, .6), t)
    return turned(f, FLAT + 8. * math.sin(math.pi * min(1., max(0., (t - .42) / .4))), 0., ALOFT + (10.8 + bounce - ALOFT) * fall,
                  1. if fall > .97 else None, 34. * fall)


def fly(t):
    """Launched: one full turn backwards through the air, far too slowly, and flat on the back."""
    a, land = min(1., t / .74), t > .74
    f = limp(1. - ease(t, .7, .9), t * 1.5)
    high = HIP + 96. * math.sin(math.pi * min(1., a * .98)) * (1 - .2 * a) - (HIP - 10.8) * ease(a, .55, 1.)
    if land:
        high = 10.8 + 11. * math.sin(math.pi * min(1., (t - .74) / .16))
    return turned(f, (360. + FLAT) * ease(a, 0., 1.), 0., high, 1. if land else None)


def rise(t):
    w = ease(t, .1, .8)
    f, g = limp(0.), base()
    f["head"], f["lean"] = 0., 30. * pulse(t, .1, .4, .5, .9)
    arms(f, g["arms"], w)
    feet(f, g["feet"], w)
    f["root"] = [a * (1 - w) + b * w for a, b in zip(f["root"], g["root"])]
    f["lean"] += g["lean"] * w
    f["head"] += g["head"] * w
    f["root"][1] -= .16 * pulse(t, .2, .5, .55, .95)
    h = float(c.pose_frames(f)["pelvis"][0][1])
    return turned(f, FLAT * (1 - w), 0., 10.8 + (h - 10.8) * w, 1. - ease(t, .75, .95))


CLIPS = (("ready", 40, True, ready), ("stomp", 40, False, stomp), ("crouch", 20, True, crouch), ("charge", 10, False, charge),
         ("clinch", 24, True, clinch), ("shove", 14, False, shove), ("trip", 18, False, trip), ("block", 14, False, block),
         ("stagger", 24, False, stagger), ("flex", 66, False, flex), ("brag", 60, True, brag), ("lift", 26, False, lift),
         ("hoist", 30, True, hoist), ("slam", 26, False, slam), ("elbow", 40, False, elbow), ("strut", 40, True, strut),
         ("hoisted", 26, False, hoisted), ("aloft", 30, True, aloft), ("slammed", 30, False, slammed), ("flat", 48, True, flat),
         ("fly", 40, False, fly), ("rise", 34, False, rise))


def frames(table, dump):
    at = 0
    for name, count, loop, fn in CLIPS:
        n = count if loop else count + 1
        table.append((name, at, n, loop))
        yield None
        for i in range(n):
            pose = fn(i / count)
            if "root" in pose:
                pose = c.pose_frames(pose)
            dump.setdefault(name, []).append({k: [round(float(v), 1) for v in p[0]] for k, p in pose.items() if p})
            yield pose
        at += n


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    out = Path(args[0]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hip_height()
    table, dump = [], {}
    bank(c.make_armature(c.rest_frames()), frames(table, dump), out / "sumai.mot")
    if len(args) > 1:
        json.dump(dump, open(args[1], "w"))
    print("wrote", out / "sumai.mot")
    for name, at, n, loop in table:
        print("CLIP %s %d %d %s" % (name, at, n, "loop" if loop else "once"))
