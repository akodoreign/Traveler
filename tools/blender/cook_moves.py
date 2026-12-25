"""Sayo's kitchen moves (user 2026-12-23: "a mochi game with a rabit and soyo with a hammer?"): the old mini-game bank with these
added behind it, as mini2.mot (a new name: a packed file wins over a loose one). Prints the clip table for RokuganStage3D.sk.
Run: blender -b --factory-startup --python tools/blender/cook_moves.py -- <out_dir>
"""
import math
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mini_moves as M                                                     # noqa: E402
from mini_moves import c, ease, mix, pulse, table, bank, frames, TAU       # noqa: E402

UP = {"F": (.40, .40, -.06), "N": (.12, .74, .06)}                         # the hammer over the shoulder: lower hand F, upper hand N
DOWN = {"F": (.46, -.46, -.05), "N": (.84, -.44, .02)}


def hammer(k, lean=0., sway=0., pull=0.):
    """standing, feet apart, both hands on the shaft; k 0 raised, 1 on the dough"""
    f = c.poses.controls("idle8", 0, 1, "fist")
    f["weapon"] = None
    f["feet"], f["poles"] = {"N": (-.18, 0., .16, 10, 0), "F": (.26, 0., -.16, -10, 0)}, {"N": (.6, .1, .6), "F": (.8, .1, -.5)}
    f["root"] = [.03 * k - .10 * pull, -.03 - .10 * k + .008 * sway, 0.]
    f["lean"], f["head"], f["twist"], f["bend"] = -6. + 32. * k - 24. * pull + lean, 6. - 14. * k + 10 * pull, 0., 0.
    f["arms"] = {s: mix(UP[s], DOWN[s], k) for s in "NF"}
    return f


def pound_up(t):
    return hammer(0., sway=math.sin(TAU * t))


def pound_hit(t):                                                          # it lands at once, rests, and goes up again
    return hammer(ease(t, 0., .16) * (1 - ease(t, .42, .95)))


def pound_tug(t):                                                          # the dough has the hammer: heave, heave
    return hammer(1. - .16 * pulse(t, 0., .2, .8, 1.), pull=.55 + .45 * math.sin(TAU * 3 * t))


def seat_arms(n, far=None, nod=0., lean=0.):
    f = table(0., nod=nod)
    f["arms"] = {"N": n, "F": far or (.34, -.66, -.02)}
    f["lean"] += lean
    return f


def chop(t):
    w = pulse(t, 0., .18, .4, .9)
    return seat_arms((.62, -.30 - .30 * w, .04), (.60, -.52, -.12), nod=.5 + .3 * w, lean=8.)


def stir_loop(t):
    return seat_arms((.62 + .12 * math.cos(TAU * t), -.42, .12 * math.sin(TAU * t)), nod=.6, lean=8. + 2 * math.sin(TAU * t))


def fan_loop(t):                                                           # both hands on the fan
    k = math.sin(TAU * t)
    return seat_arms((.60, -.42 + .22 * k, .05), (.56, -.44 + .22 * k, -.06), nod=.3, lean=6.)


def pour_hold(t):
    return seat_arms((.66, -.10 + .01 * math.sin(TAU * t), .08), nod=.7, lean=6.)


def panic(t):                                                              # arms up, flapping
    k = math.sin(TAU * 4 * t)
    w = pulse(t, 0., .12, .86, 1.)
    return seat_arms(mix((.34, -.66, -.02), (.30, .72 + .10 * k, .34), w), mix((.34, -.66, -.02), (.30, .72 - .10 * k, -.34), w), nod=-1.2 * w, lean=-6. * w)


def cheer_sit(t):
    w = pulse(t, 0., .2, .8, 1.)
    y = .80 + .06 * math.sin(TAU * 3 * t)
    return seat_arms(mix((.34, -.66, -.02), (.22, y, .22), w), mix((.34, -.66, -.02), (.22, y, -.22), w), nod=-.9 * w, lean=-4. * w)


M.CLIPS = M.CLIPS + (("pound_up", 40, True, pound_up), ("pound_hit", 16, False, pound_hit), ("pound_tug", 30, False, pound_tug), ("chop", 10, False, chop),
                     ("stir_loop", 24, True, stir_loop), ("fan_loop", 14, True, fan_loop), ("pour_hold", 30, True, pour_hold), ("panic", 36, False, panic), ("cheer_sit", 45, False, cheer_sit),
                     # Append only. The existing minigames share the preceding frame ranges.
                     ("ride_approach", 14, True, lambda t: M.ride_track(t, -60.)),
                     ("ride_past", 14, True, lambda t: M.ride_track(t, 22.)))

if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    table_ = []
    bank(c.make_armature(c.rest_frames()), frames(table_, {}), out / "mini2.mot")
    for name, at, n, loop in table_:
        print("CLIP %s = [%d, %d, %s]" % (name, at, at + n - 1, str(loop).lower()))
