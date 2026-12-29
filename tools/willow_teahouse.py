"""S02. Use the existing north-garden landing, pond and keep exits.

Norie and the attendant move inside when the audience begins. The Many Faces
lesson, parcel and gate can each be interrupted without repeating a reward.
"""
import json
from copy import deepcopy

from floating_flowers import clock_gate
from kudo_staging import actor, choice, code, either, event, flag, go, msg, obj, page, setv, wait

TITLE = "Kyuden Bayushi - Willow Teahouse"
FLAGS = {
    "G1970": "Willow Teahouse: reached the peninsula",
    "G1971": "Willow Teahouse: entered with Norie",
    "G1972": "Willow Teahouse: received the summons",
    "G1973": "Willow Teahouse: studied Kudo on the map",
    "G1974": "Willow Teahouse: read the Mantis papers",
    "G1975": "Willow Teahouse: asked about the caravan and dreams",
    "G1976": "Willow Teahouse: learned the servant's part",
    "G1977": "Willow Teahouse: put on the maid uniform",
    "G1978": "Willow Teahouse: carrying the servant's tray",
    "G1979": "Willow Teahouse: passed the household guard",
}
OBJECTIVES = (
    "Meet Norie by the willow teahouse in the North Garden at dusk.",
    "Speak to Norie at the low tea table.",
    "Find Kudo on the map east of the tea table.",
    "Read the papers bearing the Mantis seal.",
    "Ask Norie about the missing caravan and the dreams.",
    "Collect the parcel Norie slid across the tea table.",
    "Study the teahouse servant beside the folding screen.",
    "Use Many Faces at the folding screen to take the servant's place.",
    "Take the tray of buns from the serving table by the door.",
    "Carry the tray out into the North Garden.",
    "Cross the garden south to the servants' gate. Greet the guard in your maid uniform.",
    "Walk through the servants' gate with the tray and leave for the castle town.",
)
MARKER = """    if( ::rpgvar["G837"] && !::rpgvar["G839"] && (cur == "M497" || "M588" in road.dist)){
        local v = ::rpgvar;
        if( cur != "M497"){
            if( !v["G1978"]) return ["M588", 50.5, 28.0];
            return v["G1979"] ? ["M588", 54.5, 3.5] : ["M588", 54.0, 10.5];
        }
        if( !v["G838"]){
            if( !v["G1972"]) return ["M497", 7.5, 8.5];
            if( !v["G1973"]) return ["M497", 10.5, 10.0];
            if( !v["G1974"]) return ["M497", 9.5, 10.0];
            if( !v["G1975"]) return ["M497", 7.5, 8.5];
            return ["M497", 7.5, 9.0];
        }
        if( !v["G1976"]) return ["M497", 12.0, 8.0];
        if( !v["G1977"]) return ["M497", 12.0, 6.5];
        return v["G1978"] ? ["M497", 4.0, 6.0] : ["M497", 5.5, 7.5];
    }"""


def pose(n, key, ms):
    return [code(f'::Rokugan.sceneAction({n}, "{key}");'), wait(ms)]


def east_door():
    return go("M497", 4.0, 7.5)


def dressed(cmds):
    # A player can change outfits in the menu between the screen and the
    # gate. Reuse the existing garment, including a tailored one.
    wear = code('::Rokugan.takeDisguise("A181", "A185");')
    check = code('W = ::Rokugan.disguise(::rpgstat.playermap["P105"]) == "maid";')
    return [check, either([flag("W")], cmds, [choice("Put the maid uniform back on.", [
        wear, wait(520), deepcopy(check), either([flag("W")], deepcopy(cmds))], "Not now.")])]


