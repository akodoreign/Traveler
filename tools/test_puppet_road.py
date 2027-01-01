"""Play the deepest cell into the court, including the real puppet battle and party exits."""
from pathlib import Path
import re
import sys

import playbot

OUT = Path(__file__).resolve().parents[1] / "_art/preview/bot"
TRACE = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
PARTIES = {
    "spare": "P100,P123,P120,P124",
    "eight": "P100,P106,P101,P107,P102,P103,P104,P105",
    "keep": "P100,P132,P124",
    "relief": "P100,P132,P123,P120",
}

def play(case):
    tag = "puppet_road_" + case
    team = PARTIES[case].split(",")
    flags = "G100,G101,G054,G060=5,G200,G201,G209,G210,G211=1,G229,G230,G224,G225,G226,G1227=231,G293=7,G294=3"
    if case == "eight":
        flags += ",G1363"
    else:
        flags += ",G213"
    steps = ["wait 1800", TRACE, "warp M150 56 12", "untilmap M504 245000", "wait 2000",
             "vars G214 G215 G216 G227 G060 G1227 G293 G294 G1340 G1343 G1344 G1352", TRACE, "pos", "shot " + tag + "_return"]
    if case == "relief":
        # Enter the actual shrine with all four slots occupied. Skip only
        # travel through the intervening floors, keeping the live party.
        flags = "G100,G101,G054,G060=5,G200,G201,G208,G209,G607,G608,G293=7,G294=3"
        steps[2:2] = ["answer 1", "warp M147 65 10", "untilmap M148 240000", "wait 2100",
                      "vars G607 G608 G1352 G1344", TRACE, "answer 0"]
        steps += ["warp M160 17 13", "wait 2350", "answer 0", "talkto 17 15", "until G608 24000",
                  "wait 4500", "vars G608 G1352", TRACE]
    _, late = playbot._launch(tag, "M903", 27, 22, steps, vars_=flags, lead=team[0], party=",".join(team[1:]),
                              choice="1" if case == "eight" else "0", lv="39", quiet=True, hidden=True,
                              fast=True, laptop=True, extra=[tag, "encinc 0"], secs=545 if case == "relief" else 295)
    assert not late
    verify(case)

def verify(case):
    log = (OUT/("puppet_road_" + case)/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and "BOT reached M504" in log
    assert not re.search(r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|BOT STUCK|NOT reached|compile error|cast unavailable", log)
    assert "dmg " in log and "order now:" in log and "VICTORY!!" in log
    marks = ["Who's holding your strings?", "the troll sits down", "VICTORY!!", "The troll, sated and confused",
             "hour: the story says 8.3 (Dragon)", "Morning. The audience hall.",
             "The puppet's \"confession\"", "The puppet didn't do it alone.", "Keep looking."]
    pos = [log.index(line) for line in marks]
    assert sorted(pos) == pos and all(log.count(x) == 1 for x in marks if x != "VICTORY!!")
    stats = re.findall(r"\[RT\] stat (.+?) LV\d+ HP", log)
    assert "Maho Puppet" in stats and "Troll" in stats and len(stats) == len(PARTIES[case].split(",")) + 2, stats
    if case == "relief":
        assert "BOT reached M148" in log and "party full (" not in log
        assert log.count("Company! Then I'll wait at the next inn") == log.count("Isawa Michio joins the party.") == 1
        assert "[PUPPET-ROAD] M148 free=1 roster=P100,P124,P123,P120" in log
        assert set(stats) == {"Hiruma Natsuko","Hiruma Goro","Hida Sachiko","Isawa Michio","Troll","Maho Puppet"}, stats
        assert "BOT var G607 = true" in log and "BOT var G1344 = true" in log
        assert "Togashi Yosai joins the party." in log and "[PUPPET-ROAD] M160 free=1 roster=P100,P132" in log
        for k in ("G608","G1352"):
            assert log.index(f"BOT var {k} = false") < log.index("VICTORY!!") < log.index(f"BOT var {k} = true")
    spare = case != "eight"
    for key, value in {"G214":"true", "G215":str(spare).lower(), "G216":"true", "G227":"true",
                       "G060":5+int(spare), "G1227":14, "G293":7, "G294":3,
                       "G1340":"false", "G1343":"false", "G1344":"false",
                       "G1352":str(case == "keep").lower()}.items():
        assert f"BOT var {key} = {value}\n" in log, key
    keep = [pid for pid in PARTIES[case].split(",") if pid not in ("P123","P120","P124") and not (case == "relief" and pid == "P132")]
    assert "[PUPPET-ROAD] M504 free=1 roster=" + ",".join(keep) + "\n" in log
    observed = re.findall(r"^\[PUPPET-BEAT\] (.+)$", log, re.M)
    cell = ["rock", "borrowed", "strings", "beauty", "warning", "bind", "afraid", "spare" if spare else "mercy"]
    court = ["read", "bow", "window", "strings", "know", "why", "truth", "look", "tears"]
    if len(keep) != len(PARTIES[case].split(",")):
        court.append("depart")
    expected = [f"M150 filedChains {key} 1" for key in cell] + [f"M504 winterVerdict {key} 1" for key in court]
    assert observed == expected, observed
    print(case, "choice, court and party release OK", keep)

if __name__ == "__main__":
    for name in sys.argv[1:] or PARTIES:
        play(name)
