"""S05. Follow the prints, the hairpin and Squeak to the Egg Caves."""
from copy import deepcopy

from kudo_staging import code, either, event, flag, obj, page, setv, wait

OBJECTIVES = (
    "Follow Squeak west along the coast. Look for what he dropped.",
    "Keep going west toward the cliffs.",
    "Meet Squeak at the mouth of the Egg Caves.",
    "Pick up your father’s map case beside Squeak.",
)
CASE = "G1830"
PENDING = [flag("G024", False), flag(CASE, False)]


def beat(name, ms):
    return [code(f'::Rokugan.roadBeat("{name}");'), wait(ms)]


def chase(events):
    # These cues can be found out of order. A detour back to a missed
    # clue must not call Squeak away from the cave or overwrite the goal.
    for n, key, target in ((1, "G025", 324), (2, "G026", 325), (3, "G027", 326)):
        branch = events[f"#{n}#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
        if len(branch) != 2 or branch[0] != setv(key) or branch[1]["cmd"] != "cmd_showmsg":
            raise ValueError(f"Review the night road clue #{n}")
        later = [flag("G%03d" % (24+i), False) for i in range(n+1, 4)]
        run = []
        if n < 3:
            # A player who missed the prints can first see Squeak at the
            # hairpin, with the first rat already behind the camera.
            active = [flag("G1342", False)] + ([flag("G025")] if n == 2 else [])
            run = [either(active, beat("trail" if n == 1 else "cliff", 1760 if n == 1 else 2180))]
        branch[:] = [branch[1], either(PENDING + later, run + [obj(target)]), branch[0]]

    # M105 saves made before the split can have any combination of the
    # three clue flags. Only the furthest clue determines the actor.
    alone = [flag("G1342", False)]
    for n, gates in (
        (4, [flag("G025", False), flag("G026", False), flag("G027", False)]),
        (5, [flag("G025"), flag("G026", False), flag("G027", False)]),
        (6, [flag("G026")]),
    ):
        who = events[f"#{n}#"]
        if who["mdlid"] != "EP351":
            raise ValueError("Check Squeak's field model")
        who["reqs0"] = PENDING + alone + gates
    arrived = deepcopy(events["#6#"])
    arrived["name"] = "*villager-83"
    arrived["reqs0"] = PENDING + alone + [flag("G026", False), flag("G027")]
    events["#83#"] = arrived

    # No ambient talk hitbox competes with the tube once it is down.
    guide = event(84, [96, 4, 27, 1], [page([], None, 0)], "EP351")
    guide["reqs0"] = [flag(CASE), flag("G024", False)] + alone
    events["#84#"] = guide


def return_case(events):
    intro = events["#7#"]["page"][0]["cmdblock"][0]
    body = intro["cmdblocks"][0]
    if (len(body) != 16 or body[0] != setv("G024") or body[15].get("rvar") != 7
            or [c["cmd"] for c in body[1:15]] != ["cmd_showmsg"]*14):
        raise ValueError("Review the S05 cave conversation")
    intro["reqs"] = PENDING + [flag("G027")]
    finish = [*beat("reach", 935), *beat("lift", 910), *beat("check", 890),
              body[11], *beat("lower", 630), body[12], wait(470), body[13],
              *beat("lead", 1310), *body[14:], body[0], setv(CASE, False)]
    check = event(82, [98, 4, 26, 2], [page(finish)])
    check["reqs0"] = [flag(CASE), flag("G024", False)]
    events["#82#"] = check
    body[:] = [*beat("down", 1110), *beat("show", 725), body[1], *beat("speak", 455),
               *body[2:11], setv(CASE), obj(327)]


def apply(maps, gvars):
    row = dict(defval=False, name="Egg Caves: Squeak set down the map case", type=1)
    if gvars.setdefault(CASE, row) != row:
        raise ValueError("Check reserved map case flag")
    events = maps["M105"]["event"]
    slots = ("#82#", "#83#", "#84#")
    if CASE in str(events["#7#"]):
        if not all(CASE in str(events.get(k)) for k in slots):
            raise ValueError("Incomplete night road installation")
        return
    if any(k in events for k in slots):
        raise ValueError("Night road event ID occupied")
    chase(events)
    return_case(events)


def write_props(project):
    """The clue pin remains here. The stolen cache gives I112 in M130."""
    from quarry_clues import Shape
    root = project / "resource/native_environment"
    pin = Shape()
    for side in (-1, 1):
        pin.round((-.075,.017,.018*side),(.23,.015,.012),(.9,.5,.119))
    pin.round((.115,.032,0.),(.08,.026,.05),(.56,.1,.046))
    pin.round((.17,.038,0.),(.072,.028,.072),(1.,.67,.154))
    pin.round((.17,.057,0.),(.056,.033,.055),(.048,.62,.57))
    pin.save(root, "squeak_pin")
    # Only the spilled shells are outside the entrance.
    clutch = Shape()
    for i, (x,z) in enumerate(((-.3,.19),(.13,.09),(-.08,-.14),(.225,-.235),(.02,.3))):
        clutch.round((x,.016,z),(.172,.017,.14),(.30,.26,.063))
        clutch.round((x,.066,z),(.123,.094,.106),(.91,.78,.52))
        clutch.round((x-.027,.144,z+.017),(.068,.021,.057),(.27,.31,.036))
        for j in range(4):
            clutch.round((x-.061+j*.039,.10-.017*(j%2),z-.081),(.014,.016,.018),(.49,.33,.15))
    clutch.save(root, "squeak_shells")