def garden(events, body):
    intro = [wait(850), body[1], setv("G1970"), obj(271)]
    events["#10#"]["page"][1] = page(intro, [flag("G837"), flag("G839", False), flag("G1970", False)], 6)
    # Leave both the later memory in #11/#12 and the ordinary garden
    # entrances alone. #8 stands just outside the real door in the pond.
    norie, attendant = events["#8#"], events["#9#"]
    norie["pos"][3] = 2
    norie["reqs0"].append(flag("G1971", False))
    usher = [*pose(8, "rei", 670), code("::Rokugan.sceneWalk(8, 50.5, 28.75, 0.64);"), wait(690),
             setv("G1971"), either([flag("G838")], [obj(277)], [obj(272)]), east_door()]
    norie["page"] = [page([choice("Join Norie in the teahouse.", clock_gate(
        "h >= 18.0", "Wait by the pond until 6 pm.", 18.0, usher), "Stay in the garden.")])]
    attendant["reqs0"] = [flag("G1971", False)]
    events["#190#"] = event(190, [101, 4, 56, 0], [page([
        choice("Return to the Willow Teahouse.", [east_door()])],
        [flag("G1971"), flag("G839", False)], 1)])
    # Restore the ordinary attendant on later visits to the garden.
    events["#195#"] = actor(195, list(attendant["pos"]), attendant["mdlid"], [flag("G1971"), flag("G839")])

    duty = [flag("G1978"), flag("G839", False)]
    exchange = [*pose(191, "t_greet", 540), body[22], wait(380), body[23],
                code("::Rokugan.sceneWalk(191, 53.0, 10.5, 0.68);"), wait(730),
                setv("G1979"), obj(282)]
    greeting = clock_gate("h >= 18.0", "Wait until the evening shift at 6 pm.", 18.0, exchange)
    guard = event(191, [108, 4, 21, 0], [page([choice("Pass with the serving tray.", dressed(greeting),
                                                      "Wait a moment.")])], "EP623")
    guard["reqs0"] = duty + [flag("G1979", False)]
    events["#191#"] = guard
    events["#192#"] = actor(192, [112, 4, 21, 3], "EP623", duty)
    events["#193#"] = actor(193, [106, 4, 21, 1], "EP623", duty + [flag("G1979")])
    # The final choice is beyond the guards. The original transition and
    # objective remain together and fire only on an actual departure.
    depart = [body[20], *body[24:]]
    events["#194#"] = event(194, [109, 4, 7, 2], [page([
        choice("Leave for the castle town.", dressed(depart), "Stay in the garden.")],
        duty + [flag("G1979")], 1)])


def teahouse(body, norie, servant):
    first = [*pose(0, "rei", 640), *pose(9, "rei", 690), body[2], wait(410), *pose(9, "stand", 150),
             *pose(0, "stand", 120),
             setv("G1972"), obj(273)]
    study = [*pose(0, "t_squat", 640), *body[3:7], wait(360), *body[7:9],
             *pose(0, "stand", 160), setv("G1973"), obj(274)]
    papers = [*pose(0, "t_squat", 740), body[9], wait(430), body[10],
              setv("G1974"), *pose(0, "stand", 240), obj(275)]
    # Keep the original checks on all three nested reward blocks. A zero
    # count has no parcel and goes straight to the disguise lesson.
    reply = [body[11], wait(1100), body[12], *pose(9, "t_squat", 530), setv("G1975"),
             either([flag("G833", 1, ">=")], [wait(1050), obj(276)], [body[16], obj(277)]),
             *pose(9, "stand", 120)]
    parcel = [*pose(0, "t_squat", 670), *body[13:16], setv("G838"), *pose(0, "stand", 190), obj(277)]
    lesson = [*pose(6, "t_greet", 710), body[17], *pose(6, "stand", 140), setv("G1976"), obj(278)]
    change = [body[18], *pose(0, "t_squat", 550), body[19], wait(580), *pose(0, "stand", 300),
              body[21], setv("G1977"), obj(279)]
    take = [*pose(0, "t_squat", 670), setv("G1978"), *pose(0, "stand", 610), obj(280)]
    back = [either([flag("G1978"), flag("G1979", False)], [obj(281)]), go("M588", 50.5, 26.)]
    return {
        "#1#": event(1, [8, 2, 12, 2], [page([choice("Return to the North Garden.", back, "Stay inside.")])]),
        "#2#": event(2, [15, 2, 17, 0], [
            page([], trigger=0),
            page([choice("Bow and receive the Champion's orders.", first)],
                 [flag("G1972", False), flag("G838", False)]),
            page([choice("Ask about the caravan and the dreams.", reply)],
                 [flag("G1974"), flag("G1975", False), flag("G838", False)])]),
        "#3#": event(3, [21, 2, 20, 0], [
            page([choice("Trace the River of Gold on the map.", study)],
                 [flag("G1972"), flag("G1973", False), flag("G838", False)], 1)]),
        "#4#": event(4, [19, 2, 20, 0], [
            page([choice("Read the sealed papers.", papers)],
                 [flag("G1973"), flag("G1974", False), flag("G838", False)], 1)]),
        "#5#": event(5, [15, 2, 18, 0], [
            page([choice("Take Norie's parcel.", parcel)], [flag("G1975"), flag("G838", False)], 1)]),
        "#6#": event(6, [24, 2, 16, 3], [
            page([], trigger=0),
            page([choice("Study the servant's movements.", lesson)], [flag("G838"), flag("G1976", False)])],
            servant),
        "#7#": event(7, [24, 2, 13, 0], [
            page([choice("Step behind the screen.", change)], [flag("G1976"), flag("G1977", False)], 1)]),
        "#8#": event(8, [11, 2, 15, 2], [
            page([choice("Pick up the serving tray.", dressed(take))],
                 [flag("G1977"), flag("G1978", False)], 1)]),
        "#9#": actor(9, [15, 2, 21, 2], norie, []),
    }


