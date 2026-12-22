"""Authored victory celebrations and battle fidgets for the ten travelling companions (pure data, no Blender).

A clip is a list of keyframes. Each key inherits everything the previous one set. Poses use the units of
rig3d_poses: feet and root in leg lengths, hands in arm reaches from their own shoulder. Both hands and feet
are written as (forward, up, OUTWARD) so one line works for either side. "w" is the weapon hand and "x" the
free hand; which side that is depends on the weapon group, so one choreography serves every weapon.

A celebration variant is a chain of segments ending in a looping hold. Variants share segments, and every
segment starts in exactly the pose the one before it ended in (tools/blender/chara3d_celebrate.py checks it).
The game picks a variant by weight in ::Rokugan.pickCelebration (RokuganCelebration.sk).
"""
import copy

FPS = 15

# weapon kind -> group. One motion bank per group: the weapon rides the weapon bone, so the mesh is free.
KINDS = {"yari": "pole", "naginata": "pole", "bo": "pole", "shakujo": "pole",
         "katana": "sword", "kakita": "sword", "nodachi": "sword", "tanto": "sword",
         "bokken": "blade", "kama": "blade", "nunchaku": "blade", "fan": "blade",
         "tetsubo": "heavy", "musket": "heavy", "yumi": "bow", "none": "empty", "claws": "empty"}
# How far each kind reaches below and above the grip along its own axis (for the floor and frame checks).
EXTENT = {"yari": (-56, 62), "naginata": (-56, 65), "bo": (-56, 52), "shakujo": (-56, 52), "katana": (-7, 39),
          "kakita": (-7, 39), "nodachi": (-7, 53), "tanto": (-4, 17), "bokken": (-6, 28), "kama": (-6, 16),
          "nunchaku": (-6, 18), "fan": (-2, 15), "tetsubo": (-18.5, 100.5), "musket": (-20, 43),
          "yumi": (-22, 31)}
HAND = {"pole": "N", "heavy": "N", "bow": "N", "sword": "F", "blade": "F", "empty": "F"}
GROUPS = tuple(HAND)


def free_side(group):
    return "N" if HAND[group] == "F" else "F"


def At(forward, height, out):
    """A hand target in character space (sprite units: floor 0, shoulder 93)."""
    return ("at", forward, height, out)


def Face(forward, up, out):
    """A hand target beside the face (from the point 11 above the neck, turning with the torso)."""
    return ("face", forward, up, out)


# ------------------------------------------------------------------------------------------------ stances
IDLE_ARM = (.08, -.95, .14)
HIP = (-.04, -.80, .20)                        # fist on the hip, elbow out
FEET = dict(N=(-.02, 0, .03, 10, 0), F=(.02, 0, .03, 10, 0))
WIDE = dict(N=(-.04, 0, .15, 22, 0), F=(.04, 0, .15, 22, 0))
CROSS_N, CROSS_F = (.42, -.40, -.62), (.38, -.50, -.60)
# how each group holds its weapon between gestures: (hand target, weapon direction forward/up/out)
CARRY = {"pole": (At(8, 57.5, 24), (0, 1, 0)), "heavy": ((.40, -.42, .10), (-.55, .82, .20)),
         "bow": ((.20, -.70, .34), (.05, 1, .08)), "sword": ((.28, -.76, .28), (.80, -.42, .30)),
         "blade": ((.28, -.76, .28), (.80, -.42, .30)), "empty": (IDLE_ARM, (0, 1, 0))}
# the cool stance: the weapon worn with some swagger
SWAGGER = {"pole": (At(8, 57.5, 27), (0, 1, .06)), "heavy": ((.38, -.36, .08), (-.62, .76, .24)),
           "bow": ((.34, -.55, .42), (.05, .97, .22)), "sword": ((.30, -.30, .12), (-.52, .80, .28)),
           "blade": ((.30, -.30, .12), (-.52, .80, .28)), "empty": (HIP, (0, 1, 0))}


def state(group, stance=CARRY, **changes):
    hand, direction = stance[group]
    s = dict(root=(0, 0, 0), lean=0, twist=0, bend=0, head=0, yaw=0, bank=0, turn=0, feet=copy.deepcopy(FEET),
             w=hand, x=IDLE_ARM, wdir=direction, wfree=None, stow=False, welbow=None, xelbow=None)
    s.update(changes)
    return s


class Clip:
    """Keyframes of one segment. k(ms, ...) moves to a new pose; hold(ms) keeps the last one."""

    def __init__(self, start):
        self.keys = [(0, copy.deepcopy(start))]
        self.props = []                                    # (prop name, from ms, to ms)

    @property
    def now(self):
        return self.keys[-1][0]

    @property
    def last(self):
        return self.keys[-1][1]

    def k(self, ms, ease="io", **changes):
        """Reach the given pose `ms` after the previous key. feet=dict may name one side only."""
        pose = copy.deepcopy(self.last)
        for name, value in changes.items():
            if name == "feet":
                pose["feet"].update(value)
            else:
                if name not in pose:
                    raise KeyError(name)
                pose[name] = value
        pose["ease"] = ease
        self.keys.append((self.now + ms, pose))
        return self

    def hold(self, ms):
        return self.k(ms)

    def prop(self, name, start=0, end=None):
        self.props.append((name, start, end))
        return self

    def close(self):
        """Return to the first pose (loops and fidgets must end where they began)."""
        first, last = self.keys[0][1], self.last
        if {k: v for k, v in first.items() if k != "ease"} != {k: v for k, v in last.items() if k != "ease"}:
            pose = copy.deepcopy(first)
            pose["ease"] = "io"
            total = self.now
            self.keys.append((total + 320, pose))
            self.props = [(n, a, self.now + 100 if b >= total else b) for n, a, b in self.props]
        return self

    def done(self):
        total = self.now
        self.props = [(n, a, total + 100 if b is None else b) for n, a, b in self.props]
        return self


