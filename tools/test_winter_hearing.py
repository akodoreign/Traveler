"""Winter Court. Preserve both menus, branch-local proof, X015 and the night transfer."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import human_fit as h
from pack_voices import key
import winter_hearing as scene
import winter_hearing_assets as art

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
CASES={"mud":(3,True,True),"yogo":(2,False,False),"duel":(1,False,True),
       "loss":(1,True,False),"cut":(3,False,True)}
INTRO="audience1236 mats1055 lean1328 names766 bride864 stain744 jokes661 yogo554 forges826 filed897 inside719 hem924 mud611 risk877 proof802 eyes463 eyes1672 lord1243".split()
VERDICT=(
    "shield981 shield2448 demand867 alone927 alone1754 blood772 blood2763 confined604 confined2592 thanks805",
    "read1234 read2438 protest639 protest1759 protest2965 regret845",
    "culprit894 ripple716 ripple1526 ask629 night1204"
)


def walk(seq):
    for c in seq:
        yield c
        for child in c.get("cmdblocks",[]):yield from walk(child)


def room():
    return json.loads((h.PROJECT/"data/map.json").read_bytes())["M504"]


def skin(name,side,coat=False):
    p=h.mesh(h.game_person("side_"+name)[int(coat)]["path"])[0]
    w=p.weights()
    bones=[n in ("fore"+side,"hand"+side) or n.startswith(art.FINGERS) and n[-2]==side for n in p.bones]
    mask=w[:,bones].sum(axis=1)>(.28 if coat else .62)
    def points(frame,role):
        pose=h.frame(art.BANK,frame)
        return h.skin(p.points[mask],w[mask],p.bones,pose)*art.SCALE[role]+art.LIFT[role]*art.Y
    return points


class HearingTests(unittest.TestCase):
    def test_script(self):
        live=room()
        plain=scene.original(live,"M504")
        stock=scene.body(plain)
        self.assertEqual(len(stock),21)
        self.assertEqual(stock[-1]["dest"],{"mapid":"M541","pos":[48.,None,6.5,0.]})
        for objective in (True,False):
            working=deepcopy(plain)
            b=scene.body(working)
            if not objective:b.pop(19)
            # Raw generation can alias the first two responses.
            menus=[row[0] for row in b[17]["cmdblocks"]]
            menus[1]["cmdblocks"]=menus[0]["cmdblocks"][:2]
            before=json.dumps(working)
            for _ in range(2):
                scene.stage({"M504":working})
                self.assertEqual(json.dumps(scene.original(working,"M504")),before)
                self.assertEqual(sum(c.get("code","").startswith(scene.PREFIX) for c in walk(b)),42)
            if not objective:b.insert(-1,deepcopy(stock[19]))
            scene.stage({"M504":working})
            self.assertEqual(b[-4:],[scene.cue("end"),*stock[18:]])
            self.assertEqual(working,live)
            self.assertEqual([c["gid"] for c in walk(b) if c["cmd"]=="cmd_battle1"],[15,15])
            self.assertEqual([c["rvar"] for c in walk(b) if c.get("lvar")=="G211"],[1,2,3,1,2])
            self.assertEqual([c["rvar"] for c in walk(b) if c.get("lvar")=="G1227"],[231])
            # An interrupted or partial install cannot silently change a verdict.
            b.remove(scene.cue("eyes"))
            with self.assertRaises(ValueError):scene.stage({"M504":working})
        vo=h.PROJECT/"resource/voice_en"
        lines=json.loads((vo/"index.json").read_bytes())["lines"]
        uids=[key(c["name"],c["text"]) for c in walk(stock) if c["cmd"]=="cmd_showmsg"]
        self.assertEqual((len(uids),len(set(uids))),(40,31))
        for uid in set(uids):
            part,start,size=lines[uid]
            with (vo/f"voice{part:02d}.pak").open("rb") as src:
                src.seek(start)
                self.assertEqual(src.read(4),b"OggS")
                self.assertGreaterEqual(src.seek(0,2),start+size)

    def test_rollers(self):
        for s,side in ((-1,"N"),(1,"F")):
            get=skin("takakana",side)
            for i in range(45):
                pts=get(art.INDEX["scroll"]+i,"kaiu")
                target,_=art.scroll_target(s,art.smooth(i/44.,0.,.82))
                section=pts[abs(pts[:,1]-target[1])<.059]
                clearance=np.linalg.norm((section-target)[:,[0,2]],axis=1).min()-art.HANDLE
                self.assertTrue(-.00008<clearance<.00058,(s,i,clearance))

    def test_guard_hands(self):
        from scipy.spatial import cKDTree
        for s,name,role,clip in ((-1,"sergeant","chief","west"),(1,"townguard","guard","east")):
            sleeve=skin("shigeru","F" if s>0 else "N",coat=True)
            wrist=skin(name,"N" if s>0 else "F")
            for i in range(73):
                a=sleeve(art.INDEX["pull"]+i,"yogo")
                b=wrist(art.INDEX[clip]+i,role)+[.025,0.,s*art.SIDE]
                gap=cKDTree(a).query(b)[0].min()
                self.assertLess(gap,.0041,(clip,i,gap))

    def test_feet(self):
        # The soles on court robes are part of the outfit. Check both
        # meshes at every sampled frame, including the first and last.
        keys=dict(scout="trav_natsuko",shield="side_noboru",guard="side_townguard",
                  chief="side_sergeant",bride="side_mutsuye",yogo="side_shigeru")
        for clip,role,n in art.CLIPS[12:]:
            if clip=="watch":role="chief"
            feet=[]
            for obj in h.game_person(keys[role])[:2]:
                mesh=h.mesh(obj["path"])[0]
                mask=mesh.points[:,1]<19.
                feet.append((mesh.points[mask],mesh.weights()[mask],mesh.bones))
            for f in range(n):
                pose=h.frame(art.BANK,art.INDEX[clip]+f)
                gap=min(h.skin(p,w,b,pose)[:,1].min() for p,w,b in feet)*art.SCALE[role][1]+art.LIFT[role]
                self.assertTrue(-.00014<gap<.0008,(clip,role,f,gap))

    def test_clues(self):
        # The same costume masks and fitted marks are used at the shrine.
        for actor,prop in (("kuhime","hem"),("mutsuye","collar")):
            outfit=h.mesh(h.game_person("side_"+actor)[1]["path"])[0]
            pose=h.frame("native_environment/discovery_steps",243)
            size=.01125*np.array(h.table("native_chara/roster.json")["side_"+actor]["proportions"])
            cloth=h.skin(outfit.points,outfit.weights(),outfit.bones,pose)*size
            mark=h.mesh("native_environment/discovery_"+prop)[0].points/32.
            self.assertTrue(len(mark)>800)
            if actor=="mutsuye":
                x,y,z=outfit.points.T
                v=.0112317*y-.0003365*x-.00794
                w=.01121625*z
                radius=np.minimum.reduce([((v-1.003)/.041)**2+((w+.062)/.033)**2,
                    ((v-.993)/.026)**2+((w+.039)/.018)**2,((v-.961)/.031)**2+((w+.034)/.007)**2])
                ids=np.where((x>=6.2)&(radius<1))[0]
                self.assertEqual((len(ids),min(ids),max(ids)),(356,16678,40541))
                self.assertEqual(len(x),47231)
                self.assertEqual(outfit.data[9],7)
                self.assertEqual(outfit.face_offsets[0]-5,14+7*14+46*len(x))
                np.testing.assert_allclose(cloth[ids,1:],np.stack((v[ids],w[ids]),1),atol=.0013)
            else:
                self.assertTrue(np.all((mark[:,1]>.028)&(mark[:,1]<.236)))

    def test_steps(self):
        for count in (4.,6.):
            for s in (-1.,1.):
                for t in (0.,count):
                    np.testing.assert_allclose(art.foot(t,s,count),[0.,0.,s*.067],atol=.00001)
            for f in range(int(art.TIME*count)):
                t=f/art.TIME
                self.assertLess(min(art.foot(t,s,count)[1] for s in (-1.,1.)),.00001)


def launch(label,k):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    tag=f"hearing_{label}_{k}"
    n,jokes,proof=CASES[k]
    flags="G100,G101,G054,G200,G201,G210,G608,G607,G293=7,G294=3"
    if proof:flags+=",G208"
    if jokes:flags+=",G202"
    steps=["wait 4307",TRACE,"warp M504 52 48","untilmap M148 213000",
           "wait 1692","vars G210 G211 G608 G230 G293 G294 G1227",TRACE,"pos","shot "+tag+"_end"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead="P100",party="P132,P123,"+("P120" if proof else "P124"),
        vars_=flags,lv="1" if k=="loss" else "39",choice=str(n-1),fast=True,hidden=True,laptop=True,quiet=True,
        extra=[tag,"clock 18","clockspeed 0","encinc 0"]+(["tank"] if k=="duel" else []),secs=252)
    assert not late


def verify(label,k):
    tag=f"hearing_{label}_{k}"
    folder=OUT/tag
    t=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in t and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|compile error|cast unavailable",t)
    n,jokes,proof=CASES[k]
    team="CP100,P132,P123,"+("P120" if proof else "P124")
    stops=[s.split()[1:] for s in t.splitlines() if s.startswith("[HEARING]")]
    assert stops==[["M903","V1",team],["M148","V1",team]],stops
    marks=[s.split()[1:] for s in t.splitlines() if s.startswith("[AUDIENCE]")]
    intro=[v for v in INTRO if (jokes or not v.startswith("jokes")) and
           (proof or not v.startswith(("filed","inside")))]
    wanted=intro[:intro.index("eyes463")+1] if k=="cut" else intro+VERDICT[n-1].split()
    assert [m[0] for m in marks]==wanted,marks
    for name,ms,ok,flags,cast,items,grey,eyes,members in marks:
        assert ok=="O1" and members==team and cast=="B15",name
        assert grey==("D1011" if name.startswith(("confined","thanks")) else "D1111"),(name,grey)
        # A quick menu choice can set G211 before the last lord frame.
        if name=="lord1243":assert flags in ("G10",f"G1{n}")
        else:assert flags==("G10" if name in intro else f"G1{n}"),(name,flags)
        assert items==("M1111" if name.startswith("read") else "M1110"),(name,items)
        if name.startswith("eyes"):assert eyes==("E18" if name=="eyes463" else "E0"),(name,eyes)
        assert (folder/f"{tag}_{name}.png").stat().st_size>4096
    assert t.count("[HEARING-END] B0 V1")==1+int(n==1)
    grips=[s.split()[1:] for s in t.splitlines() if s.startswith("[ROLL]")]
    assert len(grips)==2*int(n==2)
    for name,*figures in grips:
        center,near,far=np.array(figures,float).reshape(3,3)
        for sign,p in ((-1,near),(1,far)):
            np.testing.assert_allclose(p-center,[sign*(art.WIDTH+.04315),0.,.0465],atol=.0014)
    for var,value in (("G211",n),("G608","true"),("G230","true"),("G293",7),("G294",3),("G1227",231)):
        assert f"BOT var {var} = {value}\n" in t,(var,value)
    assert t.index("ARRIVE M541")<t.index("ARRIVE M148")<t.index("[HEARING] M148")
    assert t.index("ARRIVE M541")<t.index("BOT reached M148")<t.index("[HEARING] M148")
    assert t.count(f"[RT] CHOICE {n-1}:")==1
    stock=scene.body(scene.original(room(),"M504"))
    sequence=[]
    for i,c in enumerate(stock):
        if i in (7,10):sequence.extend(c["cmdblocks"][0 if (jokes if i==7 else proof) else 1])
        elif i==17:sequence.extend(c["cmdblocks"][int(not proof)][0]["cmdblocks"][n-1])
        else:sequence.append(c)
    expected=[c["name"]+": "+c["text"] for c in sequence if c["cmd"]=="cmd_showmsg"]
    spoken=re.findall(r"^\[RT\] MSG (.*)$",t.split("ARRIVE M541",1)[0],re.M)
    assert spoken==expected,(spoken,expected)
    assert t.count("solo fight P100: companions sit out")==int(n==1)
    assert t.count("solo fight over: 4 members back")==int(n==1)
    assert t.count("DEFEATED")==int(k=="loss") and t.count("VICTORY!!!!")==int(k=="duel")
    order=re.findall(r"order (?:now|next): ([^\r\n]+)",t)
    assert bool(order)==(n==1)
    assert all(sorted(row.strip().rstrip(">").split(">"))==["Hiruma Natsuko","Shiba Noboru"] for row in order),order
    print(tag,len(marks),stops[-1],"G211",n,"M541 to M148",flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            verify(sys.argv[2],case)
    else:unittest.main()