def apply(maps, gvars):
    for key, name in FLAGS.items():
        value = dict(defval=False, name=name, type=1)
        if gvars.setdefault(key, value) != value:
            raise ValueError("Willow flag already assigned: " + key)
    if "M497" in maps and maps["M497"]["name"] != TITLE:
        raise ValueError("Check the Willow Teahouse map slot")
    ev = maps["M588"]["event"]
    if "G1970" in str(ev["#10#"]):
        if "M497" not in maps or "G1979" not in str(ev.get("#194#")):
            raise ValueError("Rebuild the North Garden to restore the teahouse and gate")
        return
    body = list(ev["#10#"]["page"][1]["cmdblock"][0]["cmdblocks"][0])
    # Standalone make() precedes the dialogue and objective passes. Keep
    # the shipped clarifications and order the text before the transfer.
    # register() has already annotated the last line in a full map build.
    # The raw branch below places that same objective before the transfer.
    if len(body) == 30 and body[-1] == dict(obj(229), desc="RT objective"):
        body.pop()
    if len(body) == 29 and body[22].get("lvar") == "G839" and body[27]["cmd"] == "cmd_mapmove":
        body[27:] = [body[28], dict(obj(229), desc="RT objective"), body[27]]
        body[3] = dict(body[3], text=body[3]["text"].replace("the Shinomen.", "the Shinomen forest."))
        body[8] = dict(body[8], emo="neutral")
        body.insert(7, msg("A yoriki is a magistrate's deputy."))
        body[5:5] = [dict(msg("Which one is lying, sensei?", "Shosuro Mitsue"),
                          act="think", emo="neutral", rtfx="65e4982f2663"),
                     dict(msg("Both. That is what makes it a town.", "Shosuro Norie"), rtfx="65e4982f2663")]
    if (body[0].get("lvar") != "G838" or body[25].get("lvar") != "G839"
            or "A181" not in body[19]["code"] or "M347" not in str(body[26:])
            or ev["#8#"]["mdlid"] != "EP319" or ev["#9#"]["mdlid"] != "EP379"
            or any(f"#{n}#" in ev for n in range(190, 196))):
        raise ValueError("Review Norie, the servant, and the guard before rebuilding S02")
    room = {k: deepcopy(v) for k, v in maps["M354"].items() if k != "event"}
    room.update(name=TITLE, event=teahouse(body, ev["#8#"]["mdlid"], ev["#9#"]["mdlid"]))
    room["camwork"]["viewport"] = 7.25
    maps["M497"] = room
    garden(ev, body)


