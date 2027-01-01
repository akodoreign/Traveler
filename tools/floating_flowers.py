"""Play the second night of Sayo's Floating Flowers visit, including the optional office clue."""
from copy import deepcopy
import json
from math import cos, hypot, sin, tau
import random

from kudo_staging import actor, choice, code, either, event, flag, go, msg, obj, page, setv, wait

OBJECTIVES = (
    "Check Jinnai's bedding across the guest room in Floating Flowers.",
    "Examine the wet prints by the guest room door.",
    "Follow the wet footprints west to the harbourmaster's office under the stair.",
    "Examine the new floor mats beside the low table in the harbourmaster's office.",
    "Take the trapdoor under the loose mat in the harbourmaster's office.",
)
FLAGS = {
    "G1960": "Floating Flowers: rested for the second night",
    "G1961": "Floating Flowers: checked Jinnai's empty bed",
    "G1962": "Floating Flowers: found the wet trail",
    "G1963": "Floating Flowers: followed the trail inside",
    "G1964": "Floating Flowers: moved the loose mat",
    "G1965": "Floating Flowers: Tokubei away during the search",
    "G1966": "Floating Flowers: woke in the guest room",
    "G1967": "Floating Flowers: noticed the table out of place",
}
ROOMS = {"M479": "Floating Flowers - the guest room", "M496": "Floating Flowers - the harbourmaster's office"}
MARKER = """    if( cur == "M479"){
        if( !::rpgvar["G1961"]) return ["M479", 11.0, 10.5];
        return ::rpgvar["G1962"] ? ["M479", 4.0, 6.0] : ["M479", 5.5, 7.0];
    }
    if( cur == "M496"){
        if( ::rpgvar["G1075"]) return ["M496", 4.0, 6.0];
        if( ::rpgvar["G1963"] || ::rpgvar["G1071"]) return ["M496", 9.5, 8.5];
        return ::rpgvar["G1088"] ? ["M496", 4.0, 6.0] : ["M496", 6.5, 10.5];
    }
    if( pid == "P107" && ::rpgvar["G1068"] && !::rpgvar["G1071"] && ("M424" in road.dist))
        return ::rpgvar["G1962"] ? ["M424", 17.5, 13.5] : ["M424", 41.5, 12.5];"""


def clock_gate(window, label, target, cmds):
    return [code("local h = ::Rokugan.clock.hour(); W = " + window + ";"),
            either([flag("W")], cmds, [choice(label, [code(f"::Rokugan.waitForSceneHour({target});"),
                                                     *deepcopy(cmds)], "Come back later.")])]


def search():
    return [code('::Rokugan.sceneAction(0, "t_squat");'), wait(650)]


def rise():
    return code('::Rokugan.sceneAction(0, "stand");')


def clue_pages(town):
    # A later page replaces reqs0. Knowing a rumour keeps the repeat dialogue,
    # but cannot summon an absent harbourmaster or the departed spy.
    for key, clue, base in (
        ("#8#", "G1085", [flag("G1965", False)]),
        ("#19#", "G1083", [flag("G1067"), flag("G1068", False)]),
    ):
        actor = town[key]
        repeat = actor["page"][1]
        if actor["reqs0"] != base or repeat["reqs"] not in ([flag(clue)], [flag(clue)] + base):
            raise ValueError(f"Check the Floating Flowers repeat conditions for {key}")
        repeat["reqs"] = [flag(clue)] + base


