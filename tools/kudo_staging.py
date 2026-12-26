"""Split Mitsue's S04b/S05 at the actions, preserving the original speaking parts.

Run via stage_quests after the dialogue, party, and fitted-room passes. Work
from each map independently so a one-map rebuild doesn't revert other scenes.
"""
from copy import deepcopy
import json

OBJECTIVES = (
    "Listen by the Fox pillar beside the kitchen in Kitsune Hall after 8 pm.",
    "Take the covered plate from the Fox servant at the kitchen door.",
    "Use the east stair in Kitsune Hall. Deliver the fish upstairs to Hyobe.",
    "Meet Rui's runner beside the river at the west docks from 8 pm to dawn.",
    "Report to Rui inside the Mantis guest house in Kudo.",
)
FLAGS = {
    "G1900": "Kudo: found the listening post",
    "G1901": "Kudo: carrying Hyobe's supper",
    "G1902": "Kudo: served the plate upstairs",
    "G1903": "Kudo: received the summons at the river",
    "G1904": "Kudo: messenger on the quay",
    "G1905": "Kudo: Hana at the guest house door",
    "G1906": "Kudo: murder flag on the Mantis chart",
    "G1907": "Kudo: changed into the Fox household kimono on the stair",
}
RUNNER = [("G849", True), ("G876", True), ("G853", False), ("G1903", False)]
MARKER = """    if( pid == "P105" && ::rpgvar["G845"] && ::rpgvar["G876"] && !::rpgvar["G853"] && ("M352" in road.dist)){
        if( ::rpgvar["G1902"] && !::rpgvar["G849"]) return ["M373", 3.0, 6.0];
        if( ::rpgvar["G1901"] && !::rpgvar["G849"])
            return cur == "M373" ? ["M373", 8.0, 8.5] : ["M352", 13.0, 8.5];
        if( !::rpgvar["G849"]){
            if( ::rpgvar["G858"]) return ["M352", 4.5, 10.0];
            if( ::rpgvar["G1900"]) return ["M352", 6.5, 10.5];
            return ["M352", 8.0, 8.5];
        }
        if( ::rpgvar["G851"] < 2) return !::rpgvar["G850"] ? ["M351", 16.0, 6.0] : ["M352", 10.0, 8.0];
        return ::rpgvar["G1903"] ? ["M353", 7.5, 8.0] : ["M351", 17.0, 8.0];
    }"""


def flag(key, value=True, op="=="):
    return dict(lvar=key, op=op, rvar=value)


def setv(key, value=True):
    return dict(cmd="cmd_compute", **flag(key, value, "="))


def obj(n):
    return dict(setv("G1227", n), desc="Story step")


def msg(text, name=""):
    return dict(cmd="cmd_showmsg", key="message_talk", name=name, text=text, uiclose=2)


def code(s):
    return dict(cmd="cmd_script", code=s, desc="SCRIPT")


def wait(ms):
    return dict(cmd="cmd_wait", time=ms)


def go(mid, x, z):
    return dict(cmd="cmd_mapmove", dest=dict(mapid=mid, pos=[x, None, z, 0.0]), wipe=1, remap=True)


def either(reqs, yes, no=None):
    return dict(cmd="cmd_if", reqs=reqs, cmdblocks=[yes, no or []])


def choice(label, yes, decline="Not yet.", no=None):
    return dict(cmd="cmd_choices", backenable=False, pos=dict(left=340, right=340, y=380),
                text0=label, text1=decline, cmdblocks=[yes, no or []])


def evening(action):
    # Never move time when the player is already in the overnight window.
    return [code("local h = ::Rokugan.clock.hour(); W = h >= 20.0 || h < 5.0;"),
            either([flag("W")], action, [
                choice("Wait until 8 pm.", [code("::Rokugan.waitForSceneHour(20.0);")] + deepcopy(action),
                       "Come back later.")])]


def page(cmds, reqs=None, trigger=2):
    return dict(ani={"id": "stand"}, cmdblock=cmds, memo="", moveaction="stop", movespd=4,
                pararun=False, reqs=reqs, standani=None, trigger=trigger)


