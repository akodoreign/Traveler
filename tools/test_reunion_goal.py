"""Verify the old directions disappear only after Yosai's reunion."""
from pathlib import Path
import json
import re
import sys
import unittest
from test_unicorn_return import EIGHT, LATE
from test_unicorn_road import OUT

TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
PARTY=LATE.replace("G1227=146","G1227=226")+(",G1000,G1027,G1029,G1031,G1230,G1234,G1235,G1236,G1237,G1238,G1239,G1241,"
     "G286,G434,G830,G573,G698,G953,G1154,G1054,"
     "G200,G201,G271,G321,G346,G347,G486,G489,G604,G610,G727,G740,G861,G879,G1055,G1064,"
     "G010,G011,G012,G013,G014,G015,G019,G053,G054,G209,G216,G240,G249,G254,G255,G270")

def travel(tag):
    import playbot
    def guard():
        return ["warp M101 52 19.8","wait 6180","goto 52 23.78 4782","wait 785","face 52 25","wait 888",TRACE,"hold z 139"]
    seq=["pin 2","wait 3212","warp M413 39.5 15.5","wait 2868","face 40 18","wait 877","tap z",
         "until G1801 32004","untilmap M120 46033","wait 4376","shot "+tag+"_joined",TRACE,"wait 719",
         "hold down 1275","untilmap M103 38005","wait 6287",
         "warp M103 14 30","wait 2419",TRACE,"goto -1 30 8400","untilmap M102 15817","wait 3651",
         "warp M102 7 22","wait 2848",TRACE,"hold left 1643","untilmap M101 17657","wait 5471",
         *guard(),"wait 2187","untilmap M101 13717","wait 1433", "face 52 25", "wait 573", TRACE, "hold z 163",
         "until G1162 22760","untilmap M444 14760","wait 3540",TRACE,"shot "+tag+"_plains"]
    _,late=playbot._launch(tag,"M903",27,22,seq,vars_=PARTY,lead="P106",party=EIGHT[5:],lv="52",choice="1,8,1,0",
            fast=True,quiet=True,laptop=True,hidden=True,secs=175,extra=[tag,"clock 12","encinc 0","reviewEnding"])
    assert not late

def verify(tag,corrected=True):
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(r"AN ERROR|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|BOT STUCK|HUD ERROR",log)
    assert "CHOICE 1: Not yet." in log and "CHOICE 0: Follow the road to the plain." in log
    rows=[s.split(" ",12) for s in log.splitlines() if s.startswith("[REUNION]")]
    keys={key:[s for s in rows if s[1]==key] for key in set(s[1] for s in rows)}
    assert all(s[8:10]==["J1","V1"] for s in rows),rows
    assert {s[3]:s[4] for s in keys["captain"]}=={f"P10{i}":f"O{oi}" for i,oi in enumerate((216,220,212,223,247,225,226,227))}
    assert [s[4] for s in keys["old"]]==["O209","O210","O211","O224"]
    assert [s[4] for s in keys["other"]]==["O0","O133","O174","O221","O222","O228"]
    assert [s[2] for s in keys["road"]]==["M120","M103","M102","M101","M101","M444"]
    assert keys["road"][-1][4:6]==["O174","F11"]
    assert "Shrine of Osano-Wo" in keys["road"][-1][-1]
    assert keys["road"][0][2:]==keys["restored"][0][2:]
    for s in keys["road"][:-1]+keys["captain"]+keys["old"]:
        assert s[5]=="F10",s
        if corrected:
            assert s[7]=="U1" and "Plains of Thunder" in s[12] and "guard" in s[12],s
            assert "road-marker" not in s[12] and "letter" not in s[12],s
        else:
            assert s[7]=="U0" and ("road-marker" in s[12] or "letter" in s[12]),s
    assert all(s[11]=="D500" for s in keys["road"][3:5])
    assert keys["forced"][0][7]=="U1" and "Norie" in keys["forced"][0][-1]
    # From M120 the original tracker falls back to Hiro's well.
    assert keys["tracked"][0][6:8]==["GM421","U1"]
    if corrected:
        assert keys["sword"][0][6:8]==["GM101","U1"]
        assert "The Bent Sword" in log
        assert "G2511=1" in log
        assert "[TRACK] tracked 00 M418 Hiro's cure Find Hiro" in log
        assert "[TRACK] well 00 M421 Hiro's cure Meet Hiro" in log
        assert [(s[3],s[6],s[7]) for s in keys["inherited"]]==[("P100","GM444","U1"),("P101","GM444","U1")]
        assert all(s[6]=="GM444" for s in keys["captain"]+keys["road"][:-1]+keys["old"])
        assert keys["interview"][0][6]=="GM103" and re.search(r"\[BLOCKED\] (?!M444)\S+ G2511=1",log)
    assert keys["well"][0][6:8]==["GM421","U1"]
    for key in ("G1197","G1162","G1801"):
        assert keys[key][0][7]=="U0" and "valley road home" in keys[key][0][-1]
    assert all("Wall guard" not in s[12] and "Plains of Thunder" not in s[12] for s in keys["other"])
    print(tag,len(rows),"checks"," -> ".join(s[2] for s in keys["road"]))

class ReunionDirections(unittest.TestCase):
    def test_terminal_rows(self):
        tools=Path(__file__).resolve().parent
        objectives=json.loads((tools/"_objectives.json").read_text(encoding="utf8"))
        ends={i for i,line in enumerate(objectives,1)
              if line.startswith(("The road-marker ","The letter on the table","The unsigned letter on the table"))}
        self.assertEqual(ends,{209,210,211,212,216,220,223,224,225,226,227,247})
        plugins=tools.parent/"_tools/rpgcobo-tool/project/plugin/rokugan"
        journal=(plugins/"RokuganJournal.sk").read_text(encoding="utf8")
        hud=(plugins/"RokuganHUD.sk").read_text(encoding="utf8")
        helper=journal.split("::Rokugan.reunionDirection <-",1)[1].split("::Rokugan.journalMainText <-",1)[0]
        self.assertEqual(set(map(int,re.findall(r"case (\d+):",helper))),ends)
        self.assertIn("this.reunionDirection()",journal)
        self.assertLess(hud.index("this.journalTracked()"),hud.index("this.reunionDirection()"))

if __name__=="__main__":
    label="reunion_"+sys.argv[2]
    if sys.argv[1]=="--engine":travel(label)
    verify(label,"--baseline" not in sys.argv)
