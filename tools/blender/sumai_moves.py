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


CLIPS = (("ready", 40, True, ready), ("stomp", 40, False, stomp), ("crouch", 20, True, crouch), ("charge", 10, False, charge),
         ("clinch", 24, True, clinch), ("shove", 14, False, shove), ("trip", 18, False, trip), ("block", 14, False, block),
         ("stagger", 24, False, stagger), ("flex", 66, False, flex), ("brag", 60, True, brag), ("lift", 26, False, lift),
         ("hoist", 30, True, hoist), ("slam", 26, False, slam), ("elbow", 40, False, elbow), ("strut", 40, True, strut),
         ("hoisted", 26, False, hoisted), ("aloft", 30, True, aloft), ("slammed", 30, False, slammed), ("flat", 48, True, flat),
         ("fly", 40, False, fly), ("rise", 34, False, rise),
         ("hurl", 24, False, hurl), ("hurled", 28, False, hurled), ("suplex", 34, False, suplex), ("suplexed", 34, False, suplexed),
         ("headlock", 40, True, headlock), ("headlocked", 40, True, headlocked), ("dodge", 20, False, dodge), ("cheer", 18, True, cheer),
         ("clap", 24, True, clap), ("point", 40, False, point), ("count", 24, False, count), ("bow", 44, False, bow), ("salt", 34, False, salt))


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
