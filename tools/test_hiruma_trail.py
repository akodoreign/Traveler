"""Run -m unittest test_hiruma_trail, or --engine LABEL CASE... for local captures."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

import numpy as np
import human_fit as h
import hiruma_trail as story
import hiruma_trail_assets as art
import motfile

ROOT=Path(__file__).resolve().parents[1]
TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
OUT=ROOT/"_art/preview/bot"
OVERLAY=None
FULL="P105,P106,P102,P103,P107,P101,P104,P100"
CASES="named eight route retreat legacy visitor cut wrong".split()
STONE="stone511 stone1718 chant210 chant1620 chant3461 father1382".split()
RIDGE="reach817 reach2599 part164 part1092 crest1232 map719 map1743".split()
# Warp only within the current room to shorten long corridor approaches.
# Actual border events and their destinations still drive each transition.
MAZE=[(458,159,20,"right",459),(459,5,28,"left",465),(465,62,58,"up",466),
      (466,62,6,"down",467),(467,5,28,"left",468),(468,5,28,"left",469),
      (469,118,28,"right",460)]


def export(name):
    if OVERLAY:return (OVERLAY/name).read_bytes()
    return h.read("resource/native_environment/"+name)


class HirumaTrail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        world=json.loads((h.PROJECT/"data/map.json").read_bytes())
        cls.maps={m:world[m] for m in story.BEATS}
        cls.plain={m:story.original(room,m) for m,room in cls.maps.items()}

    def check_pair(self,plain):
        trial=deepcopy(plain)
        for _ in range(2):
            story.stage(trial)
            for mid,room in trial.items():
                self.assertEqual(json.dumps(story.original(room,mid)),json.dumps(plain[mid]))
                self.assertEqual(list(room["event"]),list(plain[mid]["event"]))
                for key,e in room["event"].items():
                    if key!="#5#":self.assertEqual(e,plain[mid]["event"][key])
        self.assertEqual(str(trial).count(story.PREFIX),9)
        return trial

    def test_reversal(self):
        trial=self.check_pair(self.plain)
        if not OVERLAY:self.assertEqual(trial,self.maps)
        for mid in trial:
            only={mid:deepcopy(trial[mid])}
            story.stage(only)
            self.assertEqual(only[mid],trial[mid])
        a=trial["M458"]["event"]["#5#"]["page"][0]["cmdblock"]
        self.assertEqual([a[i] for i in (1,3,5,7)],list(map(story.cue,["stone","chant","father","end"])))
        event=trial["M460"]["event"]["#5#"]
        b,old=event["page"]
        original=self.plain["M460"]["event"]["#5#"]["page"]
        self.assertEqual(old,original[1])
        b=b["cmdblock"]
        self.assertEqual(b[3:6],[story.cue("part"),original[0]["cmdblock"][1],story.cue("crest")])
        self.assertEqual(b[-2:],[story.cue("end"),original[0]["cmdblock"][4]])
        self.assertEqual(b[-1]["cmdblocks"][0][-1]["dest"]["mapid"],"M461")
        self.assertEqual(b[-1]["cmdblocks"][1][0]["pos"],[-2.,0])
        self.assertEqual(a[0],story.CHECK)
        self.assertEqual(b[0],story.CHECK)
        for decision in [a[6],b[2],b[8]]:
            named,guest=decision["cmdblocks"]
            self.assertIn("Natsuko",str(named))
            self.assertNotIn("Natsuko",str(guest))
            self.assertEqual(guest[0]["name"],"")
        del b[3]
        with self.assertRaises(ValueError):story.stage(trial)

    def test_authoring_and_directions(self):
        import gen_maps as gm
        self.check_pair({k:{"event":gm.make(k)[1].ev} for k in self.maps})
        self.assertEqual(gm.MAZE_SEQ,art.DIRS)
        self.assertEqual("".join(d[0].translate(str.maketrans("rlud","ewns")) for _,x,z,d,_ in MAZE),art.DIRS)
        self.assertEqual(["M"+str(v) for _,x,z,d,v in MAZE[:-1]],gm.MAZE)

    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            art.build(folder)
            self.assertEqual(len(list(folder.iterdir())),5)
            for f in folder.iterdir():
                self.assertTrue(f.read_bytes()==export(f.name),f.name)
        points=h.Mesh(export("trail_cuts.mdl")).points/32
        self.assertTrue(np.all((points[:,1]>.42)&(points[:,1]<.84)))
        self.assertGreater(np.ptp(points[:,0]),.36)
        self.assertGreater(np.ptp(points[:,2]),.087)

    def test_touch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"seek.mot"
            path.write_bytes(export("trail_seek.mot"))
            parts=motfile.load(path)["parts"]
        body,coat=[h.mesh(k["path"])[0] for k in h.person("trav_natsuko",runtime=True)[:2]]
        hands={}
        for side,tag in [(-1,"N"),(1,"F")]:
            mask=[i for i,b in enumerate(body.bones) if b.startswith(("index"+tag,"middle"+tag))]
            weights=body.weights()
            keep=weights[:,mask].sum(1)>.2
            hands[side]=body.points[keep],weights[keep]
        def skin(points,w,mesh):
            return h.skin(points,w,mesh.bones,world,width=1.075)*art.SIZE/[1.075,1.,1.075]
        for f in (53,67,81,95,109,123,137,141,150,280,281):
            world={}
            for b in parts:
                world[b["id"]]=world[b["name"]]=h.matrix(b["keys"][f])@world.get(b["parent"],np.eye(4))
            if f<202:
                pts=skin(*hands[-1],body)@art.yaw(-np.pi/2)+art.READ
                self.assertLess(np.linalg.norm(pts-art.touch(f),axis=1).min(),.0015,f)
            else:
                for s,hand in hands.items():
                    pts=skin(*hand,body)+art.PUSH
                    self.assertLess(np.linalg.norm(pts-art.TIPS[s],axis=1).min(),.0015,(f,s))
            if f in (53,281):
                low=coat.points[:,1]<20.
                y=skin(coat.points[low],coat.weights()[low],coat)[:,1].min()
                gap=y+(.0254 if f<202 else -.0016)
                self.assertTrue(0<=gap<.0016,(f,gap))

    def test_legacy_scout_clearance(self):
        # All eight body widths differ. Measure the skin rather than
        # projecting the palm centre onto the stone's tangent plane.
        src=(h.PROJECT/"plugin/rokugan/RokuganHirumaTrail.sk").read_text(encoding="utf-8")
        def offsets(key):
            row=src.split("local "+key+"=[",1)[1].split("];",1)[0]
            return np.fromstring(row,sep=",")
        seated,forward=offsets("seated"),offsets("approach")
        names="natsuko rensei gendo shizue haruki mitsue tamotsu sayo".split()
        width=(1.075,1.045,1.025,1.045,1.,1.045,1.14,1.)
        frames=[]
        for f in (53,81,109,137):
            world={}
            for b,k in zip(art.PARTS,art.pose(f),strict=True):
                world[b["id"]]=world[b["name"]]=h.matrix(k)@world.get(b["parent"],np.eye(4))
            frames.append(world)
        for i,n in enumerate(names):
            name="trav_"+n
            role=h.table("native_chara/roster.json")[name]
            scale=.01125*np.array(role["proportions"])
            mesh=h.mesh(h.person(name,runtime=True)[0]["path"])[0]
            weights=mesh.weights()
            mask=[j for j,b in enumerate(mesh.bones) if b.startswith(("middleN","indexN"))]
            keep=weights[:,mask].sum(1)>.2
            origin=art.READ-art.STONE+[0,seated[i]-seated[0],forward[i]]
            for world in frames:
                hand=h.skin(mesh.points[keep],weights[keep],mesh.bones,world,width=width[i])*scale
                tip=origin+hand@art.yaw(-np.pi/2)
                gap=min(art.surface(x,y)-z for x,y,z in tip[tip[:,2].argsort()[-6:]])
                self.assertTrue(-.0001<gap<.010,(name,gap))

def crew(k):
    if k=="visitor":return "P103,P101"
    return "P100" if k=="named" else FULL


def border(mid,x,z,key,target):
    return [f"warp M{mid} {x} {z}","wait 3041",f"hold {key} 1124",
            f"untilmap M{target} 26000","wait 2110",TRACE]


def run(tag,k):
    import playbot
    p=crew(k).split(",")
    steps=["wait 3791",TRACE]
    flags="G060=12,G1800,G1801,G1206,G1207,G1209"
    if k=="legacy":flags+=",G1215"
    choice={"retreat":"1,0","route":"0,0","named":"1","visitor":"1","cut":"1"}.get(k,"0")
    if k in ("named","eight","visitor","route"):
        if k=="route":
            # botGoto still belongs to the M457 warp after crossing the
            # gate. Walk from the real M458 landing with directional input.
            steps+=["warp M457 81 31","wait 4036","hold up 1219","untilmap M458 29000","wait 4860",TRACE,
                    "hold down 476","wait 292","hold right 940","wait 489"]
        else:
            # A cold warp on top of the marker leaves the field followers
            # stacked. Walk the party in and check the normal reach test.
            steps+=["warp M458 40 12.8","wait 4339",TRACE,"hold up 362","wait 525"]
        check=["face 40 17","wait 696","pos",TRACE,"hold z 127","wait 2041","untilmap M458 24000","wait 892",TRACE]
        steps+=check
        if k=="eight":steps+=check
    if k in ("route","wrong"):
        for turn in MAZE[:4] if k=="wrong" else MAZE:steps+=border(*turn)
    if k=="wrong":
        steps+=border(467,62,6,"down",458)
    else:
        steps+=["warp M460 130 46","wait 3771",TRACE,"hold right 869","wait 2598"]
        if k in ("named","visitor","cut","retreat"):
            steps+=["until G1215 17900","untilmap M460 29800","wait 1251",TRACE]
        if k=="retreat":steps+=["hold right 908","wait 1420"]
        if k in ("eight","route","legacy","retreat"):
            steps+=["untilmap M461 43000","wait 1458",TRACE]
    steps+=["shot "+tag+"_free","wait 473"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=p[0],party=",".join(p[1:]),lv="70",choice=choice,
                     vars_=flags,quiet=True,hidden=True,fast=True,laptop=True,extra=[tag,"clock 11.5","encinc 0"],secs=278)
    assert not late


def verify(tag,k):
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
       "STUCK|NOT reached|NOT set|AN ERROR|EventRunner ERROR|Exception in thread| threw |compile error|field unavailable|cast unavailable",log)
    group=crew(k)
    stone=k in ("named","eight","visitor","route")
    ridge=k not in ("legacy","wrong")
    gate=k in ("eight","legacy","route","retreat")
    scout="P103" if k=="visitor" else "P100"
    states=re.findall(r"^\[TRAIL-STATE\] (\w+) D(-?\d+) G(\d+) A([.\d-]+) S(\d) X([.\d-]+) Z([.\d-]+) T(.*)$",log,re.M)
    assert states and all(s[-1]==group for s in states),states
    assert states[-1][4]=="1" and (folder/(tag+"_free.png")).stat().st_size>4096,states
    marks=(STONE if stone else [])+(RIDGE[:1] if k=="cut" else RIDGE if ridge else [])
    captures=re.findall(r"^\[TRAIL\] (\w+) O1 G(\d) A([.\d-]+) S(\w+) R1 M(\d) T(.*)$",log,re.M)
    assert [row[0] for row in captures]==marks,captures
    for name,g,phase,id_,opened,party in captures:
        assert id_==scout and party==group
        assert int(g)==int(name.startswith(("part","crest","map"))),name
        if name.startswith("reach"):assert float(phase)==0.
        if name.startswith(("crest","map")):assert float(phase)>.988
        assert int(opened)==int(name.startswith("map") and k!="visitor")
        assert (folder/(tag+"_"+name+".png")).stat().st_size>4096
    assert log.count("[TRAIL-JOINT]")==2*len(marks)
    releases=re.findall(r"^\[TRAIL-END\] (\w+) V0 L1 P1 H(\d+) C(\d+) N(\d+) E([.\d]+)$",log,re.M)
    expected=([("M458","2")]*(2 if k=="eight" else 1) if stone else [])+(
        [("M460","1" if k=="cut" else "2" if k=="visitor" else "3")] if ridge else [])
    assert [(a,b) for a,b,c,n,e in releases]==expected,releases
    assert all(b==c and int(n)>5 and float(e)<.0001 for a,b,c,n,e in releases)
    if stone:
        assert log.count("East. West. North. South. West, west, east.")==(2 if k=="eight" else 1)
        assert ("Father taught me" in log)==(k!="visitor")
        readings=[s for s in states if s[0]=="M458"]
        assert len(readings)>=3 and readings[1][1]=="5",readings
        assert "[TRAIL-CHECK] P1 B1 T1 R1 C1" in log
        if k!="route":
            assert float(readings[1][6])-float(readings[0][6])>1.,readings
        else:
            assert "CHOICE 0: Go through." in log and "CHOICE 0: Go on, to the castle." in log
            assert readings[0][5:7]==("15.500","10.000"),readings
            assert float(readings[1][5])-float(readings[0][5])>3.,readings
        if k=="eight":
            assert len(readings)==5 and all(s[1]=="5" and s[4]=="1" for s in readings[1:]),readings
    if ridge:
        assert log.count("wall of thorns")==1
        assert ("That's on Father's map" in log)==(k!="visitor")
    if k in ("route","wrong"):
        arrived=[s[0] for s in states]
        route=["M"+str(i) for *_,i in MAZE]
        if k=="wrong":
            route=route[:4]+["M458"]
            assert "The Shadowlands fold like paper" in log
        assert arrived[arrived.index("M459"):][:len(route)]==route,arrived
    if gate:
        assert states[-1][0:3:2]==("M461","11"),states[-1]
        assert "ARRIVE M461" in log
    if k=="legacy":
        assert not captures and "wall of thorns" not in log
        assert f"[TRAIL-SAVE] M460 G10 T{group}" in log
        assert f"[TRAIL-SAVE] M461 G11 T{group}" in log
        assert any(s[0]=="M460" and s[2]=="10" and float(s[3])>.99 and s[4]=="1" for s in states)
    if k in ("legacy","retreat"):
        assert log.count("On to Shiro Hiruma.")==1
    if k in ("named","visitor","cut","retreat"):
        assert any(s[0]=="M460" and s[2]=="10" and float(s[3])>.99 and s[4]=="1" and float(s[5])<66.5 for s in states),states
        assert "Not yet." in log
    if k=="wrong":assert states[-1][0]=="M458" and states[-1][2]=="00" and not captures
    print(tag,len(marks),releases,states[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2]==["--offline"]:
        OVERLAY=Path(sys.argv[2])
        unittest.main(argv=[sys.argv[0]])
    elif sys.argv[1:2] in (["--engine"],["--verify"]):
        for k in sys.argv[3:]:
            assert k in CASES
            tag=f"heath_{sys.argv[2]}_{k}"
            if sys.argv[1]=="--engine":run(tag,k)
            verify(tag,k)
    else:unittest.main()
