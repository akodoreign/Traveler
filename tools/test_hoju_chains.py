"""Retain the two tellings of Hoju's history and the one jade chain award."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import numpy as np

import hoju_chains as stage
import hoju_chains_assets as art
import human_fit as fit

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"_art/preview/bot"
PROBE="evalf "+str(Path(__file__).with_suffix(".sk"))
CASES=("solo","home","eight","cut","prior","early")



def shape(n,f):
    return fit.frame(art.BANK,(0,195,390)[n]+f)


def grip(n,f,world,parts):
    hand,coat=[fit.skin(*p,world,1.045 if n==2 else 1.)*art.scale(n)+art.Y*art.FEET[n] for p in parts]
    if n==2 and f<=58:
        h=art.angle(f)
        centre=np.array([art.HINGE-art.GRIP*np.cos(h)+.023*np.sin(h),
            art.DECK+art.GRIP*np.sin(h)+.023*np.cos(h),-.094])
        def clearance(a):
            delta=a-centre
            return np.linalg.norm(delta[np.abs(delta[:,2])<.043,:2],axis=1).min()-.00415
        assert clearance(coat)>0
        return [clearance(hand)]
    plate=n==2
    x,y=art.tray(f) if plate else art.read(f)
    w,d=(.123,.06) if plate else (.146,.098)
    def section(a):
        return a[(np.abs(a[:,2])<w)&(np.abs(a[:,0]-x)<d)]
    cloth=section(coat)
    assert not np.any((cloth[:,1]>y)&(cloth[:,1]<y+.016)),(n,f)
    active=section(hand)
    return [y-a[:,1].max() for a in (active[active[:,2]>0],active[active[:,2]<0])]


def limbs(name):
    obj=fit.mesh(name)[0]
    weights=obj.weights()
    use=weights[:,[i for i,b in enumerate(obj.bones) if b.startswith(art.FINGERS+("hand","fore","upper"))]].sum(1)>.1
    return obj.points[use],weights[use],obj.bones

class History(unittest.TestCase):
    def test_fitted_assets(self):
        for name,data in art.assets():
            self.assertEqual(data,fit.read("resource/native_environment/"+name),name)

    def test_grip(self):
        for n,coat in enumerate(("trav_haruki_signature","A140","L_shizue")):
            parts=[limbs("native_human/"+art.KINDS[n]),limbs("native_tailoring/"+coat)]
            frames=(*range(32,59),*range(131,185)) if n==2 else range(38,195)
            support=[]
            for f in frames:
                pose=shape(n,f)
                support.extend(grip(n,f,pose,parts))
            self.assertGreater(min(support),0.,(n,min(support)))
            self.assertLess(max(support),.00125,(n,max(support)))

    def test_story(self):
        raw=json.loads((ROOT/"_tools/rpgcobo-tool/project/data/map.json").read_bytes())["M253"]
        before=stage.original(raw,"M253")
        maps={"M253":deepcopy(before)}
        stage.stage(maps)
        self.assertEqual(str(maps).count(stage.PREFIX),15)
        self.assertEqual(stage.original(maps["M253"],"M253"),before)
        first=deepcopy(maps)
        stage.stage(maps)
        self.assertEqual(maps,first)
        if stage.PREFIX in str(raw):self.assertEqual(maps["M253"],raw)
        for name in ("#3#","#4#","#5#","#7#","#8#","#9#","#11#","#100#","#101#"):
            self.assertEqual(maps["M253"]["event"][name],raw["event"][name])
        body=maps["M253"]["event"]["#10#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        w=next(i for i,c in enumerate(body) if c.get("code","").startswith("W ="))
        self.assertEqual(body[w+1]["reqs"],[dict(lvar="W",op="==",rvar=True)])
        grant=next(i for i,c in enumerate(body) if c.get("itemid")=="I152")
        self.assertEqual(body[grant-1]["code"],'::Rokugan.hojuChains("end");')
        self.assertEqual([c.get("num") for c in body if c.get("itemid")=="I152"],[1])
        self.assertEqual(body[grant+2]["lvar"],"G470")
        self.assertEqual(body[-1]["text1"],"Not yet.")
        self.assertEqual(body[-1]["cmdblocks"][0][-1]["key"],"menu_save")


def run(label,case):
    import playbot
    tag=f"study_{label}_{case}"
    flags=["G441","G442","G443","G444","G446","G447","G448","G449","G450","G451","G453=5",
           "G454","G455","G456","G457","G462","G463","G464","G468","G1162=1","G1227=41"]
    if case!="early":flags.append("G467")
    if case=="home":flags.extend(["G585","G586","G590","G591","G598","G601","G602","G603","G1661","G469"])
    if case=="prior":flags.extend(["G479","G470"])
    visit=["warp M253 16 13","wait 2851"]
    steps=["wait 3200",PROBE,*visit]
    if case not in ("prior","early"):steps+=["until G470 118000"]
    steps+=["untilmap M253 68000","wait 2388",PROBE]
    if case in ("home","solo","cut"):
        steps+=["warp M903 27 22","wait 2266",*visit,"wait 1690",PROBE]
    party={"home":"P103","eight":"P100,P101,P102,P104,P105,P106,P107"}.get(case,"")
    _,late=playbot._launch(tag,"M903",27,22,steps,lead="P104" if case=="home" else "P103",
        lv="66",party=party,choice="0" if case=="home" else "1",vars_=",".join(flags),
        hidden=True,laptop=True,fast=True,quiet=True,secs=226,extra=[tag,"clock 17","clockspeed 0","encinc 0"])
    assert not late


def check_loaded(log,marks,home):
    rows=re.findall(r"^\[HISTORY-HAND\] (\w+) F(\S+) H(\S+) P(\S+)",log,re.M)
    assert [r[0] for r in rows]==[k for k in marks if not k.startswith(("sun","home","ask","tea"))],rows
    for label,frame,hand,item in rows:
        if label.startswith(("meet","fetch","walk")): continue
        f=float(frame)
        i=int(f)
        n=i//195
        assert n==(2 if label.startswith(("box","lock")) else int(not home)),(label,n)
        def at(j):return fit.frame(art.BANK,j)["handN"][3,:3]
        x,y,z=(at(i)+(at(min(art.STOP,i+1))-at(i))*(f-i))*art.scale(n)
        t=f-195*n
        x0,z0=(8.49,7.33) if n==2 else (7.75,7.52)
        target=[x0-z,19+art.FEET[n]+y,z0+x]
        u,v=art.tray(t) if n==2 else art.read(t)
        assert np.linalg.norm(np.fromstring(hand,sep=",")-target)<.0014,(label,frame,hand,target)
        assert np.linalg.norm(np.fromstring(item,sep=",")-[x0,19+v,z0+u])<.00025,(label,frame,item)


def verify_closeups(path,tag):
    # The artist's paper, jade and warm plaster stay visible on both routes.
    # Earlier angles caught a bun, a shelf leg and a gap beneath the cutaway.
    from PIL import Image
    for shot in ("old841","lock621","lock1853","lock2910","kaiki1034","bind1043","boy1171"):
        with Image.open(path/f"{tag}_{shot}.png") as source:
            red,green,blue=np.asarray(source.convert("RGB"),dtype=np.int16).transpose((2,0,1))
        if shot.startswith("lock"):
            share=np.mean((green>red+23)&(blue>red+17)&(green>84))
            assert share>.024,(shot,share)
        elif shot=="old841":
            share=np.mean((red>214)&(green>189)&(blue>148)&(blue<202))
            assert share>.105,(shot,share)
        else:
            sky=np.mean((blue>red+22)&(green>red+13)&(blue>137))
            assert sky<.009,(shot,sky)


def verify(label,case):
    tag=f"study_{label}_{case}"
    path=OUT/tag
    log=(path/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|Exception in thread|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Script Compile Error|Forest (?:field|cast) unavailable",log)
    active=case not in ("prior","early")
    home=case in ("home","eight")
    if case=="cut":assert "[HISTORY-CUT] P1 O0" in log
    states=re.findall(r"^\[HISTORY-STATE\] (M\d+) P(\d) L(\d+) I(\d+) S(\d+) G(\d+) T(\S+)$",log,re.M)
    assert len(states)==2+int(case in ("home","solo","cut")),states
    team=states[0][-1]
    assert ("P104" in team)==home and (len(team.split(","))==8)==(case=="eight")
    for mid,p,l,i,s,g,t in states[1:]:
        assert (mid,p,l,i,s,g,t)==("M253","1","0",str(int(active)),"0","0000" if case=="early" else "1110",team),states
    samples=re.findall(r"^\[HISTORY\] (\w+) A(\d) R(\d) O(\d) I(\d) G(\d+) V(\d) T(\S+)$",log,re.M)
    marks=["sun540","sun2154"]+(["home1279","ask910","tea1240"] if home else ["meet983","fetch1026"])
    marks+=["walk1681","page657","page2145"]
    if case!="cut":marks+=["kaiki1034","old841","bind1043","boy1171","box870","box2106","box3518","lock621","lock1853","lock2910"]
    assert [x[0] for x in samples]==marks*int(active),samples
    check_loaded(log,marks if active else [],home)
    for key,a,h,o,i,g,dupe,t in samples:
        assert (a,h,o,i,g,dupe,t)==("1" if key.startswith("sun") and not home else "2",str(int(home)),"1","0","10","0",team),samples
        assert (path/f"{tag}_{key}.png").stat().st_size>4096
    if active and case!="cut":verify_closeups(path,tag)
    assert log.count("Got the Jade Chains.")==int(active)
    assert log.count("This was my teacher's home.")==int(active and home)
    assert log.count("A nervous young Isawa acolyte")==int(active and not home)
    assert log.count("Iuchiban: the Bloodspeaker of old")==int(active)
    assert log.count("(Rested. HP and MP restored.)")==int(case=="home")
    print(tag,len(samples),states[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        label=sys.argv[2]
        assert re.fullmatch(r"[a-z0-9]+",label)
        for case in sys.argv[3:]:
            assert case in CASES
            if sys.argv[1]=="--engine":run(label,case)
            verify(label,case)
    else:unittest.main()
