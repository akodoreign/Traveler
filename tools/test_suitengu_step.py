"""Check the central offering and the other boat at the western lantern."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import human_fit as h
import numpy as np
from PIL import Image
import suitengu_step as scene

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
POST="G1206,G1207,G1209,G1801,G1221,G1686=1,G1687,G1244=18,G385"
CASES={
    "rensei":("P101","P104","1"),
    "guest":("P104","","1"),
    "eight":("P103","","1"),
    "settled":("P103","","1"),
    "water":("P101","P103","00"),
    "leave":("P103","P101","21"),
    "cut":("P102","P104","1")
}


class SuitenguStep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room=json.loads((h.PROJECT/"data/map.json").read_bytes())["M220"]
        cls.old=scene.original(cls.room,"M220")

    def test_inverse(self):
        maps={"M220":deepcopy(self.old)}
        for _ in range(2):
            scene.stage(maps)
            self.assertEqual(maps["M220"],self.room)
            self.assertEqual(scene.original(maps["M220"],"M220"),self.old)
        old,new=self.old["event"],self.room["event"]
        self.assertEqual({key for key in old if old[key]!=new[key]},{"#26#"})
        self.assertEqual(new["#26#"]["pos"],[105,4,33,2])
        for k in (18,31,112,113,114):
            self.assertEqual(old[f"#{k}#"],new[f"#{k}#"])
        self.assertEqual(new["#113#"]["pos"],[98.48,4,34.12,2])
        scene.body(maps["M220"]).pop(0)
        with self.assertRaises(ValueError):scene.stage(maps)

    def test_both_results_after_each_write(self):
        before,options=scene.body(self.old)
        new=scene.body(self.room)
        self.assertEqual(new[:3],[scene.cue("offer"),before,scene.cue("end")])
        original=options["cmdblocks"]
        pray,meditate,leave=new[3]["cmdblocks"]
        self.assertEqual(leave,[])
        self.assertEqual(pray[:1],original[0][:1])
        self.assertEqual(meditate[:2],original[1][:2])
        for i,(arm,keys) in enumerate(((pray,("cloud","clear")),(meditate,("rensei","guest")))):
            for j,k in enumerate(keys):
                line,=original[i][-1]["cmdblocks"][j]
                self.assertEqual(arm[-1]["cmdblocks"][j],[scene.cue(k),line,scene.cue("end")])
        self.assertNotIn("G168",str(new))

    def test_stone_contact(self):
        env=h.table("native_environment/index.json")["M220"]
        door,=[d for d in env["doors"] if d["x"]==52]
        self.assertEqual(door["stoop"],"town_door_stoop_half")
        upper=h.mesh("native_environment/"+door["stoop"])[0].points
        lip=upper[upper[:,1]>.49]+[door["x"],door["grade"],door["z"]]
        points=h.mesh("native_environment/suitengu_offerings")[0].points*.015+[52.5,2.49872,16.710]
        self.assertTrue(np.all(points[:,0]>lip[:,0].min()) and np.all(points[:,0]<lip[:,0].max()))
        self.assertGreater(points[:,2].min(),lip[:,2].min())
        self.assertLess(points[:,2].max(),door["z"]-.0724)
        self.assertTrue(0.<points[:,1].min()-lip[:,1].max()<.001)

    def test_visitor_clothing(self):
        # Read back the exported tracks, including Rensei and Tamotsu's
        # distinct heel turns, using each Traveler's own tailored mesh.
        for i,who in enumerate(("natsuko","rensei","gendo","shizue","haruki","mitsue","tamotsu","sayo")):
            obj=h.mesh(h.game_person("trav_"+who)[1]["path"])[0]
            start=0 if i==1 else 252 if i==6 else 126
            under=obj.points[:,1]<62.
            weights=obj.weights()[under]
            for f in (0,26,32,45,51,60,66,82,106,125):
                pose=h.frame("native_environment/suitengu_kneel",start+f)
                shape=h.skin(obj.points[under],weights,obj.bones,pose)
                height=shape[:,1].min()*11.25-(1.5 if i==0 else 0.)
                self.assertTrue(0.<height<2.,(who,f,height))


def launch(label,k):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    tag=f"salt_{label}_{k}"
    leader,extra,keys=CASES[k]
    flags="G060=12,G362"
    if k in ("leave","eight","settled"):flags+=","+POST
    approach=["warp M220 105 30.65","wait 9520" if k=="settled" else "wait 4578"]
    if k in ("eight","leave"):
        # Walk in from the west so followers settle away from #26.
        approach=["warp M220 101.68 30.34","wait 4786","goto 104.96 31.44 6284","wait 421"]
    steps=["wait 3424",TRACE,*approach,"face 105 33","wait 766",TRACE]
    for j,answer in enumerate(keys):
        if k=="leave" and j==1:
            steps+=["goto 98.65 32.2 7731","face 98.48 34.12","wait 722",TRACE]
        steps+=["hold z 219","wait 1840","untilmap M220 22252","wait 951",TRACE]
    steps+=["shot "+tag+"_end","wait 472"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=leader,party=extra,vars_=flags,
        lv="41",hidden=True,laptop=True,quiet=True,fast=True,choice=",".join(keys),
        extra=[tag,"clock 12","clockspeed 0","encinc 0"],secs=103)
    assert not late


def verify(label,k):
    tag=f"salt_{label}_{k}"
    folder=OUT/tag
    text=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in text and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|field unavailable|cast unavailable",text)
    rows=[s.split()[1:] for s in text.splitlines() if s.startswith("[SALT-END]")]
    shots=[s.split()[1:] for s in text.splitlines() if s.startswith("[SALT]")]
    lead,party,answers=CASES[k]
    assert len(rows)==2+len(answers)+int(k=="leave") and rows[1][1]=="D26",rows
    team=rows[0][-1][1:].split(",")
    if k in ("eight","settled"):
        assert sorted(team)==[f"P{i}" for i in range(100,108)] and team[0]=="P103"
        if k=="settled":
            assert "[SALT-READY] 52.500 15.325 D26 T1 C0 B0" in text
    else:assert team==([lead,party] if party else [lead])
    assert all(row[-1]==rows[0][-1] for row in rows+shots)
    checks=re.findall(r"^\[SALT-MP\] (P\d+) (\d+)/(\d+)",text,re.M)
    assert len(checks)==len(rows)*len(team),checks
    for i,row in enumerate(rows):
        assert row[2:4]==["V1","H0"],rows
        visit=checks[i*len(team):(i+1)*len(team)]
        assert [p for p,_,_ in visit]==team
        restored=i>=2 and answers=="1"
        assert all(int(mp)==(int(cap) if restored else 0) for _,mp,cap in visit),visit
        casters=sum(int(cap)>0 for _,_,cap in visit)
        if answers=="1":assert casters
        assert row[4]=="M"+str(casters if restored else 0),rows
        assert row[5]=="T"+str(int(k=="leave" or (k=="water" and i<=1))),rows
        if i:
            assert row[0]=="M220"
            if k in ("leave","eight","settled"):
                assert row[6:9]==["G110" if k=="leave" and i==4 else "G100","O18","B1"],row
    assert text.count("Suitengu's shrine. Rope")==1+int(k=="water")
    # The hirer may be present to the right of the stair. The camera
    # hides only his own active body, then gives it back on release.
    before=re.findall(r"^\[SALT-FREE\] E(\d)",text,re.M)
    seen=re.findall(r"^\[SALT-NEAR\] (\w+) E(\d) H(\d)",text,re.M)
    # Visitors can meet the hirer before G385. When Rensei is present
    # the #31 gate instead requires the actual port permission.
    present=str(int("P101" not in team or k in ("eight","leave","settled")))
    assert before[:2]==[present,present] and len(seen)==len(shots),(before,seen)
    assert all((v,h)==("0",present) for _,v,h in seen),seen
    wanted=["offer963"]
    if answers=="1":
        name="rensei" if k in ("rensei","eight","settled") else "guest"
        assert text.count("Rensei kneels")==int(name=="rensei")
        assert text.count("You kneel")==int(name=="guest")
        wanted += [name+str(ms) for ms in ([394,1627] if k=="cut" else [394,1627,2674,3312])]
    if k=="water":
        wanted+=["cloud310","cloud1477","cloud2881","clear728"]
        assert text.count("cleanse: 1 Taint lifted")==text.count("cleanse: 0 Taint lifted")==1
        assert text.count("offering water clouds over")==text.count("nothing in you for it to take")==1
    if k=="leave":
        assert rows[3][1]=="D113" and text.count("You set the boat down.")==1
        assert "cleanse:" not in text and "MP restored." not in text
    assert [s[0] for s in shots]==wanted,shots
    def color(key):
        with Image.open(folder/f"{tag}_{key}.png") as img:
            return np.asarray(img.convert("RGB").resize((960,540)))[197:245,449:507].mean((0,1))
    red,green,blue=color("offer963")
    assert green>red+27 and blue>red+27,(red,green,blue)
    if k=="water":
        a,b,c,d=map(color,("cloud310","cloud1477","cloud2881","clear728"))
        assert b[0]-a[0]>70 and b[0]>b[2]
        assert np.max(np.abs(a-c))<25 and np.max(np.abs(a-d))<25
    for key,owner,props,hero,mp,taint,_ in shots:
        assert owner=="O1" and props==("H11" if key=="cloud1477" else "H10"),shots
        assert hero==("P101" if key.startswith("rensei") else lead if key.startswith("guest") else "none")
        assert (folder/f"{tag}_{key}.png").stat().st_size>4096
    print(tag,len(shots),rows[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for k in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],k)
            verify(sys.argv[2],k)
    else:unittest.main()
