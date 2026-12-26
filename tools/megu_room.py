"""Megu's paid room in Shutai. Inspect the floor without advancing the main story."""
from copy import deepcopy
import json
from math import cos, sin, tau
import random

from kudo_staging import choice, code, event, flag, go, msg, page, setv, wait

TITLE = "Shutai - above Megu's sake house"
FLAGS = {
    "G1950": "Shutai: paid Megu for the room",
    "G1951": "Shutai: entered the upstairs room",
    "G1952": "Shutai: spotted the old blood",
}
MARKER = """    if( cur == "M478"){
        if( ::rpgvar["G843"]) return ["M478", 3.5, 6.0];
        return ::rpgvar["G1952"] ? ["M478", 10.5, 9.5] : ["M478", 6.5, 8.0];
    }
    if( cur == "M349" && ::rpgvar["G1950"] && !::rpgvar["G843"]) return ["M349", 50.5, 12.5];"""


def apply(maps, gvars):
    for key, name in FLAGS.items():
        entry = dict(defval=False, name=name, type=1)
        if gvars.setdefault(key, entry) != entry:
            raise ValueError("Flag already assigned: " + key)
    if "M478" in maps and maps["M478"]["name"] != TITLE:
        raise ValueError("Check M478 before adding Megu's room")
    town = maps["M349"]["event"]
    megu = town["#7#"]
    if "G1950" in str(megu):
        if "#190#" not in town or "M478" not in maps:
            raise ValueError("Megu's stair or the room is missing")
        return
    if "#190#" in town or megu["mdlid"] != "EP628":
        raise ValueError("Review Megu and the stair in Shutai")
    opening, done = megu["page"]
    offer = next(c for c in opening["cmdblock"] if c["cmd"] == "cmd_choices")
    test = offer["cmdblocks"][0][0]
    paid = test["cmdblocks"][0]
    if (test["reqs"] != [flag("MONEY", 20, ">=")] or paid[0].get("amount") != 20 or
            paid[-1].get("lvar") != "G843" or "spatter" not in paid[1].get("text", "")):
        raise ValueError("Check the price and investigation before restaging Shutai")
    old = paid[1]["text"]
    room_text, blood = old.split(" Old blood", 1)
    directions = msg("Your room's upstairs. Go to the stair beside my sign.", "Megu")
    test["cmdblocks"][0] = [paid[0], setv("G1950"), code('::Rokugan.sceneAction(7, "t_greet");'),
                            wait(620), directions, code('::Rokugan.sceneAction(7, "stand");')]
    megu["page"] = [opening, page([deepcopy(directions)], [flag("G1950")]), done]
    town["#190#"] = event(190, [101, 4, 25, 0], [
        page([choice("Go upstairs to Megu's room.", [go("M478", 3.5, 7.5)], "Stay in Shutai.")],
             [flag("G1950")])])
    # The upper floor shares the room shape of the Dreaming Carp. No guest,
    # inn service or main-story event from Kudo belongs to this room.
    room = {k: deepcopy(v) for k, v in maps["M354"].items() if k != "event"}
    room["name"] = TITLE
    room["camwork"]["viewport"] = 6.2
    leave = page([choice("Go back down to Shutai.", [go("M349", 50.5, 11.0)], "Keep looking.")])
    bend = [code('::Rokugan.sceneAction(0, "t_squat");'), wait(750)]
    rise = code('::Rokugan.sceneAction(0, "stand");')
    inspect = [*bend, msg("Old blood" + blood), rise, setv("G1952")]
    trace = [*deepcopy(bend), paid[2], deepcopy(rise), *paid[3:]]
    room["event"] = {
        "#1#": event(1, [7, 2, 12, 2], [leave]),
        "#2#": event(2, [13, 2, 16, 0], [
            page([choice("Examine the spatter.", inspect)],
                 [flag("G1950"), flag("G1952", False), flag("G843", False)], trigger=1)]),
        "#3#": event(3, [21, 2, 19, 0], [
            page([choice("Trace the unfinished lines.", trace)],
                 [flag("G1952"), flag("G843", False)], trigger=1)]),
        "#4#": event(4, [7, 2, 15, 0], [
            page([], trigger=0), page([setv("G1951"), msg(room_text)],
                                     [flag("G1950"), flag("G1951", False), flag("G843", False)], trigger=6)]),
    }
    maps["M478"] = room


