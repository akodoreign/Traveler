"""Mitsue's six disguise quests, played in the real game by the test player: she asks each seamstress, comes back too
early, visits every stop (there must be a walking route from the map's entrance), and has each disguise made. Also: the
roads from her castle town reach every place in the quests.   python -E -X utf8 tools/test_seamstresses.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import playbot  # noqa: E402
import seamstresses as sm  # noqa: E402

BOT = os.path.join(playbot.TOOL, "tmp", "bot")
ENTRANCE = {"M639": (74, 6), "M640": (74, 6), "M584": (74, 6), "M586": (74, 6), "M641": (74, 65), "M643": (74, 65),
            "M644": (74, 65), "M357": (114, 20), "M385": (36, 6)}
GATES = ["G861", "G853", "G854", "G856", "G881", "G909", "G926", "G927", "G936", "G945", "G946", "G948"]   # her story's doors
lines, want, count = [], [], 0


def ev(code):
    global count
    count += 1
    with open(os.path.join(BOT, "seam%03d.sk" % count), "w", encoding="utf-8") as f:
        f.write(code)
    lines.append("evalf tmp/bot/seam%03d.sk" % count)


def say(what, code, expect):
    """Log WHAT and the value of CODE; it must be EXPECT."""
    want.append("SEAM %s = %s" % (what, expect))
    ev('::Rokugan.seamSync(); printf( "[RT] BOT SEAM %s = %%S\\n", "" .. (%s));' % (what, code))


def answer(*picks):
    ev("::Rokugan.rtq = [%s]; ::Rokugan.rtqi = 0;" % ",".join(map(str, picks)))


def talk(x, z):
    lines.extend(["talkto %d %d" % (x, z), "wait 700"])


def at(who):
    lines.append("warp %s %d %d" % (who["map"], who["pos"][0], who["pos"][2] - 3))


def main():
    os.makedirs(BOT, exist_ok=True)
    marker = "::Rokugan.qmState( [[[\"%s\"], \"%s\", \"%s\"]])"
    for who in sm.PEOPLE:                                                   # asked, then too early
        at(who)
        for i, r in enumerate(who["roles"]):
            f = sm.FLAGS[r]
            ev('::rpgstat.addItem( RPGObject.create( "%s"));' % sm.ROLES[r][0])
            say(r + " offered", '::Rokugan.seamState( "%s") .. " " .. ' % r + marker % (f[0], f[1], f[3]), "2 1")
            answer(i, 0)
            talk(who["pos"][0], who["pos"][2])
            say(r + " taken", '::Rokugan.seamState( "%s") .. " " .. ' % r + marker % (f[0], f[1], f[3]), "3 2")
            answer(i)
            talk(who["pos"][0], who["pos"][2])
            say(r + " early", '::Rokugan.seamState( "%s")' % r, "3")
    for st in sm.STOPS:                                                     # every person and find
        x, _, z, _ = st["pos"]
        ex, ez = ENTRANCE[st["map"]]
        lines.append("warp %s %d %d" % (st["map"], ex, ez))
        name = "%s %s" % (st["map"], st["name"] or "find")
        say(name + " route", '::Rokugan.navPath( %.1f, %.1f, %.1f, %.1f) ? "yes" : "none"' % (
            ex / 2, ez / 2, x / 2 + .25, z / 2 + 1.25), "yes")
        lines.append("warp %s %d %d" % (st["map"], x, z + 2))
        for role, n in st["gives"]:
            _, item, num, _, _, _, _, _ = sm.QUESTS[role][1][n]
            talk(x, z)
            say("%s %s" % (role, item), '::rpgstat.countItems( "%s", false) .. " " .. !!::rpgvar["%s"]' % (
                item, sm.FOUND[role, n]), "%d true" % num)
        if st["name"]:                                                      # nothing twice
            talk(x, z)
            say(name + " again", " + ".join('::rpgstat.countItems( "%s", false)' % sm.QUESTS[r][1][n][1]
                                            for r, n in st["gives"]), len(st["gives"]))
    for who in sm.PEOPLE:                                                   # the foes' loot, then the sewing
        at(who)
        for i, r in enumerate(who["roles"]):
            stops = sm.QUESTS[r][1]
            for st in stops:
                if st[0] == sm.LOOT:
                    ev('::rpgstat.addItemID( "%s", %d);' % (st[1], st[2]))
            say(r + " ready", '::Rokugan.seamState( "%s")' % r, "4")
            answer(i, 0)
            talk(who["pos"][0], who["pos"][2])
            say(r + " made", '::Rokugan.seamState( "%s") .. " " .. ::Rokugan.seamOwns( "%s") .. " " .. (%s)' % (
                r, sm.ROLES[r][1], " + ".join('::rpgstat.countItems( "%s", false)' % st[1] for st in stops)), "5 true 0")
    ev("foreach( f in [%s]) ::rpgvar[f] = true;" % ",".join('"%s"' % f for f in GATES))
    maps = sorted({st[3] for q in sm.QUESTS.values() for st in q[1]} | {w["map"] for w in sm.PEOPLE})
    say("roads", '(@(){ local d = ::Rokugan.journalWalkable( "M347"), out = "open"; foreach( m in [%s]) if( !(m in d)) out = out'
                 ' .. " no " .. m; return out; })()' % ",".join('"%s"' % m for m in maps), "open")
    _, late = playbot.launch("seam", "M952", 16, 10, lines, "G000", "20", "", "", 420.0, quiet=True, lead="P105")
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_art", "preview", "bot", "seam", "log.txt")
    log = open(path, errors="replace").read()
    got = {ln.split("SEAM ")[1].split(" = ")[0]: ln.split(" = ")[1].strip() for ln in log.splitlines() if "BOT SEAM " in ln}
    wrong = [w for w in want if got.get(w[5:].split(" = ")[0]) != w.split(" = ")[1]]
    bad = log.count("Exception in") + sum('evalf' in ln and ' threw ' in ln for ln in log.splitlines())
    print("%d of %d checks right, %d script errors%s" % (len(want) - len(wrong), len(want), bad, ", TIMED OUT" if late else ""))
    for w in wrong:
        print("  wanted", w[5:], "| got", got.get(w[5:].split(" = ")[0]))
    return 1 if wrong or bad or late else 0


if __name__ == "__main__":
    sys.exit(main())
