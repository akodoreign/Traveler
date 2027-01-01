"""Rebuild both gift events; exercise the original Check and reward commands."""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import human_fit as h
import hoshi_gifts as scene
import hoshi_gifts_assets as art
from pack_voices import key


ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
FOLDER=ROOT/".git/traveler-local/market513/hall"
PREFIX="resource/native_environment/hoshi_gift_"
CHILD=("mirror","eight","guest","cut","before","heard")
BOX=("sealed","claim","old","empty","hinge")
MARKS="mirror470 mirror1450 answer791 feather557 feather1450 luck1214".split()


@lru_cache(None)
def room():
    return json.loads((h.PROJECT/"data/map.json").read_bytes())["M103"]


def asset(name):
    path=PREFIX+name
    if h.exists(path):
        return h.read(path)
    return (FOLDER/path).read_bytes()


def frames():
    import motfile
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"clip.mot"
        path.write_bytes(asset("hands.mot"))
        bones=motfile.load(path)["parts"]
    for i in range(art.N*2):
        by_id={}
        pose={}
        for b in bones:
            k=b["keys"][min(max(i-b["start"],0),len(b["keys"])-1)]
            mat=h.matrix(k)
            if b["parent"]>=0:mat=mat@by_id[b["parent"]]
            by_id[b["id"]]=pose[b["name"]]=mat
        yield pose


def heights(name,xz):
    p=h.read("resource/native_environment/"+name+".pm").decode()
    filename=re.search(r'modeldata = "(.+?).mdl',p)[1]
    mesh=h.Mesh(h.read("resource/native_environment/"+filename+".mdl"))
    triangles=mesh.points[np.concatenate(mesh.faces).astype(int).reshape(-1,3)]
    a,b,c=triangles.transpose(1,0,2)
    u,v=b-a,c-a
    den=u[:,0]*v[:,2]-v[:,0]*u[:,2]
    valid=np.abs(den)>.0000001
    den=np.where(valid,den,1.)
    for x,z in xz:
        i=((x-a[:,0])*v[:,2]-(z-a[:,2])*v[:,0])/den
        j=(u[:,0]*(z-a[:,2])-u[:,2]*(x-a[:,0]))/den
        use=valid&(i>=0)&(j>=0)&(i+j<=1.)
        yield (a[:,1]+i*u[:,1]+j*v[:,1])[use].max()


