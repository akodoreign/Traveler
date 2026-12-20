"""Calibrate the travelers' real in-engine strength (balance work, 2026-12-19).

For each traveler (P100-P107) and each level, run one watched auto-battle with that traveler leading at -debuglv LV
and record what the engine reports: the lead's stats ([RT] stat) and the damage the party deals / takes per hit
([RT] dmg). The rules docs and gen_data's player curve predate the live systems (user: "that kit was pre everything is
working and things get crazy"), so the balance work is tuned against these measurements instead.

python -E tools/calibrate_party.py [--levels 5,20,...] [--pids P100,P101] [--map M102] [--group 4] [--fast]
       [--csv PATH]
"""
import os
import re
import statistics
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine_lock  # noqa: E402
import testbattle as tb  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool"))
LEVELS = (5, 20, 35, 50, 65, 75, 80, 90, 99)
PIDS = ("P100", "P101", "P102", "P103", "P104", "P105", "P106", "P107")
NAMES = {"P100": "Hiruma Natsuko", "P101": "Kakita Rensei", "P102": "Kitsuki Gendo", "P103": "Akodo Shizue",
         "P104": "Isawa Haruki", "P105": "Shosuro Mitsue", "P106": "Ide Tamotsu", "P107": "Sayo"}
STAT = re.compile(r"\[RT\] stat (.+?) LV(\d+) HP(\d+) PATK(\d+) PDEF(\d+) MATK(\d+) MDEF(\d+) AGI(\d+)")
DMG = re.compile(r"\[RT\] dmg (.+?) -> (.+?) (.+?) (-?\d+)( MISS)? \(HP (\d+)/(\d+)\)\s*$")


def opt(a, k, d):
    return a[a.index(k) + 1] if k in a else d


def run(pid, lv, mid, gid, fast):
    engine_lock.wait_free()
    os.makedirs(os.path.join(HERE, "..", "_art", "preview"), exist_ok=True)
    log = os.path.join(HERE, "..", "_art", "preview", "cal_%s_%d.log" % (pid, lv))
    args = [os.path.join(TOOL, "rpgcobo.exe"), "-testplay", "-battle", mid, str(gid), "-debuglv", str(lv),
            "-rtauto"] + (["-rtfast"] if fast else []) + ["-rt", "lead %s" % pid]
    with open(log, "w") as lf:
        p = engine_lock.launch(args, cwd=TOOL, stdout=lf, stderr=subprocess.STDOUT)
    tb.wait_end(p, log, 300 if fast else 1800)
    return open(log, errors="replace").read()


def summarise(txt, pid):
    lead = NAMES[pid]
    st = {}
    party = set()
    for m in STAT.finditer(txt):
        if m.group(1).startswith(tb.PARTY_NAMES):
            party.add(m.group(1))
        if m.group(1) == lead and not st:
            st = dict(zip(("LV", "HP", "PATK", "PDEF", "MATK", "MDEF", "AGI"), map(int, m.groups()[1:])))
    out_hits, in_hits = [], []
    for line in txt.splitlines():
        m = DMG.search(line)
        if not m or m.group(5):
            continue
        src, dst, dmg = m.group(1), m.group(2), int(m.group(4))
        if src == lead and dmg > 0:
            out_hits.append(dmg)
        elif dst in party and src not in party and dmg >= 0:
            in_hits.append(dmg)
    won = "[RT] victory bonus" in txt or "rt_victory.ogg" in txt
    return st, out_hits, in_hits, won, txt.count("[RT] order now"), sorted(party)


def main():
    a = sys.argv[1:]
    levels = [int(x) for x in opt(a, "--levels", ",".join(map(str, LEVELS))).split(",")]
    pids = opt(a, "--pids", ",".join(PIDS)).split(",")
    mid, gid, fast, csv = opt(a, "--map", "M102"), int(opt(a, "--group", "4")), "--fast" in a, opt(a, "--csv", "")
    for pid in pids:
        for lv in levels:
            st, out_hits, in_hits, won, rounds, party = summarise(run(pid, lv, mid, gid, fast), pid)
            row = (pid, NAMES[pid], lv, st.get("HP", 0), st.get("PATK", 0), st.get("PDEF", 0), st.get("MATK", 0),
                   st.get("MDEF", 0), st.get("AGI", 0), len(out_hits),
                   int(statistics.median(out_hits)) if out_hits else 0, max(out_hits) if out_hits else 0,
                   int(statistics.median(in_hits)) if in_hits else 0, rounds, int(won), "+".join(party))
            print("%s %-15s Lv%-2d HP%-5d PATK%-4d PDEF%-4d MATK%-4d MDEF%-4d AGI%-3d hits %2d med %-6d max %-6d "
                  "taken %-5d %d rds won %d [%s]" % row)
            sys.stdout.flush()
            if csv:
                new = not os.path.exists(csv)
                with open(csv, "a", encoding="utf-8") as f:
                    if new:
                        f.write("pid,name,lv,hp,patk,pdef,matk,mdef,agi,hits,dmg_med,dmg_max,taken_med,rounds,won,"
                                "party,time\n")
                    f.write("%s,%s,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%s,%s\n" % (
                        row + (time.strftime("%Y-%m-%d %H:%M:%S"),)))


if __name__ == "__main__":
    main()
