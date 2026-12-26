"""Turn Haruki's four Bless shortcuts into escorts to the existing hospital.

G1990-93 select the route. Only the original treatment flags and count
record a patient actually helped. A detour or a save never marks them done.
"""
from copy import deepcopy

from kudo_staging import choice, code, event, flag, msg as _msg, page, setv, wait

# Give both paths to recovery the same acting cues, including older saves
# where the charcoal-burner recovers on the road instead of in the ward.
BURNER_EMOTIONS = {
    "Leave me. Treat the young ones.": "worried",
    "I told you to take a child. I can walk.": "determined",
    "Stubborn of you. Thank you.": "happy",
}


def msg(text, name=""):
    line = _msg(text, name)
    if name == "Charcoal-burner" and text in BURNER_EMOTIONS:
        line["emo"] = BURNER_EMOTIONS[text]
    return line


PATIENTS = (
    # Road, source, appearance, name, original flag, repeat line, handoff, ward position
    ("M289", 6, "EP541", "Little Hana", "G653", "I'm still being good. Just in case.",
     "Lay Hana on the mat.", (10, 18)),
    ("M289", 7, "EP462", "Charcoal-burner", "G654", "Stubborn of you. Thank you.",
     "Help the charcoal-burner onto the mat.", (19, 18)),
    ("M291", 5, "EP555", "Lion deserter", "G657",
     "I deserted from the raid on the Magonojo. Don't tell anyone that either.",
     "Find a quiet mat for the Lion.", (24, 18)),
    ("M291", 6, "EP473", "Ronin bodyguard", "G659",
     "I guard the hospital door now. It needs guarding more than a grave does.",
     "Ask the ronin to stand watch at the door.", (7, 17)),
)
FLAGS = {f"G199{i}": f"The fever road: Bless escort for {p[3]}" for i, p in enumerate(PATIENTS)}
FLAGS["G1994"] = "The fever road: argued with the charcoal-burner on the way"
MARKER = """    local patient = this.wardPatient(cur, pid);
    if(patient == 1) return ["M290", 5.0, 8.0];
    if(patient == 2) return ["M290", 9.0, 8.0];
    if(patient == 3) return ["M290", 12.0, 8.0];
    if(patient == 4) return ["M290", 3.5, 8.5];
    if( pid == "P104" && (cur == "M289" || cur == "M290" || cur == "M291")){
        local v = ::rpgvar;
        if(v["G651"] && !v["G660"] && (v["G1227"]==78 || v["G1227"]==81)){
            if(v["G650"]>=5) return ["M289", 14.5, 10.0];
            if(cur=="M290" && !v["G681"]) return ["M290", 7.5, 8.5];
            local villages=[["G652",21.],["G653",27.],["G654",59.],["G655",65.],["G658",71.]];
            local ferry=[["G682",26.],["G657",45.],["G659",51.]];
            foreach(area in (cur=="M291" ? ["M291","M289"] : ["M289","M291"])){
                foreach(stop in (area=="M291" ? ferry : villages)){
                    if(!v[stop[0]]) return [area, stop[1], 11.5];
                }
            }
        }
    }"""


def pending(i):
    return [flag(f"G199{i}"), flag(PATIENTS[i][4], False)]


def finish(done):
    return [msg("At the temple hospital, they rest."), setv(done),
            dict(cmd="cmd_compute", **flag("G650", 1, "+=")),
            dict(cmd="cmd_if", reqs=[flag("G650", 5)], cmdblocks=[[
                msg("Five of the sick are eased. The Council must hear what is spreading. Objective: back to "
                    "Kyuden Isawa to report (the north road)."), dict(setv("G1227", 81), desc="RT objective")]])]


def bless(source, i):
    # Keep the costed Hand of Jurojin, Remedy and Inner Peace branches intact.
    chosen = f"G199{i}"
    if all(flag(chosen, False) in (p["reqs"] or []) for p in source["page"]):
        return
    if len(source["page"]) != 3:
        raise ValueError(f"Review treatment variants for {chosen}")
    for p in source["page"][:2]:
        select = p["cmdblock"][1]
        options = [b for j, b in enumerate(select["cmdblocks"]) if select[f"text{j}"].startswith("Bless (")]
        result = finish(PATIENTS[i][4])
        before_objectives = deepcopy(result)
        before_objectives[-1]["cmdblocks"][0].pop()
        if len(options) != 1 or options[0][1:] not in (result, before_objectives):
            raise ValueError(f"Review the hospital outcome for {chosen}")
        options[0][1:] = [code('::Rokugan.sceneAction(0, "rei");'), wait(520),
                          code('::Rokugan.sceneAction(0, "stand");'), setv(chosen)]
    for p in source["page"]:
        p["reqs"] = (p["reqs"] or []) + [flag(chosen, False)]


def add(ev, node):
    key = "#" + node["name"].split("-")[-1] + "#"
    if ev.setdefault(key, node) != node:
        raise ValueError("Review the fever road slot " + key)