class HoshiGifts(unittest.TestCase):
    def test_byte_round_trip(self):
        import gen_maps as gm
        for data in ({"event":gm.make("M103")[1].ev},room()):
            base=scene.original(data,"M103")
            other=deepcopy(data)
            maps={"M103":other,"M125":{}}
            old=other["event"]
            refs={k:e for k,e in old.items() if k not in ("#7#","#12#")}
            serialize=lambda x:json.dumps(x,ensure_ascii=False).encode("utf-8")
            scene.stage(maps)
            staged=serialize(other)
            self.assertEqual(staged.count(scene.PREFIX.encode()),18)
            scene.stage(maps)
            self.assertEqual(staged,serialize(other))
            self.assertEqual(serialize(scene.original(other,"M103")),serialize(base))
            for k,e in refs.items():
                self.assertIs(old[k],e)
                self.assertEqual(serialize(e),serialize(base["event"][k]))
            self.assertEqual(old["#7#"]["page"][0],base["event"]["#7#"]["page"][0])
            self.assertEqual(old["#7#"]["pos"],scene.PATH_CHILD)
            self.assertEqual(base["event"]["#7#"]["pos"],scene.OLD_CHILD)
            self.assertEqual(maps["M125"],{})
            if scene.PREFIX.encode() in serialize(data):
                self.assertEqual(serialize(data),staged)
            old["#7#"]["page"][1]["cmdblock"].remove(scene.cue("luck"))
            with self.assertRaises(ValueError):scene.stage(maps)

    def test_rewards_and_recovery(self):
        ev=scene.original(room(),"M103")["event"]
        self.assertEqual(ev["#20#"]["pos"],ev["#107#"]["pos"])
        for done in (False,True):
            for has_key in (False,True):
                for back in (False,True):
                    values={"G054":back,"G297":done,"NUM_I573":int(has_key)}
                    def active(page):
                        for req in page["reqs"] or []:
                            x,y=values[req["lvar"]],req["rvar"]
                            if not (x<y if req["op"]=="<" else x==y):return False
                        return True
                    pages=ev["#12#"]["page"]
                    i=max(i for i,p in enumerate(pages) if active(p))
                    self.assertEqual(i,(2 if has_key else 3) if done else int(back))
                    self.assertEqual([c.get("itemid",c.get("amount")) for c in pages[i]["cmdblock"]
                                      if c["cmd"] in ("cmd_moneyop","cmd_itemop")],
                                     {1:[200,"I114","I573"],3:["I573"]}.get(i,[]))

    def test_packed_recordings(self):
        directory=h.PROJECT/"resource/voice_en"
        clips=json.loads((directory/"index.json").read_bytes())["lines"]
        ev=scene.original(room(),"M103")["event"]
        spoken=0
        for event,i in scene.CUES:
            for c in ev[f"#{event}#"]["page"][i]["cmdblock"]:
                if c["cmd"]!="cmd_showmsg" or c["text"].startswith("Got "):continue
                part,at,size=clips[key(c["name"],c["text"])]
                with (directory/f"voice{part:02d}.pak").open("rb") as f:
                    f.seek(at)
                    self.assertEqual(f.read(4),b"OggS")
                    self.assertGreaterEqual(f.seek(0,2),at+size)
                spoken+=1
        self.assertEqual(spoken,9)

    def test_stoop_and_footing(self):
        island=h.table("native_environment/index.json")["M103"]
        door=next(d for d in island["doors"] if d["event"]==20)
        self.assertEqual(door["dest"],"M125")
        box=h.Mesh(asset("box.mdl")).points/32.
        self.assertAlmostEqual(box[:,1].min(),0.,places=4)
        foot=[(32.924+x-door["x"],17.55+z-door["z"])
              for x in (box[:,0].min(),box[:,0].max()) for z in (box[:,2].min(),box[:,2].max())]
        np.testing.assert_allclose(np.array(list(heights(door["stoop"],foot)))+door["grade"],2.240,atol=.0001)
        child_x,_,child_z,_=scene.PATH_CHILD
        feet=[(62.96+sign*.409+dx,33.943+dz)
              for sign in (1,-1) for dx in (-.15,.15) for dz in (-.15,.15)]
        feet.append((child_x*.5,child_z*.5))
        shrine=next(p for p in island["placements"] if p[0]=="m103_cedar_hill_shrine")
        self.assertEqual(shrine[1:6],[0.,0.,0.,1.,0.])
        model=re.search(r'modeldata = "(.+?).mdl',h.read("resource/native_environment/"+shrine[0]+".pm").decode())[1]
        edge=h.Mesh(h.read("resource/native_environment/"+model+".mdl")).points[:,0].max()
        self.assertGreater(min(x for x,z in feet),edge+.1)
        np.testing.assert_allclose(list(heights(island["terrain"],feet)),5.015625,atol=.0001)
        for key in art.MODELS:
            self.assertIn(("hoshi_gift_"+key+".mdl").encode(),asset(key+".pm"))
            self.assertTrue(np.isfinite(h.Mesh(asset(key+".mdl")).points).all())

    def test_handoffs(self):
        all_frames=list(frames())
        for i,role in enumerate(art.ROLES):
            body=h.mesh(h.game_person(role)[0]["path"])[0]
            w=body.weights()
            clips=all_frames[art.N*i:art.N*(i+1)]
            scale=art.SCALE[i]*[art.WIDTH[i],1.,art.WIDTH[i]]
            for side,k in ((1,"F"),(-1,"N")):
                hand=w[:,[n=="hand"+k or n.startswith(art.FINGERS) and n[-2]==k
                           for n in body.bones]].sum(axis=1)>.55
                feather=(side==1)!=bool(i)
                first,last=((0,135) if i else (125,179)) if feather else ((36,179) if i else (0,46))
                for f,pose in enumerate(clips):
                    at=pose["hand"+k][3,:3]*scale+art.LIFT[i]*art.Y
                    goal=art.wrist(i,f,side)[0]
                    self.assertLess(np.linalg.norm(at-goal),.0007,(i,f,k))
                    if first<=f<=last:
                        palm=h.skin(body.points[hand],w[hand],body.bones,pose,art.WIDTH[i])
                        palm=palm*art.SCALE[i]+art.LIFT[i]*art.Y
                        d=1.-2.*i
                        palm[:,::2]*=d
                        palm-=art.parcel(feather,f)+[.409*d,0.,0.]
                        x,y,z=palm.T
                        if feather:
                            gap=(np.hypot(y-.002,z)-.002)[np.abs(x)<.102].min()
                        else:
                            gap=-y[(np.abs(x)<.10)&(np.abs(z)<.017)].max()
                        self.assertLess(abs(gap),.00085,(i,f,k,gap))