def event(n, pos, pages, model="CE000"):
    node = dict(col=0, flags=1, mdlid=model, name="*custom-%d" % n, page=pages, pos=pos,
                role="custom", spawndist=1, reqs0=None)
    if model == "CE000":
        node["mdl"] = {"r": [0, 1.0, 0, 1.0, 1.0, 1.0]}
    return node


def actor(n, pos, model, reqs):
    return event(n, pos, [page([], reqs, 0)], model)


def runner_ready():
    return [flag(*pair) for pair in RUNNER] + [flag("G851", 2, ">=")]


def next_clue():
    return either([flag("G849"), flag("G876"), flag("G851", 2, ">="), flag("G1903", False),
                   flag("G853", False)], [obj(253)])


def hall(maps):
    hall = maps["M352"]
    ev = hall["event"]
    if "G1901" in str(ev["#2#"]):
        if "M373" not in maps:
            raise ValueError("Kitsune Hall lost its upper floor")
        return
    if "M373" in maps and maps["M373"]["name"] != "Kudo - the governor's rooms":
        raise ValueError("M373 is occupied")
    if "#190#" in ev:
        raise ValueError("M352 #190 occupied")
    hyobe, maid = ev["#5#"]["page"], ev["#7#"]["page"]
    opening, repeat = hyobe[:2]
    offer = next(c for c in opening["cmdblock"] if c["cmd"] == "cmd_choices")
    listen = offer["cmdblocks"][0]
    test = next(c for c in listen if c["cmd"] == "cmd_if")
    success = test["cmdblocks"][0]
    many = next(c for c in maid[0]["cmdblock"] if c["cmd"] == "cmd_choices")
    original = many["cmdblocks"][0]
    start = next(i for i, c in enumerate(original) if c.get("text", "").startswith("The governor's rooms"))
    turn = next(i for i, c in enumerate(original) if "too many teeth" in c.get("text", ""))
    end = next(i for i, c in enumerate(original) if c.get("text", "").startswith("The corridor."))
    if not any(c.get("lvar") == "G849" for c in original[end:]) or not any(
            c.get("lvar") == "G858" for c in success):
        raise ValueError("Check S04b before restaging")
    # The eavesdrop is guaranteed even on a save with an earlier failed roll.
    # The kitchen servant remains a valid alternate route, worth no extra clue.
    offer["text0"] = "Find a place to listen."
    offer["cmdblocks"][0] = [
        setv("G1900"), obj(250),
        msg("The cook sets out supper at eight. From the pillar beside her door I could hear every word.",
            "Shosuro Mitsue")]
    test["cmdblocks"] = [[code('::Rokugan.sceneAction(3, "t_drink");'), wait(1150),
                          msg("From the shadow of the pillar Mitsue watches him eat the river fish. Raw."),
                          msg("Soon. The box is near. The blood is near.", "Kitsune Hyobe"),
                          code('::Rokugan.sceneAction(3, "stand");'),
                          msg("Raw river fish. He's whispering to his supper.", "Shosuro Mitsue"),
                          *(c for c in success if c["cmd"] == "cmd_compute"), obj(251)], []]
    live = [flag("G853", False), flag("G849", False), flag("G1901", False)]
    ev["#190#"] = event(190, [13, 2, 21, 0], [
        page([choice("Eavesdrop (100%)", evening(listen), "Leave him.")],
             live + [flag("G1900"), flag("G858", False)], trigger=1)])
    repeat["cmdblock"] = [msg("Kudo is very calm.", "Kitsune Hyobe"),
                          msg("The servant has his supper. I need her place.", "Shosuro Mitsue"), obj(251)]
    for pg in (opening, repeat):
        pg["reqs"] = live + (pg["reqs"] or [])
    del hyobe[2:]
    ev["#3#"]["reqs0"] = live
    ev["#5#"]["reqs0"] = live
    # Nobody should see two Hyobes while the governor is upstairs.
    if "#191#" in ev or "#192#" in ev:
        raise ValueError("Reserved Kitsune Hall actor slot occupied")
    ev["#191#"] = actor(191, [11, 2, 19, 3], "EP339", [flag("G849", False)])
    many["cmdblocks"][0] = evening([
        code('::Rokugan.sceneAction(191, "t_call");'),
        msg("You'll be all night! His supper, upstairs. Now!", "Fox cook"),
        code('::Rokugan.sceneAction(191, "stand");'),
        msg("The east stair. Don't lift the cover.", "Fox servant"),
        setv("G1901"), wait(500), obj(252)])
    maid.insert(1, page([msg("The east stair, past the lantern. Hurry!", "Fox servant"), obj(252)],
                        [flag("G1901")]))
    ev["#2#"] = event(2, [26, 2, 17, 1], [
        page([choice("Carry the fish upstairs.", [either([flag("G1907", False)], [
                    original[0], setv("G1907"),
                    msg("Halfway up the stair, she is Mitsue in her third face."), *original[2:start]]),
                    go("M373", 3.0, 7.5)])],
             [flag("G1901"), flag("G849", False)])])
    # Give Hana a path to the side door after she excuses herself.
    hana = ev["#6#"]["page"][0]["cmdblock"]
    done = next(i for i,c in enumerate(hana) if c.get("lvar") == "G852")
    hana[done:done] = [code('::Rokugan.sceneAction(4, "rei");'), wait(650),
                       code("::Rokugan.sceneWalk(4, 11.75, 7.5, 0.85);"), wait(950)]
    hana.append(next_clue())
    ev["#4#"]["reqs0"] = [flag("G853", False), flag("G852", False)]
    ev["#6#"]["reqs0"] = [flag("G853", False), flag("G852", False)]
    later = ev["#6#"]["page"].pop()
    later["reqs"] = [flag("G852"), flag("G853", False), flag("G1903", False)]
    ev["#192#"] = event(192, [24, 2, 15, 3], [later], "EP630")
    upper = {k: deepcopy(v) for k, v in hall.items() if k != "event"}
    upper["name"] = "Kudo - the governor's rooms"
    upper["camwork"]["viewport"] = 6.4
    retreat = original[end:]
    retreat[-1:-1] = [setv("G1901", False), obj(109), next_clue()]
    leave = go("M352", 11.5, 8.5)
    serve = [original[start], setv("G1902"), wait(400), *original[start+1:turn],
             code("local a = ::rpgstage.getEvent(3).rp3d; a.dir = ::aimdir(a.pos, ::rpgstage.player3d.pos); a.matdirty = true;"),
             wait(480), *original[turn:end],
             msg("Back to the stair. Slowly.", "Shosuro Mitsue"), obj(258)]
    upper["event"] = {
        "#1#": event(1, [6, 2, 12, 2], [
            page([choice("Return to the hall.", [leave], "Stay upstairs.")]),
            page([*retreat, leave], [flag("G1902"), flag("G849", False)])]),
        "#2#": event(2, [16, 2, 17, 2], [
            page([choice("Set down the covered plate.", serve)],
                 [flag("G1901"), flag("G1902", False), flag("G849", False)])]),
        "#3#": actor(3, [16, 2, 21, 0], ev["#3#"]["mdlid"], []),
    }
    maps["M373"] = upper


