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


# --- the second set (2026-12-23, "way up the quality"): throws with their victims, a headlock, the crowd and the referee ----
def hurl(t):
    """The belt throw: sink under, turn the hip in, and the other one goes over it."""
    f = clinch(0)
    dip, turn, end = pulse(t, 0, .22, .3, .5), ease(t, .22, .55), ease(t, .72, 1.)
    turn *= 1 - end
    f["root"][1] += -.16 * dip - .06 * turn
    f["lean"] += 8. * dip + 26. * turn
    f["twist"] += -20. * dip + 62. * turn
    f["head_yaw"] = 30. * turn
    arms(f, {"N": (.55, -.62, -.42), "F": (.30, -.70, .46)}, turn)
    arms(f, KNEES, end)
    feet(f, WIDE, max(turn, end))
    f["lean"] += (10. - f["lean"]) * end
    return f


def tumble(t, top, land):
    """Over the hip or the head, heels last, and flat on the back."""
    a = min(1., t / land)
    f = limp(1. - ease(t, land, 1.), t * 1.4)
    high = HIP + (top - HIP) * math.sin(math.pi * min(1., a * .92)) - (HIP - 10.8) * ease(a, .5, 1.)
    if a >= 1.:
        high = 10.8 + 9. * math.sin(math.pi * min(1., (t - land) / .16))
    return turned(f, (FLAT - 360.) * ease(a, .04, 1.), 0., high, 1. if a >= 1. else None)


def hurled(t):
    return tumble(t, 92., .62)


def suplexed(t):
    return tumble(max(0., (t - .22) / .78), 128., .62)


def suplex(t):
    """Up, over, and a bridge she did not know her back could do."""
    f = clinch(0)
    dip, back, down = pulse(t, 0, .16, .2, .36), ease(t, .22, .62), ease(t, .66, .8)
    f["root"][1] -= .14 * dip
    f["lean"] += 8. * dip - 26. * back
    f["head"] -= 16. * back
    arms(f, {"N": (.05, .96, .22), "F": (.05, .96, .22)}, back)
    feet(f, WIDE, back)
    if back <= 0.:
        return f
    h = float(c.pose_frames(f)["pelvis"][0][1])
    return turned(f, 62. * back + 14. * down, 0., h - (h - 21.) * back ** 1.4 - 7. * down, down if down > 0. else None)


def headlock(t):
    """One arm round the neck, the other free to wave to the back row."""
    f = base(WIDE, KNEES, .10, 6.)
    b = math.sin(TAU * t)
    f["arms"]["F"] = (.52, .02 + .04 * b, -.30)
    f["arms"]["N"] = (.10, .80 + .08 * math.sin(TAU * 2 * t), .58 + .12 * math.sin(TAU * 2 * t + 1.))
    f["twist"] = -14. + 7. * b
    f["root"][1] -= .025 * (.5 - .5 * math.cos(TAU * 2 * t))
    f["head_yaw"] = 18. * b
    return f


def headlocked(t):
    f = base(BRACE, KNEES, .16, 72.)
    a = TAU * 3 * t
    f["head"] = -8.
    f["root"][2] = .03 * math.sin(TAU * t)
    f["arms"] = {"N": (.55 + .22 * math.sin(a), -.30 + .30 * math.cos(a), .50), "F": (.55 - .22 * math.sin(a), -.30 - .30 * math.cos(a), .50)}
    return f


def dodge(t):
    """The matador: one step aside, and a sleeve to charge at."""
    f = base()
    w = pulse(t, 0, .24, .70, 1.)
    f["root"][2] = .26 * w
    f["twist"] = 46. * w
    f["lean"] -= 14. * w
    f["head_yaw"] = -34. * w
    f["arms"]["N"] = mix(KNEES["N"], (.62, -.20, .74), w)
    f["arms"]["F"] = mix(KNEES["F"], (-.10, .55, .66), w)
    f["feet"]["F"] = (-.16 * w, 0., -.24 + .16 * w, -32, 0)
    return f


def cheer(t):
    f = base(sink=.02, lean=-4.)
    b = math.sin(TAU * t)
    up = max(0., b)
    f["root"][1] += .10 * up - .05 * max(0., -b)
    f["arms"] = {"N": (.16, .84 + .12 * b, .30), "F": (.16, .84 + .12 * math.sin(TAU * t + .7), .30)}
    f["head"] = -10.
    for s, sg in (("N", 1), ("F", -1)):
        f["feet"][s] = (.02, .10 * up, sg * .13, sg * 14, 12 * up)
    return f