def crew(case):
    if case=="guest":return "P104",[]
    if case=="eight":return "P106",["P101","P102","P103","P104","P105","P107","P100"]
    return "P100",[]


def run(label,case):
    import playbot
    assert case in CHILD+BOX and re.fullmatch("[a-z0-9]+",label)
    tag=f"gift_{label}_{case}"
    lead,other=crew(case)
    extra=[tag,"clock 13","clockspeed 0","encinc 0","money 2200"]
    flags="G100,G101,G010,G011,G012,G013,G019=3,G036,G1227=317"
    if case=="before":flags=flags.replace("G019=3,G036","G019=2")
    elif case!="sealed":flags+=",G054"
    if case in ("empty","old"):flags+=",G297"
    if case in CHILD and case!="before":extra.append("item I110x1")
    if case=="empty":extra.append("item I573x1")
    if case=="old":extra.append("item I114x1")
    if case=="heard":extra.append("hear")
    route=("131 68","127.78 68","126 68") if case in CHILD else ("68 29","67 31.56","67 34")
    begin,near,look=route
    face=["face "+look,"wait 645"]
    check=["hold z 149","wait 1730","untilmap M103 85000","wait 1077",TRACE]
    steps=["wait 4140",TRACE,"warp M103 "+begin,"wait 8670","goto "+near+" 10700",
           *face,TRACE,"shot "+tag+"_field",*check]
    if case not in ("sealed","empty"):
        steps+=face+check
    steps+=["vars G019 G036 G063 G297 G1227","shot "+tag+"_end","pos"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=lead,party=",".join(other),
        vars_=flags,lv="27",choice="0",hidden=True,laptop=True,quiet=True,fast=case!="heard",
        extra=extra,secs=190)
    assert not late


