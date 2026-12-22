"""The spells that used to do nothing (tools/spell_effects.py, RokuganSpells.sk), cast in real battles.

    python -E tools/test_dead_spells.py            every spell, in four battles of about a minute each
    python -E tools/test_dead_spells.py S343+S353  only these
    python -E tools/test_dead_spells.py --probe    cast each spell once, one a round, and say whether anything changed
                                                   (how the dead ones were found; S361 is a control that works)
Logs go to _art/preview/dead_spells_N.log. The engine is single-instance: this waits its turn (tools/engine_lock.py).
"""
import os
import re
import sys
import time

import engine_lock
import spell_effects

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool"))
OUT = os.path.normpath(os.path.join(HERE, "..", "_art", "preview"))
BATCHES = ("S307+S308+S309+S311+S313+S325+S327+S328+S329+S331", "S338+S340+S343+S344+S349+S350+S351",
           "S353+S355+S370+S373+S374+S375+S381+S382+S383", "S315+S320+S345+S360+S384",
           "S689")
# what each spell's part of the log must show, in this order
WANT = {
    "S307": ["ATK Down goes from Shiba Ashimita to Isawa Haruki", "DEF Up goes from Isawa Haruki to Shiba Ashimita"],
    "S308": [r"Reversal of Fortunes: Shiba Ashimita's (roll|miss)"],
    "S309": [r"Castle of Water: .* takes [1-9]"],
    "S311": ["Haruki is bonded to Shiba Ashimita", r"Path to Inner Peace reaches Shiba Ashimita at x1\.",
             "already bonded to P131", "Haruki is bonded to Isawa Haruki"],
    "S313": ["Near to Ice clears ATK Down", r"Fear refused \(Near", r"DEF Down refused \(Near"],
    "S315": [r"stored spell answers for Shiba Ashimita \(HP (200|1\d\d)/", r"-> Shiba Ashimita Path to Inner Peace -[1-9]"],
    "S320": ["Haruki calls Water Kami", r"-> Shiba Ashimita Water Kami -[1-9]"],
    "S345": ["Haruki calls Fire Kami", r"Fire Kami [1-9]", r"Fire Kami [1-9]", r"Fire Kami [1-9]", "K191"],
    "S360": ["Haruki calls Air Kami", r"Air Kami [1-9]", "WALL OF AIR"],
    "S384": ["Haruki calls Earth Kami", "Shiba Ashimita{[^}]*K197", r"Earth Kami [1-9]", "Earth Kami ends on",
             r"Haruki calls Water Kami(?![\s\S]*Earth Kami [1-9])"],
    "S325": [r"Fires of Purity: .* takes [1-9]", r"dmg Shiba Ashimita -> ", r"Fires of Purity: .* takes [1-9]",
             r"-> Shiba Ashimita Test Blow \d+ \("],
    "S327": ["acts first next turn", "order now: Shiba Ashimita>"],
    "S328": [r"casts The Fires from Within at once \(8 MP\)", r"dmg Isawa Haruki -> .* The Fires from Within [1-9]"],
    "S329": [r"Aura of Flame: .* takes [1-9]"],
    "S331": [r"dmg Isawa Haruki -> .* Fire Whip [1-9]"],
    "S338": ["FIRE WALKING: .*Test Flare does nothing to Shiba Ashimita", "Fire Walking ends on Shiba Ashimita",
             r"-> Shiba Ashimita Test Flare \d+ \("],
    "S340": [r"dmg Isawa Haruki -> .* Follow the Flame [1-9]", "K191", r"Follow the Flame [1-9]"],
    "S343": ["party Honor 2 -> 1", r"takes [1-9]\d* \(x0\.5\)", r"takes [1-9]\d* \(x1\.0\)", r"takes [1-9]\d* \(x2\.0\)",
             "Burn the Soul ends on", r"takes [1-9]\d* \(x0\.5\)", "Haruki turns to The Fires from Within",
             "Burn the Soul ends on"],
    "S344": [r"Call of Heaven [1-9]", r"Call of Heaven [1-9]", r"Call of Heaven [1-9]", "BURNT UP"],
    "S349": ["MIRAGE", "thins to 20%", "thins to 0%", "Way of Deception ends"],
    "S350": ["ILLUSION: .* does nothing to Shiba Ashimita", r"-> Shiba Ashimita Test Blow \d+ \("],
    "S351": ["turns from Isawa Haruki to Shiba Ashimita", "Unseen ends on", r"-> Isawa Haruki Test Blow \d+ "],
    "S353": ["will use .*, then ", "does as foreseen", "does as foreseen"],
    "S355": ["WALL OF AIR", r"-> Shiba Ashimita Test Blow \d+ "],
    "S370": ["clears Prone", "Prone refused", "Paralysis refused", "Netted refused"],
    "S373": [r"needs a test of will \(\d+%\)", r"(passes|fails) the test of will"],
    "S374": [r"Earth's Protection: Test Flare -25%", "TILE warded", "TILE after an inn", "TILE rule runs"],
    "S375": ["Taint refused"],
    "S381": ["Prison of Earth: no effect on", "Prison of Earth: Test Kansen is sealed", r"Test Kansen\{0"],
    "S382": ["KAMI'S STRENGTH: .*Test Blow", "Kami's Strength: Test Flare halved", "KAMI spent, useable: no"],
    "S383": [r"Fraying of Ningen-do [1-9]", r"Fraying of Ningen-do [1-9]", "K190", "Test Quake at half damage"],
    # Tamotsu's worried words: once per ally, so the second time nobody calls
    "S689": ["Worried words: Ide Tamotsu calls to Shiba Ashimita", r"-> Shiba Ashimita Worried Words -[1-9]",
             r"SPELL round 2 of S689(?![\s\S]*Worried words: )"],
}


