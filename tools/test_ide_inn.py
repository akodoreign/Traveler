"""The east wall of the tribunal inn. Run --engine LABEL MODE ... or --verify."""
from copy import deepcopy
from pathlib import Path
from uuid import uuid4
from tempfile import TemporaryDirectory
import json
import re
import sys
import unittest

import numpy as np

import human_fit as h
import ide_inn as scene
import ide_inn_assets as a
import motfile
from test_unicorn_road import OUT, PROJECT, THREE, TWO, unused_slot

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
GATE=Path(__file__).resolve().parent/"resource/native_environment"
if not GATE.is_dir(): GATE=None
START="G967,G968,"
EIGHT="P105,P140,P100,P103,P101,P107,P104,P106"
CASES=("first","eight","member","cut","earlier","prior","heard","save","resume")
MARKS=("toast414 toast1648 wall768 wall1574 rescue524 rescue1449 rescue2425 rescue4398 rescue6468 rescue7562 "
       "everyone1295 four819 cat850 landing760 landing2040 landing2255 landing2449 landing2772 landing3250 note982 smoke1043 powder864 ash961 glass468 glass1840 escort843").split()


def asset(name):
    if GATE:return (GATE/name).read_bytes()
    return h.read("resource/native_environment/"+name)


def world(parts,f):
    named,by_id={},{}
    for p in parts:
        sample=p["keys"][min(max(f-p["start"],0),len(p["keys"])-1)]
        named[p["name"]]=by_id[p["id"]]=h.matrix(sample)@by_id.get(p["parent"],np.eye(4))
    return named


def select(role,part,names):
    obj=h.mesh(h.person(a.ANGLES[role],runtime=True)[part]["path"])[0]
    all_weights=obj.weights()
    visible=sum(all_weights[:,i] for i,n in enumerate(obj.bones) if n in names)>.1
    points=obj.points[visible]
    weights=all_weights[visible]
    width=1.14 if role=="ide" else 1.
    def at(frame):
        return h.skin(points,weights,obj.bones,frame,width)*a.SIZE[role]/[width,1.,width]
    return at


def fit(hand,robe):
    p=np.unique(hand.round(5),axis=0)
    use=((robe>p.min(0)-.028)&(robe<p.max(0)+.028)).all(1)
    near=np.unique(robe[use].round(5),axis=0)
    return np.linalg.norm(p[:,None]-near,axis=2).min(initial=1.)


def belly_contact():
    # First ellipsoid in the packed cat is the full belly. Project its actual
    # lower triangles over the supporting hand, not the enclosing fur bounds.
    body=h.Mesh(asset("ide_inn_cat.mdl"))
    tri=np.concatenate(body.faces)
    xyz=body.points[tri[tri.max(1)<260]]*.03125
    edges=xyz[:,1:]-xyz[:,:1]
    lower=(xyz[:,:,1].mean(1)<.08)&(abs(np.linalg.det(edges[:,:,[0,2]]))>1e-8)
    tip,base=edges[lower],xyz[lower,0]
    proj=np.linalg.inv(tip[:,:,[0,2]])
    def gap(flesh):
        coords=flesh-[.304,1.931-.9995,.090]
        x,y,z=coords.T
        coords=coords[(x>-.159)&(x<.144)&(y>-.031)&(y<.078)&(abs(z)<.08)]
        # Restrict expensive triangle tests to the contact patch.
        z=coords[:,2]
        x=coords[:,0]+.039
        y=coords[:,1]-.08
        path=((x*.9968+y*.0799)/.185)**2+((y*.9968-x*.0799)/.092)**2+(z/.079)**2
        coords=coords[path<path.min()+.044]
        uv=np.einsum("kti,tij->ktj",coords[:,None,[0,2]]-base[:,[0,2]],proj)
        hit=(uv.min(axis=2)>=-1.e-7)&(uv.sum(axis=2)<=1.0000001)
        d=base[:,1]+np.einsum("tq,ktq->kt",tip[:,:,1],uv)-coords[:,1,None]
        return d[hit].min()
    return gap