def clap(t):
    f = base(sink=.02, lean=2.)
    k = .5 + .5 * math.cos(TAU * 2 * t)
    f["arms"] = {"N": (.52, .22, .03 + .24 * k), "F": (.52, .22, .03 + .24 * k)}
    f["head_yaw"] = 8. * math.sin(TAU * t)
    for s, sg in (("N", 1), ("F", -1)):
        f["feet"][s] = (.02, 0., sg * .13, sg * 14, 0)
    return f


def point(t):
    """The referee's fan goes up and out: that one."""
    f = base(sink=.02, lean=0.)
    w, hold = pulse(t, 0, .14, .20, .34), ease(t, .22, .36)
    f["arms"]["N"] = mix(mix((.30, -.55, .30), (.10, .92, .20), w), (.86, .34, .30), hold)
    f["arms"]["F"] = (.16, -.60, .36)
    f["lean"] += 8. * hold
    f["twist"] = -12. * hold
    for s, sg in (("N", 1), ("F", -1)):
        f["feet"][s] = (.05 * sg, 0., sg * .16, sg * 16, 0)
    return f


def count(t):
    """Down on one knee, and the flat of the hand on the clay."""
    f = base(sink=.42, lean=44.)
    up = pulse(t, .02, .34, .44, .60)
    f["feet"] = {"N": (.30, 0., .16, 8, 0), "F": (-.34, .02, -.14, -8, 46)}
    f["arms"]["N"] = mix((.62, -.88, .16), (.50, .60, .30), up)
    f["arms"]["F"] = (.40, -.70, .22)
    f["head"] = -26.
    f["lean"] -= 12. * up
    return f


def bow(t):
    f = base(sink=.02, lean=0.)
    w = pulse(t, .05, .32, .62, .95)
    f["arms"] = {"N": (.18 + .10 * w, -.70, .24), "F": (.18 + .10 * w, -.70, .24)}
    f["lean"] = 48. * w
    f["head"] = -6. * w
    for s, sg in (("N", 1), ("F", -1)):
        f["feet"][s] = (.0, 0., sg * .12, sg * 10, 0)
    return f


def salt(t):
    """A handful of salt, thrown as if it had insulted her family."""
    f = base(sink=.06, lean=4.)
    back, out = pulse(t, 0, .28, .34, .5), pulse(t, .34, .52, .72, 1.)
    f["arms"]["N"] = mix(mix((.30, -.55, .30), (-.50, -.45, .40), back), (.46, .86, .40), out)
    f["twist"] = 24. * back - 22. * out
    f["lean"] += 10. * back - 12. * out
    f["root"][1] -= .06 * back
    return f


# --- the mawashi moves (user 2026-12-23: "earn better ones with different wrestling moves") --------------------------------
def swing(t):
    """The giant swing: leaning back against the weight of somebody held by the ankles, small quick steps round and round."""
    f = base(sink=.13, lean=-17.)
    b = TAU * 2 * t
    f["arms"] = {"N": (.86, -.10, .12), "F": (.86, -.10, .12)}
    f["head"] = 12.
    f["root"][1] += .018 * math.sin(b * 2)
    f["root"][0] = -.05
    for s, sg in (("N", 1), ("F", -1)):
        f["feet"][s] = (.04 - sg * .07 * math.cos(b), .07 * max(0., sg * math.sin(b)), sg * .20, sg * 24, 0)
    return f


def swung(t):
    """The one on the other end: stretched out flat, arms streaming."""
    f = limp(0., 0.)
    b = TAU * t
    f["feet"] = {"N": (.02, .02, .06, 6, 40), "F": (.02, .02, -.06, -6, 40)}
    f["arms"] = {"N": (-.12 + .10 * math.sin(b * 2), .95, .42), "F": (-.12 + .10 * math.sin(b * 2 + 1.3), .95, .42)}
    f["head"] = -12. + 5. * math.sin(b)
    return turned(f, 82. + 4. * math.sin(b), 7. * math.sin(b), 58. + 2. * math.sin(b))


def hug(t):
    """The long pause: both arms round, off the ground, and nobody says anything for quite a while."""
    f = base(sink=.05, lean=-13.)
    b = math.sin(TAU * t)
    f["arms"] = {"N": (.52, .10 + .03 * b, -.12), "F": (.52, -.04 + .03 * b, -.12)}
    f["head"] = 8.
    f["head_yaw"] = 26.
    f["root"][1] += .012 * b
    f["twist"] = 5. * b
    f["poles"] = {"N": (1, .1, .55), "F": (1, .1, -.55)}
    return f