def write_stain(env):
    """A broken circle, uneven strokes and scattered drops directly on the boards."""
    import cave_mouths as mesh
    rng = random.Random(349)
    pts, tris, uv = [], [], []

    def vertex(x, z):
        pts.append((x, 0., z))
        uv.append((x * .45, z * .45))

    def stroke(x, z, xx, zz, w):
        length = ((xx-x)**2 + (zz-z)**2) ** .5
        dx, dz = -(zz-z)*w/length, (xx-x)*w/length
        i = len(pts)
        vertex(x-dx, z-dz)
        vertex(x+dx, z+dz)
        vertex(xx+dx, zz+dz)
        vertex(xx-dx, zz-dz)
        tris.extend(((i, i+1, i+2), (i+2, i+3, i)))

    def drop(x, z, size):
        i = len(pts)
        vertex(x, z)
        for j in range(9):
            a = tau * j / 9
            vertex(x + cos(a)*size*rng.uniform(.55, 1.15), z + sin(a)*size*rng.uniform(.55, 1.30))
            tris.append((i, i+1+(j+1) % 9, i+1+j))

    def polar(r, a):
        return (10.5+r*cos(a), 9.75+r*sin(a))

    for radius, start, stop in [(1.18, .2, 5.51), (.98, 1.0, 5.8), (.49, .4, 4.44)]:
        previous = polar(radius, start)
        for i in range(1, 85):
            point = polar(radius+rng.uniform(-.014, .014), start+(stop-start)*i/84)
            if rng.random() < .94:
                stroke(*previous, *point, rng.uniform(.014, .031))
            previous = point
    for a in (1.15, 2.76, 4.15):
        stroke(*polar(.12, a), *polar(1.28, a), .025)
        stroke(*polar(.46, a), *polar(.91, a+.72), .017)
        drop(*polar(.17, a), .09)
    for x, z, radius, size in [(6.54,8.19,.48,.125), (6.66,8.38,.28,.081), (10.61,9.59,.55,.11)]:
        drop(x,z,size*1.5)
        for _ in range(45):
            drop(rng.gauss(x,radius), rng.gauss(z,radius*.64), size*rng.uniform(.08,.47))
    for i in range(12):
        drop(7.25+.17*i,8.48+.09*i+rng.uniform(-.14,.14),rng.uniform(.012,.064))
    key = "shutai_circle"
    mesh.sheet_model(key, pts, uv, tris, ("stain", "castle_rs1_scorpion_floor.png", 0x5D1718, .96, 0, False))
    for suffix in (".mdl", ".pm"):
        path = env / (key + suffix)
        if not path.exists() or path.read_bytes() != mesh.MADE[path.name]:
            path.write_bytes(mesh.MADE[path.name])


def write_room(project):
    env = project / "resource/native_environment"
    bw = project / "data/mapdata"
    write_stain(env)
    row = dict(terrain="m354_rs1_ground", hideStockScenery=True, placements=[
        ["scorp2_cellar_hatch", 3.5, 1.008, 6.0, .85, 3.142],
        ["hoshi_andon", 3.0, 1.06, 6.9, .95, 0.],
        ["hoshi_andon", 8.0, 1.06, 11.87, 1.05, -.1],
        ["hoshi_andon", 13.5, 1.06, 8.5, .95, .04],
        ["scorp2_m_ojatara_nihime_screen", 5.95, 1.075, 11.57, .96, -.16],
        ["scorp2_m_kudo_carp_sake_rack", 3.93, 1.07, 11.86, 1.18, .02],
        ["scorp2_m_kamen_rotted_sleep_mat", 12.56, 1.06, 11.49, 1.3, .25],
        ["hoshi_storage_jar", 3.33, 1.08, 10.82, .93, 0.],
        ["hoshi_storage_jar", 4.06, 1.08, 10.89, .7, 0.],
        ["hoshi_tea_table", 5.2, 1.07, 9.47, 1.07, .11],
        ["hoshi_tea_cushion", 5.26, 1.07, 10.33, 1.17, .45],
        ["shutai_circle", 0., 1.018, 0., 1., 0.],
    ], poolLights=[[3., 1.56, 6.9, 4.35, 1.14], [8., 1.57, 11.87, 4.8, 1.1], [13.5, 1.55, 8.5, 4.5, 1.12]])
    (env / "rows").mkdir(exist_ok=True)
    (env / "rows/M478.json").write_bytes((json.dumps(row, indent=2) + "\n").encode())
    (bw / "M478.bw").write_bytes((bw / "M354.bw").read_bytes())
