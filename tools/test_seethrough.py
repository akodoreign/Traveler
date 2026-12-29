"""The see-through circle: the traveler behind a house, a wall, a tree, with and without it.   python tools/test_seethrough.py [M103,M424,M101] [--off]
Pictures: _art/preview/bot/see_MAP/ ."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import playbot  # noqa: E402
maps = sys.argv[1].split(",") if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ["M103", "M424"]


#   behind (north of) something tall, in blocks (world * 2); the camera looks from the south
SPOTS = {"M103": [("pine", 87, 54), ("storehouse", 66, 49), ("stall", 115, 41)], "M424": [("snow_pine", 74, 48), ("snow_pine2", 104, 46)],
         "M101": [("watchtower", 74, 35), ("tree", 9, 24)], "M967": [("counter", 24, 17), ("south wall", 20, 6)]}


if __name__ == "__main__":
    for m in maps:
        sp = SPOTS[m]; print(m, sp); name = "see_" + m + ("_off" if "--off" in sys.argv else "")
        if "--list" in sys.argv: continue
        steps = []
        for i, (k, x, z) in enumerate(sp): steps += ["warp %s %d %d" % (m, x, z), "wait 1200", "shot %s_at%d" % (name, i)]
        kept, late = playbot.launch(name, m, sp[0][1], sp[0][2], steps, vars_="G000", lv="22", secs=120, quiet=True, extra=["nocut"] if "--off" in sys.argv else [])
        for ln in open(os.path.join(HERE, "..", "_art", "preview", "bot", name, "log.txt"), errors="replace").read().splitlines():
            if re.search(r"xception|ERROR|\.sk:\d+|technique|compile|BOT (step|MAP|STUCK)", ln) and "sharedstat" not in ln: print(ln[max(0, ln.find("[RT]")):][:160])
        print("TIMED OUT" if late else "finished")