def hugged(t):
    """At first the legs still go."""
    k = 1. - ease(t, .45, .85)
    f = limp(k, t * 2)
    f["arms"] = {"N": mix((.10, -.85, .20), (.10 + .3 * math.sin(TAU * 4 * t), .55, .80), k), "F": mix((.10, -.85, .20), (.10 - .3 * math.sin(TAU * 4 * t), .55, .80), k)}
    f["head"] = 46. * (1 - k)
    return turned(f, -4., 0., HIP + 13.)


def dropkick(t):
    """Two steps, and both feet arrive before she does."""
    run, up, kick, down = pulse(t, 0, .06, .22, .32), ease(t, .26, .46), pulse(t, .36, .48, .60, .72), ease(t, .60, .82)
    f = base(sink=.06, lean=12. * run)
    for s, sg in (("N", 1), ("F", -1)):
        k = max(0., math.sin(TAU * 3 * t) * sg) * run
        f["feet"][s] = (.10 * k + .02, .30 * k + .30 * up * (1 - kick) * (1 - down), sg * (.20 - .13 * up), sg * 10, 20 * up)
    f["arms"] = {"N": mix(KNEES["N"], (-.10, .60, .80), up), "F": mix(KNEES["F"], (-.10, .60, .80), up)}
    if up <= 0.:
        return f
    h = float(c.pose_frames(f)["pelvis"][0][1])
    high = h + 46. * math.sin(math.pi * min(1., (t - .26) / .56)) * (1 - down) - (h - 10.8) * down
    return turned(f, 88. * up, 0., high, 1. if down >= 1. else None, 30. * up)


def slaps(t):
    """A hundred hands. Somebody is counting."""
    f = base(sink=.15, lean=17.)
    b = TAU * 3 * t
    n, m = .5 + .5 * math.sin(b), .5 - .5 * math.sin(b)
    f["arms"] = {"N": mix((.26, -.10, .34), (.96, .24, .04), n), "F": mix((.26, -.10, .34), (.96, .24, .04), m)}
    f["twist"] = -15. * math.sin(b)
    f["head"] = -8.
    f["root"][0] = .04 + .02 * math.sin(b * 2)
    for s, sg in (("N", 1), ("F", -1)):
        f["feet"][s] = (.06 * sg, .035 * max(0., sg * math.sin(b)), sg * .22, sg * 24, 0)
    return f


def slapped(t):
    f = base(sink=.08, lean=-12.)
    b = TAU * 3 * t
    f["head_yaw"] = 26. * math.sin(b)
    f["twist"] = 12. * math.sin(b)
    f["lean"] += 4. * math.sin(b * 2)
    f["arms"] = {"N": (.18 + .16 * math.sin(b), -.40, .62), "F": (.18 - .16 * math.sin(b), -.40, .62)}
    return f


def poke(t):
    """Then one finger, quite gently."""
    f = base(sink=.03, lean=2.)
    back, out, home = pulse(t, .05, .26, .40, .52), ease(t, .40, .56), ease(t, .82, 1.)
    f["arms"]["F"] = (.10, -.55, -.30)
    f["arms"]["N"] = mix(mix((.30, -.45, .30), (.22, .20, .30), back), (.93, .30, .02), out)
    f["lean"] += -7. * back + 9. * out * (1 - home)
    f["twist"] = 12. * back - 12. * out
    return f


def timber(t):
    """Swaying like a tree that has been told, and over backwards in one piece."""
    f = base(sink=0., lean=0.)
    sway = pulse(t, 0, .10, .30, .40)
    f["feet"] = {"N": (.0, 0., .12, 14, 0), "F": (.0, 0., -.12, -14, 0)}
    f["arms"] = {"N": (.10, -.86, .22), "F": (.10, -.86, .22)}
    f["head"] = 0.
    a = max(0., (t - .34) / .40)
    fall = min(1., a) ** 2.3
    b = max(0., t - .74)
    bounce = 7. * math.sin(math.pi * min(1., b / .12)) if b > 0 else 0.
    tilt = 6. * math.sin(TAU * 1.5 * t / .36) * sway
    h = float(c.pose_frames(f)["pelvis"][0][1])
    rad = math.radians(FLAT * fall)
    return turned(f, FLAT * fall + tilt, 0., 10.8 + (h - 10.8) * math.cos(rad) + bounce, 1. if fall >= 1. and bounce < .1 else None, -h * .92 * math.sin(rad))