def town_and_rooms(maps):
    town = maps["M424"]["event"]
    inn, door, tokubei = [town[f"#{n}#"] for n in (7, 9, 8)]
    for mid, name in ROOMS.items():
        if mid in maps and maps[mid]["name"] != name:
            raise ValueError(f"{mid} is already in use")
    if "G1960" in str(inn):
        if not ROOMS.keys() <= maps.keys() or "M496" not in str(door):
            raise ValueError("Rebuild M424 to restore the missing guest room or office")
        clue_pages(town)
        return

    first, second, ordinary = inn["page"]
    early, repeat = door["page"]
    rest = second["cmdblock"][1]["cmdblocks"][0]
    charts, newer, daylight, clue = early["cmdblock"]
    if (len(rest) != 13 or rest[6].get("lvar") != "G1071" or rest[7].get("lvar") != "G232"
            or rest[-1]["dest"]["mapid"] != "M425" or clue.get("lvar") != "G1088"
            or tokubei["mdlid"] != "EP1134" or tokubei.get("reqs0")):
        raise ValueError("Check the second night and the harbourmaster before staging")
    wake, bed = rest[3]["text"].split(" Jinnai's ", 1)
    trail, unlocked = rest[4]["text"].split(" Its door ", 1)
    table, mat = rest[5]["text"].split(" Under it, ", 1)
    # The same request to rest is the player's consent to the second night.
    # A second prompt is needed only if that means waiting until nightfall.
    sleep = [*rest[:3], setv("G1960"), setv("G1965"), rest[7], obj(266), go("M479", 7.5, 10.0)]
    second["cmdblock"][1]["cmdblocks"][0] = clock_gate(
        "h >= 22.0 || h < 5.0", "Wait until 10 pm and sleep.", 22.0, sleep)
    resume = page([choice("Return to the guest room.", [go("M479", 4.0, 7.5)])], [flag("G1960")])
    inn["page"] = [first, second, resume, ordinary]
    tokubei["reqs0"] = [flag("G1965", False)]
    clue_pages(town)

    def room(mid, events):
        m = {k: deepcopy(v) for k, v in maps["M354"].items() if k != "event"}
        m.update(name=ROOMS[mid], bgmid=maps["M424"]["bgmid"], event=events)
        m["camwork"]["viewport"] = 7.6
        maps[mid] = m

    def exit_to_street(x):
        return event(1, [8, 2, 12, 2], [
            page([choice("Go out to the street.", [go("M424", x, 11.0)], "Stay inside.")])])

    room("M479", {
        "#1#": exit_to_street(41.5),
        "#2#": event(2, [22, 2, 21, 0], [
            page([choice("Check the bedding.", [*search(), msg("Jinnai's " + bed), rise(),
                                                 setv("G1961"), obj(267)])], [flag("G1961", False)], 1)]),
        "#3#": event(3, [11, 2, 14, 0], [
            page([choice("Examine the wet prints.", [*search(), msg(trail), rise(), setv("G1962"), obj(268)])],
                 [flag("G1961"), flag("G1962", False)], 1)]),
        "#4#": event(4, [15, 2, 20, 0], [
            page([], trigger=0), page([wait(720), setv("G1966"), msg(wake)],
                                     [flag("G1960"), flag("G1966", False)], 6)]),
    })

    # The family house and its NPCs are next door. Keep their existing portal
    # and the original exterior chest; neither is the harbourmaster's stair.
    def enter():
        return go("M496", 4.0, 7.5)

    daytime = clock_gate("h >= 7.0 && h < 18.0", "Wait until 7 am for the office to open.", 7.0, [enter()])
    follow = [msg("Its door " + unlocked), setv("G1963"), obj(269), enter()]
    door["page"] = [
        page([choice("Visit the harbourmaster's office.", daytime)], trigger=1),
        page([msg("The harbourmaster's door. The trail starts back at the inn.")], [flag("G1960")], 1),
        page([choice("Try the harbourmaster's door.", clock_gate(
            "h >= 22.0 || h < 5.0", "Wait until 10 pm to slip inside.", 22.0, follow))], [flag("G1962")], 1),
        *[page([choice("Enter the harbourmaster's office.", [enter()])], [flag(key)], 1)
          for key in ("G1963", "G1071")],
    ]
    inspect = [*search(), charts, rise(), either([flag("G1963", False), flag("G1071", False)], [
        newer, code('::Rokugan.sceneAction(5, "t_greet");'), wait(680), daylight,
        code('::Rokugan.sceneAction(5, "stand");')]), clue]
    discover = [*search(), setv("G1964"), wait(940), msg("Under it, " + mat), rise(), obj(270)]
    descend = [rest[6], setv("G1965", False), *rest[8:]]
    # Old saves already have G1071 but none of the new flags. They must be
    # able to descend again without repeating the discovery or changing G232.
    room("M496", {
        "#1#": exit_to_street(17.5),
        "#2#": event(2, [13, 2, 21, 0], [page([choice("Read the charts and letters.", inspect)], trigger=1)]),
        "#3#": event(3, [19, 2, 17, 0], [
            page([choice("Pull back the loose mat.", discover)], [flag("G1963"), flag("G1964", False)], 1),
            page([choice("Go down.", descend, "Not now.")], [flag("G1964"), flag("G1071", False)], 1)]),
        "#4#": event(4, [8, 2, 15, 0], [
            page([], trigger=0), page([wait(720), setv("G1967"), msg(table)],
                                     [flag("G1963"), flag("G1967", False), flag("G1071", False)], 6)]),
        "#5#": actor(5, [10, 2, 13, 2], tokubei["mdlid"], [flag("G1963", False), flag("G1071", False)]),
        "#6#": event(6, [19, 2, 17, 0], [repeat]),
    })


