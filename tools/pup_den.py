"""The Smallest Nezumi. Retain the original people quest, including its rewards."""
from kudo_staging import choice, code, either, flag, setv, wait

FAMILY = [67, 3, 37, 2]
RIDER = [59, 3, 37, 2]
FLAGS = ("Saw the smallest nezumi riding", "Cleared the beetle and viper")


def beat(key, ms):
    return [code(f'::Rokugan.pupBeat("{key}");'), wait(ms)]


def flags(data):
    for n, name in enumerate(FLAGS, 1851):
        row = dict(defval=False, name="Egg Caves: " + name, type=1)
        if data.setdefault(f"G{n}", row) != row:
            raise ValueError(f"Check Tk'ria flag {n}")


def nest(event):
    pages = event["page"]
    if len(pages) != 5 or event["mdlid"] != "EP354" or "G2528" not in str(pages[3]):
        raise ValueError("Check Tk'ria and the reward page")
    # The old acceptance unconditionally cleared tracking. A levelled
    # party can already have the main gate open, so offer Journal 302
    # in that case. A player's unrelated selection always wins.
    offer = pages[1]["cmdblock"][-1]
    take = offer["cmdblocks"][0]
    if setv("G1244", 0) in take:
        take[take.index(setv("G1244", 0))] = code(
            'if(!::Rokugan.peopleTracked()) ::rpgvar["G1244"]=::rpgvar["G2511"] ? 302 : 0;')
        pages[3]["cmdblock"].append(either([flag("G1244", 302)], [setv("G1244", 0)]))
    after = pages[4]["cmdblock"]
    if "pupBeat" not in str(after):
        # A promise, not another condition for the gate. An evening caller
        # can join straight away. Earlier callers can wait until this dusk.
        after += [
            code("W=::Rokugan.clock.hour()>=18.;"),
            either([flag("W")], [
                choice("Stay for Tk'ria's story.", [], "Say goodnight.", [code("W=false;")])
            ], [
                choice("Wait for the story at dusk.", [code("::Rokugan.waitForSceneHour(18.); W=true;")],
                       "Come back later.")
            ]),
            either([flag("W")], [
                *beat("story", 2380),
                choice("Hold out your arm again.", [*beat("play", 2130), *beat("bow", 1830)],
                       "Say goodnight.", [*beat("wave", 800)])
            ])
        ]
    if "pupBeat" in str(pages[1]):
        if "pupBeat" not in str(pages[3]):
            raise ValueError("Missing pup reunion")
        return
    event["pos"] = FAMILY[:]
    a = pages[1]["cmdblock"]
    if len(a) != 4 or a[-1]["cmd"] != "cmd_choices" or "G2526" not in str(a[-1]):
        raise ValueError("Check the den invitation")
    pages[1]["cmdblock"] = [a[0], *beat("six", 2590), a[1], *beat("again", 1950), *a[2:]]
    pages[3]["cmdblock"][:0] = [*beat("home", 1980), *beat("ears", 1910), *beat("family", 1330)]


def rider(event):
    pages = event["page"]
    if "G1851" in str(pages):
        if len(pages) != 3 or "G1852" not in str(pages[2]) or "G2527" not in str(pages[2]):
            raise ValueError("Incomplete beetle rescue")
        return
    src, = pages
    first, battle, result = src["cmdblock"]
    if (src["trigger"] != 5 or battle.get("gid") != 5 or battle.get("mapid") != "M132"
            or result.get("reqs") != [flag("RESULT", 1)] or "G2527" not in str(result["cmdblocks"][0])):
        raise ValueError("Check the rider and his original battle")
    event["pos"] = RIDER[:]
    event["mdl"]["r"] = [0, 1., 0, 2.45, 3., 2.45]
    # The approach belongs to the player. Once spotted, the rider can be
    # left alone, fought for, or picked up after a detour without a rematch.
    ready = event["reqs0"]
    found = result["cmdblocks"][0]
    result["cmdblocks"][0] = [setv("G1852"), *beat("land", 1180)]
    event["page"] = [
        dict(src, reqs=ready+[flag("G1851", False), flag("G1852", False)],
             cmdblock=[*beat("ride", 1880), first, setv("G1851")]),
        dict(src, trigger=2, reqs=ready+[flag("G1851"), flag("G1852", False)],
             cmdblock=[choice("Get him off the beetle.", [*beat("jump", 1160), battle, result],
                              "Keep your distance.")]),
        dict(src, trigger=2, reqs=ready+[flag("G1852")],
             cmdblock=[choice("Hold out your arm.", [*beat("arm", 1110), *beat("climb", 1570), *found])]),
    ]


def apply(maps, gvars=None):
    if gvars is not None:
        flags(gvars)
    for mid, key, install in (("M130", "#91#", nest), ("M132", "#92#", rider)):
        event = maps[mid]["event"].get(key)
        if not event or event.get("memo") != "people":
            raise ValueError(f"Check {mid} {key} for the smallest nezumi")
        install(event)


def write_props(project):
    from hoshi_roofs import Mesh, save
    root = project / "resource/native_environment"
    lamp = Mesh()
    # A stolen paper andon with a hoop handle and one patched side.
    dark, gold = (89, 43, 28), (243, 154, 53)
    for y in (0., .665):
        lamp.box("wood", -.247, .247, y, y+.067, -.24, .24, col=dark, faces="nsewtb")
        lamp.box("white", -.233, .233, y+.026, y+.042, -.246, .246, col=gold)
    lamp.box("lamp", -.195, .195, .056, .682, -.195, .195, col=(255, 203, 95))
    for x in (-.197, .197):
        for z in (-.198, .198):
            lamp.box("wood", x-.024, x+.024, .05, .69, z-.024, z+.024, col=dark)
        lamp.tube("wood", (x, .715, 0.), (x*.54, .92, 0.), .021, col=dark)
    lamp.tube("wood", (-.11, .92, 0.), (.11, .92, 0.), .021, col=dark)
    lamp.box("white", -.135, .009, .139, .248, -.201, -.196, col=(246, 144, 67))
    save(root, "nezumi_andon", lamp)

    # A folded cloth hood below the nape. Leave the lip open so the pup's
    # ears and muzzle show over the rim while the scout is running.
    from math import cos, sin, tau
    hood = Mesh()
    def rib(i, r, y):
        a = i*tau/20
        fold = 1. + .075*sin(5*a) + .08*cos(2*a)
        return (r*sin(a)*fold, y+.049*cos(a)+.015*cos(3*a), r*.62*cos(a)*fold)
    for i in range(20):
        bands = [(0., -.153), (.09, -.089), (.135, .014), (.141, .091), (.123, .087), (.091, -.094)]
        for j, (lo, hi) in enumerate(zip(bands, bands[1:])):
            points = [rib(i, *lo), rib(i+1, *lo), rib(i+1, *hi), rib(i, *hi)]
            hood.quad("white" if j == 3 else "quilt", points, col=gold if j == 3 else (98, 124, 155))
        hood.tube("white", rib(i,.141,.091), rib(i+1,.141,.091), .006, k=5, col=gold)
    hood.quad("quilt", [(-.112,.024,.025),(.112,.024,.025),(.108,.131,.167),(-.108,.131,.167)],
              col=(98,124,155))
    save(root, "nezumi_hood", hood)