def bomb(t):
    """The closed book: from overhead straight down to the seat, taking the other one along."""
    f = lift(1.)
    w, sit = ease(t, .12, .44), ease(t, .20, .46)
    f["root"][1] -= .80 * sit - .05 * pulse(t, .46, .54, .56, .68)
    f["lean"] += 16. * sit
    arms(f, {"N": (.62, -.30, .10), "F": (.62, -.30, .10)}, w)
    f["feet"] = {"N": (.05 + .86 * sit, .04 * sit, .24 + .10 * sit, 22, 24 * sit), "F": (.05 + .86 * sit, .04 * sit, -.24 - .10 * sit, -22, 24 * sit)}
    f["head"] = f["head"] * (1 - sit) - 10. * sit
    return f


def bombed(t):
    """Folded shut on the shoulder blades, feet by the ears, and then, slowly, open again."""
    fall, open_ = ease(t, .10, .42) ** 1.4, ease(t, .66, .94)
    f = limp(1. - ease(t, .2, .42), t)
    shut = ease(t, .30, .46) * (1 - open_)
    f["feet"] = {k: mix(v[:3], (.62, .52, .16 if k == "N" else -.16), shut) + v[3:] for k, v in f["feet"].items()}
    f["arms"] = {k: mix(v, (.05, -.10, .95), ease(t, .3, .45)) for k, v in f["arms"].items()}
    low = 10.8 + 17. * shut
    return turned(f, FLAT + 38. * shut, 0., ALOFT + (low - ALOFT) * fall, 1. if fall >= 1. else None, 40. * fall)


def sweep(t):
    """The footnote: down on one hand, and a leg that comes all the way round."""
    f = base(sink=.36, lean=30.)
    down, spin, end = ease(t, 0., .20), ease(t, .14, .66), ease(t, .74, 1.)
    w = down * (1 - end)
    f["root"][1] = -.17 - .25 * w
    f["lean"] = 10. + 26. * w
    f["head"] = -8. - 16. * w
    f["arms"] = {"N": mix(KNEES["N"], (.30, -.95, .30), w), "F": mix(KNEES["F"], (-.20, .30, .80), w)}
    f["feet"] = {"N": (.04 + .02 * w, 0., .24 - .10 * w, 32, 0), "F": (.04 + .62 * w, .03 * w, -.24 - .10 * w, -20, 10 * w)}
    F = c.pose_frames(f)
    T = c.ry(360. * spin)
    return {n: tuple(T @ np.asarray(a) for a in p) if p else None for n, p in F.items()}


def swept(t):
    """Both feet leave at once. The rest hangs there for a moment, reading the bottom of the page."""
    up, hang, down = ease(t, .0, .24), pulse(t, .16, .30, .46, .60), ease(t, .48, .70)
    f = limp(1. - down, t * 1.6)
    f["arms"] = {k: mix(v, (.05, .35, .95), hang) for k, v in f["arms"].items()}
    b = max(0., t - .70)
    bounce = 8. * math.sin(math.pi * min(1., b / .14)) if b > 0 else 0.
    return turned(f, FLAT * up + 6. * hang, 0., HIP + 17. * up - (HIP + 17. - 10.8) * down ** 1.7 + bounce, 1. if down >= 1. and bounce < .1 else None)


def splash(t):
    """The falling archive: a bounce, arms out like a crane, and everything arrives at once, face down."""
    dip, air, land = pulse(t, 0., .14, .18, .28), ease(t, .20, .36), ease(t, .70, .80)
    f = base(sink=.05, lean=4.)
    f["root"][1] -= .26 * dip
    f["lean"] += 24. * dip
    spread = {"N": (.02, .20, 1.), "F": (.02, .20, 1.)}
    arms(f, {"N": (-.45, -.40, .40), "F": (-.45, -.40, .40)}, dip)
    arms(f, spread, air * (1 - land))
    arms(f, {"N": (.10, .55, .80), "F": (.10, .55, .80)}, land)
    f["feet"] = {"N": (.02 - .20 * air * (1 - land), .10 * air * (1 - land), .16, 14, 40 * air), "F": (.02 - .20 * air * (1 - land), .10 * air * (1 - land), -.16, -14, 40 * air)}
    f["head"] = -8. - 26. * air
    if air <= 0.:
        return f
    h = float(c.pose_frames(f)["pelvis"][0][1])
    b = max(0., t - .80)
    bounce = 9. * math.sin(math.pi * min(1., b / .12)) if b > 0 else 0.
    return turned(f, -82. * ease(t, .24, .62), 0., h + 14. * air * (1 - land) - (h - 13.) * land + bounce, None)


