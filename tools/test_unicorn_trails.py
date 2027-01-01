"""Exercise the two shared winter roads and the jade mine in the game."""
import json
import re
import sys
import unittest
from pathlib import Path
from test_unicorn_winter import TRACE, IDE, OUT, PROJECT, ask


CHECK="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
MINE=(IDE+",G990,G991,G994,G926,G927,G929,G932,G933,G934,G998,G1000,G1001,"
      "G1002,G1003,G1004,G1020,G1021,G232=12,G1227=143")


class Payments(unittest.TestCase):
    def test_guardian_reachable_from_lower_gate(self):
        # The innermost passage goes around the chamber. A direct march
        # from the stairs stops at a rock face a few metres from the boss.
        import gen_maps as gm
        room,_=gm.make("M407")
        flat={(x,z) for x,z in zip(*(room.hgt==2).nonzero()[::-1])}
        clear={(x,z) for x,z in flat if {(x-1,z),(x,z-1),(x-1,z-1)}<=flat}
        queue=[(56,9)]
        reached=set(queue)
        for x,z in queue:
            for p in ((x+1,z),(x-1,z),(x,z+1),(x,z-1)):
                if p not in reached and p in clear:
                    reached.add(p)
                    queue.append(p)
        self.assertTrue({(64,22),(56,21)}<=reached)

    def test_tribunal_is_on_both_roads(self):
        script=(PROJECT/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        shared=script.split("::Rokugan.MK_SHARED_PATH <- {",1)[1].split("};",1)[0]
        self.assertEqual(re.findall(r"\bM370 = (\[.*?\])",shared),['["P105", "P106"]'])

    def test_seam_and_barricade(self):
        import math
        import road_blocks as rb
        from human_fit import Mesh,read
        world=json.loads(rb.MAP.read_bytes())
        room=world["M405"]
        ev=room["event"]
        index=json.loads(read("resource/native_environment/index.json"))
        ground=json.loads(rb.GROUND.read_bytes())["M405"]
        wall,guards=rb.build("M405",room,ground,index,world)
        self.assertEqual(wall,json.loads(read("resource/native_environment/road_blocks.json"))["M405"])
        self.assertEqual(len(guards),1)
        self.assertEqual(dict(guards[0],name="*custom-100"),ev["#100#"])
        self.assertEqual(guards[0]["pos"],[85,3,40,2])
        x,y,z,_=guards[0]["pos"]
        # Four half-metre cells contain the character at this grid joint.
        occupied={(u,w) for u in (x-1,x) for w in (z-1,z)}
        self.assertTrue(all(ground[w][u]==str(y-1) for u,w in occupied))
        for row in wall:
            for a,b,w,h in row["cells"]:
                self.assertFalse(any(a<=u<a+w and b<=v<b+h for u,v in occupied))
            for name,_,_,centre,scale,yaw in row["models"]:
                vertices=Mesh(read("resource/native_environment/"+name+".mdl")).points
                front=centre+scale*min(vertices[:,2]*math.cos(yaw)-abs(vertices[:,0]*math.sin(yaw)))
                self.assertGreater(front,z/2+.4)
        self.assertEqual(guards[0]["reqs0"],[dict(lvar="G1007",op="==",rvar=False)])
        for k,z in ((2,42),(99,46)):
            e=ev[f"#{k}#"]
            self.assertEqual(e["pos"],[86,3,z,0])
            self.assertEqual(e["reqs0"],[dict(lvar="G1007",op="==",rvar=True)])
        self.assertEqual(ev["#99#"]["dest"],dict(mapid="M406",evid=1))
        self.assertEqual(ev["#10#"]["pos"],[88,3,35,2])
        self.assertEqual(ev["#89#"]["pos"],[88,3,34,0])

    def test_three_proofs_without_a_starting_purse(self):
        room=json.loads((PROJECT/"data/map.json").read_bytes())
        enemies=json.loads((PROJECT/"data/enemy.json").read_bytes())
        road=room["M368"]
        self.assertGreater(road["encntrate"],0)
        groups=[g for g in road["encount"] if g["rate"] and g.get("rt_if")=="G967"]
        for earlier in (True, False):
            awards=[sum(enemies[e["id"]]["money"] for e in group["enemies"]) for group in groups
                    if ("G936" in (group.get("rt_if2"),group.get("rt_if")))==earlier
                    and (group.get("rt_ifnot")=="G936")!=earlier]
            self.assertGreaterEqual(len(awards),3)
            self.assertGreaterEqual(min(awards),150+200)


def fees(tag):
    import playbot
    # Seed only the meter so the first walk is short. Keep the active road's
    # encounter table, random draw, combat and victory payouts unchanged.
    steps=["wait 3774",*ask(369,50,24),
           "warp M369 7 20","wait 2188","hold left 911","untilmap M368 28000","wait 1960",
           TRACE,CHECK,"hold left 3684","wait 2287","untilmap M368 108000","wait 1968",TRACE,CHECK,
           *ask(368,98,23),
           "warp M368 146 25","wait 2196","hold right 997","untilmap M369 28000","wait 3174",
           "warp M369 82 21","wait 2196","hold down 721","untilmap M371 28000","wait 2093",
           *ask(371,66,23),
           "warp M371 82 20","wait 2207","hold down 700","untilmap M369 28000","wait 2451",
           *ask(369,50,24),"wait 2046","untilmap M369 20000","wait 1385",TRACE,
           *ask(369,50,24),"wait 572"]
    flags=IDE+",G990,G1227=122,G924=0,ENCOUNTER=95"
    _,late=playbot._launch(tag,"M903",27,22,steps,lead="P106",party="P140,P138,P105",
            lv="26",vars_=flags,choice="0,0,0,0",hidden=True,quiet=True,laptop=True,
            fast=True,secs=248,extra=[tag,"clock 12"])
    assert not late


def verify_fees(tag):
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    rows=[s for s in log.splitlines() if s.startswith("[WINTER]")]
    print(tag,*rows,sep="\n",flush=True)
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|NOT set|compile error|STUCK",log)
    assert len(rows)==13 and all(" V1 " in s and s.endswith(" TP106,P140,P138,P105") for s in rows)
    assert log.count("VICTORY!!")==1
    assert "[TRAIL] M368 E95" in log
    assert log.count("Two hundred, Unicorn. Fox masks don't grow on trees.")==1
    assert log.count("General Furayaru. One less witness.")==1
    assert log.count("For a Unicorn, two hundred.")==1
    assert log.count("For a yoke? Sit, then.")==1
    assert "Sold you the heavy one, didn't I." in log
    for i,target in ((0,13),(4,7),(6,7),(8,13),(11,13)):
        assert f" D{target} " in rows[i]
    coins=[int(re.search(r" Z(\d+) I",s)[1]) for s in rows]
    prize=coins[3]
    assert prize>=450
    assert coins==[100]*3+[prize]*4+[prize-150]*2+[prize-350]*4
    assert [int(re.search(r" C(\d+) O",s)[1]) for s in rows]==[0]*5+[1]*2+[2]*2+[3]*4
    assert all(" O121 " in s and " MM374 " in s for s in rows[-3:])



def prior(tag):
    import playbot
    # An entire earlier Unicorn road, through the storm and the marker. The
    # Ojatara opening must clear the shared steps but keep earlier verdicts.
    flags=("G831,G832,G833=3,G834,G835,G836,G837,G838,G839,G840,G845,G853,G854,G855,G856,G859,G860,G861,"
           "G869,G876,G879,G880,G881,G882,G883=4,G891,G892,G893,G894,G895,G898,G899,"
           "G903,G904,G906,G909,G916,G917,G232=13,G968,G969,G971,G972,G973,G974,G975=3,G978,G979,G980,G981,G982,"
           "G985,G986,G987,G988,G989,G990,G991,G992,G994,G996,G998,G1000,G1001,G1002,"
           "G1004,G1006,G1007,G1008,G1009,G1010,G1020,G1021,G1022,G1023,G1025,G1026,"
           "G1027,G1029,G1031,G1036,G1037,G1240,G920,G921,G922,G924=3,G926,G927,G929,"
           "G932,G933,G934")
    if tag.endswith("_plain"):
        flags=flags.split(",G968")[0]
    if tag.endswith("_paid"):
        flags+=",G1454"
    seq=["wait 3226","warp M368 37 20","until G918 27000","untilmap M368 30000","wait 1414",TRACE,CHECK,
         "warp M368 146 25","wait 1820","hold right 1051","untilmap M369 29000","wait 1956",TRACE,CHECK,
         "warp M370 25 16","untilmap M370 37000","wait 2653",TRACE,CHECK,"wait 420"]
    _,late=playbot._launch(tag,"M903",27,22,seq,lead="P105",party="P138",lv="31",
            vars_=flags,choice="1",hidden=True,quiet=True,laptop=True,fast=True,secs=113,extra=[tag,"clock 12"])
    assert not late


def verify_prior(tag):
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    rows=[s for s in log.splitlines() if s.startswith("[WINTER]")]
    print(tag,*rows,sep="\n",flush=True)
    assert len(rows)==3 and "BOT finished" in log and "NOT reached" not in log
    assert all(" V1 " in s and " C0 " in s and s.split(" F")[1][0]=="0" for s in rows)
    assert all(" MM370 " in s for s in rows[:2])
    assert " O122 " in rows[2] and any(" MM"+m+" " in rows[2] for m in ("368","371","372"))
    assert rows[2].endswith(" TP105,P138,P106")
    assert re.findall(r"\[TRAIL\].* R([01])",log)==[str(int(tag.endswith("_paid")))]*3


def hand(tag):
    """One ordinary press from just south of the seam or across the passage."""
    import playbot
    pos,face={"guard":("85.5 38.5","85 40"),"touch":("88 33","88 35"),
              "hand":("88.5 33.16","88 35")}[tag.rsplit("_",1)[1]]
    seq=["wait 3190","warp M405 "+pos,"wait 2404","face "+face,"wait 624",CHECK,
         "tap z","wait 2048","untilmap M405 41000","wait 1200",CHECK,"wait 644"]
    _,late=playbot._launch(tag,"M903",27,22,seq,lead="P106",party="P140,P138",
            lv="34",vars_=MINE+",G1006",hidden=True,quiet=True,laptop=True,
            fast=False,secs=84,extra=[tag,"hear","clock 12"])
    assert not late


def verify_hand(tag):
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    rows=[s for s in log.splitlines() if s.startswith("[JADE]")]
    print(tag,*rows,sep="\n",flush=True)
    assert len(rows)==2 and "BOT finished" in log and "NOT reached" not in log
    if tag.endswith("_guard"):
        assert all(" D100 I0 G100 V1" in s for s in rows)
        assert len(re.findall(r"HEAR SAY .*Mine-mouth Iuchi",log))==1
        assert len(re.findall(r"HEAR END ",log))==1
        assert "HEAR CUT" not in log and "Got Raw Jade" not in log
        return
    assert all("D100" not in s and " V1" in s for s in rows)
    assert "Mine-mouth Iuchi:" not in log and "HEAR CUT" not in log
    assert " I0 G100 " in rows[0]
    if tag.endswith("_touch"):
        assert " D10 " in rows[0] and " I2 G101 " in rows[-1] and "An empty seam." not in log
        assert len(re.findall(r"HEAR SAY .*A seam of raw jade",log))==1
        assert len(re.findall(r"HEAR END ",log))==1
    else:
        # Approaching from just outside the contact volume must not Check
        # the guard through the jade or give items before touching the seam.
        assert rows==[rows[0]]*2 and " D-1 " in rows[0]


def jade(tag):
    import playbot
    def check(x,z,focus):
        return [f"warp M405 {x} {z}","wait 1453","face "+focus,"wait 526",CHECK,
                "tap z","wait 2123","untilmap M405 31000","wait 518",CHECK]
    seq=["wait 3518","warp M405 36 10","until G1006 23000","untilmap M405 30000","wait 2116",
         "warp M903 27 22","wait 1654","warp M405 88 33","wait 2116",
         *check(88,33,"88 35")[2:],*check(86,34,"88 35"),*check(89,34,"88 35"),
         *check(84,37.5,"85 40"),
         "warp M405 86 39","wait 2283","hold up 808","wait 1566",CHECK,
         "warp M903 27 22","wait 2515",*check(88,33,"88 35"),"wait 458"]
    _,late=playbot._launch(tag,"M903",27,22,seq,lead="P106",party="P140,P138",
            lv="34",vars_=MINE,hidden=True,quiet=True,laptop=True,
            fast=True,secs=115,extra=[tag,"clock 12"])
    assert not late


def verify_jade(tag):
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    rows=[s for s in log.splitlines() if s.startswith("[JADE]")]
    print(tag,*rows,sep="\n",flush=True)
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|NOT set|compile error|STUCK",log)
    assert "ARRIVE M406" not in log and len(rows)==11
    assert " D10 I0 G100 V1" in rows[0]
    assert all(" I2 G101 V1" in s for s in rows[1:])
    assert all(" D10 " in rows[k] for k in (2,4,9)) and " D100 " in rows[6]
    assert log.count("Got Raw Jade x2.")==1 and log.count("An empty seam.")>=3
    guard="The gallery's blocked from this side."
    assert guard in log and guard not in log.split(rows[6])[0] and guard not in log.rsplit(rows[7],1)[1]


def galleries(tag):
    import playbot
    # Cross both original portals, fight each gallery, inspect the vacated
    # marker and the foreman's desk, then let the guardian return us to camp.
    def fight(flag,mid):
        return [f"until G{flag} 24000",f"untilmap M{mid} 95000","wait 2461",CHECK]
    def cross(mid):
        return [f"warp M{mid} 86 40","wait 1648","hold up 1134",
                f"untilmap M{mid+1} 17500","wait 2359",CHECK]
    def press(focus):
        return ["face "+focus,"wait 484",CHECK,"tap z","wait 1752",CHECK]
    seq=["wait 3461","warp M405 36 10","until G1006 21000","untilmap M405 27000","wait 2048",
         "warp M405 70 20",*fight(1007,405),
         "warp M405 84 37.5","wait 1851","face 85 40","wait 718",CHECK,*cross(405),
         "hold up 1198",*fight(1008,406),
         "warp M406 37.5 33.5","wait 1791",*press("38 35"),*press("38 35"),*cross(406),
         "warp M407 64 22","wait 1410","hold left 1185","until G1009 18000","until G1010 91000",
         "untilmap M404 28000","wait 3810",CHECK,TRACE,
         "warp M407 56 21","wait 2734",CHECK,
         "warp M404 46 22","wait 3624",CHECK,TRACE,"wait 395"]
    flags=MINE+(",G930,G970" if tag.endswith("_note") else "")
    _,late=playbot._launch(tag,"M903",27,22,seq,lead="P106",party="P140,P138",
            lv="40",vars_=flags,hidden=True,quiet=True,laptop=True,
            fast=True,secs=236,extra=[tag,"clock 12"])
    assert not late


def verify_galleries(tag):
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    rows=[s for s in log.splitlines() if s.startswith("[GALLERY]")]
    print(tag,*rows,sep="\n",flush=True)
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|NOT set|compile error|STUCK",log)
    assert all(s.endswith(" V1 TP106,P140,P138") for s in rows)
    assert [s.split()[1] for s in rows]==["M405"]*2+["M406"]*6+["M407","M404","M407","M404"]
    assert all(" D100 " not in s for s in rows) and "Mine-mouth Iuchi:" not in log
    assert " D-1 " in rows[1]
    assert all(" G1000 " in s for s in rows[:3])
    assert all(" G1100 " in s for s in rows[3:9])
    assert all(" D9 " in rows[k] for k in (4,6))
    assert " L0 " in rows[4] and all(" L1 " in s for s in rows[5:])
    assert log.count("VICTORY!!")==3 and log.count("Got The Foreman's Ledger.")==1
    assert "The foreman's empty desk." in log
    note=int(tag.endswith("_note"))
    assert log.count("Got Nihime's Note.")==note
    assert all(f" G1111 L1 Y1 K2 N{note} O144 " in s for s in rows[-3:])
    assert log.count("Got Jade-tipped Yumi.")==log.count("Got Jade-backed Katana x2.")==1


if __name__=="__main__":
    if sys.argv[1:2] not in (["--verify"],["--engine"]):unittest.main()
    failures=[]
    for case in sys.argv[3:]:
        launch,verify={"fees":(fees,verify_fees),"prior":(prior,verify_prior),
                       "paid":(prior,verify_prior),"plain":(prior,verify_prior),
                       "note":(galleries,verify_galleries),"mine":(galleries,verify_galleries),
                       "guard":(hand,verify_hand),"touch":(hand,verify_hand),
                       "hand":(hand,verify_hand),"jade":(jade,verify_jade)}[case]
        label="trail_"+sys.argv[2]+"_"+case
        if sys.argv[1]=="--engine":launch(label)
        try:verify(label)
        except AssertionError as error:failures.append(AssertionError(label,error))
    if failures:raise ExceptionGroup("Tribunal and travel checks",failures)
