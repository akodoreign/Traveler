"""Real checks at the mirror and the sealed ward on the neighboring tile."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import gen_maps as gm
import sun_altar as sun
from test_second_report import OUT, MAP

TRACE = "evalf " + str(Path(__file__).with_suffix(".sk").resolve())
CASES = {
    "named": ("P101", "1", "rensei"),
    "guest": ("P100", "1", "guest"),
    "coat": ("P106", "1", "guest"),
    "eight": ("P104", "1", "rensei"),
    "pray": ("P101", "00", "cloud clear"),
    "leave": ("P101", "2", ""),
    "box": ("P101", "", "seal"),
    "cut": ("P100", "1", "guest"),
}
MARKS = dict(mirror=[453,1108,1998],seal=[431,2089],clear=[430,1354],cloud=[393,1503,2916],
             rensei=[481,1686,3012,3774],guest=[481,1686,3012,3774])


class Altar(unittest.TestCase):
    def test_projection(self):
        live = json.loads(MAP.read_bytes())["M223"]
        for room in (live, {"event":gm.make("M223")[1].ev}):
            old = sun.original(room, "M223")
            work = deepcopy(old)
            for _ in range(2):
                sun.stage({"M223":work})
                self.assertEqual(str(work).count(sun.PREFIX),12)
                self.assertEqual(sun.original(work,"M223"),old)
            if room is live:
                self.assertEqual(work,live)
            original, before = sun.body(old,5)
            new = sun.body(work,5)
            self.assertEqual(new[:3],[sun.cue("mirror"),original,sun.cue("end")])
            self.assertEqual(sun.body(work,6),[sun.cue("seal"),*sun.body(old,6),sun.cue("end")])
            pray, meditate, leave = new[-1]["cmdblocks"]
            self.assertFalse(leave)
            self.assertEqual(pray[0],gm.script("W = ::Rokugan.cleanseTaint();"))
            self.assertEqual(meditate[:2],before["cmdblocks"][1][:2])
            self.assertEqual(meditate[1],gm.in_party("P101"))
            for j,(arms,labels) in enumerate(((pray[1],("cloud","clear")),(meditate[2],("rensei","guest")))):
                oldtest=before["cmdblocks"][j][-1]
                self.assertEqual(arms["reqs"],oldtest["reqs"])
                for i,label in enumerate(labels):
                    self.assertEqual(arms["cmdblocks"][i],
                        [sun.cue(label),*oldtest["cmdblocks"][i],sun.cue("end")])

    def test_paving(self):
        import numpy as np
        from human_fit import Mesh,read
        from sun_altar_assets import NAMES
        terrain = Mesh(read("resource/native_environment/sun_landing.mdl"))
        tri = terrain.points[np.concatenate(terrain.faces).astype(int).reshape(-1,3)]
        a = tri[:,0]
        b, c = tri[:,1]-a, tri[:,2]-a
        det = b[:,0]*c[:,2]-c[:,0]*b[:,2]
        det[abs(det)<1e-10] = np.nan
        for x,z,expected in ((21.578,14.364,2.015625),(21.75,15.043,2.015625),
                             (21.75,15.557,2.015625),(22.728,15.126,2.),(22.988,15.126,2.)):
            u=((x-a[:,0])*c[:,2]-(z-a[:,2])*c[:,0])/det
            v=((z-a[:,2])*b[:,0]-(x-a[:,0])*b[:,2])/det
            y=a[:,1]+u*b[:,1]+v*c[:,1]
            self.assertAlmostEqual(y[(u>=0)&(v>=0)&(u+v<=1)].max(),expected)
        for name in NAMES:
            base="resource/native_environment/"+name
            self.assertIn(name+".mdl",read(base+".pm").decode())
            model=Mesh(read(base+".mdl"))
            if name!="sun_glint":
                self.assertAlmostEqual(model.points.min(0)[1]/32.,0.,places=4)
            if name=="sun_altar":
                self.assertLess(15.557+model.points.max(0)[2]/32.,15.87)
            if name=="sun_ward_box":
                self.assertGreater(22.728+model.points.min(0)[0]/32.,21.75+.609)


def launch(tag,case):
    import playbot
    lead,choices,_ = CASES[case]
    x,z,tx,tz=(46.8,30,44,30) if case=="box" else (43,28.41,43,31)
    seq=["wait 2854",TRACE,f"warp M223 {x} {z}","wait 4826",f"face {tx} {tz}","wait 788",TRACE]
    for _ in range(len(choices) or 2):
        seq+=["hold z 217","wait 1730","untilmap M223 22613","wait 1019",TRACE]
    _,late=playbot._launch(tag,"M903",27,22,seq,lead=lead,party="" if case=="eight" else "P104",
        lv="42",vars_="G391,G392,G393",choice=",".join(choices),hidden=True,laptop=True,
        fast=True,quiet=True,secs=132,extra=[tag,"clock 11","clockspeed 0","encinc 0","money 107","item I144x1"])
    assert not late


def verify(tag,case):
    lead,choices,acts=CASES[case]
    target=6 if case=="box"else 5
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|\(auto\):|field unavailable|cast unavailable",s)
    fields=re.findall(r"^\[SUN-CHECK\] (\w+) D(-?\d+) F1 A0 T(\d) M(\d+)/(\d+) G111 Z107 I1 P(\S+)$",s,re.M)
    assert len(fields)==2+(len(choices) or 2) and fields[1][1]==str(target),fields
    team=fields[1][-1]
    if case=="eight":
        assert sorted(team.split(","))==[f"P{i}" for i in range(100,108)] and team.startswith("P104,")
    else:assert team==lead+",P104",team
    cap=fields[1][4]
    assert int(cap)>0
    for i,(mid,d,taint,mp,mx,roster) in enumerate(fields):
        assert mid==("M223" if i else "M903") and roster==team and mx==cap,fields
        assert taint==str(int(i<2 and case=="pray")),fields
        assert mp==(cap if i>=2 and choices=="1" else "0"),fields
    assert s.count("An offering box sealed with a sun-ward")==int(case=="box")*2
    assert s.count("The sun shrine. A mirror on the altar")==len(choices)
    assert s.count("Rensei kneels in the light")==int(acts=="rensei")
    assert s.count("You kneel in the sunlight")==int(acts=="guest")
    assert "".join(re.findall(r"^\[RT\] CHOICE (\d):",s,re.M))==choices
    if case=="pray":
        assert s.count("cleanse: 1 Taint lifted")==s.count("cleanse: 0 Taint lifted")==1
        assert s.count("The offering water clouds over")==s.count("The water stays clear.")==1
    shots=re.findall(r"^\[SUN-ALTAR\] (\w+) D(\d+) O1 A(\w+) C(\d) B(\d) W(-?\d+) M(\d+) T(\d) P(\S+)$",s,re.M)
    sequence=(["mirror"] if target==5 else [])+acts.split()
    expected=[k+str(t) for k in sequence for t in MARKS[k] if case!="cut" or k!="guest" or t<=1686]
    assert [row[0] for row in shots]==expected,shots
    for key,n,who,cloud,glint,w,mp,taint,roster in shots:
        k=key.rstrip("0123456789")
        assert n==str(target) and team==roster
        assert who=={"rensei":"P101","guest":lead}.get(k,"none")
        assert int(cloud)==(key=="cloud1503") and int(glint)==(k=="mirror")
        assert int(w)==(-1 if k in ("seal","mirror") else int(k in ("cloud","rensei")))
        assert mp==(cap if who!="none" else "0")
        assert int(taint)==(case=="pray" and k=="mirror")
        path=folder/(tag+"_"+key+".png")
        assert path.stat().st_size>4096
        if k in ("cloud","clear"):
            from PIL import Image,ImageStat
            with Image.open(path) as image:
                x,y=image.size
                center=image.crop((int(x*.44),int(y*.36),int(x*.56),int(y*.51)))
                red,green,blue=ImageStat.Stat(center).mean[:3]
                if key=="cloud1503":assert red>blue+22 and green>blue+17,key
                else:assert blue>red+33 and green>red+33,key
    print(tag,len(shots),fields[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="suncheck_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