def apply(maps, gvars):
    # The healer's scroll and the optional rest have priority over talk
    # targets. Keep each contact on its own mat, out of the adjacent bed.
    for key in ("#4#", "#5#"):
        check = maps["M290"]["event"][key]
        if check["mdlid"] != "CE000" or check["page"][0]["trigger"] != 1:
            raise ValueError(f"Check the existing ward mats at {key}")
        check["mdl"]["r"][3] = .25
        check["mdl"]["r"][5] = .45
    # EP588 stands between the player and the old scroll volume. Her body
    # can occlude the reach ray and redirect Talk to a distant patient.
    # Let the healer herself answer until the empty mat replaces her.
    ward = maps["M290"]["event"]
    healer, mat = ward["#3#"], ward["#4#"]
    if healer["mdlid"] != "EP588" or healer["reqs0"] != [flag("G681", False)]:
        raise ValueError("Check the dying healer before moving the scroll")
    if len(mat["page"]) == 3:
        handoff = mat["page"].pop(1)
        if handoff["reqs"] != healer["reqs0"] or healer["page"][0]["cmdblock"]:
            raise ValueError("Check the dying healer's scroll page")
        healer["page"] = [handoff]
        mat["reqs0"] = [flag("G681")]
    if not healer["page"][0]["cmdblock"] or mat["reqs0"] != [flag("G681")]:
        raise ValueError("Missing the dying healer's handoff")
    for key, name in FLAGS.items():
        data = dict(defval=False, name=name, type=1)
        if gvars.setdefault(key, data) != data:
            raise ValueError("Hospital flag already used: " + key)
    for i, (mid, eid, mdl, who, done, repeat, label, pos) in enumerate(PATIENTS):
        road = maps[mid]["event"]
        source = road[f"#{eid}#"]
        if i == 0 and source["mdlid"] == mdl:
            # The raw chapter's short name is expanded to another character
            # before the final speaker pass. Keep the child's existing voice.
            for pg in source["page"]:
                opening = pg["cmdblock"][0]
                if opening.get("name") == "Kitsune Hana":
                    opening["name"] = who
        if who == "Charcoal-burner":
            for pg in source["page"]:
                opening = pg["cmdblock"][0]
                if opening.get("name") == who:
                    opening["emo"] = BURNER_EMOTIONS[opening["text"]]
        if source["mdlid"] != mdl or source["page"][-1]["cmdblock"] != [msg(repeat, who)]:
            raise ValueError(f"Check the patient at {mid} #{eid}")
        bless(source, i)
        if done == "G657":
            # The party can contain the Lion rider with the same model.
            # Retain the engine's original alternate event in that state.
            proxies = [e for e in road.values() if e.get("pos") == source["pos"]
                       and e.get("mdlid") == "CE000" and flag("G1348") in (e.get("reqs0") or [])]
            if not proxies and flag("G1348", False) in (source.get("reqs0") or []):
                # party_npc_pass precedes objective_pass on a fresh road.
                # It cannot see the G1227 write in a raw chapter script yet.
                twin = deepcopy(source)
                twin.update(name="*custom-121", mdlid="CE000")
                for requirements in [twin["reqs0"], *(p["reqs"] for p in twin["page"])]:
                    for req in requirements:
                        if req.get("lvar") == "G1348":
                            req["rvar"] = True
                add(road, twin)
                proxies.append(twin)
            if len(proxies) != 1:
                raise ValueError("Review the Lion rider party variant")
            bless(proxies[0], i)
        if i:
            for out in ("M288", "M289", "M291"):
                if out == "M288" and out not in maps:
                    continue  # A partial rebuild can omit Kyuden Isawa.
                req = pending(i)
                if i == 2:
                    req.append(flag("G1348", False))
                pg = page([], req, 0)
                pg["moveaction"] = "rt_follow"
                escort = event(200+i, [155 if out == "M288" else 89, 4, 20, 2], [pg], mdl)
                escort.update(moveaction="rt_follow", gap=1.55+i*.95, lead=None, spawndist=5)
                add(maps[out]["event"], escort)
        x, z = pos
        ward = maps["M290"]["event"]
        for proxy in ([False, True] if i == 2 else [False]):
            party = [flag("G1348", proxy)] if i == 2 else []
            n = 200+i+(20 if proxy else 0)
            admit = [code('::Rokugan.sceneAction(0, "rei");'), wait(450)]
            if i == 0:
                admit.extend([code("::rpgstage.rtWard.layDown = 0.;"), wait(850)])
            if i and not proxy:
                admit += [code(f'::Rokugan.sceneAction({n}, "rei");'), wait(580)]
                if i in (1, 2):
                    admit.extend([code(f'::Rokugan.sceneWalk({n}, {x/2}, {z/2}, .75);'), wait(820)])
            rest, admitted, count, report = finish(done)
            admit += [code('::Rokugan.sceneAction(0, "stand");'), admitted, count, wait(520), rest, report]
            accepting = page([choice(label, admit)], pending(i)+party)
            arrived = page([msg(repeat, who)], [flag(f"G199{i}"), flag(done)] + deepcopy(party))
            approach = [[10, 2, 16, 2], [18, 2, 16, 2], [24, 2, 16, 2], [7, 2, 17, 2]][i]
            add(ward, event(n, approach, [accepting], "CE000" if proxy or not i else mdl))
            add(ward, event(n+10, [x, 2, z, 2], [arrived], "CE000" if proxy else mdl))
    # A second exchange along the road. The way to the hospital stays open
    # even for a player who skirts the trigger or comes from another village.
    dispute = event(205, [104, 4, 20, 2], [page([
        msg("I told you to take a child. I can walk.", "Charcoal-burner"),
        msg("Good. Walk with me.", "Isawa Haruki"), setv("G1994")],
        pending(1)+[flag("G1994", False)], 5)])
    dispute["mdl"]["r"] = [0, 1., 0, 1.3, 3., 2.5]
    add(maps["M289"]["event"], dispute)