def pounce(t):
    """Across the whole field in one jump, both hands out for the belt (the Void strike)."""
    dip, air, grab = pulse(t, 0., .16, .20, .32), pulse(t, .22, .38, .74, .92), ease(t, .60, .90)
    f = base(sink=.08, lean=10.)
    f["root"][1] -= .26 * dip
    f["lean"] += 26. * dip + 34. * air
    f["head"] = -.8 * f["lean"]
    arms(f, {"N": (-.50, -.50, .35), "F": (-.50, -.50, .35)}, dip)
    arms(f, {"N": (.55, .72, .34), "F": (.55, .72, .34)}, air)
    arms(f, GRIP, grab)
    f["feet"] = {"N": (.05 - .42 * air, .36 * air, .16, 14, 30 * air), "F": (.05 - .16 * air, .52 * air, -.16, -14, 30 * air)}
    return f


# --- one more pass over everything (user 2026-12-23: "smooth out some of the animations") ---------------------------------
def tall(sink=.02, lean=-3.):
    f = base(sink=sink, lean=lean)
    f["arms"] = {"N": (.20, -.62, .34), "F": (.20, -.62, .34)}
    return f


def ear(t):
    """A hand behind the ear, leaned right out to one side of the hall. Nothing? Then the other side."""
    f = tall()
    one, two = pulse(t, .02, .16, .42, .52), pulse(t, .50, .64, .92, 1.)
    for s, w, sg in (("N", one, 1), ("F", two, -1)):
        f["arms"][s] = mix(f["arms"][s], (.06, .60, .30), w)
        f["arms"]["F" if s == "N" else "N"] = mix(f["arms"]["F" if s == "N" else "N"], (-.10, -.20, .78), w)
        f["twist"] += sg * 34. * w
        f["head_yaw"] = f.get("head_yaw", 0.) + sg * 30. * w
        f["root"][2] += sg * .10 * w
        f["root"][1] -= .07 * w
        f["lean"] += 13. * w * (1. + .25 * math.sin(TAU * 5 * t))
    return f


def wave(t):
    """The open hand goes past the face, and past it again: far too quick to read."""
    f = tall(lean=2.)
    on = pulse(t, .02, .14, .84, 1.)
    side = math.sin(TAU * 2.5 * (t - .14))
    f["arms"]["N"] = mix(f["arms"]["N"], (.50, .62, .02 - .34 * side), on)
    f["arms"]["F"] = mix(f["arms"]["F"], (.12, -.50, .44), on)
    f["lean"] += 9. * on
    f["head"] += 4. * on * side
    f["head_yaw"] = -10. * on * side
    f["twist"] = 8. * on * side
    return f


def brow(t):
    """Nothing moves but the chin, and that slowly. The hall is being looked at."""
    f = tall(lean=-7.)
    on = pulse(t, .02, .16, .88, 1.)
    f["arms"] = {s: mix(f["arms"][s], (-.02, -.44, .46), on) for s in ("N", "F")}
    turn = -1. + 2. * ease(t, .22, .72)
    f["head_yaw"] = 34. * turn * on
    f["twist"] = 12. * turn * on
    f["head"] = -13. * on - 6. * pulse(t, .70, .76, .84, .90)
    return f


def wide(t):
    """Both arms out as far as they go. More. The whole library."""
    f = tall()
    gather, out = pulse(t, 0., .14, .18, .30), pulse(t, .18, .38, .88, 1.)
    f["arms"] = {s: mix(mix(f["arms"][s], (.40, .02, -.14), gather), (-.22, .50, .84), out) for s in ("N", "F")}
    f["lean"] += 14. * gather - 13. * out
    f["head"] = -16. * out + 10. * gather
    f["root"][1] += -.10 * gather + .03 * out + .012 * math.sin(TAU * 6 * t) * out
    f["twist"] = 14. * math.sin(TAU * t) * out
    return f


def windup(t):
    """The most looked-forward-to elbow in the empire: the sleeve that isn't there is pulled off and thrown to the crowd, the
    arms cross and open once over the one on the floor, and one knee comes up."""
    f = tall()
    pull, throw = pulse(t, .02, .12, .22, .30), pulse(t, .26, .34, .42, .50)
    cross, swing = pulse(t, .46, .56, .62, .70), pulse(t, .62, .72, .80, .92)
    up = pulse(t, .74, .86, .96, 1.04)
    f["arms"]["F"] = mix(mix(f["arms"]["F"], (.46, .06, -.16), pull), (.30, .80, .50), throw)
    f["arms"]["N"] = mix(f["arms"]["N"], (.52, .10, .20), pull)
    f["arms"] = {s: mix(mix(f["arms"][s], (.56, .10, -.30), cross), (-.10, .34, .82), swing) for s in ("N", "F")}
    f["arms"]["N"] = mix(f["arms"]["N"], (.10, .86, .22), up)
    f["twist"] = -20. * throw + 16. * cross - 16. * swing
    f["head"] += 16. * max(cross, swing)
    f["lean"] += 10. * cross - 6. * up
    f["feet"]["N"] = mix(f["feet"]["N"], (.22, .34, .16, 10, -20), up)
    f["root"][1] += .03 * up - .05 * cross
    return f


