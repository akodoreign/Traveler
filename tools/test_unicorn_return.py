"""Tamotsu's storm-room battle, ending branch, reward and marker."""
import json
import re
import sys
import unittest
from pathlib import Path
from test_unicorn_road import OUT, PROJECT, execute

TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
LATE=("G967,G968,G975=3,G978,G979,G980,G981,G982,G990,G994,G998,G999,"
      "G1001,G1002,G1004,G1006,G1007,G1008,G1009,G1010,G1020,G1021,G1022,"
      "G1025,G1026,G1036,G232=13,G1227=146")
EIGHT="P106,P102,P100,P103,P101,P107,P104,P105"
CREW="P106,P140,P138"
WAIT=["untilmap M413 96000","wait 4857",TRACE]


class Valley(unittest.TestCase):
    def test_fresh_and_inherited(self):
        import gen_maps as gm
        raw={"M413":{"event":gm.make("M413")[1].ev}}
        gm.chapter_end_pass(raw)
        live=json.loads((PROJECT/"data/map.json").read_text(encoding="utf8"))["M413"]
        for room in (raw["M413"],live):
            def scene(eid):
                return room["event"][f"#{eid}#"]["page"][1]["cmdblock"]
            script=scene(2)[0]["cmdblocks"][0]
            self.assertEqual(script.count(gm.setf("G1230")),1)
            self.assertLess(script.index(next(c for c in script if "the road-marker on the valley road home"
                                               in c.get("text",""))), script.index(gm.setf("G1230")))
            for old in (False,True):
                flags={"G1031":old,"G1029":True}
                lines=list(execute(scene(2),flags))
                lines.extend(execute(scene(84),flags))
                self.assertTrue(flags["G1230"] and flags["G1031"])
                self.assertEqual(sum("road-marker near here" in s for s in lines),int(old))
                self.assertEqual(sum("road-marker on the valley road home" in s for s in lines),int(not old))
                self.assertEqual(list(execute(scene(2)+scene(84),flags)),[])
                if room is live:self.assertEqual(flags["G1227"],211 if old else 226)


def launch(tag,case):
    import playbot
    seq=["wait 3025"]
    flags=LATE
    choice="2"
    if case=="older":
        flags+=",G1027,G1029,G1031"
        seq+=["warp M413 36 18",*WAIT]
    else:
        choice="1,2"
        if case=="heir":
            flags+=",G930,G1000,G1003,G1005"
            choice="1,1,0,2"
            seq+=["warp M411 8 13","until G1027 26000","untilmap M411 48000","wait 1271",TRACE,
                  "warp M411 31.5 12.5","wait 921","hold up 1014","untilmap M412 19500","wait 1031"]
        else:
            flags+=",G1027"
            seq+=["warp M412 12 13","wait 3484"]
        seq+=[TRACE,"hold right 1430","until G1029 24000","until G1031 147000",*WAIT]
    seq+=["warp M413 39.5 15.5","wait 1741","face 40 18","wait 483",TRACE,"hold z 132",
          "wait 2321","untilmap M413 20000","wait 948",TRACE,"shot "+tag+"_marker",
          "warp M903 27 22","wait 2370","warp M413 36 18",*WAIT,"wait 412"]
    crew=EIGHT if case=="eight" else CREW
    _,late=playbot._launch(tag,"M903",27,22,seq,vars_=flags,lead="P106",party=crew[5:],
                           lv="53",choice=choice,fast=True,hidden=True,quiet=True,laptop=True,
                           secs=234,extra=[tag,"clock 12","encinc 0"])
    assert not late


def verify(tag,case):
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    rows=[s for s in log.splitlines() if s.startswith("[HOMEWARD]")]
    print(tag,*rows,sep="\n",flush=True)
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|NOT set|compile error|STUCK",log)
    crew=EIGHT if case=="eight" else CREW
    assert all(" V1 " in s and s.endswith(" T"+crew) for s in rows)
    older=case=="older"
    heir=case=="heir"
    end=[s for s in rows if " M413 " in s]
    assert len(end)==4 and " D83 " in end[1]
    assert "CHOICE 2: Not yet." in log
    assert log.count("VICTORY!!")==int(not older)
    assert log.count("Got Karasu's Tuning Fork.")==int(not older)
    assert log.count("the road-marker on the valley road home")==int(not older)
    assert log.count("the road-marker near here")==int(older)
    assert all((" O211 " if older else " O226 ") in row and
               (" I0 " if older else " I1 ") in row for row in end)
    if not older:
        assert log.count("Iuchi Kurosho dies, at peace.")==int(heir)
        assert log.count("Iuchi Kurosho dies alone")==int(not heir)
        assert ("A plain treaty." if not heir else "Acknowledge Naohida as heir") in log
        assert log.count("You promised a rice cake.")==int(heir)
        for i,row in enumerate(end):
            flags=("11111101" if heir else "01010111")+str(int(i>=2))+"1"
            assert " G"+flags+" " in row,row


if __name__=="__main__":
    if sys.argv[1:2] not in (["--engine"],["--verify"]):
        unittest.main()
    for case in sys.argv[3:]:
        tag=f"return_{sys.argv[2]}_{case}"
        if sys.argv[1]=="--engine":launch(tag,case)
        verify(tag,case)
