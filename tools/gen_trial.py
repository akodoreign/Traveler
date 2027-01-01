"""The Phoenix trial's investigation (user 2026-11-28: "Gendo helps the Traveler gather the evidence during this chapter").
Reads resource/trial/phoenix_trial.json "investigation" and places each examine spot / witness on its map while the
investigation is open (G1730 on, G1732 off: Gendo has arrived, the court not yet called). The first visit plays the
find with Gendo's Kitsuki-method lines, sets the point's flag (the court record reads it: the data's "src" lists) and
logs it (::Rokugan.trialFound); later visits give a one-line reminder.
Called from tools/gen_maps.py make() for every map: place(mid, ev, gm)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", "resource", "trial",
                                     "phoenix_trial.json"))
OPEN, CALLED = "G1730", "G1732"
_cache = {}


def data():
    if "d" not in _cache:
        _cache["d"] = json.load(open(DATA, encoding="utf-8"))
    return _cache["d"]


def points(mid):
    for loc in data()["investigation"]["locations"]:
        if loc["map"] == mid:
            for p in loc["points"]:
                yield p


def model(gm, kind):
    """A side-cast body for a witness kind in the data (falls back to a plain servant)."""
    sc, svc = gm.SC, gm.EP_SERVICE
    table = {"maid": sc.get("mitsue_maid"), "servant": sc.get("servant"), "innkeeper": svc.get("innkeeper"),
             "pilgrim": sc.get("pilgrim"), "noboru": sc.get("noboru"), "clerk": sc.get("clerk")}
    return table.get(kind) or sc.get("servant")


def lines(gm, rows):
    out = []
    for r in rows:
        sp, text = r[0], r[1]
        emo = r[2] if len(r) > 2 and r[2] else None
        out.append(gm.narrate(text) if sp == "" else gm.sayd(sp, text, emo))
    return out


def place(mid, ev, gm):
    pts = list(points(mid))
    if not pts or ev is None:
        return
    open_ = [gm.flag(OPEN), gm.flag(CALLED, False)]
    for p in pts:
        got = [gm.setf(p["flag"])] + [gm.script('::Rokugan.trialFound( "%s");' % g) for g in p["gives"]]
        names = ", ".join(p["gives"]) if p["gives"] else ""
        first = lines(gm, p["lines"]) + got + ([gm.narrate("(Added to the court record.)")] if names else [])
        again = [gm.narrate("%s. Gendo's notes on it are already in the record." % p["label"])]
        pages = [(None, [gm.narrate(p["label"] + ".")]),
                 (open_ + [gm.flag(p["flag"], False)], first),
                 (open_ + [gm.flag(p["flag"])], again)]
        if mid == "M573" and p["id"] == "consumer":
            # The inquest examines the existing archive sign. A second Check
            # would displace the Phoenix seal and the subsequent doors by one ID.
            sign = ev.ev["#9#"]
            if (sign.get("mdlid") != "CE000" or sign["pos"] != ev.pos(p["x"], p["z"])
                    or len(sign["page"]) != 2 or sign["page"][1]["reqs"] != [gm.flag("G671")]):
                raise ValueError("M573 sealed shelf does not match the archive sign")
            shelf = gm.Events(ev.m)
            number = shelf.talk(p["x"], p["z"], "CE000", pages[1:], trigger=1)
            sign["page"].extend(shelf.ev["#%d#" % number]["page"])
            continue
        if mid == "M288" and p["id"] == "clerk":
            # The inquest witness is the same clerk who handles petitions. Keep his
            # normal page outside the trial and keep hirelings at event IDs 19 and 20.
            clerk = ev.ev["#12#"]
            mdl = model(gm, "clerk")
            title = "(A Council clerk.) "
            if (clerk.get("mdlid") != mdl or clerk["pos"] != ev.pos(p["x"], p["z"])
                    or not clerk.get("msg", "").startswith(title) or clerk.get("page")):
                raise ValueError("M288 clerk does not match the petition desk")
            pages[0] = (None, [gm.sayd("Council Clerk", clerk["msg"][len(title):], "neutral")])
            desk = gm.Events(ev.m)
            number = desk.talk(p["x"], p["z"], mdl, pages)
            clerk.update(role="custom", page=desk.ev["#%d#" % number]["page"])
            continue
        if p["kind"] == "talk":
            ev.talk(p["x"], p["z"], model(gm, p.get("model", "servant")), pages, reqs=[gm.flag(OPEN)], trigger=2)
        else:
            ev.talk(p["x"], p["z"], "CE000", pages, reqs=[gm.flag(OPEN)], trigger=1)
