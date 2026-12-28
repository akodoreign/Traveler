"""Independent controls for the two guest houses using their installed handlers.

Run --engine and --verify alongside test_untouched_tea.py --engine known.
"""
from pathlib import Path
import re
import sys
import unittest

import test_poisoned_tea as old

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))


def engine():
    old.run("dispatch",["wait 6150",TRACE,old.CHECK,"talkto 19 16","until G1913 21600",
        "wait 1080",old.CHECK,"goto 14 15 6650","talkto 14 13","until G1914 14800",
        "wait 1210",old.CHECK,"goto 16 13 6400","talkto 16 15","until G1915 17900",
        "wait 1120",old.CHECK,"goto 19 14 6400","talkto 19 16","until G1916 21400",
        "wait 1760",old.CHECK,"shot tea_dispatch_after"],start="M306",x=19,z=14,
        flags=old.FLAGS.replace("G1227=193","G710,G1912,G1227=298"),clock=22.15)


def verify():
    log=(old.ROOT/"_art/preview/bot/tea_dispatch/log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not any(s in log for s in (
        "NOT set","NOT reached","BOT jump","BOT detour","AN ERROR"," threw ","Exception in thread"))
    rows=[s.split() for s in re.findall(r"\[TEA\] (.*)",log)]
    assert [r[2] for r in rows]==["298","299","300","301","302"],rows
    assert rows[-1][1:4]==["111111000","302","1"] and log.count("Got Oharu's Seal.")==1
    seen=[s.split() for s in re.findall(r"\[OHARU\] (.*)",log)]
    assert [s[0] for s in seen]==["sip","cough","drop","sniff","lower","seal"],seen
    assert all(s[1]=="1" and int(s[2])==int(s[0]!="seal") and int(s[6])==int(s[0]=="seal") for s in seen)
    assert seen[1][-1]=="1"
    for i in (2,4):assert seen[i][3:6]==["8.000","1.110","7.500"],seen[i]
    for i in (0,1,3):assert float(seen[i][4])>1.25,seen[i]
    assert 8.0<float(seen[-1][7])<10.8 and float(seen[-1][8])>1.2
    print("M306 PASS",*[x[0] for x in seen])


class TeaDispatch(unittest.TestCase):
    def test_two_loaded_handlers(self):
        folder=old.PROJECT/"plugin/rokugan"
        names=("RokuganSceneProps.sk","RokuganUntouchedTea.sk")
        order=(folder/"plugin.sk").read_text(encoding="utf8")
        self.assertLess(order.index(names[0]),order.index(names[1]))
        service=(folder/names[1]).read_text(encoding="utf8")
        self.assertLess(service.index("local guestTea=::Rokugan.teaBeat;"),service.index("::Rokugan.teaBeat <-"))
        self.assertIn('if(st && st.mapid=="M306")return guestTea(k);',service)


if __name__=="__main__":
    if sys.argv[1:]==["--engine"]:engine();verify()
    elif sys.argv[1:]==["--verify"]:verify()
    else:unittest.main()