def write_room(project):
    env, bw = project / "resource/native_environment", project / "data/mapdata"
    write_props(env)
    row = dict(terrain="m354_rs1_ground", hideStockScenery=True, placements=[
        ["hoshi_andon", 3.15, 1.06, 6.05, 1., 0.],
        ["scorp2_m_ojatara_nihime_screen", 4.0, 1.065, 5.46, 1., 0.],
        ["hoshi_tea_table", 5.5, 1.04, 7.25, .87, 0.],
        ["hoshi_tea_mat", 7.5, 1.02, 9.42, 1.35, 1.571],
        ["hoshi_tea_table", 7.5, 1.1, 9.44, 1.12, 0.],
        ["scorp2_m_scorpion_willow_tea_service", 6.91, 1.66, 9.5, 1., .06],
        ["scorp2_m_hoshi_tea_bowl", 8.19, 1.66, 9.42, .86, 0.],
        ["hoshi_tea_cushion", 7.5, 1.07, 8.45, .98, 0.],
        ["hoshi_tea_cushion", 7.5, 1.07, 10.36, .98, -.12],
        ["hoshi_andon", 8.64, 1.05, 11.49, 1.08, .0],
        ["hoshi_tea_mat", 10., 1.03, 10.43, 1.3, 1.571],
        ["scorp2_m_kudo_mantis_chart_desk", 10., 1.102, 10.43, 1.45, 0.],
        ["scorp2_m_ojatara_nihime_screen", 12.42, 1.055, 6.02, 1.18, .0],
        ["scorp2_m_ojatara_nihime_screen", 13.4, 1.055, 7.35, 1.18, 1.39],
        ["hoshi_andon", 11.0, 1.06, 5.96, .89, .11],
        ["hoshi_andon", 3.7, 1.06, 10.72, 1.2, .09],
        ["scorp2_m_kudo_carp_sake_rack", 5.34, 1.075, 11.63, 1.1, .08],
        ["scorp2_m_kudo_carp_sake_rack", 4.07, 1.075, 11.63, 1.1, .05],
        ["scorp2_v_castle_bayushi_mask_stand", 12.68, 1.065, 10.98, 1.25, -.45],
    ], poolLights=[[3.15, 1.56, 6.05, 4., 1.22], [8.64, 1.58, 11.49, 5.8, 1.36],
                   [11., 1.54, 5.96, 4.8, 1.2], [3.7, 1.6, 10.72, 4., 1.1]])
    (env / "rows").mkdir(exist_ok=True)
    (env / "rows/M497.json").write_bytes((json.dumps(row, indent=2) + "\n").encode())
    (bw / "M497.bw").write_bytes((bw / "M354.bw").read_bytes())


def write_props(env):
    """Small wrapped gift and folded commission with a Mantis seal."""
    from math import cos, sin, tau
    import numpy as np
    import cave_mouths as mesh

    def make(key, parts):
        points, normals, colors, tris = [], [], [], []

        def strip(a, b, c, d, color):
            n = np.cross(np.subtract(b, a), np.subtract(c, a))
            n /= np.linalg.norm(n)
            k = len(points)
            points.extend((a, b, c, d))
            normals.extend([n] * 4)
            colors.extend([(*color, 1.)] * 4)
            tris.extend((k, k + 1, k + 2, k, k + 2, k + 3))

        for (x, y, z), (w, h, d), color, curve, yaw in parts:
            def vertex(t, f, v):
                # Rounded corners on the cloth, crisp on ribbon and paper.
                u = w * np.sign(cos(t)) * abs(cos(t))**curve * f
                r = d * np.sign(sin(t)) * abs(sin(t))**curve * f
                return (x + u*cos(yaw) - r*sin(yaw), y + h*v, z + u*sin(yaw) + r*cos(yaw))

            rings = ((.95, 0.), (1., .18), (1., .85), (.92, 1.), (.001, 1.))
            for (f0, v0), (f1, v1) in zip(rings, rings[1:]):
                for i in range(24):
                    t, u = (i+.5)*tau/24, (i+1.5)*tau/24
                    strip(vertex(t, f0, v0), vertex(t, f1, v1), vertex(u, f1, v1), vertex(u, f0, v0), color)

        b = mesh.write_mdl(key, np.array(points), np.array(normals), np.zeros((len(points), 2)),
                           np.array(colors), [tris])
        mesh.write_pm(key, key, b, [("cloth", "cm_white.png", 0xffffff, .87, 0, False)])
        for ext in (".pm", ".mdl"):
            file = env / (key + ext)
            if not file.exists() or file.read_bytes() != mesh.MADE[file.name]:
                file.write_bytes(mesh.MADE[file.name])

    red, gold, ivory = (.73, .065, .15), (1., .70, .33), (1., .92, .76)
    make("willow_parcel", [
        ((0., .0, 0.), (.221, .15, .157), red, .31, 0.),
        ((0., .003, 0.), (.225, .152, .019), gold, .07, 0.),
        ((0., .004, 0.), (.018, .154, .161), gold, .07, 0.),
        ((-.049, .153, .023), (.067, .026, .025), gold, .92, -.41),
        ((.049, .153, -.023), (.067, .026, .025), gold, .92, -.41),
        ((.0, .15, 0.), (.035, .055, .037), red, .8, 0.),
    ])
    make("willow_papers", [
        ((0., .0, 0.), (.245, .022, .149), ivory, .035, -.06),
        ((.026, .022, .015), (.242, .018, .147), ivory, .035, .06),
        ((.04, .04, .015), (.012, .01, .143), gold, .1, .06),
        ((.04, .045, .01), (.051, .019, .05), (.08, .41, .22), .92, 0.),
    ])
