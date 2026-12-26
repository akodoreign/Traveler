"""The village elder's extra day, after Haruki has treated five people."""
from kudo_staging import actor, choice, code, either, event, flag, msg, obj, page, setv, wait
from temple_hospital import add


OBJECTIVES = (
    "Treat the patient by the well just west of the temple hospital.",
    "Treat the patient on the second mat at the hospital. Wait there until half the day has passed.",
    "Finish the day with the village elder in the hospital. You can wait there.",
)
FLAGS = {
    "G1995": "Fever villages: agreed to stay another day",
    "G1996": "Fever villages: treated the patient at the well",
    "G1997": "Fever villages: treated the second patient in the ward",
    "G1998": "Fever villages: the elder is running after Haruki",
}
MARKER = """    if(pid == "P104" && ::rpgvar["G1995"] && !::rpgvar["G660"] && "M289" in road.dist){
        if(!::rpgvar["G1996"]) return ["M289", 39.5, 11.5];
        if(!::rpgvar["G1997"]) return ["M290", 6.5, 9.0];
        return ["M290", 7.0, 6.5];
    }
    if(pid == "P104" && ::rpgvar["G660"] && !::rpgvar["G662"] && ::rpgvar["G1227"] == 240 && "M519" in road.dist)
        return ["M519", 26.0, 24.0];"""


def council():
    return [setv("G660"), msg("Objective: the Council of Elemental Masters, in the audience hall at the top of Kyuden Isawa's keep."),
            dict(setv("G1227", 240), desc="RT objective")]


def treat():
    return dict(cmd="cmd_compute", **flag("G650", 1, "+="))


def ask(hours, action, commands):
    # The same watch can be reached by adventuring or waiting. The clock
    # checks elapsed time again on confirmation so we never rewind it.
    return [code(f'W = ::Rokugan.wardWatch({hours}.0, false);'),
            either([flag("W", False)], [
                choice(f"Wait until {hours} hours have passed.", [
                    code(f'W = ::Rokugan.wardWatch({hours}.0, true);'), wait(450)], "Come back later.")]),
            either([flag("W")], [choice(action, commands)])]


def road_scene(road):
    source = road["#4#"]
    pg = source["page"][1]
    if flag("G1995", False) not in pg["reqs"]:
        chase, plea, answer, *report = pg["cmdblock"]
        stay, leave = answer["cmdblocks"]
        if (report not in (council(), council()[:2]) or stay[:2] != [setv("G661"), dict(treat(), rvar=2)] or
                stay[2] != msg("Bless you. Bless you.", "Village elder") or stay[3:] != recovery()):
            raise ValueError("Review the extra day on the fever road")
        # A raw chapter rebuild predates the speaker and emotion corrections.
        if leave == [msg("Every hour he stays, it spreads further. I'm sorry. I'm so sorry.")]:
            leave[0] = dict(msg("Every hour I stay, it spreads further. I'm sorry. I'm so sorry.", "Isawa Haruki"),
                            emo="worried")
        answer["cmdblocks"] = [[
            code('::rpgstat.gvarmap["RTFEVER"] <- ::Rokugan.clock.total();'),
            setv("G1995"), obj(283), stay[2],
            code('::Rokugan.sceneAction(206, "rei");'), wait(680),
            code('::Rokugan.sceneWalk(206, 23.0, 10.0, 1.35);'), wait(1450), setv("G1998", False),
        ], [*leave, setv("G1998", False), *council()]]
        pg["reqs"].append(flag("G1995", False))
        pg["cmdblock"] = [
            setv("G1998"), wait(250), code('::Rokugan.sceneWalk(206, 16.0, 10.0, 1.30);'),
            wait(1400), chase, code('::Rokugan.sceneAction(206, "rei");'), wait(420), plea, answer,
        ]
        # Cover both sides of the path to the western exit.
        source["mdl"]["r"][5] = 3.5
    add(road, actor(206, [46, 4, 20, 3], "EP1113", [flag("G1998")]))
    # The well is a permanent landmark on the way back to the clinic.
    help_at_well = [
        code('::Rokugan.sceneAction(0, "t_pray");'), wait(1100),
        code('::Rokugan.flowersDrink(207);'), wait(2750),
        code('::Rokugan.flowersDrink(0); ::Rokugan.sceneAction(0, "stand");'),
        code('::Rokugan.sceneAction(207, "rei");'), wait(670),
        code('::Rokugan.sceneWalk(207, 44.0, 11.5, 1.75);'), wait(1850),
        treat(), setv("G1996"), obj(284),
    ]
    add(road, event(207, [79, 4, 23, 2], [page([
        choice("Bless the water and give the patient a drink.", help_at_well)],
        [flag("G1995"), flag("G1996", False), flag("G660", False)])], "EP1160"))


def recovery():
    # Original night's recovery and Council handoff, once only. The +2 has
    # been paid in two single treatments. G661 still strengthens Kuzushi.
    return [
        msg("Another day of treatments. Two more of the sick live. (The thing at the centre grows while Haruki is kind.)"),
        dict(cmd="cmd_screenfxon", color=657231871, num=1, sfxid="color0", time=1200), wait(1200),
        dict(cmd="cmd_screenfxon", color=255, num=1, sfxid="color0", time=1600), wait(1800),
        dict(cmd="cmd_condop", charaid="P000", cmdtgt=11, condbits=1, ignoredead=True, op=2, showpop=False),
        *[dict(cmd="cmd_hpmp", charaid="P000", cmdtgt=11, hp1=True, op=1, pid=m, val=100) for m in ("HP","MP")],
        dict(cmd="cmd_screenfxoff", sfxbits=7, time=900),
    ]


def close_day():
    return [*recovery(), setv("G661"), *council()]


def ward_scene(ward):
    elder = ward["#6#"]
    if elder["mdlid"] != "EP1113" or elder["reqs0"] not in (None, [flag("G1997", False)]):
        raise ValueError("Review the village elder's ward position")
    elder.update(pos=[14, 2, 13, 2], reqs0=[flag("G1997", False)])
    # Respect the optional free rest. The next patient can already be on
    # this bed before the elder asks for help.
    bed = [13, 2, 18, 2]
    add(ward, actor(215, bed, "EP1130", [flag("G674"), flag("G1996", False)]))
    help_in_ward = [
        code('::Rokugan.sceneAction(0, "t_pray");'), wait(2100),
        code('::Rokugan.sceneAction(216, "t_squat");'), wait(1150),
        code('::Rokugan.sceneAction(0, "stand");'), treat(), setv("G1997"), obj(285),
    ]
    add(ward, event(216, bed, [page(
        ask(12, "Kneel and ease the patient's fever.", help_in_ward),
        [flag("G1996"), flag("G1997", False), flag("G660", False)], 1)], "EP1130"))
    add(ward, actor(218, bed, "EP1130", [flag("G1997")]))
    add(ward, event(217, elder["pos"], [
        page(ask(24, "Finish the day's work.", [
            code('::Rokugan.sceneAction(217, "rei");'), wait(680), *close_day()]),
            [flag("G1997"), flag("G660", False)]),
        page([msg(elder["msg"])], [flag("G1997"), flag("G660")]),
    ], elder["mdlid"]))


def apply(maps, gvars):
    for key, text in FLAGS.items():
        data = dict(defval=False, name=text, type=1)
        if gvars.setdefault(key, data) != data:
            raise ValueError(f"Review occupied extra day flag {key}")
    road_scene(maps["M289"]["event"])
    ward_scene(maps["M290"]["event"])