CRISP = {"clap", "count", "slapped"}                                      # (their snap is the point)


def lagged(fn, t, loop, late):
    """The head, the arms and the turn of the shoulders follow the hips a little late, as a body's do."""
    f = fn(t)
    if "root" not in f:
        return f
    g = fn((t - late) % 1. if loop else max(0., t - late))
    if "root" not in g:
        return f
    f["arms"] = {s: mix(f["arms"][s], g["arms"][s], .7) for s in ("N", "F")}
    for k in ("head", "head_yaw", "twist"):
        if k in f or k in g:
            f[k] = f.get(k, 0.) * .4 + g.get(k, 0.) * .6
    return f


def soft(name, fn, t, count, loop):
    """One frame, averaged over its neighbours: no joint starts or stops dead."""
    late = 0. if name in ("clinch", "headlock", "headlocked", "hoist") else 1.2 / count
    taps = ((0., 1.),) if name in CRISP else ((-1.1, .16), (-.55, .22), (0., .24), (.55, .22), (1.1, .16))
    got = []
    for o, w in taps:
        u = t + o / count
        u = u % 1. if loop else min(1., max(0., u))
        p = lagged(fn, u, loop, late)
        got.append((c.pose_frames(p) if "root" in p else p, w))
    out = {}
    for n in got[0][0]:
        if not all(p[n] for p, _ in got):
            out[n] = got[len(got) // 2][0][n]
            continue
        a, x, y, z = (sum(np.asarray(p[n][k], float) * w for p, w in got) for k in range(4))
        x = x / np.linalg.norm(x)
        y = y - x * float(y @ x)
        y = y / np.linalg.norm(y)
        q = np.cross(x, y)
        out[n] = (a, x, y, q if float(q @ z) > 0 else -q)
    return out


CLIPS = (("ready", 40, True, ready), ("stomp", 40, False, stomp), ("crouch", 20, True, crouch), ("charge", 10, False, charge),
         ("clinch", 24, True, clinch), ("shove", 14, False, shove), ("trip", 18, False, trip), ("block", 14, False, block),
         ("stagger", 24, False, stagger), ("flex", 66, False, flex), ("brag", 60, True, brag), ("lift", 26, False, lift),
         ("hoist", 30, True, hoist), ("slam", 26, False, slam), ("elbow", 40, False, elbow), ("strut", 40, True, strut),
         ("hoisted", 26, False, hoisted), ("aloft", 30, True, aloft), ("slammed", 30, False, slammed), ("flat", 48, True, flat),
         ("fly", 40, False, fly), ("rise", 34, False, rise),
         ("hurl", 24, False, hurl), ("hurled", 28, False, hurled), ("suplex", 34, False, suplex), ("suplexed", 34, False, suplexed),
         ("headlock", 40, True, headlock), ("headlocked", 40, True, headlocked), ("dodge", 20, False, dodge), ("cheer", 18, True, cheer),
         ("clap", 24, True, clap), ("point", 40, False, point), ("count", 24, False, count), ("bow", 44, False, bow), ("salt", 34, False, salt),
         ("swing", 30, True, swing), ("swung", 30, True, swung), ("hug", 40, True, hug), ("hugged", 84, False, hugged),
         ("dropkick", 40, False, dropkick), ("slaps", 24, True, slaps), ("slapped", 24, True, slapped), ("poke", 40, False, poke),
         ("timber", 46, False, timber), ("bomb", 34, False, bomb), ("bombed", 50, False, bombed), ("sweep", 30, False, sweep),
         ("swept", 40, False, swept), ("splash", 44, False, splash), ("pounce", 30, False, pounce),
         ("ear", 48, False, ear), ("wave", 36, False, wave), ("brow", 44, False, brow), ("wide", 42, False, wide), ("windup", 66, False, windup))


# Ring doubles. Keep the older frame numbers intact for battle and the crowd.
# Controls use leg lengths. Hands lock to each opponent after native scaling.
def stretch(t, reach=False):
    a = TAU * t
    f = base(sink=.14, lean=9.)
    # Transfer to the far foot before lifting the near one and vice versa.
    bias = math.sin(a)
    f["root"] = [.025 * math.sin(a * 2), -.13 - .055 * math.cos(2*a), -.16 * bias]
    f["lean"] += 4 * math.cos(2*a - .4)
    f["head"] = -6 - 5 * math.cos(2*a - .8)
    f["head_yaw"] = -10 * math.sin(a - .35)
    f["twist"] = (14 if reach else -16) * math.sin(a - .25)
    f["bend"] = (16 if reach else -8) * bias
    for s, sign in c.SIDES:
        u = (t + (.5 if sign < 0 else 0)) % 1.
        raise_arm = pulse(u, .03, .24, .28, .50)
        knee = pulse(u, .09, .22, .255, .395)
        x, y, z, yaw, _ = WIDE[s]
        f["feet"][s] = (x + (.105 if reach else .22)*knee, (.13 if reach else .34)*knee,
                        z + sign*.09*knee, yaw + sign*12*knee, 15*knee)
        if reach:
            f["arms"][s] = mix((.30, -.71, .26), (.14, .91, -.30), raise_arm)
        else:
            f["arms"][s] = mix((.45, -.55, .37), (.60, .16, -.59), raise_arm)
    return f


def set_low(t):
    f = base(BRACE, sink=.30, lean=36)
    a = TAU*t
    f["root"] = [.06 + .036*math.sin(a), -.29 - .037*math.sin(a-.5), .058*math.sin(a+.3)]
    f["twist"] = -8 + 4*math.cos(a)
    f["head"] = -30 + 4*math.sin(a-.8)
    f["arms"] = {"N": (.55, -.82, -.03), "F": (.72, -.43, .16)}
    return f


def wrestle(t, mode="hold"):
    """Inside underhook and opposite overarm. Heads pass on opposite shoulders."""
    a = TAU*t
    f = base(BRACE, sink=.23, lean=16.)
    rocking = math.sin(a)
    pull = math.sin(2*a-.6)
    f["root"] = [.045 + .026*pull, -.245 + .044*rocking, .068 + .028*math.sin(a+.4)]
    f["bend"] = 16 + 1.6*math.sin(a+.7)
    f["lean"] = 14.5 - 3.2*rocking + 1.8*math.sin(2*a-.9)
    f["head"] = -10 - 5*math.sin(a-.6)
    f["head_bank"] = -8 + 2*pull
    f["head_yaw"] = -15 + 6*math.sin(a-.8)
    f["twist"] = -9 + 7.5*math.sin(a-.9)
    f["arms"] = {"N": (.76, -.48, -.08), "F": (.60, -.32, .46)}
    f["elbows"] = {"N": (-.5, -.8, .62), "F": (-.4, -.54, .94)}
    if mode == "rush":
        f["root"][1] -= .068
        f["lean"] += 3
        f["twist"] -= 5
        f["bend"] += 3
    if mode == "brace":
        f["root"][1] -= .04
        f["lean"] -= 3
        f["root"][2] -= .012
    if mode in ("drive", "give"):
        sign = 1 if mode == "drive" else -1
        load = pulse(t, 0, .17, .20, .38)
        thrust = pulse(t, .18, .40, .52, .94)
        f["root"][0] += sign*(.079*thrust - .036*load)
        f["root"][1] += sign*(.035*thrust - .079*load)
        f["twist"] -= sign*10*thrust
        f["lean"] += sign*(4*load - 5*thrust)
        f["head"] += sign*7*pulse(t, .29, .52, .60, 1.)
    return f


def spring(t):
    f, g = set_low(0), wrestle(0)
    go = ease(t, .04, .78)
    for k in ("head", "twist", "lean", "bend", "head_yaw", "head_bank"):
        f[k] = f.get(k, 0.)*(1-go) + g.get(k, 0.)*go
    arms(f, g["arms"], ease(t, .17, .71))
    f["root"] = list(mix(f["root"], g["root"], go))
    f["root"][1] += .053*math.sin(TAU*2*t)*math.sin(math.pi*t) - .056*pulse(t,.68,.81,.85,1)
    f["root"][2] += .052*math.sin(TAU*2*t)
    f["lean"] += 7*pulse(t,.10,.32,.50,.84)
    return f


def pivot(t):
    f = wrestle(0)
    under, load = pulse(t, 0, .21, .265, .445), ease(t,.10,.415)
    turn, settle = pulse(t,.19,.53,.60,.92), ease(t,.68,1.)
    f["root"] = [.04 + .08*under - .09*turn, -.225 - .135*under + .104*turn - .049*pulse(t,.53,.68,.73,.90),
                 .04 + .072*under - .124*turn]
    f["lean"] = 14 + 7*under + 27*turn - 4*settle
    f["bend"] = 16 - 18*turn - 16*settle
    f["twist"] = -13 - 16*under + 65*turn + 13*settle
    f["head_yaw"] = -12 + 42*pulse(t,.15,.37,.56,.89)
    f["head"] = -11 + 13*turn
    arms(f, {"N": (.72,-.18,-.35), "F": (.45,.05,.60)}, load)
    arms(f, {"N": (.36,-.64,-.57), "F": (.31,-.68,.47)}, ease(t,.38,.645))
    arms(f, KNEES, settle)
    # The front foot pivots on the ball, the trailing foot steps around it.
    f["feet"]["N"] = (.21, 0., .20, 16+64*turn, 0.)
    step = pulse(t,.15,.28,.31,.46)
    f["feet"]["F"] = (-.24+.28*load,.17*step,-.22-.12*turn,-26+80*turn,12*step)
    return f


def roll_over(t):
    # Stay on the belt through the dip. The outward leg trails the pelvis,
    # then the shoulders catch the floor before the heels settle.
    go, land = ease(t,.225,.72), .72
    f, g = wrestle(0), limp(1.-ease(t,.55,.91),t)
    lift = ease(t,.21,.49)
    unfold = ease(t,.22,.58)
    f["root"][1] -= .068*pulse(t,.02,.21,.24,.44)
    for k in ("lean","bend","head","head_yaw","head_bank","twist"):
        f[k] *= 1-unfold
    f["lean"] += 8*pulse(t,.15,.25,.34,.55)
    f["head"] += 10*pulse(t,.36,.62,.70,.88)
    arms(f,g["arms"],ease(t,.27,.60))
    feet(f,g["feet"],unfold)
    f["root"][2] *= 1-unfold
    f["root"][0] *= 1-unfold
    rest = c.pose_frames(f)["pelvis"][0][1]
    bounce = 6*pulse(t,.72,.77,.78,.85) + 1.7*pulse(t,.85,.89,.90,.96)
    high = rest + (89.-rest)*lift - (89.-11.)*ease(t,.47,.72)**1.5 + bounce
    return turned(f, (FLAT-360)*go, 24*pulse(t,.18,.39,.50,.72), high, ease(t,.86,1.) or None)


def scramble(t):
    # Roll to a shoulder and fold knees under the hips before standing.
    f, g = limp(), base(BRACE)
    curl = pulse(t,.04,.31,.48,.84)
    up = ease(t,.24,.77)
    f["lean"] = 36*curl + 10*up
    f["head"] = 17*pulse(t,.02,.18,.26,.51) - 12*up
    f["twist"] = -22*curl
    f["root"] = [-.093*curl,-.17*up-.18*curl,.075*curl]
    arms(f, {"N": (.58,-.47,.51), "F": (-.44,-.76,.33)}, curl)
    arms(f, KNEES, up)
    feet(f, BRACE, ease(t,.11,.58))
    high = 10.8 + (c.pose_frames(f)["pelvis"][0][1]-10.8)*up
    pose = turned(f, FLAT*(1-up), -24*curl, high, 1.-ease(t,.63,.82))
    clearance = max(0., 3.-min(pose["foreF"][0][1],pose["handF"][0][1]))
    return {n: (p[0] + c.EY*clearance,*p[1:]) if p else None for n,p in pose.items()}


RING = (("reach", 84, True, lambda t: stretch(t, True)), ("loosen", 84, True, stretch),
        ("low", 54, True, set_low), ("spring", 18, False, spring),
        ("lock", 66, True, wrestle), ("rush", 48, True, lambda t: wrestle(t,"rush")),
        ("brace", 54, True, lambda t: wrestle(t,"brace")),
        ("drive", 21, False, lambda t: wrestle(t,"drive")), ("give", 21, False, lambda t: wrestle(t,"give")),
        ("pivot", 36, False, pivot), ("roll", 36, False, roll_over), ("scramble", 34, False, scramble))
CLIPS += RING


def frames(table, dump):
    at = 0
    for name, count, loop, fn in CLIPS:
        n = count if loop else count + 1
        table.append((name, at, n, loop))
        yield None
        for i in range(n):
            pose = soft(name, fn, i / count, count, loop)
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
