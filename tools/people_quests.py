"""Help for the people of a road (user 2026-12-23: "difficulty is probably fine, she just don't need to be there till she
levels up. add some more quests and give her one of those help the people quests as main ... should be a do 3 quests for
people in the area"). Between two chapters whose levels lie far apart the main objective is to help three people near by,
one after the other, against foes that fit; each time the party learns up to four levels (caps 12, 15, 18).

apply(mp) edits the built maps, and can be run again at any time; main() also writes the flags and RokuganPeopleData.sk
(read by RokuganPeople.sk). A closed road that waits for the three is moved to their flag (gate).
    python -E -X utf8 tools/people_quests.py"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from people_quests_data import ROADS  # noqa: E402
import pup_den  # noqa: E402
from seamstresses import bare, event, patch  # noqa: E402

PROJ = os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project")
FIRST_OPEN, FIRST_FLAG, FIRST_ID = 2511, 2520, 300
CAPS, ZENI, ENOUGH = (12, 15, 18), (300, 500, 800), 16


def flags_of(r, k):
    n = FIRST_FLAG + 9 * r + 3 * k
    return tuple("G%d" % (n + i) for i in range(3))                        # taken, hunted, done


def req(f, v=True):
    return {"lvar": f, "op": "==", "rvar": v}


def pg(block, reqs, trigger=2):
    return {"ani": {"id": "stand"}, "cmdblock": block, "memo": "people", "moveaction": "stop", "movespd": 4,
            "pararun": False, "reqs": reqs, "standani": None, "trigger": trigger}


def old_talk(g, pages):
    """What somebody said before the quest, as commands: the last page whose conditions hold, like the engine picks it."""
    out = copy.deepcopy(pages[0]["cmdblock"])
    for p in pages[1:]:
        out = [g.if_(copy.deepcopy(p["reqs"]), copy.deepcopy(p["cmdblock"]), out)]
    return out


NAMES = ("Hana", "Goro", "Isao", "Kenta", "Ume")                        # ("Widow Hana", but "the fishwife")


def title_name(who):
    own = who in ("Gonbei", "Tk'ria", "Akari") or any(n in who.split() for n in NAMES)
    return who if own else "the " + who.lower()


def line_for_party(g, q, part):
    def say(text):
        return g.narrate(text) if part == "found" else g.say(q["who"], text)

    original = say(q[part])
    visitor = q.get("eaves", {}).get(part)
    if visitor:
        return g.if_([req("G1321")], [original], [say(visitor)])
    return original


def quest_pages(g, r, road, k, q, old=None):
    """first: a flag of the story that this person's older talk sets - that talk comes before the quest if it has not been held.
    keep: the older talk (a shop, a hint) stays within reach while the quest runs, and afterwards."""
    taken, hunted, done = flags_of(r, k)
    #   (2026-12-24, the user: yes to "keep the three help quests available after the next chapter begins": they ask until all
    #   three are done. Until then an early step into the next chapter's first map closed them for good.)
    before = [req(road["start"])] + ([req(flags_of(r, k - 1)[2])] if k else [])
    who = q["who"]
    end = [g.narrate(road["last"])] if k == 2 else []
    take = [g.setf(taken), g.setf("G1244", 0), g.narrate(q["go"])]
    if q.get("eaves", {}).get("slot") in ("#156#", "#157#", "#158#"):
        take.append(g.script("::rpgstage.searchpush = 0;"))
    if q.get("eaves", {}).get("slot") in ("#157#", "#158#"):
        # The handover must end before the next Check can ask for the closing joke.
        end.append(g.script("::rpgstage.searchpush = 0;"))
    claim = [g.say(who, q["thanks"])]
    if q.get("eaves", {}).get("pat"):
        claim[:0] = [g.script('W = ("widowPat" in ::Rokugan) && ::Rokugan.widowPat();'),
                     g.if_([req("W")], [{"cmd": "cmd_wait", "time": 1840}])]
    return [
        pg(([g.if_([req(q["first"], False)], copy.deepcopy(old[0]["cmdblock"]))] if q.get("first") else []) +
           [g.narrate("Help for %s: %s" % (title_name(who), q["title"])),
            g.narrate(q["pre"]), line_for_party(g, q, "offer"),
            g.choices(("\"I'll go.\"", take), ("\"Not yet.\"", []))],
           before + [req(taken, False)]),
        pg([g.say(who, q["remind"])] + (old_talk(g, old) if q.get("keep") else []), [req(taken), req(hunted, False)]),
        pg(claim + [g.setf(done), {"cmd": "cmd_itemop", "itemid": "N000", "op": 0, "num": ZENI[k], "LV": 1},
            g.narrate("Got %d zeni." % ZENI[k])] + g.got("I001", "Healing Herb", 2) +
           (g.got(*q["bonus"]) if q.get("bonus") else []) +
           [g.script("::Rokugan.peopleExp( %d);" % CAPS[k]), g.narrate("${::Rokugan.lastExpText(0)}")] + end,
           [req(hunted), req(done, False)])] + (
        [] if q.get("keep") or q.get("gone") else [pg([g.say(who, q["after"])], [req(done)])])


def new_key(ev):
    return "#%d#" % (max(int(k.strip("#")) for k in ev if k.strip("#").isdigit()) + 1)


def apply(mp, g=None):
    if g is None:
        import gen_maps as g
    # The Lion's three staged requests have split interactions, stable event IDs
    # and additional residents after their original slots. A generic rebuild
    # would delete the graded encounters and move the addresses in old saves.
    staged_lion = "lionBeat" in str(mp["M241"]["event"].get("#140#"))
    staged_kamatori = "kamatoriBeat" in str(mp["M252"]["event"].get("#141#"))
    staged_hens = "fortyHens(" in str(mp["M104"]["event"].get("#94#"))
    shared_hunts = {}
    for mid in mp:                                                          # an earlier run's work comes off first
        ev = mp[mid].get("event") or {}
        for k in [k for k, e in ev.items() if e.get("memo") == "people"]:
            if staged_kamatori and mid in ("M251","M252") and "kamatoriBeat" in str(ev[k]): continue
            # Later residents follow the quarry hunt. Its address belongs to saved games.
            if mid == "M104" and k == "#94#" and ev[k].get("reqs0") == [req("G2520"), req("G2521", False)]:
                shared_hunts["G2520"] = k
            # The umbrella hunt precedes Seigen's two encounters on the same road.
            if mid == "M201" and k == "#85#" and ev[k].get("reqs0") == [req("G2532"), req("G2533", False)]:
                shared_hunts["G2532"] = k
            if staged_lion and mid in ("M241", "M250", "M251"):
                if "lionBeat" in str(ev[k]): continue
                # Phoenix uses the same road. Keep its three hunt slots below
                # the new procession instead of allocating them again at the end.
                if mid == "M251": shared_hunts[ev[k]["reqs0"][0]["lvar"]] = k
            del ev[k]
        for e in ev.values():
            if staged_kamatori and e.get("memo") == "people" and "kamatoriBeat" in str(e): continue
            if staged_lion and e.get("memo") == "people" and "lionBeat" in str(e): continue
            if isinstance(e.get("page"), list) and any(p.get("memo") == "people" for p in e["page"]):
                e["page"] = [p for p in e["page"] if p.get("memo") != "people"]
    for r, road in enumerate(ROADS):
        for k, q in enumerate(road["quests"]):
            if staged_kamatori and q["giver"][0] == "M252": continue
            if staged_lion and q["giver"][0] == "M241": continue
            taken, hunted, _ = flags_of(r, k)
            mid, at = q["giver"]
            ev = mp[mid]["event"]
            pages = bare(quest_pages(g, r, road, k, q, ev[at]["page"] if isinstance(at, str) else None))
            if isinstance(at, str):                                         # somebody who lives there already
                e = ev[at]
                assert '"name": %s' % json.dumps(q["who"]) in json.dumps(e), (mid, at, q["who"])
                e["page"] = e["page"] + pages
            else:
                # M202 has later additions through #163. Reuse the three original giver IDs.
                key = q.get("eaves", {}).get("slot") or new_key(ev)
                if key in ev:
                    raise ValueError(f"Check the existing resident at {mid} {key}")
                e = event(g, key, q["mdl"], list(at), "people", bare([line_for_party(g, q, "idle")]), [req(road["start"])])
                e["memo"] = "people"
                e["page"] += pages
                ev[key] = e
            hmid, hat = q["hunt"]
            fight = [g.narrate(q["find"]), g.battle(*q["fight"]),
                     g.if_([{"lvar": "RESULT", "op": "==", "rvar": 1}], [line_for_party(g, q, "found"), g.setf(hunted)])]
            key = shared_hunts.get(taken) or new_key(mp[hmid]["event"])
            e = event(g, key, "CE000", list(hat), "people", bare(fight), [req(taken), req(hunted, False)])
            e["memo"] = "people"
            e["page"][0]["trigger"] = 5                                      # walked into
            e["mdl"] = {"r": [0, 1.0, 0, 3.5, 3.5, 3.5]}
            e["rt_glint"] = True
            mp[hmid]["event"][key] = e
        gate = road.get("gate")
        if gate:
            opened = "G%d" % (FIRST_OPEN + r)
            for e in mp[gate["map"]]["event"].values():
                mine = (e.get("role") == "portal" and (e.get("dest") or {}).get("mapid") == gate["to"]) or (
                    e.get("memo") == "barricade" and any(x["lvar"] in (gate["flag"], opened) for x in e.get("reqs0") or []))
                if mine:
                    for x in e["reqs0"]:
                        x["lvar"] = opened if x["lvar"] == gate["flag"] else x["lvar"]
                    if e.get("memo") == "barricade":
                        e["page"].append(pg(bare([g.say(gate["guard"], gate["says"])]), [req(road["start"])]))
    pup_den.apply(mp)
    if staged_hens:
        import forty_hens
        forty_hens.stage(mp)
    # This rebuild copies the monk's original conversation into the canal
    # reminder. Consume a Check once on the top-level visit that owns it.
    import cakon_monk
    cakon_monk.stage(mp)
    print("people: %d roads, %d quests" % (len(ROADS), sum(len(r["quests"]) for r in ROADS)))


def flags(data):
    pup_den.flags(data)
    for r, road in enumerate(ROADS):
        data["G%d" % (FIRST_OPEN + r)] = {"defval": False, "name": "%s: the people are helped, the road is open" % road["pid"], "type": 1}
        for k, q in enumerate(road["quests"]):
            for f, what in zip(flags_of(r, k), ("taken", "done there", "done")):
                data[f] = {"defval": False, "name": "%s helps: %s, %s" % (road["pid"], q["title"], what), "type": 1}


def write_plugin_data(mp):
    j = lambda o: json.dumps(o, ensure_ascii=False)
    out = ["//\tGenerated by tools/people_quests.py (do not edit; the words are in tools/people_quests_data.py).",
           "::Rokugan.PEOPLE <- {"]
    more = []
    for r, road in enumerate(ROADS):
        opened, rows = "G%d" % (FIRST_OPEN + r), []
        for k, q in enumerate(road["quests"]):
            taken, hunted, done = flags_of(r, k)
            mid, at = q["giver"]
            pos = mp[mid]["event"][at]["pos"] if isinstance(at, str) else at
            ask, go = [mid, pos[0] / 2.0, pos[2] / 2.0], [q["hunt"][0], q["hunt"][1][0] / 2.0, q["hunt"][1][2] / 2.0]
            rows.append("\t\t{ taken = %s, hunted = %s, done = %s, mark = %s }" % (
                j(taken), j(hunted), j(done), j([ask + [q["ask"]], go + [q["go"]], ask + [q["back"]]])))
            prev = [road["start"]] + ([flags_of(r, k - 1)[2]] if k else [])
            more.append("::Rokugan.JOURNAL_QUESTS.append( { id = %d, who = %s, title = %s, open = %s, taken = %s, hunted = %s, done = %s, "
                        "job = null, offer = %s, hunt = %s, back = %s });" % (FIRST_ID + 3 * r + k, j(road["pid"]), j(q["title"]), j(prev),
                                                                          j(taken), j(hunted), j(done), j(q["ask"]), j(q["go"]), j(q["back"])))
            more.append("::Rokugan.MK_QUEST[%d] <- %s;" % (FIRST_ID + 3 * r + k, j(ask + go)))
            more.append("if( !(%s in ::Rokugan.QM_NPC)) ::Rokugan.QM_NPC[%s] <- [];" % (j(mid), j(mid)))
            more.append("::Rokugan.QM_NPC[%s].append( %s);" % (j(mid), j([ask[1], ask[2], [[prev, taken, done]]])))
            if q.get("bust"):
                more.append("::Rokugan.bustnames[%s] <- %s;" % (j(q["who"]), j(q["bust"])))
        out.append("\t%s = { start = %s, open = %s, end = %s, enough = %d, where = %s, quests = [\n%s] }%s" % (
            road["pid"], j(road["start"]), j(opened), j(road["end"]), ENOUGH, j(road["where"]), ",\n".join(rows),
            "," if r < len(ROADS) - 1 else ""))
        if road.get("gate"):
            more.append("::Rokugan.MK_GATES[%s] <- %s;" % (j("%s>%s" % (road["gate"]["map"], road["gate"]["to"])), j([[[opened, "==", True]]])))
    open(os.path.join(PROJ, "plugin", "rokugan", "RokuganPeopleData.sk"), "w", encoding="utf-8", newline="\n").write(
        "\n".join(out + ["};"] + more) + "\n")


def road_blocks():
    """The barricade itself waits for the same flag (road_blocks.json; tools/road_blocks.py carries it too)."""
    path = os.path.join(PROJ, "resource", "native_environment", "road_blocks.json")
    raw = open(path, encoding="utf-8").read()
    data = json.loads(raw)
    for r, road in enumerate(ROADS):
        for row in data.get(road["gate"]["map"], []) if road.get("gate") else []:
            if row["flag"] == road["gate"]["flag"]:
                row["flag"] = "G%d" % (FIRST_OPEN + r)
    new = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    if json.dumps(json.loads(raw), ensure_ascii=False, separators=(",", ":")) != raw.rstrip("\n"):
        print("road_blocks.json: other layout, rewritten compactly")
    open(path, "w", encoding="utf-8", newline="").write(new + ("\n" if raw.endswith("\n") else ""))


def main():
    data = os.path.join(PROJ, "data")
    patch(os.path.join(data, "map.json"), lambda mp: (apply(mp), write_plugin_data(mp)), indent=2)
    patch(os.path.join(data, "gvar.json"), flags, indent=2)
    road_blocks()


if __name__ == "__main__":
    main()
