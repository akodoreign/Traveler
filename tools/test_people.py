"""Play the "help three people" quests of one road in the game (tools/people_quests.py): ask, walk to the place, fight, come
back, three times over.   python tools/test_people.py P100 [--lv 8] [--secs 150] [--shots] [--late]
--late: with the next chapter begun already (an early step into its first map)."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import playbot  # noqa: E402
import people_quests as pq  # noqa: E402
from people_quests_data import ROADS  # noqa: E402
pid = sys.argv[1]
EXTRA = {"P100": ["G040", "G041", "G042", "G043", "G044", "G045"]}          # (story scenes long past by then)
opt = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
r = [x["pid"] for x in ROADS].index(pid); road = ROADS[r]
mp = json.load(open(os.path.join(pq.PROJ, "data", "map.json"), encoding="utf-8"))
opened = "G%d" % (pq.FIRST_OPEN + r)
steps, first = ["wait 1500"], None
for k, q in enumerate(road["quests"]):
    taken, hunted, done = pq.flags_of(r, k)
    mid, at = q["giver"]
    pos = mp[mid]["event"][at]["pos"] if isinstance(at, str) else at
    first = first or (mid, pos)
    hm, h = q["hunt"]
    talk = ["warp %s %d %d" % (mid, pos[0], pos[2] - 4 if pos[2] > 30 or mid == "M130" else pos[2] + 4), "wait 900"]
    steps += talk + (["shot ask%d" % k] if "--shots" in sys.argv else []) + ["answer 0", "talkto %d %d" % (pos[0], pos[2]), "until %s 12000" % taken,
                     "warp %s %d %d" % (hm, h[0] - 9, h[2]), "wait 900"] + (["shot hunt%d" % k] if "--shots" in sys.argv else []) + [
        "goto %d %d 9000" % (h[0], h[2]), "until %s 60000" % hunted] + talk + ["talkto %d %d" % (pos[0], pos[2]), "until %s 12000" % done, "wait 1500"]
steps += ["vars " + " ".join([f for k in range(3) for f in pq.flags_of(r, k)] + [opened]), "shot end"]
print(pid, len(steps), "steps")
name = "people_" + pid
playbot.launch(name, first[0], first[1][0], first[1][2] + 4, steps, vars_=",".join([road["start"]] + ([road["end"], opened] if "--late" in sys.argv else []) + EXTRA.get(pid, [])), choice="0", lv=opt("--lv", "8"), lead=pid,
               party=opt("--party", "P132"), secs=float(opt("--secs", "170")), quiet=True)
log = open(os.path.join(HERE, "..", "_art", "preview", "bot", name, "log.txt"), errors="replace").read()
for ln in log.splitlines():
    if re.search(r"people:|too strong|BOT var|xception|ERROR|\[RT\] battle|gave up|TIMEOUT|timeout|not reached|LOST|defeat|game over", ln, re.I):
        if not re.search(r"id=16|sharedstat|BOT step", ln):
            print(ln[ln.find("[RT]"):][:170])