def breathe(clip, beats=1, ms=1200, lift=-.022, sway=2, **extra):
    """A gentle loop back to the pose it starts from."""
    base = copy.deepcopy(clip.last)
    for i in range(beats):
        side = 1 if i % 2 == 0 else -1
        clip.k(ms // 2, root=(base["root"][0], base["root"][1] + lift, base["root"][2]),
               bank=base["bank"] + sway * side, lean=base["lean"] + 1.5, **extra)
        clip.k(ms // 2, **{n: base[n] for n in ("root", "bank", "lean", *extra)})
    return clip


def spin(clip, group, centre, ms, turns=1, plane="front"):
    """Twirl the weapon once round in the plane facing the camera."""
    import math
    for i in range(1, 9):
        a = math.tau * turns * i / 8
        clip.k(ms // 8, ease="lin", w=centre, wdir=(.12, math.cos(a), math.sin(a)))
    return clip


# ------------------------------------------------------------------------------------------------ Natsuko
def natsuko(g):
    pole, empty = g == "pole", g == "empty"
    cool_w, cool_dir = SWAGGER[g]
    cool = dict(root=(0, -.03, -.06), lean=-4, twist=-10, bend=5, head=-7, yaw=16, bank=-4,
                feet=dict(N=(-.05, 0, .13, 28, 0), F=(.13, 0, -.02, 4, 0)), w=cool_w, wdir=cool_dir, x=HIP,
                xelbow=(-.25, -.1, 1))
    if empty:                                              # arms folded, weight on one hip
        cool.update(w=CROSS_F, x=CROSS_N, xelbow=None)
    base = state(g)

    def twirl(c, big):
        crouch = dict(N=(-.08, 0, .16, 30, 0), F=(.10, 0, .14, 16, 0))
        c.k(230, feet=crouch, root=(0, -.16, 0), lean=8, w=(.55, -.35, .2), x=(.4, -.3, .35), head=6)
        if empty:
            for side, t in (("x", 1), ("w", 2), ("x", 3)):       # one, two, three quick punches
                c.k(130, **{side: (.96, .02, -.05)}, **{"w" if side == "x" else "x": (.25, -.45, .15)},
                    twist=18 if side == "w" else -18, head=0)
            c.k(160, w=(.3, -.3, .2), x=(.1, .8, .45), twist=-6, root=(0, .04, 0), lean=-6)
        elif g == "heavy":
            for up, lean in ((.30, -6), (-.10, 4), (.34, -8)) + (((-.05, 4), (.36, -10)) if big else ()):
                c.k(170, w=(.50, up, .20), wdir=(.05, 1, .14), x=(.2, up + .3, .7), lean=lean, head=-6,
                    root=(0, .05 if up > 0 else -.08, 0))
            c.k(120)
        else:
            centre = (.66, .06 if big else -.06, .10)
            c.k(160, w=centre, wdir=(.12, 1, 0), root=(0, -.04, 0), lean=0, x=(.2, -.3, .7))
            spin(c, g, centre, 640 if big else 560, 2 if big else 1)
        return c

    c = Clip(base)
    twirl(c, False)
    c.k(220, root=(0, .14, 0), feet=dict(N=(-.02, .16, .12, 20, -20), F=(.04, .12, .10, 12, -15)),
        head=-6, **({} if empty else {"w": (.3, .45, .45), "wdir": (0, 1, .25)}))
    c.k(200, **{**cool, "root": (0, -.14, -.04), "lean": 6})
    c.k(260, **cool)
    c.k(300, head=-10, yaw=24)
    flourish = c.done()

    hold = breathe(Clip(flourish.last), 1, 2600, sway=1.5)
    hold.k(500, yaw=-6, head=-3).k(700, yaw=-6, head=-3).k(500, yaw=16, head=-7)
    hold = hold.done()

    # rare: the bangs fall in her eyes; she keeps the pose as long as she can, then blows them away
    b = Clip(flourish.last)
    b.k(240, head=9, yaw=4, bank=2)
    b.k(620, head=7, yaw=2)                               # ...holding it. The hair is right there.
    b.k(200, head=11, bank=6)
    b.k(320, head=-20, bank=-3, lean=-10, root=(0, -.01, -.06), yaw=0)      # pff
    b.k(330, head=-22)
    b.k(170, head=-4, yaw=20, bank=8).k(150, yaw=-16, bank=-8).k(150, yaw=16, bank=6)
    b.k(350, **cool)
    b.k(300, head=-10, yaw=24)
    b.prop("bang", 150, 1280).prop("bang_up", 1280, 1620).prop("puff", 1180, 1700)
    bangs = b.done()

    # rare: the fancy version of the flourish, and the spear does not agree
    d = Clip(base)
    if empty:
        twirl(d, True)
        d.k(200, w=(.3, .3, .8), x=(.3, .3, .8), root=(0, .02, .05), lean=-6,
            feet=dict(N=(.45, .50, .10, 10, -40)))
        for sway, arm in ((1, .9), (-1, .1), (1, .9), (-1, .1)):      # windmill
            d.k(150, bank=14 * sway, root=(0, -.02, .09 * sway), w=(.0, arm - .4, .9), x=(.0, .5 - arm, .9),
                head=-4, feet=dict(N=(.2, .30, .14, 10, -20)))
        d.k(180, root=(0, -.3, 0), lean=26, bank=0, feet=copy.deepcopy(WIDE), w=(.3, -.7, .5), x=(.3, -.7, .5))
        d.k(500, head=8, yaw=28).k(380, yaw=-30).k(300, yaw=0, head=10)
        d.k(380, **cool)
        d.k(320, yaw=24, head=-10)
    else:
        # the middle of each weapon, so it lands lying centred across in front of her feet
        centre = {"pole": 3, "heavy": 38, "bow": 4, "sword": 16, "blade": 12}[g]
        sg = 1 if HAND[g] == "N" else -1
        flat = {"heavy": 4.5}.get(g, 2.5)                                   # its own half thickness
        near = 19                                                          # any further out and the gauge hides it
        ground = ((near, flat, sg * centre), (.02, 0, -sg))
        twirl(d, True)
        high = 76 if g == "heavy" else 112
        d.k(120, w=(.5, .35, .25), wfree=((16, high, 30 * sg), (.1, .8, .6 * sg)), head=-6)
        d.k(150, ease="lin", w=(.45, .5, .3), wfree=((28, high + 20, 24 * sg), (.1, -.2, -sg)), head=-12)
        d.k(150, ease="lin", wfree=((near, 76, sg * centre * .8), (.06, -.45, -sg * .9)), head=6, yaw=10)
        d.k(120, ease="lin", wfree=ground, head=16, lean=4, root=(0, -.02, 0))
        d.k(90, wfree=((near, flat + 7, sg * centre), (.02, .04, -sg)), root=(0, .05, 0))        # clatter
        d.k(90, wfree=ground, root=(0, -.02, 0))
        d.k(420, w=(.45, .42, .28), x=(.2, -.6, .4), head=4, yaw=12, lean=0)    # hand still up. Nothing in it.
        d.k(260, yaw=34, head=0).k(240, yaw=34).k(260, yaw=-34).k(220, yaw=-34)    # did anyone see?
        d.k(420, yaw=0, head=8, lean=62, twist=0, root=(-.06, -.62, 0), feet=dict(
            N=(-.22, 0, .15, 24, 0), F=(.20, 0, .13, 12, 0)), w=At(near, flat + 4, centre), x=(.3, -.7, .4))
        d.k(150, w=At(near, flat, centre), head=10, lean=68)
        d.k(150)
        d.k(300, w=(.6, -.2, .35), wfree=None, wdir=(.2, .8, .55), root=(0, -.1, 0), lean=4, head=-4)
        d.k(260, **{**cool, "root": (0, -.14, -.04), "lean": 6})
        d.k(260, **cool)
        d.k(300, head=-10, yaw=24)
    drop = d.done()

    # fidgets
    f = Clip(base)
    f.k(300, head=9).k(350).k(300, head=-18, lean=-7).k(300).k(200, head=0, yaw=14, bank=6)
    f.k(200, yaw=-12, bank=-6).k(350, **{n: base[n] for n in ("head", "lean", "yaw", "bank")})
    f.prop("bang", 100, 1000).prop("bang_up", 1000, 1300).prop("puff", 900, 1400)
    s = Clip(base)
    s.k(350, w=(.6, -.2, .15), x=(.45, -.45, -.2), wdir=(.2, 1, -.15) if not empty else base["wdir"], head=8)
    s.k(450, head=-6, yaw=14).k(350, yaw=-10, head=6).k(500, **{n: base[n] for n in ("w", "x", "wdir", "head", "yaw")})
    return dict(flourish=flourish, bangs=bangs, drop=drop, hold=hold, f_bangs=f.done(), f_check=s.done())


# ------------------------------------------------------------------------------------------------ Sachiko
def sachiko(g):
    base = state(g, stow=False)
    shoulder_w, shoulder_dir = (SWAGGER[g] if g != "pole" else (At(8, 57.5, 30), (0, 1, .04)))
    wide = dict(N=(-.05, 0, .15, 28, 0), F=(.07, 0, .14, 24, 0))
    party = dict(feet=copy.deepcopy(wide), root=(0, -.04, 0), w=shoulder_w, wdir=shoulder_dir)
    mouth = Face(13, -8, 3)

    c = Clip(base)
    c.k(220, root=(0, .10, 0), feet=dict(N=(.0, .22, .2, 30, -10)), lean=-4, head=-6, x=(.1, .2, .8))
    c.k(170, ease="in", **party, lean=7, head=4, x=(.3, -.6, .5))                  # STOMP
    c.k(230, x=HIP, lean=0, head=0, twist=-6)                                     # out with the gourd
    c.k(300, x=(.42, .72, .34), head=-12, lean=-6, twist=4, root=(0, -.05, 0))         # KANPAI
    c.k(520, x=(.42, .75, .36), yaw=-8)
    c.k(380, x=mouth, head=-10, yaw=0, lean=-6, twist=0, xelbow=(.2, -.2, 1))
    for i in range(3):                                                           # gulp, gulp, gulp
        c.k(230, x=Face(12, -4 + i, 2), head=-24 - 3 * i, lean=-11 - i, root=(0, -.03, 0))
        c.k(150, head=-20 - 3 * i, root=(0, -.06, 0))
    c.k(320, x=(.5, -.2, .55), head=-8, lean=-12, root=(0, -.06, 0), xelbow=None)            # HAAAA
    c.k(280, head=-14, lean=-14)
    c.k(260, x=Face(12, -9, -6), head=4, lean=0, xelbow=(.3, -.5, 1))                      # wipe mouth
    c.k(200, x=Face(12, -9, 8), yaw=12)
    end = dict(x=(.30, -.55, .50), head=-6, yaw=8, lean=-6, root=(0, -.045, 0), xelbow=None, bank=0, twist=0)
    c.k(380, **end)
    c.prop("sake", 800)
    toast = c.done()

    h = Clip(toast.last)
    for _ in range(3):                                                           # belly laugh
        h.k(170, root=(0, -.075, 0), head=-12, lean=-9).k(170, root=(0, -.03, 0), head=-6, lean=-6)
    h.k(500, root=(0, -.045, 0)).k(550, bank=4, yaw=-8).k(550, bank=0, yaw=8)
    h.prop("sake")
    hold = h.done()

    # rare: one more. The second one goes down badly.
    r = Clip(toast.last)
    r.k(300, x=mouth, head=-14, lean=-8, xelbow=(.2, -.2, 1), yaw=0)
    r.k(550, x=Face(12, -1, 2), head=-34, lean=-16, root=(0, -.05, 0))
    r.k(350, head=-36)
    r.k(90, ease="in", root=(0, .10, 0), head=14, lean=10, x=(.4, -.3, .5),
        feet=dict(N=(-.05, .07, .22, 30, 0), F=(.05, .07, .22, 30, 0)))             # HIC
    r.k(170, root=(0, -.1, 0), feet=copy.deepcopy(wide))
    r.k(350, head=4, yaw=20)
    r.k(230, root=(0, -.14, .10), bank=12, twist=8, feet=dict(N=(-.05, 0, .26, 34, 0), F=(.05, .12, .10, 20, -10)),
        x=(.1, .1, .85))
    r.k(280, root=(0, -.12, -.10), bank=-11, twist=-8, feet=dict(N=(-.05, .12, .10, 30, -10),
                                                                F=(.05, 0, .26, 30, 0)))
    r.k(240, root=(0, -.18, 0), bank=0, twist=0, feet=copy.deepcopy(wide), x=(.2, -.3, .7))
    r.k(380, **end)
    r.prop("sake")
    chug = r.done()

    f = Clip(base)
    f.k(350, x=HIP).k(350, x=mouth, head=-8, xelbow=(.2, -.2, 1)).k(350, head=-22, lean=-8).k(300)
    f.k(250, x=Face(12, -9, -5), head=0, lean=0).k(250, x=Face(12, -9, 7))
    f.k(400, x=IDLE_ARM, head=0, xelbow=None)
    f.prop("sake", 200, 1850)
    s = Clip(base)
    s.k(400, x=(.2, .55, .5), head=-10, lean=-8, bank=10, twist=12).k(450, bank=-10, twist=-12, x=(-.1, .1, .9))
    s.k(450, x=IDLE_ARM, head=0, lean=0, bank=0, twist=0)
    return dict(toast=toast, chug=chug, hold=hold, f_swig=f.done(), f_shoulder=s.done())


# ------------------------------------------------------------------------------------------------ Yosai
def yosai(g):
    # the staff goes away for this: a monk cannot fold his arms around a club
    base = state(g, stow=True, w=IDLE_ARM)
    solemn = dict(w=CROSS_F, x=CROSS_N, head=13, lean=1, root=(0, 0, 0), feet=copy.deepcopy(FEET))
    wide = dict(N=(-.02, 0, .17, 30, 0), F=(.02, 0, .17, 30, 0))
    hop = dict(N=(-.02, .30, .20, 30, -25), F=(.02, .30, .20, 30, -25))

    c = Clip(base)
    c.k(420, **solemn)
    c.k(300, head=17)
    c.k(1100)                                                                   # absolutely nothing happens
    still = c.done()

    start = still.last
    # normal: WHO'S HUNGRY?!
    c = Clip(start)
    c.k(110, ease="in", head=-16, w=(.1, .45, 1), x=(.1, .45, 1), root=(0, -.14, 0), lean=-4, feet=copy.deepcopy(wide))
    c.k(190, ease="out", root=(0, .30, 0), feet=copy.deepcopy(hop), w=(.1, .8, .75), x=(.1, .8, .75))
    c.k(200, ease="in", root=(0, -.20, 0), feet=copy.deepcopy(wide), w=(.2, .2, .9), x=(.2, .2, .9))
    c.k(170, ease="out", root=(0, .18, 0), feet=copy.deepcopy(hop), w=(.1, .8, .75), x=(.1, .8, .75))
    c.k(180, root=(0, -.14, 0), feet=copy.deepcopy(wide), head=-6)
    for i in range(3):                                                          # belly pats
        c.k(150, w=(.42, -.55, -.30), x=(.42, -.62, -.34), head=10, lean=6, bank=6 if i % 2 else -6)
        c.k(130, w=(.55, -.45, -.10), x=(.55, -.55, -.10))
    c.k(280, x=(.28, -.20, -.46), w=HIP, head=12, lean=6, bank=0)                        # into the robe...
    c.k(150)
    c.k(240, ease="out", x=(.62, .34, .46), head=-8, lean=12, root=(0, -.10, 0), bank=8)    # ...one rice ball
    c.k(450)
    c.prop("onigiri", c.now - 560)
    burst = c.done()

    h = Clip(burst.last)
    for side in (1, -1):
        h.k(300, root=(0, -.04, .07 * side), bank=9 * side, head=-10, x=(.55, .50, .50), w=HIP)
        h.k(300, root=(0, -.14, 0), bank=0, head=-4, x=(.66, .28, .44))
    h.prop("onigiri")
    offer = h.done()

    # "daikon": from nowhere, a radish of great size
    c = Clip(start)
    c.k(140, ease="in", head=-14, w=(.1, .4, .9), x=(.1, .4, .9), root=(0, -.1, 0), feet=copy.deepcopy(wide))
    c.k(300, x=(-.35, -.3, .25), w=(.3, -.5, .3), head=8, twist=22, lean=8)             # behind the back
    c.k(260, ease="out", x=(.20, .92, .12), w=(.28, .84, -.12), twist=0, lean=-8, head=-16,
        root=(0, .24, 0), feet=copy.deepcopy(hop))
    c.k(230, ease="in", root=(0, -.18, 0), feet=copy.deepcopy(wide))
    c.k(200, root=(0, .06, 0), turn=-20).k(200, root=(0, -.14, 0), turn=20).k(200, turn=0)
    c.k(500)
    c.k(420, x=(.52, -.34, -.12), w=(.55, -.55, -.42), head=14, lean=6, root=(0, -.08, 0))     # cradle it
    c.k(400, bank=9, twist=8)
    c.prop("daikon", 440)
    daikon = c.done()

    h = Clip(daikon.last)
    for side in (-1, 1):
        h.k(520, bank=9 * side, twist=8 * side, head=14 + 2 * side)
    h.prop("daikon")
    cradle = h.done()

    # "crane": a secret technique of no known use
    c = Clip(start)
    crane = dict(w=(.15, .42, .95), x=(.15, .42, .95), head=-8, lean=-4)
    one_leg = dict(N=(.30, .52, .04, 10, -30), F=(0, 0, .02, 10, 0))
    c.k(150, ease="in", **crane, root=(0, .24, 0), feet=copy.deepcopy(hop))
    c.k(260, ease="out", root=(0, -.04, 0), feet=copy.deepcopy(one_leg))
    c.k(450)
    for bank, arm in ((13, .7), (-12, .15), (10, .65)):                               # wobble
        c.k(190, bank=bank, w=(.15, .85 - arm, .95), x=(.15, arm, .95), root=(0, -.04, -.004 * bank))
    for i in range(3):                                                           # hop, hop, hop
        c.k(120, ease="out", bank=0, root=(.0, .12, .06 * (i + 1) - .1), feet=dict(F=(0, .14, .02, 10, -20)),
            w=(.15, .6, .9), x=(.15, .6, .9))
        c.k(120, ease="in", root=(0, -.07, .06 * (i + 1) - .1), feet=dict(F=(0, 0, .02, 10, 0)))
    c.k(160, **{**solemn, "head": -4, "root": (0, -.1, 0)}, bank=0)                       # and nothing happened
    c.k(280, **solemn)
    c.k(650)
    c.k(420, yaw=30, head=8)                                                     # peek
    crane_clip = c.done()

    h = Clip(crane_clip.last)
    h.k(900).k(350, yaw=0, head=14).k(1300).k(350, yaw=30, head=8)
    peek = h.done()

    f = Clip(base)
    f.k(350, **solemn).k(700).k(160, head=-12, w=(.2, .25, .9), x=(.2, .25, .9), root=(0, .12, 0)).k(250, root=(0, -.08, 0))
    f.k(500, w=IDLE_ARM, x=IDLE_ARM, head=0, lean=0, root=(0, 0, 0))
    s = Clip(base)
    for i in range(3):
        s.k(260 if i == 0 else 160, w=(.42, -.55, -.30), x=(.42, -.62, -.34), head=12, lean=5)
        s.k(160, w=(.55, -.45, -.12), x=(.55, -.55, -.12))
    s.k(450, w=IDLE_ARM, x=IDLE_ARM, head=0, lean=0)
    return dict(still=still, burst=burst, offer=offer, daikon=daikon, cradle=cradle, crane=crane_clip, peek=peek,
                f_cross=f.done(), f_belly=s.done())


# ------------------------------------------------------------------------------------------------ Rensei
def rensei(g):
    base = state(g)
    sheathes = g == "sword"
    w0, d0 = CARRY[g]
    together = dict(N=(-.01, 0, .0, 8, 0), F=(.01, 0, .0, 8, 0))
    formal = dict(root=(0, 0, 0), lean=-2, head=0, yaw=0, bank=0, twist=0, feet=copy.deepcopy(together))
    fan_at = (.62, -.30, -.12)

    c = Clip(base)
    if g == "empty":
        c.k(300, w=(.6, .05, -.3), x=(.5, -.4, .1), twist=-16, feet=copy.deepcopy(WIDE), root=(0, -.14, 0))
        c.k(130, ease="in", w=(.75, -.15, .7), twist=16, head=4)                        # a flawless hand-blade
        c.k(550)
        c.k(420, w=HIP, x=HIP)
    else:
        c.k(330, w=(.45, .42, -.20), wdir=(-.3, .8, -.5), x=(.35, -.35, .1), twist=-18, head=-3,
            feet=dict(N=(-.12, 0, .12, 30, 0), F=(.16, 0, .10, 8, 0)), root=(0, -.12, 0))
        flick = (.75, .45, .40) if g == "heavy" else (.45, -.35, .82)
        c.k(130, ease="in", w=(.55, -.35, .72), wdir=flick, twist=20, head=6, lean=8)   # flick the blade
        c.k(550)
        if sheathes:
            c.k(420, w=At(20, 68, -2), x=At(10, 62, 12), wdir=(-.7, -.4, -.5), twist=0, head=14, lean=8)
            c.k(380, w=At(10, 60, 2), wdir=(-.75, -.65, -.1))
            c.k(120, stow=True)                                                  # click
            c.k(200, w=IDLE_ARM, x=IDLE_ARM)
        else:
            c.k(600, w=w0, wdir=d0, x=IDLE_ARM, twist=0, lean=0)
    c.k(320, **formal, w=IDLE_ARM if (sheathes or g == "empty") else w0, x=IDLE_ARM)
    c.k(380, lean=46, head=14, root=(-.05, -.04, 0))                                   # a textbook bow
    c.k(520)
    c.k(360, lean=-3, head=-3, root=(0, 0, 0))
    bow = c.done()

    def fan_out(c, ms=300):
        c.k(ms, x=fan_at, head=-2, xelbow=(-.2, -.6, 1))
        return c

    def flutter(c, beats=1):
        for _ in range(beats):
            c.k(130, x=(.60, -.18, -.20)).k(130, x=(.64, -.34, -.08))
        return c

    c = Clip(bow.last)
    fan_out(c)
    flutter(c, 2)
    c.k(260, yaw=30, head=2)                                                     # was anyone watching?
    flutter(c)
    c.k(260, yaw=-30)
    flutter(c)
    c.k(260, yaw=0, head=-4)
    c.prop("fan", 160)
    fan = c.done()

    h = Clip(fan.last)
    flutter(h, 4)
    h.k(260, yaw=14, bank=4)
    flutter(h, 2)
    h.k(260, yaw=0, bank=0)
    h.prop("fan")
    cool = h.done()

    # rare: a grin gets out. He hides it behind the fan and then over-corrects, twice.
    c = Clip(bow.last)
    fan_out(c)
    c.k(260, x=Face(16, -10, 2), head=8, yaw=-8, bank=10, lean=4, xelbow=(.2, -.6, 1))
    for _ in range(3):
        c.k(120, root=(0, -.04, 0), head=12).k(120, root=(0, 0, 0), head=8)                   # giggling
    c.k(250, yaw=34, bank=0, head=2)
    c.k(120, ease="in", x=IDLE_ARM, yaw=0, head=0, lean=-6, xelbow=None)                        # caught!
    c.k(300)
    for _ in range(2):
        c.k(200, ease="out", lean=42, head=14).k(200, ease="out", lean=-6, head=-6)
    c.k(350, x=(.64, -.34, -.08), lean=-3, head=-4, xelbow=(-.2, -.6, 1))
    c.prop("fan", 160, 2050).prop("fan", c.now - 200)
    fluster = c.done()

    f = Clip(base)
    f.k(350, x=Face(8, -20, -2), head=-4, lean=-3).k(250, x=Face(8, -20, 8), bank=5).k(250, x=Face(8, -20, -2), bank=-5)
    f.k(350, x=IDLE_ARM, head=0, lean=0, bank=0)
    s = Clip(base)
    fan_out(s)
    flutter(s, 3)
    s.k(200, yaw=26).k(300).k(300, x=IDLE_ARM, yaw=0, head=0, xelbow=None)
    s.prop("fan", 150, s.now - 150)
    return dict(bow=bow, fan=fan, hold=cool, fluster=fluster, f_collar=f.done(), f_fan=s.done())


# ------------------------------------------------------------------------------------------------ Gendo
def gendo(g):
    base = state(g)
    empty = g == "empty"
    specs = Face(13, -2, 2)
    book_at = (.58, -.34, -.22)

    c = Clip(base)
    c.k(350, x=specs, head=8, xelbow=(.3, -.7, .9))
    c.k(150, x=Face(12, 1, 2), head=2)                                              # push the spectacles up
    c.k(300)
    c.k(450, x=Face(12, -14, 0), lean=26, head=14, yaw=-22, twist=-10, root=(0, -.14, 0),
        feet=dict(N=(-.12, 0, .09, 20, 0), F=(.14, 0, .06, 6, 0)))                          # peer at the evidence
    c.k(350).k(450, yaw=24, twist=10).k(300)
    c.k(400, x=book_at, lean=4, head=20, yaw=0, twist=0, root=(0, -.02, 0), feet=copy.deepcopy(FEET),
        xelbow=(-.3, -.7, .8))
    for i in range(4):                                                             # write it down
        c.k(150, head=22, bank=3 if i % 2 else -3, **({"w": (.62, -.30 - .03 * (i % 2), -.18)} if empty else {}))
    c.k(250, head=6, bank=0)
    c.k(130, ease="in", x=(.5, -.45, -.05), head=10, **({"w": IDLE_ARM} if empty else {}))           # snap shut
    c.k(350, ease="out", x=(.38, .52, .30), head=-12, lean=-6, twist=-8, yaw=8, xelbow=None,
        feet=copy.deepcopy(WIDE), root=(0, -.06, 0))                                    # "there it is"
    c.prop("book", 1900, c.now - 360)
    solve = c.done()

    h = Clip(solve.last)
    h.k(700).k(300, x=(.38, .58, .30), head=-14).k(300, x=(.38, .52, .30), head=-12)
    h.k(400, x=specs, head=6, lean=0, xelbow=(.3, -.7, .9)).k(150, x=Face(12, 1, 2), head=0).k(350)
    h.k(450, x=(.38, .52, .30), head=-12, lean=-6, xelbow=None)
    hold = h.done()

    # rare: lost in his own notes, until he notices the audience
    c = Clip(base)
    c.k(350, x=book_at, head=22, xelbow=(-.3, -.7, .8))
    for i, side in enumerate((1, -1, 1)):                                                # pacing
        c.k(380, root=(0, -.05, .14 * side), head=20, yaw=12 * side, twist=8 * side,
            feet=dict(N=(.05 * side, 0, .03 + .10 * max(side, 0), 10, 0), F=(-.05 * side, 0, .03 + .10 * max(-side, 0), 10, 0)))
    c.k(350, root=(0, 0, 0), yaw=0, twist=0, bank=12, head=4, feet=copy.deepcopy(FEET), x=Face(-3, 7, 8),
        xelbow=(-.2, -.2, 1))                                                          # scratch, scratch
    for i in range(3):
        c.k(130, x=Face(-3, 9, 5)).k(130, x=Face(-3, 6, 9))
    c.k(300, yaw=0, bank=0, head=-10, lean=-8, x=(.35, .10, .75), root=(0, .08, 0), xelbow=None)     # oh. Everyone.
    c.k(550)
    c.k(400, x=specs, head=10, lean=6, root=(0, 0, 0), xelbow=(.3, -.7, .9))
    c.k(150, x=Face(12, 1, 2))
    c.k(300, head=20, lean=14)
    c.k(400, **{n: solve.last[n] for n in ("x", "head", "lean", "twist", "yaw", "feet", "root", "xelbow")})
    c.prop("book", 200, 1550)
    mutter = c.done()

    f = Clip(base)
    f.k(350, x=specs, head=8, xelbow=(.3, -.7, .9)).k(150, x=Face(12, 1, 2), head=0).k(500, yaw=20).k(300, yaw=-14)
    f.k(350, x=IDLE_ARM, yaw=0, xelbow=None)
    s = Clip(base)
    s.k(400, x=book_at, head=20, xelbow=(-.3, -.7, .8)).k(350, head=23, bank=4).k(350, head=18, bank=-4)
    s.k(250, head=-4, yaw=18, bank=0).k(400).k(400, x=IDLE_ARM, head=0, yaw=0, xelbow=None)
    s.prop("book", 200, s.now - 250)
    return dict(solve=solve, hold=hold, mutter=mutter, f_specs=f.done(), f_note=s.done())


# ------------------------------------------------------------------------------------------------ Shizue
def shizue(g):
    lead = (.20, 0, .06, 6, 0)                            # her lead foot never moves: the go board sits by it
    stand = dict(N=(-.08, 0, .07, 34, 0), F=lead)
    kneel = dict(N=(-.30, .05, .08, 0, 65), F=lead)
    base = state(g, feet=copy.deepcopy(stand))
    command = dict(root=(0, -.02, 0), lean=-4, head=-9, yaw=10, twist=-6, bank=0, feet=copy.deepcopy(stand),
                   x=(-.30, -.72, -.10), xelbow=(-.3, -.1, 1))                             # hand behind the back
    place = At(30, 17, 0)

    c = Clip(base)
    for i, (twist, out) in enumerate(((-24, .85), (0, .2), (26, .85))):                      # here, here, and here
        c.k(230, x=(.30, .28, .15), twist=twist * .5, head=2)
        c.k(120, ease="in", x=(.92, -.05, out if i != 1 else .05), twist=twist, head=4, yaw=twist * .4)
        c.k(160)
    c.k(450, root=(-.02, -.48, 0), lean=20, twist=0, head=18, yaw=0, feet=copy.deepcopy(kneel), x=(.35, .05, .2))
    c.k(300, lean=24)
    c.k(110, ease="in", x=place, lean=36, root=(0, -.50, 0), head=20)                           # pachi.
    c.k(420)
    c.k(250, x=(.5, -.4, .3), lean=18, head=8)
    c.k(450, **command)
    c.k(400, head=-12, yaw=16)
    c.prop("board", 0).prop("stone", 0, 2510).prop("board_stone", 2510)
    order = c.done()

    h = breathe(Clip(order.last), 1, 2400, sway=0)
    h.k(400, yaw=-12, head=-7).k(800).k(400, yaw=16, head=-12)
    h.prop("board").prop("board_stone")
    hold = h.done()

    # rare: it is one point out of true. She cannot leave it.
    c = Clip(order.last)
    c.k(500, head=16, yaw=-4, bank=8)
    c.k(500, head=18, bank=-6, lean=6)
    c.k(400, root=(0, -.50, 0), lean=30, head=20, bank=0, yaw=0, feet=copy.deepcopy(kneel), x=At(34, 24, 0),
        xelbow=None, twist=0)
    c.k(200, x=place)
    c.k(150, x=At(30, 17, 9))                                                        # nudge
    c.k(400)
    c.k(150, head=10).k(150, head=20).k(150, head=12)                                        # ...yes.
    c.k(550, **command)
    c.k(400, head=-12, yaw=16)
    c.prop("board").prop("board_stone")
    recount = c.done()

    f = Clip(base)
    f.k(400, x=Face(12, -13, 0), head=8, yaw=-10, xelbow=(.3, -.7, .8)).k(600, yaw=14, bank=6).k(300, head=-4)
    f.k(400, x=IDLE_ARM, head=0, yaw=0, bank=0, xelbow=None)
    s = Clip(base)
    s.k(300, x=(.3, .35, .2), head=-4).k(130, ease="in", x=(.9, -.12, .1), twist=10, head=6).k(500)
    s.k(400, x=IDLE_ARM, head=0, twist=0)
    s.prop("stone", 100, 1100)
    return dict(order=order, hold=hold, recount=recount, f_think=f.done(), f_place=s.done())


# ------------------------------------------------------------------------------------------------ Haruki
def haruki(g):
    base = state(g)
    w0, d0 = CARRY[g]
    count = (.50, .06, .46)
    bob = (.48, .22, .46)

    c = Clip(base)
    c.k(450, root=(0, -.18, .07), bank=10, twist=16, x=(.45, -.55, .5), feet=copy.deepcopy(WIDE), head=8)   # water
    c.k(450, root=(0, -.04, -.07), bank=-10, twist=-16, x=(.35, .25, .7), head=-6)
    c.k(400, root=(0, .06, 0), bank=4, twist=8, x=(.25, .78, .30), head=-12,
        feet=dict(N=(-.04, 0, .06, 14, 0)))                                              # air
    c.k(450, root=(0, -.05, 0), bank=0, twist=0, x=count, head=14, feet=copy.deepcopy(FEET), xelbow=(-.2, -.7, .9))
    start = c.now
    for i in range(5):                                                             # earth, air, fire, water, void
        c.k(130, x=bob, head=10)
        c.k(210, x=count, head=14)
        c.prop(f"motes{i + 1}", start + 340 * i + 60, start + 340 * (i + 1) + 60 if i < 4 else None)
    c.k(200)
    five = c.done()

    bloom = (.42, .66, .34)
    c = Clip(five.last)
    c.k(400, x=bloom, head=-14, lean=-5, xelbow=None)
    c.k(900, turn=360, root=(0, .08, 0), feet=dict(N=(-.02, .06, .03, 10, -15)))
    c.k(10, turn=0, root=(0, 0, 0), feet=copy.deepcopy(FEET))
    c.k(400, x=(.5, -.3, .2), lean=22, head=12)
    c.k(400)
    c.k(400, x=(.34, -.45, .30), lean=0, head=2, bank=5)
    c.prop("motes5", 0, 1800)
    rise = c.done()

    h = breathe(Clip(rise.last), 1, 1800, sway=3)
    h.k(500)                                                                     # ...and only now he gets the joke
    for _ in range(4):
        h.k(110, root=(0, -.045, 0), head=10, x=Face(13, -10, 4)).k(110, root=(0, 0, 0), head=4, x=Face(13, -9, 4))
    h.k(500, x=rise.last["x"], head=2)
    hold = h.done()

    # rare: the count comes out wrong
    c = Clip(five.last)
    c.k(350, bank=10, head=12, yaw=-10)
    c.k(400)
    start = c.now
    for i in range(6):                                                             # ...five, six?
        c.k(100, x=bob, head=10, bank=0, yaw=0).k(140, x=count, head=16)
        c.prop(f"motes{i + 1}", start + 240 * i + 50, start + 240 * (i + 1) + 50 if i < 5 else None)
    c.k(400, head=-6, lean=-6, bank=-8)
    c.k(500)
    c.k(300, x=(.3, -.35, .75), head=8, bank=12, root=(0, .05, 0), xelbow=None)              # shrug
    c.k(500)
    c.k(450, x=rise.last["x"], head=2, bank=5, lean=0, root=(0, 0, 0))
    c.prop("motes6", c.now - 2250, c.now - 1600)
    miscount = c.done()

    f = Clip(base)
    f.k(350, x=count, head=12, xelbow=(-.2, -.7, .9))
    for i in range(3):
        f.k(130, x=bob).k(220, x=count)
        f.prop(f"motes{i + 1}", 400 + 350 * i, 750 + 350 * i if i < 2 else 1900)
    f.k(400).k(400, x=IDLE_ARM, head=0, xelbow=None)
    s = Clip(base)
    s.k(550, root=(0, -.08, .06), bank=8, twist=12, x=(.4, -.3, .6), head=-4).k(700, root=(0, -.08, -.06), bank=-8,
                                                                               twist=-12, x=(.3, .1, .7))
    s.k(550, root=(0, 0, 0), bank=0, twist=0, x=IDLE_ARM, head=0)
    return dict(five=five, rise=rise, hold=hold, miscount=miscount, f_count=f.done(), f_sway=s.done())


# ------------------------------------------------------------------------------------------------ Mitsue
def mitsue(g):
    base = state(g)
    empty = g == "empty"
    masked = Face(15, -5, 6)
    side = (.34, -.10, .72)

    c = Clip(base)
    c.k(220, root=(0, -.16, 0), x=(.4, -.3, -.5), twist=-20, feet=copy.deepcopy(WIDE))
    c.k(560, ease="io", turn=360, root=(0, .08, 0), x=(.1, .15, .95), twist=10,
        feet=dict(N=(-.02, .14, .05, 10, -30), F=(.02, 0, .02, 10, 0)), **({"w": (.1, .15, .95)} if empty else {}))
    c.k(10, turn=0)
    c.k(230, root=(0, -.05, 0), x=masked, twist=0, head=4, bank=14, feet=dict(N=(-.02, 0, .03, 10, 0)),
        xelbow=(.1, -.7, 1), **({"w": HIP} if empty else {}))                               # the mask
    c.k(560)
    c.k(170, ease="in", x=Face(14, -5, 26), root=(0, -.24, -.06), bank=-14, yaw=20, head=-2, twist=14, lean=-4,
        feet=dict(N=(-.10, 0, .24, 40, 0), F=(.20, 0, .10, 6, 0)))                           # mie!
    c.k(550)
    c.k(250, x=side, root=(0, -.06, 0), bank=8, yaw=-10, head=-6, twist=0, lean=0, xelbow=None,
        feet=copy.deepcopy(FEET))
    c.k(350)
    c.k(450, x=(.05, -.05, .98), lean=36, head=12, bank=0, yaw=0, root=(-.04, -.14, 0),
        feet=dict(N=(-.22, 0, -.02, 20, 0), F=(.10, 0, .05, 6, 0)))                          # curtain call
    c.k(450)
    pose = dict(x=side, lean=-4, head=-4, bank=10, yaw=14, twist=-8, root=(0, -.05, -.04),
                feet=dict(N=(-.04, 0, .10, 24, 0), F=(.12, 0, -.03, 2, 0)))
    c.k(420, **pose, **({"w": HIP} if empty else {}))
    c.prop("mask", 830)
    curtain = c.done()

    h = breathe(Clip(curtain.last), 1, 1700, sway=3)
    h.k(350, x=Face(15, -5, 14), head=2, bank=14, xelbow=(.1, -.7, 1)).k(600).k(350, x=side, head=-4, bank=10, xelbow=None)
    h.prop("mask")
    hold = h.done()

    # rare: her impression of a very important samurai
    c = Clip(base)
    proud = dict(w=HIP, x=HIP, lean=-12, head=-14, xelbow=(-.2, -.1, 1), feet=copy.deepcopy(WIDE))
    if not empty:
        proud.pop("w")
    c.k(350, **proud)
    for i, s in enumerate((1, -1, 1, -1)):                                               # strut
        c.k(260, root=(0, -.04, .09 * s), twist=16 * s, bank=4 * s, feet=dict(
            N=(.04, .13 if s > 0 else 0, .14, 22, 0), F=(.04, 0 if s > 0 else .13, .14, 22, 0)))
    c.k(250, root=(0, 0, 0), twist=0, bank=0, feet=copy.deepcopy(WIDE))
    c.k(150, head=2).k(150, head=-16).k(400)                                              # harrumph
    c.k(250, x=Face(14, -10, 3), head=10, lean=6, bank=14, feet=copy.deepcopy(FEET), xelbow=(.2, -.6, 1),
        **({"w": CARRY[g][0]} if not empty else {"w": HIP}))
    for _ in range(4):
        c.k(110, root=(0, -.05, 0)).k(110, root=(0, 0, 0))                                      # giggles
    c.k(450, **pose, xelbow=None, **({"w": HIP} if empty else {"w": CARRY[g][0]}))
    c.prop("mask", c.now - 300)
    mimic = c.done()

    f = Clip(base)
    f.k(350, x=masked, head=4, bank=12, xelbow=(.1, -.7, 1)).k(500).k(250, x=Face(15, -5, 20), yaw=16).k(500)
    f.k(350, x=IDLE_ARM, head=0, bank=0, yaw=0, xelbow=None)
    f.prop("mask", 250, f.now - 200)
    s = Clip(base)
    s.k(300, yaw=38, twist=16, head=4).k(500).k(300, yaw=-38, twist=-16).k(500).k(300, yaw=0, twist=0, head=0)
    return dict(curtain=curtain, hold=hold, mimic=mimic, f_mask=f.done(), f_glance=s.done())


# ------------------------------------------------------------------------------------------------ Tamotsu
def tamotsu(g):
    base = state(g)
    empty = g == "empty"
    wide = dict(N=(-.02, 0, .11, 24, 0), F=(.02, 0, .11, 24, 0))
    high_w = {"pole": (.25, .45, .62), "heavy": (.36, -.20, .15), "bow": (.2, .5, .6), "sword": (.2, .55, .62),
              "blade": (.2, .55, .62), "empty": (.45, .62, -.20)}[g]
    low_w = (.30, -.45, .50) if g != "heavy" else CARRY[g][0]
    wdir = {"pole": (0, 1, .12), "heavy": CARRY[g][1], "bow": (0, 1, .1), "sword": (0, 1, .25),
            "blade": (0, 1, .25), "empty": (0, 1, 0)}[g]

    c = Clip(base)
    for i, s in enumerate((1, -1, 1, -1)):                                               # the caravan step
        c.k(170, ease="out", root=(0, .08, .09 * s), bank=-7 * s, twist=10 * s, head=-6, wdir=wdir,
            feet=dict(N=(-.02, .18 if s < 0 else 0, .17, 30, 0), F=(.02, .18 if s > 0 else 0, .17, 30, 0)),
            w=high_w if i % 2 == 0 else low_w, x=(.45, .62, -.20) if i % 2 == 0 else (.3, -.35, .7))
        c.k(170, ease="in", root=(0, -.08, .12 * s), feet=copy.deepcopy(wide))
    c.k(520, turn=360, root=(0, .05, 0), x=(.1, .2, .95), w=high_w, bank=0, twist=0)
    c.k(10, turn=0)
    c.k(250, x=Face(4, 2, 19), head=10, bank=14, w=CARRY[g][0] if not empty else HIP, wdir=CARRY[g][1],
        root=(0, -.08, 0), xelbow=(.1, -.9, .8))                                           # hear that?
    for _ in range(4):
        c.k(100, x=Face(4, 6, 19)).k(100, x=Face(4, -1, 19))
    c.k(300, x=(.35, .05, .90), head=-16, lean=-10, bank=0, xelbow=None, root=(0, -.04, 0))           # FRIENDS!
    c.k(380)
    c.k(380, lean=34, head=8, x=(.55, -.25, .65), root=(-.03, -.12, 0))
    c.k(250)
    merry = dict(x=(.55, -.42, .26), lean=-8, head=-10, root=(0, -.02, 0), bank=0, twist=0)
    c.k(350, **merry)
    c.prop("pouch", 1880)
    friends = c.done()

    h = Clip(friends.last)
    for _ in range(3):
        h.k(160, root=(0, -.06, 0), head=-15, x=(.55, -.34, .26)).k(160, root=(0, -.005, 0), head=-8, x=(.55, -.46, .26))
    h.k(400, root=(0, -.02, 0), head=-10, x=(.55, -.42, .26)).k(500, bank=7, yaw=-14).k(500, bank=0, yaw=0)
    h.prop("pouch")
    hold = h.done()

    # rare: his impression of Persimmon the pony, which tires him out
    c = Clip(base)
    reins = (.62, -.30, -.15)
    for i in range(6):
        s = 1 if i % 2 == 0 else -1
        c.k(150, ease="out", root=(.0, .08, .02 * s), x=reins, head=-16, lean=-6, feet=dict(
            N=(.20, .42, .08, 14, -25) if s > 0 else (-.02, 0, .08, 14, 0),
            F=(.02, 0, .08, 14, 0) if s > 0 else (.22, .42, .08, 14, -25)))
        c.k(110, ease="in", root=(0, -.08, 0), x=(.62, -.42, -.15), head=6,
            feet=dict(N=(-.02, 0, .08, 14, 0), F=(.02, 0, .08, 14, 0)))
    c.k(400, root=(0, -.22, 0), lean=40, head=14, x=At(20, 40, 13), feet=copy.deepcopy(wide))       # winded
    for _ in range(3):
        c.k(200, root=(0, -.19, 0), lean=36, head=8).k(230, root=(0, -.23, 0), lean=41, head=16)
    c.k(350, **{**merry, "x": (.30, .50, .60)})                                               # never better!
    c.k(200, x=(.30, .48, .85)).k(200, x=(.30, .55, .40)).k(200, x=(.30, .48, .85))
    c.k(350, **merry, feet=copy.deepcopy(wide), **({"w": HIP} if empty else {}))
    c.prop("pouch", c.now - 200)
    pony = c.done()

    f = Clip(base)
    f.k(350, x=(.62, -.20, -.05), head=14).k(200, x=(.62, -.36, -.05)).k(200, x=(.62, -.12, -.05))
    f.k(200, x=(.62, -.36, -.05)).k(350, head=-4, yaw=16).k(400, x=IDLE_ARM, head=0, yaw=0)
    f.prop("pouch", 150, f.now - 200)
    s = Clip(base)
    for _ in range(3):
        s.k(180, x=(.42, -.55, -.30), head=-12, lean=-8, root=(0, -.06, 0)).k(180, x=(.55, -.45, -.10), root=(0, -.01, 0))
    s.k(400, x=IDLE_ARM, head=0, lean=0, root=(0, 0, 0))
    return dict(friends=friends, hold=hold, pony=pony, f_pouch=f.done(), f_belly=s.done())


# ------------------------------------------------------------------------------------------------ Sayo
def sayo(g):
    base = state(g)
    empty = g == "empty"
    w0, d0 = CARRY[g]
    behind = Face(-9, 1, 11)
    flow_w = {"pole": (.3, -.1, .6), "heavy": CARRY[g][0], "bow": (.25, .2, .65), "sword": (.2, .1, .8),
              "blade": (.2, .1, .8), "empty": (.2, .3, .9)}[g]

    def hop(c, s, x_up):
        c.k(200, ease="out", root=(0, .17, .07 * s), bank=8 * s, twist=14 * s, head=-6,
            x=(.2, .55 if x_up else -.1, .75), w=flow_w if not x_up else (w0 if g != "empty" else (.2, -.1, .9)),
            feet=dict(N=(.0, .42, .10, 10, -35) if s > 0 else (-.02, .07, .03, 10, -10),
                      F=(.0, .42, .10, 10, -35) if s < 0 else (-.02, .07, .03, 10, -10)))
        c.k(170, ease="in", root=(0, -.13, .10 * s), feet=copy.deepcopy(FEET))

    c = Clip(base)
    for i in range(4):
        hop(c, 1 if i % 2 == 0 else -1, i % 2 == 0)
    c.k(560, turn=360, root=(0, .12, 0), x=(.1, .2, .95), w=flow_w, bank=0, twist=0, head=-10,
        feet=dict(N=(-.02, .2, .06, 10, -30), F=(.02, .1, .04, 10, -20)))
    c.k(10, turn=0)
    c.k(200, root=(0, -.22, 0), feet=copy.deepcopy(WIDE), x=(.2, -.2, .9), head=4, w=w0 if not empty else flow_w)
    c.k(360, lean=20, head=-8, root=(0, -.1, 0), x=(.5, -.35, .6))                        # a very low-effort bow
    c.k(350)
    lazy = dict(x=behind, lean=-9, head=-7, bank=9, yaw=-10, root=(0, -.04, .05), twist=8,
                feet=dict(N=(-.02, 0, .08, 18, 0), F=(.14, 0, -.10, 4, 25)), xelbow=(.0, .2, 1))
    c.k(420, **lazy, **({"w": Face(-9, 1, 11), "welbow": (.0, .2, 1)} if empty else {}))
    c.prop("herb", 0, c.now - 250)
    river = c.done()

    h = Clip(river.last)
    for s in (1, -1):
        h.k(600, bank=9 - 5 * s, yaw=-10 + 12 * max(s, 0), root=(0, -.06, .05))
        h.k(600, bank=9, yaw=-10, root=(0, -.04, .05))
    hold = h.done()

    # rare: a herb too close to the nose
    c = Clip(base)
    nose = Face(14, -8, 2)
    c.k(350, x=(.6, -.2, -.1), head=8)
    c.k(350, x=nose, head=4, xelbow=(.2, -.7, .9))
    c.k(300, head=-6, lean=-4)                                                    # sniff
    c.k(250, x=(.5, -.35, .2), head=2, xelbow=None)
    c.k(380, head=-14, lean=-8)                                                   # ah...
    c.k(150, head=-6, lean=-3)
    c.k(420, head=-24, lean=-15, root=(0, .05, 0))                                       # ah...
    c.k(100, ease="in", head=30, lean=36, root=(0, -.20, 0), x=(.4, -.5, .6),
        feet=copy.deepcopy(WIDE))                                                       # CHOO
    c.k(400)
    c.k(300, x=Face(14, -8, -6), head=8, lean=6, root=(0, -.04, 0), xelbow=(.3, -.5, 1))          # sleeve
    c.k(250, x=Face(14, -8, 8))
    c.k(450, **lazy, **({"w": Face(-9, 1, 11), "welbow": (.0, .2, 1)} if empty else {}))
    c.prop("herb", 0, 2300)
    sneeze = c.done()

    f = Clip(base)
    f.k(400, x=nose, head=4, xelbow=(.2, -.7, .9)).k(500, head=-8, lean=-4).k(300, head=2, lean=0, bank=6)
    f.k(450, x=IDLE_ARM, head=0, bank=0, xelbow=None)
    f.prop("herb", 200, f.now - 200)
    s = Clip(base)
    s.k(500, x=(.15, .85, .15), head=-14, lean=-10, root=(0, .03, 0), bank=10).k(500, bank=-10)
    s.k(500, x=IDLE_ARM, head=0, lean=0, root=(0, 0, 0), bank=0)
    return dict(river=river, hold=hold, sneeze=sneeze, f_sniff=f.done(), f_stretch=s.done())


# ------------------------------------------------------------------------------------------------ the cast
# name -> (weight, segments). The last segment of a chain loops while the result screen is up.
CAST = {
    "trav_natsuko": (natsuko, {"cool": (60, ["flourish", "hold"]), "bangs": (22, ["flourish", "bangs", "hold"]),
                               "drop": (18, ["drop", "hold"])}, ["f_bangs", "f_check"]),
    "side_sachiko": (sachiko, {"toast": (75, ["toast", "hold"]), "chug": (25, ["toast", "chug", "hold"])},
                     ["f_swig", "f_shoulder"]),
    "side_yosai": (yosai, {"riceball": (45, ["still", "burst", "offer"]), "daikon": (30, ["still", "daikon", "cradle"]),
                           "crane": (25, ["still", "crane", "peek"])}, ["f_cross", "f_belly"]),
    "trav_rensei": (rensei, {"noto": (75, ["bow", "fan", "hold"]), "fluster": (25, ["bow", "fluster", "hold"])},
                    ["f_collar", "f_fan"]),
    "trav_gendo": (gendo, {"deduce": (75, ["solve", "hold"]), "mutter": (25, ["mutter", "hold"])},
                   ["f_specs", "f_note"]),
    "trav_shizue": (shizue, {"command": (75, ["order", "hold"]), "recount": (25, ["order", "recount", "hold"])},
                    ["f_think", "f_place"]),
    "trav_haruki": (haruki, {"elements": (75, ["five", "rise", "hold"]), "miscount": (25, ["five", "miscount", "hold"])},
                    ["f_count", "f_sway"]),
    "trav_mitsue": (mitsue, {"curtain": (70, ["curtain", "hold"]), "mimic": (30, ["mimic", "hold"])},
                    ["f_mask", "f_glance"]),
    "trav_tamotsu": (tamotsu, {"friends": (70, ["friends", "hold"]), "pony": (30, ["pony", "hold"])},
                     ["f_pouch", "f_belly"]),
    "trav_sayo": (sayo, {"river": (70, ["river", "hold"]), "sneeze": (30, ["sneeze", "hold"])},
                  ["f_sniff", "f_stretch"]),
}
HOLDS = ("hold", "offer", "cradle", "peek")
HAND_PROPS = ("sake", "onigiri", "daikon", "fan", "book", "stone", "motes1", "motes2", "motes3", "motes4", "motes5",
              "motes6", "mask", "pouch", "herb")
BODY_PROPS = ("bang", "bang_up", "puff", "board", "board_stone")


def segments(actor, group):
    clips = CAST[actor][0](group)
    for name, clip in clips.items():
        if name in HOLDS or name.startswith("f_"):
            clip.close()
    return clips


def frame_count(clip):
    return round(clip.now * FPS / 1000) + 1


def index():
    """What the game needs: where each segment sits in each group's bank, and when its props show."""
    actors, start = {}, dict.fromkeys(GROUPS, 0)
    for actor, (author, variants, fidgets) in CAST.items():
        groups = {}
        for group in GROUPS:
            groups[group] = {}
            for name, clip in segments(actor, group).items():
                n = frame_count(clip)
                groups[group][name] = dict(st=start[group], en=start[group] + n - 1, loop=name in HOLDS,
                                           props=[list(p) for p in clip.props])
                start[group] += n
        actors[actor] = dict(groups=groups, fidgets=list(fidgets),
                             variants={n: dict(weight=w, chain=list(chain)) for n, (w, chain) in variants.items()})
    return dict(fps=FPS, kinds=KINDS, free={g: free_side(g) for g in GROUPS}, handProps=list(HAND_PROPS),
                actors=actors)
