"""Run one M001 battle group on auto, unattended, and summarise it (rounds, outcome, key plugin log lines).
python -E tools/testbattle.py GID [--map M102] [--lv 34] [--rt "party P120,P123;equip P100+0+W128"] [--vars G281] [--grep a|b]
A -battle test exits when the fight ends; the log is _art/preview/battle_<gid>.log."""
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine_lock  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool"))
with open(os.path.join(TOOL, "project", "data", "player.json"), encoding="utf-8") as _f:
    # whole names: a clan name alone also matched foes (a dead Shosuro Renegade counted as a fallen member)
    PARTY_NAMES = tuple(x["name"] for x in json.load(_f).values() if isinstance(x, dict) and x.get("name"))


def party_hp(txt):
    """From a -battle log: {member: (hp, max)} at the end, from the [RT] stat and [RT] dmg lines."""
    hp = {}
    for name, val in re.findall(r"\[RT\] stat (.+?) LV\d+ HP(\d+) ", txt):
        if name.startswith(PARTY_NAMES):
            hp.setdefault(name, (int(val), int(val)))
    for line in txt.splitlines():                  # "(HP a/b)" is the HP before this hit (or heal): apply it
        m = re.search(r"\[RT\] dmg .* (-?\d+)( MISS)? \(HP (\d+)/(\d+)\)\s*$", line)
        if m:
            dmg, top = (0 if m.group(2) else int(m.group(1))), int(m.group(4))
            for n in hp:
                if ("-> %s " % n) in line:
                    hp[n] = (max(0, min(top, int(m.group(3)) - dmg)), top)
    return hp


# Watch mode: the engine stays on the "Won the Battle!" / defeat screen; once the log shows the fight ended, keep
# the result screen up briefly, then close it and move on (user 2026-12-19: "shut the window and go into the next one
# when you hit this screen").
END_MARKS = ("[RT] victory bonus", "rt_victory.ogg", "DEFEATED")
RESULT_HOLD = 5.0


def wait_end(p, log, limit):
    """Wait for the engine to exit, the fight to end (then close it after RESULT_HOLD s), or the time limit."""
    t0, seen = time.time(), None
    while p.poll() is None and time.time() - t0 < limit:
        time.sleep(1)
        if seen is None:
            try:
                txt = open(log, errors="replace").read()
            except OSError:
                continue
            if any(m in txt for m in END_MARKS):
                seen = time.time()
        elif time.time() - seen >= RESULT_HOLD:
            break
    if p.poll() is None:
        subprocess.run(["taskkill", "/PID", str(p.pid), "/F"], capture_output=True)
        p.wait(timeout=30)


def main():
    a = sys.argv[1:]
    opts = {"--lv": "30", "--rt": "", "--vars": "", "--grep": "", "--wait": "420", "--map": "M001"}
    for k in list(opts):
        if k in a:
            i = a.index(k)
            opts[k] = a[i + 1]
            a = a[:i] + a[i + 2:]
    gid = a[0]
    engine_lock.wait_free()                                              # (single-instance engine: never kill one this script did not start)
    os.makedirs(os.path.join(HERE, "..", "_art", "preview"), exist_ok=True)          # (sparse checkouts omit _art/)
    log = os.path.join(HERE, "..", "_art", "preview", "battle_%s.log" % gid)
    args = [os.path.join(TOOL, "rpgcobo.exe"), "-testplay", "-battle", opts["--map"], gid, "-debuglv", opts["--lv"],
            "-rtauto"] + (["-rtfast"] if "--fast" in sys.argv else [])     # watch mode by default
    if opts["--vars"]:
        args += ["-rtvar", opts["--vars"]]
    if opts["--rt"]:
        args += ["-rt", opts["--rt"]]
    with open(log, "w") as lf:
        proc = engine_lock.launch(args, cwd=TOOL, stdout=lf, stderr=subprocess.STDOUT)
    wait_end(proc, log, float(opts["--wait"]))
    txt = open(log, errors="replace").read()
    rounds = txt.count("[RT] order now")
    lost = "DEFEATED" in txt
    hp = party_hp(txt)
    print("gid %s: %d rounds, %s%s  %s" % (gid, rounds, "LOST" if lost else "won/ended",
                                          "" if proc.returncode is not None else " (timed out)",
                                          ", ".join("%s %d/%d" % (n, a, b) for n, (a, b) in hp.items())))
    pat = re.compile(opts["--grep"] or r"raises|alone|WARD|ward|Blood Ward|Shield the Master|War Chant|Grave Feast|"
                                       r"Rally|courtiers|bounce|volley|xception")
    for ln in txt.splitlines():
        if "[RT]" in ln and pat.search(ln) or "xception" in ln and "serializable" not in ln:
            print("  ", ln[ln.find("["):][:150])


if __name__ == "__main__":
    main()