def run(script, party, done, log, limit):
    args = [os.path.join(TOOL, "rpgcobo.exe"), "-testplay", "-battle", "M492", "3", "-debuglv", "50", "-rtfast",
            "-rt", party, "-rtbot", "evalf,../../tools/" + script]
    os.makedirs(os.path.join(TOOL, "tmp", "rt_shot"), exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    proc = engine_lock.launch(args, cwd=TOOL, log=log)
    t0, text = time.time(), ""
    try:
        while proc.poll() is None and time.time() - t0 < limit and done not in text:
            time.sleep(0.5)
            text = open(log, encoding="utf-8", errors="replace").read()
    finally:
        engine_lock.stop(proc)
    return open(log, encoding="utf-8", errors="replace").read()


def judge(text, sid):
    part = "\n".join(re.findall(r"CASE %s [^\n]*\n(.*?)(?=\[RT\] CASE |\[RT\] SPELL TEST COMPLETE|\Z)" % sid, text, re.S))
    if not part:
        return "not reached"
    at = 0
    for pat in WANT[sid]:
        m = re.compile(pat).search(part, at)
        if not m:
            return "missing: " + pat
        at = m.end()
    return None


def main(argv):
    if "--probe" in argv:
        text = run("test_dead_spells_probe.sk", "lead P104;party P131", "PROBE COMPLETE",
                   os.path.join(OUT, "dead_spells_probe.log"), 120)
        print("\n".join(re.findall(r"PROBE (S\d+ [^\n]*)", text)))
        return 0
    bad = 0
    assert set(WANT) == {*spell_effects.SKILLS, "S689"}, "every changed spell needs a case"
    for n, ids in enumerate(argv or BATCHES):
        text = run("test_dead_spells.sk", ("lead P106;party P131;spell " if ids == "S689" else "lead P104;party P131;spell ") + ids, "SPELL TEST COMPLETE",
                   os.path.join(OUT, "dead_spells_%d.log" % (n + 1)), 120)
        for sid in ids.split("+"):
            why = judge(text, sid)
            print("%-4s %s%s" % ("ok" if not why else "FAIL", sid, "" if not why else ": " + why))
            bad += bool(why)
        for err in re.findall(r"[^\n]*(?:Exception in thread|CASE THREW)[^\n]*", text):
            print("SCRIPT ERROR", err[:200])
            bad += 1
    print("all good" if not bad else "%d problem(s)" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
