"""One Check per harbor contact. Use the isolated game bench for --engine."""
import re
import sys
from pathlib import Path

import playbot
from test_twelfth_name import TRACE, BASE, POST, OUT, FULL, HIRE

OBSERVE = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))

CASES = "market old hire poor cross rear captain salt clerk".split()
NAME = "quay_"
POST2 = POST + ",G385,G1686=2,G1244=18"
MARKET = (107, 27)
SHRINE = (105, 31)


def talk(x, z, tag, wait=3880, hold=111):
    return [f"face {x} {z}", "wait 650", TRACE, f"shot @name_{tag}", f"hold z {hold}", f"wait {wait}", TRACE]


def case(k):
    storm = talk(107, 30, "wind")
    clothes = talk(105.5, 27.5, "seller", 2770, 54)
    again = talk(107, 30, "back", 5000)
    meditate = talk(105, 33, "sea", 5260)
    pray = talk(105, 33, "water", 4700)
    if k == "market":
        return MARKET, storm + clothes + again, "22", 14.2, "P100", "P101", POST2, []
    if k == "old":
        return MARKET, clothes + storm, "2", 14.2, "P100", "", "G385", []
    if k == "hire":
        return (109, 27), storm + clothes, "0", 14.2, "P101", "P100,P102,P104", POST2, ["money 900"]
    if k == "poor":
        return (108, 28), storm, "0", 14.2, "P101", "", "G385", []
    if k == "rear":
        return SHRINE, meditate + pray, "10", 9.3, "P104", "P102,P103,P101", POST2+","+HIRE, []
    if k == "captain":
        return SHRINE, pray + meditate, "01", 10.5, "P101", "", "G385", []
    if k == "cross":
        return MARKET, [OBSERVE, TRACE, "hold z 111", "wait 3600", TRACE], "", 14.2, "P100", "", "G385", []
    if k == "salt":
        return SHRINE, [OBSERVE] + pray + meditate + [OBSERVE], "01", 11.5, "P100", "P104", POST, []
    if k == "clerk":
        return (59, 19), ["goto 53 17.56 7300"] + talk(52.84, 14.96, "book", 12430), "0", 12.6, "P100", FULL, POST+","+HIRE, []
    raise ValueError(k)


def run(k):
    (x, z), steps, answers, hour, lead, party, flags, extra = case(k)
    name = NAME + k
    steps = ["wait 7650", TRACE, *steps, "wait 600", "shot @name_end"]
    _, late = playbot._launch(name, "M220", x, z, [c.replace("@name", name) for c in steps],
                         vars_=BASE + "," + flags, choice=",".join(answers), lead=lead, lv="65",
                         party=party, hidden=True, quiet=True, fast=True, laptop=k in ("old", "rear"),
                         extra=[name, "encinc 0", f"clock {hour}", *extra], secs=220)
    assert not late, k


def verify(k):
    b = (OUT/(NAME + k)/"log.txt").read_text(errors="replace")
    lines = [z for z in b.splitlines() if z.startswith(("[PAY] ", "[RT] MSG ", "[RT] CHOICE "))]
    print(k, *lines, sep="\n", flush=True)
    assert "BOT finished" in b
    assert not re.search(r"BOT jump|BOT STUCK|BOT detour|AN ERROR|NOT (?:set|reached)|BOT evalf .* threw|\(auto\):", b)
    assert "".join(re.findall(r"^\[RT\] CHOICE (\d+):", b, re.M)) == case(k)[2]

    reports = [x for x in lines if x.startswith("[PAY] ")]
    actual = [int(x.split()[4]) for x in reports[1::2]]
    wind, cloth, carry = 31, 1700005, 1700001
    targets = dict(market=[wind, cloth, wind], old=[cloth, wind], hire=[wind, cloth],
                   poor=[wind], cross=[carry], rear=[26, 26], captain=[26, 26],
                   salt=[26, 26], clerk=[112])
    assert actual == targets[k] and len(reports) == 2 * len(actual) + 1, reports
    chunks = re.split(r"^\[RT\] BOT step \d+: hold,z,\d+", b, flags=re.M)
    assert len(chunks) == len(actual) + 1, k
    for press, target in zip(chunks[1:], actual):
        messages = re.findall(r"^\[RT\] MSG (.*?): (.*)$", press, re.M)
        names = [x[0] for x in messages]
        if target == cloth:
            assert names == ["Heita"], messages
        if target == carry:
            assert names == ["Bunta"], messages
        if target == wind:
            expect = ["Moshi Wind-caller"]
            if k == "hire":
                expect += ["Moshi Wind-caller", ""]
            if k == "poor":
                expect += ["Moshi Wind-caller"]
            assert names == expect, messages
        if target == 26:
            assert names == ["", ""] and "Suitengu's shrine." in messages[0][1], messages
        if target == 112:
            assert "Harbour clerk" in names and set(names) == {"Harbour clerk", ""}, messages
    if k == "hire":
        assert "hire0/0 P101P100P102P104 Z900" in reports[0]
        assert all("hire17/3 P101P100P102P104 Z100" in x for x in reports[2:])
    elif k == "clerk":
        assert "STEP1 H1 F0 K0 D0 T18" in reports[-1] and "hire8/3 " in reports[-1]
        assert "[PAY-GOAL] M220 49.240 17.060" in b
    else:
        assert len({x.split("STEP")[1] for x in reports}) == 1, reports
    if k in ("captain", "rear", "salt"):
        assert b.count("(MP restored.)") == 1
        assert b.count("Rensei kneels and asks") == int(k != "salt")
        assert b.count("You kneel and listen") == int(k == "salt")
        assert b.count("The water stays clear.") == int(k != "salt")
    if k == "salt":
        assert "[QUAY] cleansed 1 restored 1" in b and "The offering water clouds" in b
    if k == "rear":
        assert "hire8/3 P104P102P103P101 " in reports[-1]
    if k == "captain":
        assert "hire0/0 P101 Z" in reports[-1]


if __name__ == "__main__":
    for key in CASES if sys.argv[2] == "all" else sys.argv[2:]:
        if sys.argv[1] == "--engine":
            run(key)
        verify(key)
