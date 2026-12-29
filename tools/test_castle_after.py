"""Kyuden Hida after Crab chapter 4 (tools/castle_after.py), played from a real save made after it: in by the summer town's castle
door, out again, in again; the odd job "Kaiu Survey Seal" from start to end; then a look at every map of the castle.
python tools/test_castle_after.py SAVE.bin [--secs 230] [--job] [--tour]"""
import json, os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engine_lock  # noqa: E402
import playbot  # noqa: E402
TOOL = playbot.TOOL
SLOT = "91"
secs = float(sys.argv[sys.argv.index("--secs") + 1]) if "--secs" in sys.argv else 230.0
mp = json.load(open(os.path.join(TOOL, "project", "data", "map.json"), encoding="utf-8"))


def sets(flag):
    """(map, x, z) of the event that sets this flag."""
    for m, v in mp.items():
        for e in (v.get("event") or {}).values() if isinstance(v, dict) else ():
            if '"lvar": "%s", "op": "=", "rvar": true' % flag in json.dumps(e):
                return m, e["pos"][0], e["pos"][2]


def at(flag):
    m, x, z = sets(flag)
    return ["warp %s %d %d" % (m, x, z - 5), "wait 1200", "answer 0", "talkto %d %d" % (x, z), "until %s 15000" % flag, "wait 1200"]


steps = ["wait 14000", "until G286 20000", "warp M151 80 40", "wait 1500", "vars G286 G1644 G271", "shot gate", "goto 80 50 12000", "untilmap M500 12000",
         "wait 1500", "shot in", "warp M500 74 12", "wait 800", "goto 74 0 15000", "untilmap M151 15000", "wait 1200", "pos", "shot out", "warp M151 80 42", "wait 800", "goto 80 50 12000", "untilmap M500 12000", "wait 800"]
for f in ("G1400", "G1401", "G1402") if "--job" in sys.argv else ():
    steps += at(f)
steps += ["vars G1400 G1401 G1402"]
for m in ["M%d" % i for i in list(range(501, 505)) + list(range(535, 543))] if "--tour" in sys.argv else []:
    v = mp[m]
    steps += ["warp %s %d %d" % (m, v["size"][0] // 2 if isinstance(v.get("size"), list) else 74, 10), "wait 1500", "shot %s" % m]
name = "castle_after"
out = os.path.join(HERE, "..", "_art", "preview", "bot", name)
os.makedirs(out, exist_ok=True)
save = os.path.join(TOOL, "savedata", "save0%s.bin" % SLOT)
assert not os.path.exists(save), save
shutil.copyfile(sys.argv[1], save)
log = os.path.join(out, "log.txt")
engine_lock.wait_free()
args = [os.path.join(TOOL, "rpgcobo.exe"), "-testplay", "-map", "M151", playbot.start_pos("M151", 80, 40), "-rtfast", "-rtauto", "-rtloadsave", SLOT,
        "-rt", "bot " + "|".join(s.replace("shot ", "shot %s_" % name).replace(" ", ",") for s in steps) + ";choice 0"]
try:
    with open(log, "w") as lf:
        proc = engine_lock.launch(args, cwd=TOOL, stdout=lf, stderr=subprocess.STDOUT)
    t0 = time.time()
    while time.time() - t0 < secs and proc.poll() is None:
        time.sleep(1)
        if "[RT] BOT finished" in open(log, errors="replace").read():
            break
    engine_lock.stop(proc)
finally:
    os.remove(save)
playbot.convert_shots(name, out)
for ln in open(log, errors="replace").read().replace("\0", "").splitlines():
    if re.search(r"LOADSAVE|BOT (MAP|var|until|talkto|goto|pos|finished|step.*(gave|time))|MSG|siege check|xception|ERROR|timeout|gave up", ln):
        print(ln[max(0, ln.find("[RT]")):][:150])