class WelcomeDinner(unittest.TestCase):
    def test_full_and_fresh(self):
        import gen_maps as gm
        installed=json.loads((PROJECT/"data/map.json").read_bytes())["M388"]
        for source in (installed,{"event":gm.make("M388")[1].ev}):
            bare=scene.original(source,"M388")
            maps={"M388":deepcopy(bare)}
            for _ in range(2):
                scene.stage(maps)
                shown=maps["M388"]
                self.assertEqual(json.dumps(scene.original(shown,"M388")),json.dumps(bare))
                self.assertEqual(str(shown).count(scene.PREFIX),14)
            if source is installed and not GATE:self.assertEqual(installed,shown)
            lines=lambda m:m["event"]["#8#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
            new,old=lines(shown),lines(bare)
            self.assertEqual(new[0],old[0])
            self.assertEqual(new[2:28:2],old[1:14])
            self.assertEqual([c["code"] for c in new[1:29:2]], [scene.PREFIX+'"'+x+'");' for x in scene.KEYS])
            self.assertEqual(new[28:],old[14:])
            self.assertIn("partyCap()",old[14]["code"])
            self.assertIn('"P138"',old[14]["code"])
            self.assertEqual(old[15]["cmdblocks"][0][0]["playerid"],"P138")
            if source is installed:
                self.assertIn("1134",old[17]["code"])
                self.assertEqual(old[-1]["rvar"],134)
            save,=[row for row in old[16:] if row["cmd"]=="cmd_choices"]
            self.assertEqual([save["text0"],save["text1"]],["Rest and save.","Not yet."])
            new.pop(3)
            with self.assertRaises(ValueError):scene.stage(maps)

    def test_original_recordings(self):
        from pack_voices import key
        folder=PROJECT/"resource/voice_en"
        clips=json.loads((folder/"index.json").read_bytes())["lines"]
        room=json.loads((PROJECT/"data/map.json").read_bytes())["M388"]
        page=scene.original(room,"M388")["event"]["#8#"]["page"][1]
        rows=page["cmdblock"][0]["cmdblocks"][0][1:14]
        self.assertEqual(len(rows),13)
        for c in rows:
            part,offset,size=clips[key(c["name"],c["text"])]
            with (folder/f"voice{part:02d}.pak").open("rb") as f:
                f.seek(offset)
                self.assertEqual(f.read(4),b"OggS")
                self.assertGreaterEqual(f.seek(0,2),offset+size)

    def test_assets(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            a.build(out)
            self.assertEqual(len(list(out.iterdir())),32)
            for file in out.iterdir():
                self.assertTrue(file.name.startswith("ide_inn_"))
                self.assertTrue(asset(file.name)==file.read_bytes(),file.name)

    def test_soles_and_collar(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"ide_inn_rescue.mot"
            p.write_bytes(asset(p.name))
            parts=motfile.load(p)["parts"]
        base={"ide":-.0005,"judge":.0049,"tsune":.0051,"clerk":.0047,"child":.0039,"rin":.0048,"iuchi":.0044}
        start=0
        for role,key,n in a.CLIPS:
            soles=[select(role,part,("footN","footF")) for part in (0,1)]
            for frame in range(start,start+n,8):
                at=world(parts,frame)
                y=min(foot(at)[:,1].min() for foot in soles)+base[role]
                self.assertLess(abs(y),.0022,(key,frame,y))
            start+=n
        self.assertEqual(start,924)
        robe=select("judge",1,("chest","spine","neck","collarN","collarF"))
        palms=[select("ide",0,[k+s+str(i) for k in a.FINGERS for i in (1,2,3)]) for s in "NF"]
        for i in (0,5,9,13,17,28,36,43,52,64,67,75,79,88):
            coat=robe(world(parts,175+i))+[.416,.0054,0.]
            for hand in palms:
                gap=fit(hand(world(parts,86+i)),coat)
                self.assertLess(gap,.004,(i,gap))

    def test_supporting_arm(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"ide_inn_rescue.mot"
            p.write_bytes(asset(p.name))
            parts=motfile.load(p)["parts"]
        script=(PROJECT/"plugin/rokugan/RokuganIdeInn.sk").read_text()
        self.assertIn("x+.304*s-.090*c,1.931,z+.304*c+.090*s,h-Math.HPI",script)
        gap=belly_contact()
        fingers=[k+"F"+str(i) for k in a.FINGERS for i in (1,2,3)]
        hand=select("ide",0,["handF"]+fingers)
        sleeve=select("ide",1,["foreF","handF"])
        for frame in (*range(531,574),*range(835,924)):
            mat=world(parts,frame)
            # The palm bears the weight. The wide cuff moves with the elbow
            # during running, then settles directly under the fur at rest.
            self.assertLess(abs(gap(hand(mat))),.0007,frame)
            self.assertLess(abs(gap(sleeve(mat))),.006 if frame<574 else .010,frame)

    def test_door(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"ide_inn_kick.mot"
            p.write_bytes(asset(p.name))
            parts=motfile.load(p)["parts"]
        pony=h.mesh("native_foe/EP172")[0]
        scale=h.table("native_foe/index.json")["EP172"]["scale"]
        weights=pony.weights()
        name="rear_leg-1"
        contact=weights[:,list(pony.bones).index(name)]>.9
        verts=np.column_stack((pony.points[contact],np.ones(contact.sum())))
        joint=next(p for p in parts if p["name"]==name)
        strike=lambda i:((verts@np.linalg.inv(joint["bind"])@world(parts,i)[name])[:,0]*scale).min()
        self.assertGreater(strike(17),-1.57)
        self.assertLess(abs(strike(18)+1.57),.005)
        self.assertLess(strike(20),-1.66)
        self.assertGreater(strike(43),-1.)


def setup(case):
    assert case in CASES
    group=EIGHT if case=="eight" else "P106,P140,P138" if case in ("member","prior","resume") else "P106,P140"
    flags=START+(TWO if case=="earlier" else THREE)
    if case=="prior": flags=flags.replace("=138","=134")+",G978"
    return group,flags


def visit(tag,case):
    import playbot
    team,flags=setup(case)
    if case=="resume":
        payload=(OUT/(tag.rsplit("_",1)[0]+"_save")/"state.bin").read_bytes()
        assert len(payload)>1024
        steps=["untilmap M388 72000","wait 5586",TRACE,"shot "+tag+"_room"]
        with unused_slot(Path(playbot.TOOL)/"savedata",payload) as slot:
            _,late=playbot._launch(tag,"M903",27,22,steps,vars_="G000",quiet=True,hidden=True,
                laptop=True,fast=True,extra=[tag,"loadsave "+str(slot),"encinc 0"],secs=114)
            assert not late
        return
    steps=["wait 3816",TRACE]
    args=[tag,"clock 19.5","encinc 0"]
    if case=="heard":args.append("hear")
    if case=="save":
        from test_ronin_route import TRACE as save_listener
        temp=Path("tmp")/("welcome_"+uuid4().hex+".bin")
        args.append("roninsave "+temp.as_posix())
        steps.append(save_listener)
    steps+=["warp M388 16 15","wait 3408"]
    if case not in ("earlier","prior"):steps+=["until G978 35000"]
    steps+=["untilmap M388 154000","wait 2405",TRACE,"shot "+tag+"_room",
            "warp M388 6 16","wait 2539","hold down 910","untilmap M387 33310","wait 1690",TRACE,
            "warp M388 16 15","wait 3652","untilmap M388 44210","wait 1921",TRACE,"shot "+tag+"_again"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=team[:4],party=team[5:],lv="10",
        vars_=flags,choice="0" if case=="save" else "1",quiet=True,hidden=True,laptop=True,fast=case!="heard",
        extra=args,secs=265)
    assert not late
    if case=="save":
        packet=Path(playbot.TOOL)/temp
        payload=packet.read_bytes()
        assert len(payload)>1024
        (OUT/tag/"state.bin").write_bytes(payload)
        packet.unlink()


def check_transfer(text):
    samples=np.array([row.split()[1:] for row in text.splitlines() if row.startswith("[CASE]")],float)
    assert len(samples)>20
    t=samples[:,0]
    tube=samples[:,1:4]
    dt=np.diff(t)
    assert min(dt)>=0
    speed=np.linalg.norm(np.diff(tube,axis=0),axis=1)*1000/np.maximum(dt,1.)
    assert speed.max()<1.6,(speed.max(),t[speed.argmax()])
    on_cuff=(t>1400)&(t<2000)
    held=(t>2670)&(t<3290)
    assert on_cuff.any() and held.any()
    assert np.allclose(tube[on_cuff],[14.914,1.772,7.217],atol=.00005)
    fingers=(samples[:,4:7]+samples[:,7:10])*.5
    assert np.allclose((tube-fingers)[held],[.107,.025,-.063],atol=.00005)
    assert samples[on_cuff,-1].max()==0 and samples[held,-1].min()==1


def verify(tag,case):
    team,_=setup(case)
    text=(OUT/tag/"log.txt").read_text(errors="replace")
    assert "BOT finished" in text and not re.search(
        r"NOT reached|NOT set|AN ERROR|EventRunner ERROR|Exception in thread| threw |compile error|field unavailable|cast unavailable",text)
    shown=case not in ("earlier","prior")
    added=shown and case not in ("member","eight")
    expected=team+(",P138" if added else "")
    rooms=re.findall(r"^\[INN-ROOM\] (\w+) F(\d+) G(\d+) O(\d+) R(\d) A(\d+) T(.*)$",text,re.M)
    if case=="resume":
        assert "Resume scene 1134 on M388 after save" in text
        assert rooms==[("M388","31","0","134","1","0001",team)],rooms
        assert "[INN] " not in text and "Akodo Rin joins the party." not in text
        print(tag,rooms)
        return
    assert [row[0] for row in rooms]==["M903","M388","M387","M388"],rooms
    for row in rooms[1:]:
        assert row[1:5]==(("20","0","137","1") if case=="earlier" else ("31","0","134","1")),row
        assert row[-1]==expected,row
        if row[0]=="M388":
            assert row[5]==("1110" if case=="earlier" else "0001"),row
    copies=2 if case=="heard" else 1
    assert text.count("[RT] MSG : Akodo Rin joins the party.")==copies*int(added),tag
    if shown:
        room=json.loads((PROJECT/"data/map.json").read_bytes())["M388"]
        page=scene.original(room,"M388")["event"]["#8#"]["page"][1]
        lines=page["cmdblock"][0]["cmdblocks"][0][1:14]
        messages=re.findall(r"^\[RT\] MSG (.*)$",text,re.M)
        order=[c["name"]+": "+c["text"] for c in lines for _ in range(copies)]
        assert messages[:len(order)]==order,messages[:len(order)]
        if case=="heard":
            from pack_voices import key
            want=[key(c["name"],c["text"]) for c in lines]
            for action in ("SAY","END"):
                got=re.findall(r"HEAR "+action+r" (-?\d+)",text)
                assert got[:len(want)]==want,(action,got,want)
            assert "HEAR CUT" not in text
    frames=re.findall(r"^\[INN\] (\w+) O(\d) L(\d+) T(\S+) A(\S+) P(\S+)$",text,re.M)
    assert [line[0] for line in frames]==(MARKS[:7] if case=="cut" else MARKS if shown else []),frames[-1:]
    exits=re.findall(r"^\[INN-END\] T(\S+) V(\d) C(\d) P(\d) L(\d+) N(\d+) E([.\d]+)$",text,re.M)
    if shown:
        assert len(exits)==1 and exits[0][:4]==(team,"0","1","1"),exits
        lenses=re.findall(r"^\[INN-LENS\] (\w+) ",text,re.M)
        assert lenses==("toast wall rescue".split() if case=="cut" else "toast wall rescue everyone landing smoke".split()),lenses
        assert int(exits[0][5])>=40 and float(exits[0][-1])<.00005,exits
        if case!="cut":check_transfer(text)
        if case=="save":assert "[RONIN-SAVED] M388 1134" in text
        else:assert "CHOICE 1: Not yet." in text
        assert "Objective: Yotomo" in text
        for name,ok,lens,roster,cast,props in frames:
            assert ok=="1" and roster==team,(name,roster)
            assert "east" in props.split(",")
            if name.startswith(("toast","wall")):assert "cupB" in props and "tsune" in cast
            if name.startswith("rescue"):assert "judge" in cast and "child" in cast and "pony" in cast
            if name.startswith(("everyone","cat","four")):assert "cat" in props and "ide" in cast
            if name.startswith(("landing","note")):assert "pigeon" in props and "tube" in props
            if name.startswith(("note","landing3250")):assert "letter" in props
            if name.startswith(("smoke","ash","powder","glass","escort")):assert "rin" in cast and "glass" in props
            assert (OUT/tag/(tag+"_"+name+".png")).exists()
    else:assert not exits and "Night. The tribunal's welcome dinner." not in text
    print(tag,len(frames),expected,exits)


if __name__=="__main__":
    for case in sys.argv[3:]:
        tag="welcome_"+sys.argv[2]+"_"+case
        if sys.argv[1]=="--engine":visit(tag,case)
        verify(tag,case)
