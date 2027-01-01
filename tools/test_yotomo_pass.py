"""The outer loop, the tunnel guards, the return from the vat chamber."""
import json
from pathlib import Path
import re
import sys
import unittest

import yotomo_pass as scene
from test_unicorn_crossings import PARTY
from test_unicorn_road import THREE, OUT, PROJECT

CHECK="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
EIGHT="P106,P140,P105,P101,P100,P102,P104,P138"
CASES=("bend","straight","old","done","return","east","west","stores")
GRANTED=[dict(lvar="G980",op="==",rvar=True)]


class VatChamber(unittest.TestCase):
    def test_only_the_opening(self):
        import gen_maps as gm
        live=json.loads((PROJECT/"data/map.json").read_bytes())
        for source in [live["M397"],{"event":gm.make("M397")[1].ev}]:
            plain=scene.original(source,"M397")
            mp={"M397":scene.original(plain,"M397"),"M398":live["M398"]}
            back=json.dumps(mp["M398"])
            for _ in range(2):
                scene.stage(mp)
                self.assertEqual(json.dumps(scene.original(mp["M397"],"M397")),json.dumps(plain))
                self.assertEqual(json.dumps(mp["M398"]),back)
            events=mp["M397"]["event"]
            self.assertEqual(set(events)-set(plain["event"]),{"#86#"})
            for k,ev in plain["event"].items():
                self.assertEqual(events[k],ev if k!="#85#" else dict(ev,reqs0=GRANTED))
            if source is live["M397"]:self.assertEqual(source,mp["M397"])
            warn=events["#86#"]
            self.assertEqual(warn["reqs0"],[gm.flag("G980",False)])
            self.assertLess(events["#2#"]["pos"][2],warn["pos"][2]-2*warn["mdl"]["r"][-1]-.76)
            page,=warn["page"]
            self.assertEqual(page["trigger"],5)
            cue,step=page["cmdblock"]
            self.assertEqual((cue["text"],step["pos"]),(scene.CUE,[0,-4.0]))
            self.assertEqual(str(mp["M397"]).count("'gid': 123"),1)
            self.assertEqual(str(mp["M398"]).count("'gid': 124"),1)
            warn["pos"][2]-=1
            with self.assertRaises(ValueError):scene.stage(mp)

    def test_direction(self):
        sk=(PROJECT/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        self.assertEqual(sk.count('["M397>M398"] = [[["G980", "==", true]]]'),1)
        self.assertNotIn('["M398>M397"] = ',sk)
        self.assertIn('["M397", 28.0, 10.5, [["G980", "==", false]]]',sk)
        self.assertIn('["M398", 30.5, 11.0, [["G981", "==", false], ["G980", "==", true]]]',sk)


OPEN="G967,G968,G060=2,G978,G979,"+THREE.replace("1227=138","1227=139")
BEND=[(41,10.7),(65,10.7),(76.5,11.1),(79.6,12.2),(87.6,15.3),(93,16.7),(98,16),(105,17.8),
      (110,15.7),(113,15.8),(118,22.3),(118,26),(115,28.6),(110,30),(102,31),(96,31.6),(89,32),(84,36),(84,42.5)]
VAULT=[(68,12.4),(84,21.3),(93,30.1),(99,37),(99,41.8),(87.8,50),
       (64,50),(46.5,50),(41.4,47),(40,37),(46,31),(50,29),(54,29),(61,22)]
DIRECT=[(38,11),(43,15),(46.3,16.5)]
TAIL=[(65,21),(71,21),(76,24),(80,27),(83,31),(84,37),(84,42.5)]
def drive(points):
    return [s for x,z in points for s in (f"goto {x} {z} 5500","pos")]

def check(x,z):
    return ["face "+str(x)+" "+str(z),"wait 536",CHECK,"hold z 141","wait 1792",CHECK]


def steps(tag,case):
    # Every traversal starts on the village side. The two exceptions isolate a
    # prior save inside the chamber and the southern cache beyond the patrol.
    start=["wait 3902"]
    if case=="return":
        return start+["warp M398 61 22","wait 4177",CHECK,"shot "+tag+"_legacy",*drive(VAULT[-2::-1]),
                      "goto 61 7 7400","hold down 1920","wait 3817",CHECK]
    if case=="stores":
        return start+["warp M397 56 32","wait 4804",CHECK,"goto 56 35.5 4700",*check(56,37),*check(56,37)]
    path=start+["warp M396 127 24","wait 4493","goto 132.5 24 3750",CHECK,"hold right 1450",
                "untilmap M397 19000","wait 2835",CHECK]
    if case=="straight":
        path+=drive(DIRECT)+["goto 65 21 32000","until G980 5901","untilmap M397 73000","wait 2073",CHECK]+drive(TAIL[1:])
    elif case=="east":
        path+=drive(BEND[:7])+check(98,18)+drive(BEND[7:12])+["goto 121.3 26 4870"]+check(123,26)
        path+=drive(BEND[12:-1])+drive([(85.6,42)])
    elif case=="west":
        path+=drive(BEND[:-1])+drive([(82.8,42)])
    else:
        path+=drive(BEND)
    path+=["wait 1030",CHECK,"shot "+tag+"_mouth","hold up 2025","wait 3940",CHECK,"shot "+tag+"_entry"]
    if case in ("old","straight"):
        path+=drive(VAULT[:-1])+["hold down+right 1757","until G981 7400","until G982 99000","untilmap M388 26000","wait 2341",CHECK]
    return path


def launch(tag,case):
    import playbot
    flags=OPEN+(",G980" if case=="old" else ",G980,G981,G982" if case=="done" else "")
    if case=="done":flags=flags.replace("1227=139","1227=135")
    team=EIGHT if case=="done" else PARTY
    _,late=playbot._launch(tag,"M903",27,22,steps(tag,case),lead="P106",party=team[5:],lv="22",vars_=flags,
            choice="1",extra=[tag,"clock 12","encinc 0"],hidden=True,quiet=True,laptop=True,fast=True,secs=274)
    assert not late


def verify(tag,case):
    data=(OUT/tag/"log.txt").read_text(errors="ignore")
    assert "BOT finished" in data and not re.search(
        r"AN ERROR|NOT reached|NOT set|BOT STUCK|evalf .* threw|Exception in thread|EventRunner ERROR",data)
    rows=re.findall(r"^\[PASS\] (M\d+) X([.\d]+) Z([.\d]+) F(\d+) O(\d+) V(\d+) M(\S+) B(\d+) T(\S+)",data,re.M)
    print(tag,*rows,sep="\n")
    assert all(r[-1]==(EIGHT if case=="done" else PARTY) and r[5]=="1" for r in rows)
    assert data.count("[RT] MSG : "+scene.CUE)==int(case in ("bend","east","west"))
    assert data.count("VICTORY!!")=={"straight":2,"old":1}.get(case,0)
    assert data.count("[RT] MSG : Three guards in the tunnel,")==int(case=="straight")
    assert data.count("[RT] MSG : Vats. Pigeons. Barrels.")==int(case in ("old","straight"))
    assert data.count("Got A Grey Pebble.")==int(case in ("old","straight"))
    stash=re.findall(r"^\[STASH\] D(-?\d+) E(\d+) I(\d+),(\d+),(\d+) (\S+) (\S+) (\S+)",data,re.M)
    assert stash
    if case=="return":
        assert [r[0] for r in rows]==["M398","M397"] and rows[0][7]=="1"
        assert all(r[3:7]==("11000","139","1","M397") for r in rows)
    elif case=="stores":
        assert rows[0][0]=="M397" and stash[1][0]=="8"
        assert int(stash[-1][2])-int(stash[0][2])==1,stash
    else:
        assert [r[0] for r in rows[:2]]==["M396","M397"]
        assert data.count("BOT step 1: warp,M396")==1
        assert "warp,M397" not in data and "warp,M398" not in data
        if case in ("bend","east","west"):
            assert all(r[0]=="M397" and r[3:7]==("11000","139","1","M397") for r in rows[1:])
            assert all(obs[-3:]==("M397","28.00","10.50") for obs in stash)
            assert float(rows[-1][2])<21.8,rows[-1]
            if case=="east":
                assert {"82","83"}<={s[0] for s in stash}
                assert [int(stash[-1][j])-int(stash[0][j]) for j in (3,4)]==[1,1],stash
        elif case=="done":
            assert rows[-1][0]=="M398" and rows[-1][3:5]==("11111","135")
        else:
            assert rows[-2][0]=="M398" and rows[-2][3]=="11100"
            assert rows[-1][0]=="M388" and rows[-1][3:5]==("11111","135")
            assert stash[-1][-3:]==("M398","30.50","11.00")


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            assert case in CASES
            tag="route_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