def verify(label,case):
    tag=f"gift_{label}_{case}"
    base=OUT/tag
    text=(base/"log.txt").read_text(errors="replace")
    assert "BOT finished" in text and not re.search(
        r"NOT reached|NOT set|BOT STUCK|EventRunner ERROR|AN ERROR|Exception in thread| threw |GIFT-DRIFT|BOT MAP M125",text)
    child=case in CHILD
    lead,party=crew(case)
    team="C"+",".join([lead,*party])
    states=[s.split()[1:] for s in text.splitlines() if s.startswith("[GIFT-OUT]")]
    count=1 if case in ("sealed","empty") else 2
    assert len(states)==1+count and all(v[0]==("D7" if child else "D12") for v in states),states
    assert all(v[1]=="V1" and v[-1]==team for v in states),states
    if child:assert all(v[2]=="A1" for v in states),states
    assert states[1]==states[-1],states
    if child:
        before=case=="before"
        expected=["M0","F0"] if before else ["M0","F1"]
        assert states[-1][4:10]==expected+["E0","K0","Z2200","G00" if before else "G10"],states
        shots=[] if before else MARKS[:2] if case=="cut" else MARKS
        pages=[0] if before else [1,2][:count]
    else:
        got=case in ("claim","hinge")
        assert states[-1][4:10]==["M0","F0","E"+str(int(got or case=="old")),
                    "K"+str(int(case!="sealed")),"Z2400" if got else "Z2200",
                    "G00" if case=="sealed" else "G01"],states
        assert states[-1][3]==("sealed" if case=="sealed" else "empty"),states
        shots={"claim":"cut330 cut1764 inside805 coins380 egg446 key610 empty512",
               "sealed":"sealed701","hinge":"cut330 empty512","empty":"empty512",
               "old":"under211 under1453 key610 empty512"}[case].split()
        pages={"sealed":[0],"claim":[1,2],"old":[3,2],"empty":[2],"hinge":[1,2]}[case]
    seen=[s.split()[1:] for s in text.splitlines() if s.startswith("[GIFT]")]
    assert [s[0] for s in seen]==shots,seen
    for mark,ms,actors,box,order in seen:
        assert order==team and actors[3]=="0",(mark,actors,order)
        if child:assert actors==("A1000" if case=="guest" else "A1100"),actors
        else:
            if mark in ("under211","under1453","key610"):assert box=="K11011001",box
            if mark=="empty512":assert box=="K11011000",box
            if mark=="sealed701":assert box=="K11100000",box
            if mark=="inside805":assert box=="K11011111",box
        assert (base/f"{tag}_{mark}.png").stat().st_size>4096
    # These are the two shared-support intervals, independent of frame rate.
    points={(s[1],s[2]):np.array(s[3:],float) for line in text.splitlines()
            if line.startswith(("[GIFT-HAND]","[GIFT-PROP]")) for s in [line.split()]}
    for mark,prop,scout,kid,xyz in (("mirror1450","mirror","scoutN","childF",[0.,.911,-.123]),
                                    ("feather1450","feather","scoutF","childN",[0.,.908,.126])):
        if mark not in shots:continue
        center=points[mark,prop]
        np.testing.assert_allclose(center,np.array(xyz)+[62.96,5.015625,33.943],atol=.0003)
        for i,hand in enumerate((scout,kid)):
            if i==0 and case=="guest":continue
            delta=[.128*(2*i-1),-art.PALM[i],.0274 if prop=="mirror" else -.0274]
            np.testing.assert_allclose(points[mark,hand]-center,delta,atol=.0013)
    assert "BOT var G019 = 3" in text and "BOT var G036 = true" in text
    assert ("BOT var G1227 = 2" if case=="before" else "BOT var G1227 = 317") in text
    cams=re.findall(r"^\[GIFT-CAM\] (\w+)",text,re.M)
    expected_cams={"cut":["mirror"],"before":[],"old":["under","empty"],"hinge":["cut","empty"],
                   "claim":["cut","inside","empty"],"empty":["empty"],"sealed":["sealed"],
                   "guest":["mirror"]}.get(case,["mirror","feather"])
    assert cams==expected_cams,cams
    rows=scene.original(room(),"M103")["event"]["#7#" if child else "#12#"]["page"]
    expected=[c for i in pages for c in rows[i]["cmdblock"] if c["cmd"]=="cmd_showmsg"]
    if case=="before":
        objective=rows[0]["cmdblock"][1]["cmdblocks"][0][2]["cmdblocks"][0][0]
        expected.extend([objective,expected[0]])
    lines=[c["name"]+": "+c["text"] for c in expected]
    if case=="heard":
        lines=[l for line in lines for l in (line,line)]
        clips=[key(c["name"],c["text"]) for c in expected if not c["text"].startswith("Got ")]
        for action in ("SAY","END","CUT"):
            observed=re.findall(r"HEAR "+action+r" (-?\d+)",text)
            assert observed==([] if action=="CUT" else clips),(action,observed,clips)
    assert re.findall(r"^\[RT\] MSG (.*)$",text,re.M)==lines,lines
    print(tag,len(shots),states[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":run(sys.argv[2],case)
            verify(sys.argv[2],case)
    else:unittest.main()