def den(maps):
    events = maps["M425"]["event"]
    stair = events["#2#"]["page"][0]["cmdblock"][1]["cmdblocks"][0]
    if stair[0]["dest"]["mapid"] == "M496":
        if "sceneWalk(190," not in str(events["#3#"]):
            raise ValueError("Missing Jinnai's entrance")
        return
    body = events["#3#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
    far = events["#4#"]
    if (stair[0]["dest"]["mapid"] != "M424" or body[0].get("lvar") != "G1093"
            or "Jinnai's grey back" not in body[4]["text"] or "#190#" in events or far["mdlid"] != "EP326"):
        raise ValueError("Review Jinnai and the den entrance")
    stair[0] = go("M496", 9.5, 7.0)
    # Use the real monk close to the stair while he crosses the first pool of
    # light. The distant sighting remains in its original position afterwards.
    far["reqs0"].append(flag("G1093"))
    events["#190#"] = actor(190, [42, 3, 19, 3], far["mdlid"],
                             [flag("G1071"), flag("G1093", False), flag("G1072", False)])
    seen = body.pop(0)
    body[3:4] = [code("::Rokugan.sceneWalk(190, 27.0, 9.5, 2.9);"), wait(800), body[3], wait(2200), seen]
    # Autoruns can start before the stage has spawned its figures.
    body.insert(0, wait(1300))


def apply(maps, gvars):
    for key, name in FLAGS.items():
        value = dict(defval=False, name=name, type=1)
        if gvars.setdefault(key, value) != value:
            raise ValueError(f"Flag already assigned: {key}")
    town_and_rooms(maps)
    den(maps)


def footprints(env, key, path):
    """Paired, broken sole marks. Use a fixed seed so partial builds are identical."""
    import cave_mouths as mesh
    rng = random.Random(424)
    pts, tris, uv = [], [], []
    side = -1
    for (x, z), (xx, zz) in zip(path, path[1:]):
        length = hypot(xx - x, zz - z)
        dx, dz = (xx - x) / length, (zz - z) / length
        count = max(1, round(length / .61))
        for i in range(count):
            d = length * (i + .5) / count
            offset = side * rng.uniform(.115, .155)
            side *= -1

            def point(f, w):
                pts.append((x + (d + f) * dx - (offset + w) * dz, .0,
                            z + (d + f) * dz + (offset + w) * dx))
                uv.append((f + .5, w + .5))

            for shift, a, b in ((.068, .108, .087), (-.121, .064, .069),
                                (-.21, .021, .016), (.21, .019, .013)):
                start = len(pts)
                point(shift, 0.)
                for j in range(10):
                    angle = j * tau / 10
                    point(shift + cos(angle) * a * rng.uniform(.9, 1.1),
                          sin(angle) * b * rng.uniform(.85, 1.1))
                    tris.append((start, start + 1 + (j + 1) % 10, start + 1 + j))
    mesh.sheet_model(key, pts, uv, tris, ("wet", "castle_rs1_scorpion_floor.png", 0x203854, .79, 0, False))
    for ext in (".pm", ".mdl"):
        file = env / (key + ext)
        if not file.exists() or file.read_bytes() != mesh.MADE[file.name]:
            file.write_bytes(mesh.MADE[file.name])


def write_rooms(project):
    env, bw = project / "resource/native_environment", project / "data/mapdata"
    footprints(env, "flowers_guest_prints", [(11., 10.5), (9.7, 8.5), (5.5, 7.), (4., 6.2)])
    footprints(env, "flowers_street_prints", [(41.5, 12.1), (40.4, 10.3), (30.5, 10.2),
                                             (26.5, 9.7), (18.5, 10.6), (17.5, 13.6)])
    for mid in ROOMS:
        placements = [
            ["snake_den_harbour_stair", 4., 1.04, 5.85, .78, 0.],
            ["hoshi_andon", 3.0, 1.06, 6.55, .90, 0.],
            ["hoshi_andon", 8.94, 1.06, 11.87, 1.05, -.1],
            ["hoshi_andon", 13.25, 1.06, 7.0, .95, .04],
            ["hoshi_storage_jar", 3.38, 1.08, 10.82, .93, 0.],
            ["hoshi_storage_jar", 4.06, 1.08, 10.89, .7, 0.],
        ]
        if mid == "M479":
            placements += [
                ["scorp2_v_hoshi_inn_bedding", 7.5, 1.10, 11.6, .93, 0.],
                ["scorp2_v_hoshi_inn_bedding", 11., 1.10, 11.6, .93, 0.],
                ["scorp2_m_ojatara_nihime_screen", 5.84, 1.075, 11.57, .96, 1.35],
                ["hoshi_tea_table", 4.4, 1.07, 9.45, .9, .08],
                ["hoshi_tea_cushion", 4.45, 1.07, 10.24, 1.12, .13],
                ["flowers_guest_prints", 0., 1.023, 0., 1., 0.],
            ]
        else:
            placements += [
                ["hoshi_tea_mat", 6.5, 1.03, 11.0, 1.25, 1.571],
                ["scorp2_m_kudo_mantis_chart_desk", 6.5, 1.098, 11.1, 1.28, .0],
                ["mini_bit_paper", 6.14, 2.12, 10.92, 1.4, -.25],
                ["hoshi_tea_cushion", 5.4, 1.07, 10.44, 1.12, .2],
                ["hoshi_tea_mat", 8.19, 1.03, 8.5, 1.34, 0.],
                ["hoshi_tea_mat", 10.81, 1.03, 8.5, 1.34, 0.],
                ["floating_flowers_ribbon_wares", 12.63, 1.085, 11.5, .96, .1],
                ["scorp2_m_cakon_fish_basket", 12., 1.085, 11.1, .88, -.15],
            ]
        row = dict(terrain="m354_rs1_ground", hideStockScenery=True, placements=placements,
                   poolLights=[[3., 1.56, 6.55, 4.5, 1.14], [8.94, 1.57, 11.87, 5.2, 1.2],
                               [13.25, 1.55, 7.0, 4.5, 1.12]])
        (env / "rows").mkdir(exist_ok=True)
        (env / "rows" / (mid + ".json")).write_bytes((json.dumps(row, indent=2) + "\n").encode())
        (bw / (mid + ".bw")).write_bytes((bw / "M354.bw").read_bytes())
