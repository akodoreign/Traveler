"""Bring Back Maps. Post-clear, independent of the regional and maze unlocks."""
from copy import deepcopy

from kudo_staging import choice, code, either, event, flag, msg, page, setv, wait
from postgame_maps_lines import CHOICES, LINES, MOODS


TAG = "bring_back_maps"
STEP, CORD, ASKED, PAID = ("G1691", "G1692", "G1693", "G1694")
SEARCH, PAUSE, RETURN, SURVEY, CHART = range(1, 6)
SCOUT = "EP659"
ORIGINAL = "Nobody's gone this deep since the Hiruma lost their castle. Bring back maps. Bring back yourselves."
# The same guard speaks before and after the travelers find Shiro Hiruma.
GREETING = "Fifteen generations since we lost Shiro Hiruma. Bring back maps. Bring back yourselves."


def speech(key):
    turns = []
    assert len(LINES[key]) == len(MOODS[key])
    for (who, text), mood in zip(LINES[key], MOODS[key]):
        row = msg(text, who)
        if mood:
            row["emo"] = mood
        turns.append(row)
    return turns


def beat(key, ms):
    return [code(f'::Rokugan.fallenBeat("{key}");'), wait(ms)]


def prompt(key, *options):
    names = CHOICES[key]
    assert len(names) == len(options)
    row = choice(names[0], options[0], names[1], options[1])
    for i in range(2, len(names)):
        row["text%d" % i] = names[i]
        row["cmdblocks"].append(options[i])
    return row


def check(rows, n, pos, model, needs, body, label):
    # selectPage can disregard reqs0. Each interaction is gated at all three levels.
    req = [flag("G1207"), *needs]
    p = page([either(deepcopy(req), body)], deepcopy(req))
    p["searchtext"] = label
    e = event(n, pos, [p], model)
    e.update(reqs0=req, spawndist=5, memo=TAG)
    rows[f"#{n}#"] = e


def stage(n):
    return [setv(STEP, n), code("::Rokugan.fallenHint();")]


def offer():
    return [either([flag(ASKED)], speech("offer_repeat"),
            [msg(GREETING), *beat("ask", 790), *speech("offer"), setv(ASKED)]),
            prompt("offer", [*beat("point", 1380), *speech("accept"),
                              either([flag("G1244", 0)], [setv("G1244", 17)]), *stage(SEARCH)],
                   speech("decline"))]


def report(chart):
    rows = speech("home_survey" if chart else "home_direct")
    pay = 5000 if chart else 3000
    return [*beat("arrive", 1640), rows[0], *beat("hand" if chart else "borrow", 1820),
            rows[1], *beat("route" if chart else "strike", 2030), rows[2],
            *beat("relief", 1260), rows[3],
            either([flag(PAID, False)], [setv(PAID), dict(cmd="cmd_moneyop", op=0, amount=pay),
                either([flag("G1244", 17)], [setv("G1244", 0)]),
                code(f'::Rokugan.hudNotice("Bring Back Maps complete. {pay:,} zeni.",6300);')])]


def guard(rows):
    old = rows["#3#"]
    if old.get("msg") not in (ORIGINAL, GREETING) or old["mdlid"] != "EP347" or old["pos"] != [56, 3, 19, 2]:
        raise ValueError("Check wall watch")
    return old


def refresh_greeting(rows):
    """Update the two existing greetings without rebuilding the expedition."""
    def greetings(block):
        for c in block:
            if c["cmd"] == "cmd_showmsg" and not c["name"] and c["text"] in (ORIGINAL, GREETING):
                yield c
            for child in c.get("cmdblocks", []):
                yield from greetings(child)

    line, = greetings(rows["#81#"]["page"][0]["cmdblock"])
    guard(rows)["msg"] = GREETING
    line["text"] = GREETING


def wall(rows):
    old = guard(rows)
    old["msg"] = GREETING
    old["reqs0"] = [flag("G1207", False)]
    turn = [*speech("turn_back"), prompt("turn_back", stage(RETURN), speech("survey_reminder"))]
    check(rows, 80, [59.15, 3, 18.15, 2], SCOUT, [flag(STEP, RETURN, ">=")], [
        either([flag(PAID)], speech("post_reward"), [
            either([flag(STEP, SURVEY)], deepcopy(turn), [
                either([flag(STEP, CHART)], speech("scout_survey"), speech("scout_direct"))])])],
        "Hiruma pathfinder")
    jobs = [
        either([flag(STEP, SURVEY)], turn),
        either([flag(STEP, RETURN)], report(False)),
        either([flag(STEP, CHART)], report(True)),
    ]
    check(rows, 81, list(old["pos"]), "EP347", [], [
        either([flag(PAID)], speech("done"), [
            either([flag(STEP, 0)], offer(), [
                either([flag(STEP, RETURN, "<")],
                       [either([flag(STEP, PAUSE)], speech("reminder_found"), speech("reminder")),
                        code("::Rokugan.fallenHint();")], jobs)])])],
        "Shinomen gate guard")


def road(rows):
    ask = [either([flag(STEP, PAUSE)], speech("found_repeat"),
                  [*beat("seep", 1530), *speech("found")]),
           prompt("found",
                  [*speech("direct"), *beat("join", 1570), *stage(RETURN)],
                  [*speech("survey"), *beat("join", 1570), *stage(SURVEY)],
                  [*speech("pause"), *stage(PAUSE)])]
    check(rows, 78, [61.2, 4, 17.85, 2], SCOUT,
          [flag(PAID, False), flag(STEP, SEARCH, ">="), flag(STEP, PAUSE, "<=")], ask,
          "Hiruma pathfinder")
    a,b = speech("crossing")
    check(rows, 79, [77.4, 4, 20.25, 2], "CE000",
          [flag(PAID, False), flag(STEP, SURVEY)],
          [*beat("view", 1980), a, *beat("unroll", 1390), b, *beat("draw", 2750), *stage(CHART)],
          "Survey the crossing")
    check(rows, 80, [52.28, 4, 17.38, 2], "CE000",
          [flag(PAID, False), flag(STEP, SEARCH)],
          [*beat("cord", 1220), *speech("cord"), setv(CORD), code("::Rokugan.fallenHint();")],
          "Blue cord")


def apply(maps, gvars):
    for var, label in ((STEP, "Fallen road expedition"), (CORD, "Found blue cord"),
                       (ASKED, "Heard the gate guard"), (PAID, "Bring Back Maps complete")):
        row = dict(name=label, type=2 if var == STEP else 1, defval=0 if var == STEP else False)
        if gvars.setdefault(var, row) != row:
            raise ValueError("Check " + var)
    for mid, fn, ids in (("M457", wall, (80, 81)), ("M458", road, (78, 79, 80))):
        rows = maps[mid]["event"]
        taken = [rows[f"#{n}#"] for n in ids if f"#{n}#" in rows]
        if not taken:
            fn(rows)
        elif len(taken) != len(ids) or any(x.get("memo") != TAG for x in taken):
            raise ValueError("Occupied or incomplete Bring Back Maps events in " + mid)
        elif mid == "M457":
            refresh_greeting(rows)
