"""Exercise Last Watch event ownership, original branches and hand contact."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import last_watch as w

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"_art/preview/bot"
TRACE = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
VISITS = {"offer": "audience trail request accept", "road": "arm wrap tight bound cover look graze shafts son",
          "gift": "report teacher late laugh offer jade take oath", "lone": "arm wrap tight bound",
          "stop": "cover look graze shafts"}


class LastWatch(unittest.TestCase):
    def setUp(self):
        maps = json.loads((ROOT/"_tools/rpgcobo-tool/project/data/map.json").read_bytes())
        self.before = {mid: w.original(maps[mid],mid) for mid in w.PAGES}
        self.after = deepcopy(self.before)
        w.stage(self.after)
        for mid in w.PAGES:
            if w.PREFIX in str(maps[mid]):
                self.assertEqual(maps[mid], self.after[mid])

    def test_inverse(self):
        again = deepcopy(self.after)
        w.stage(again)
        self.assertEqual(again, self.after)
        for mid,n in (("M504",15),("M140",14)):
            self.assertEqual(str(again[mid]).count(w.PREFIX),n)
            self.assertEqual(w.original(again[mid],mid),self.before[mid])

    def test_choices(self):
        pages=self.after["M504"]["event"]["#11#"]["page"]
        yes,no=pages[1]["cmdblock"][-1]["cmdblocks"]
        self.assertEqual(yes[0],w.cue("accept"))
        self.assertEqual(no[-1],w.cue("end"))
        self.assertEqual(yes[-1]["lvar"],"G1870")
        claim=pages[3]["cmdblock"]
        self.assertLess(claim.index(w.cue("take")),claim.index(w.cue("oath")))
        self.assertEqual(claim[-4],w.cue("end"))
        self.assertEqual(claim[-3]["itemid"],"W164")
        self.assertEqual(claim[-1]["lvar"],"G1874")
        road=self.after["M140"]["event"]
        bind,wait=road["#87#"]["page"][0]["cmdblock"][2]["cmdblocks"]
        self.assertFalse(wait)
        self.assertEqual(bind[-1]["lvar"],"G1871")
        son=road["#88#"]["page"][0]["cmdblock"]
        self.assertEqual(son[-2],w.cue("end"))
        self.assertEqual(son[-1]["lvar"],"G1872")
        for n in (89,90,91):
            key=f"#{n}#"
            self.assertEqual(road[key],self.before["M140"]["event"][key])

    def test_grip(self):
        from last_watch_assets import handoff,wrist
        for f in range(40,160):
            h=handoff(f,surface=True)
            for sign in (+1,-1):
                if f<=96:
                    lord=wrist(f,sign,"lord")[0]
                    self.assertAlmostEqual(.74-lord[2],h[2])
                    self.assertAlmostEqual(h[1]-lord[1],.0726 if sign>0 else .0859)
                if f>=84:
                    hida=wrist(f,sign,"hida")[0]
                    self.assertAlmostEqual(hida[2],h[2])
                    self.assertAlmostEqual(h[1]-hida[1],.0772 if sign>0 else .0709)

    def test_packed_palms(self):
        # Measure the underside of the actual studded W164 rather than a
        # constant radius. A carry pose can hit its wrist goals edge-on.
        import numpy as np
        from human_fit import Mesh, frame, mesh, read, skin
        from last_watch_assets import handoff
        club=Mesh(read("resource/native_environment/watch_club.mdl"))
        t=club.points[club.faces[0].astype(int).reshape(-1,3)]/32.
        scale=.01125
        for name,shape,width,base in (("trav_natsuko",[.99,1.1483,1.025],1.075,0),
                                      ("side_kisada",[1.233,1.27,1.243],1.,160)):
            body,_=mesh("native_human/"+name)
            weights=body.weights()
            for side in "NF":
                fingers=tuple(k+side for k in ("hand","thumb","index","middle","ring","little"))
                bones=[i for i,b in enumerate(body.bones) if b.startswith(fingers)]
                ids=np.flatnonzero(weights[:,bones].sum(1)>.45)
                self.assertGreater(len(ids),100)
                for f in ((40,84,91,96) if base else (84,91,96,150)):
                    pose=frame("native_environment/watch_hands",base+f)
                    across=(pose["index"+side+"2"]-pose["little"+side+"2"])[3,:3]
                    self.assertLess(abs(across[1]),.1*np.linalg.norm(across))
                    points=skin(body.points[ids],weights[ids],body.bones,pose,width)*np.array(shape)*scale
                    p=points[:,[2,1,0]]*([1,1,-1] if base else [-1,1,1])
                    p+=[0.,0.,.74 if base else 0.]
                    p-=handoff(f,surface=True)
                    p=p[np.linalg.norm(p[:,1:],axis=1)<.051]
                    tri=t[(t[:,:,0].max(1)>=p[:,0].min()) & (t[:,:,0].min(1)<=p[:,0].max())]
                    a=tri[:,0]
                    b,c=tri[:,1]-a,tri[:,2]-a
                    det=b[:,0]*c[:,2]-b[:,2]*c[:,0]
                    det[abs(det)<1.e-10]=np.nan
                    gap=float("inf")
                    for x,y,z in p:
                        u=((x-a[:,0])*c[:,2]-(z-a[:,2])*c[:,0])/det
                        v=((z-a[:,2])*b[:,0]-(x-a[:,0])*b[:,2])/det
                        h=a[:,1]+u*b[:,1]+v*c[:,1]
                        gap=min(gap,h[(u>=0)&(v>=0)&(u+v<=1)].min(initial=.5)-y)
                    self.assertLess(abs(gap),.001,(name,side,f,gap))


def verify(tag,case):
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable",log)
    seen=re.findall(r"^\[POST\] M\d+ (\w+) A(\d+) P(\d+) B1 W0$",log,re.M)
    assert [k for k,a,p in seen]==VISITS[case].split(),seen
    for key,count,props in seen:
        assert (folder/f"{tag}_{key}.png").stat().st_size>4096,key
        assert int(count)==(3 if key in ("graze","shafts") else 1),key
        if key in ("offer","jade","take","oath"):
            assert int(props)==1
        if key in ("graze","shafts"):
            assert int(props)==2
        if key in ("tight","bound"):
            assert int(props)==3
    if case=="stop":
        assert "[POST-STOP] release1 scale1 skin1 visible1" in log
    if case=="offer":
        assert log.count("Two men still have the watch") == 2
        assert log.index("CHOICE 1: I need to prepare.") < log.index("CHOICE 0: Take the watch.")
    assert log.count("Got Kisada's Tetsubo.")==int(case=="gift")
    if case=="gift":
        assert "Go easy on the old man." in log and "Summer at Kyuden Hida." not in log
    n={"offer":1,"road":3,"lone":2,"gift":5,"stop":3}[case]
    team=1 if case=="lone" else 8
    end=f"clear1 objects0 hero1 team{team} G"+("1"*n).ljust(5,"0")+f" W{int(n==5)}"
    room="M504" if case in ("offer","gift") else "M140"
    assert f"[POST-END] {room} {end}" in log,end
    print(tag,len(seen),end,flush=True)


def main(case,label,review):
    import playbot
    from test_watch import FLAGS
    assert re.fullmatch(r"[a-z0-9]+",label)
    tag="last_"+label+"_"+case
    if not review:
        flags=FLAGS
        if case!="lone":
            flags+=",G1162=1"
        n={"offer":0,"road":1,"lone":1,"gift":4,"stop":2}[case]
        flags+="".join(f",G{1870+i}" for i in range(n))
        hall=case in ("offer","gift")
        mid="M504" if hall else "M140"
        coords="52 52.6" if hall else ("118 20.5" if case=="stop" else "73 19.5")
        steps=["wait 3911",TRACE,f"warp {mid} {coords}","wait 3247"]
        choices="0"
        if hall:
            if case=="offer":
                steps+=["talkto 52 55","wait 5520","talkto 52 55","until G1870 27100"]
                choices="1,0"
            else:
                steps+=["talkto 52 55","until G1874 30400","wait 1391","talkto 52 55","wait 1550"]
        if case in ("road","lone"):
            steps+=["talkto 73 22","until G1871 21900","wait 1191","talkto 73 22","wait 2333"]
            if case=="road":
                steps+=["goto 117 19 19800","wait 787"]
        if case in ("road","stop"):
            steps+=["talkto 118 23","until G1872 23200"]
        steps+=["wait 1228",TRACE,"shot "+tag+"_field","wait 733"]
        _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,choice=choices,lead="P100",lv="61",
                               hidden=True,laptop=True,quiet=True,fast=True,secs=167,
                               extra=[tag,"clock 11.","encinc 0"])
        assert not late
    verify(tag,case)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            main(case,sys.argv[2],sys.argv[1]=="--verify")
    else:
        unittest.main()