def quay_and_council(maps):
    town, house = [maps[k]["event"] for k in ("M351", "M353")]
    fresh = "G1903" not in str(town["#8#"])
    fresh_house = "G1903" not in str(house["#7#"])
    if fresh:
        raw = town["#8#"]["page"][-1]["cmdblock"][0]["cmdblocks"][0]
        council = raw[next(i for i,c in enumerate(raw) if "a council of war" in c.get("text", "")):]
        if not any(c.get("lvar") == "G853" for c in council):
            raise ValueError("Expected S05_JOIN after the summons")
        if "#190#" in town:
            raise ValueError("M351 #190 occupied")
        town["#190#"] = actor(190, [43, 4, 16, 3], "EP617", [flag("G1904"), flag("G1903", False)])
        signal = [setv("G1904"), wait(400), code("::Rokugan.sceneWalk(190, 18.25, 8.0, 0.65);"),
                  wait(800), msg("Yoriki! Rui sent me. The sickbeds are empty. Come to the guest house, quickly!",
                                 "Mantis runner"), setv("G1903"), setv("G1904", False), obj(254)]
        town["#8#"] = event(8, [34, 4, 16, 2], [page(evening(signal), runner_ready())])
        town["#13#"]["page"][0]["cmdblock"].append(next_clue())
    if not fresh_house:
        return
    if not fresh:
        # The source council has already moved out of the town in a M353-only rebuild.
        from gen_maps import S05_SCP1, S05_JOIN
        council = deepcopy(S05_SCP1[1:] + S05_JOIN)
    if not any(c.get("lvar") == "G1227" for c in council):
        council.append(dict(obj(108), desc="RT objective"))
    if "#190#" in house and "G1905" not in str(house["#190#"]):
        raise ValueError("M353 #190 occupied")
    house["#190#"] = actor(190, [7, 2, 12, 2], "EP630", [flag("G1905"), flag("G853", False)])
    arrival = next(i for i,c in enumerate(council) if "Running feet." in c.get("text", ""))
    council[arrival:arrival+1] = [
        setv("G1905"), wait(400), code("::Rokugan.sceneWalk(190, 6.1, 7.1, 0.55);"),
        wait(700), council[arrival]]
    council += [setv("G1905", False)]
    talk = house["#7#"]["page"]
    talk[1:] = [page(council, [flag("G1903"), flag("G853", False), flag("G876")])]
    brief = house["#5#"]["page"][-1]["cmdblock"][0]["cmdblocks"][0]
    if "sceneWalk(4," not in str(brief):
        # Keep him at the chart on return visits as well as immediately after
        # the briefing. The moving actor retires when the new flag goes up.
        if "#191#" in house:
            raise ValueError("M353 #191 occupied")
        house["#4#"]["reqs0"] = [flag("G1906", False)]
        house["#191#"] = actor(191, [12, 2, 18, 3], house["#4#"]["mdlid"], [flag("G1906")])
        whisper = next(i for i,c in enumerate(brief) if "whispers to " in c.get("text", ""))
        brief[whisper:whisper+1] = [
            code("::Rokugan.sceneWalk(4, 8.5, 8.55, 0.7);"), wait(850),
            code('::Rokugan.sceneAction(4, "rei");'), wait(550),
            msg("Another flag, Rui-sama. Murder.", "Mantis clerk"),
            code("::Rokugan.sceneWalk(4, 7.2, 9.2, 0.65);"), wait(750),
            code("::Rokugan.sceneWalk(4, 5.6, 9.2, 0.8);"), wait(900),
            code('::Rokugan.sceneAction(4, "t_hang");'), wait(800),
            code('::Rokugan.sceneAction(4, "stand");'), setv("G1906"), brief[whisper]]
        brief.append(next_clue())


def apply(maps, gvars):
    for key, label in FLAGS.items():
        entry = dict(defval=False, name=label, type=1)
        if gvars.setdefault(key, entry) != entry:
            raise ValueError("Flag already assigned: " + key)
    hall(maps)
    quay_and_council(maps)


def write_room(project):
    # Same footprint and structural timbers as the storey below. The upstairs
    # furnishings belong to a private chamber and are not in the packed index.
    bw = project / "data/mapdata"
    env = project / "resource/native_environment"
    base = json.loads((env / "index.json").read_bytes())["M352"]
    row = deepcopy(base)
    row["placements"] = [[p[0].removeprefix("scorp2_v_"), *p[1:]] for p in base["placements"]
                         if p[0].endswith(("andon", "storage_jar"))]
    row["placements"] += [
        ["scorp2_cellar_hatch", 3.0, 1.008, 6.0, .85, 3.142],
        ["scorp2_m_ojatara_nihime_screen", 6.15, 1.075, 10.9, 1.09, -0.13],
        ["scorp2_m_ojatara_nihime_screen", 11.18, 1.075, 9.85, 1.1, 0.17],
        ["hoshi_tea_table", 8.4, 1.114, 9.05, 1.13, 0.0],
        ["smooth_hoshi_trade_chest", 4.26, 1.12, 9.90, 1.13, -0.15],
    ]
    row["storyPlacements"] = [dict(
        pose=["scorp2_m_kudo_bamboo_food_cover", 8.4, 1.44, 9.05, 1.03, 0.1],
        reqs=[flag("G1902")])]
    (bw / "M373.bw").write_bytes((bw / "M352.bw").read_bytes())
    (env / "rows").mkdir(exist_ok=True)
    (env / "rows/M373.json").write_bytes((json.dumps(row, indent=2) + "\n").encode())
