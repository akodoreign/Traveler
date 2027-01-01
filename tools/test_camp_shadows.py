"""Four visits before the two camps separate at the edge of the meadow."""
from copy import deepcopy
from math import sin,cos
from pathlib import Path
import json
import re
import sys
import unittest

import numpy as np

import camp_shadows as scene
import camp_shadows_assets as art
import human_fit as h

TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
CASES={"together":("P101","P100",2),"split":("P101","P123",1),"escort":("P101","P123,P132",1),"rear":("P100","P101,P132",1),
       "eight":("P101","",2),"cut":("P101","P100",1),"prior":("P101","",2),
       "guest":("P104","",1),"past":("P101","",2)}
MARKS=(454,919,1225,1478,1672,1972)


class Camps(unittest.TestCase):
    def test_night(self):
        room=json.loads((h.PROJECT/"data/map.json").read_bytes())["M214"]
        original=scene.original(room,"M214")
        self.assertEqual(scene.original(original,"M214"),original)
        copy={"M214":deepcopy(original)}
        for _ in range(2):
            scene.stage(copy)
            self.assertEqual(copy["M214"],room)
        expected=deepcopy(original)
        arm=scene.opening(expected)
        self.assertEqual(arm[3]["text"],scene.LINE)
        arm[3:4]=[scene.DRAW,arm[3],scene.END]
        self.assertEqual(expected,room)
        self.assertEqual(arm[-2:],scene.opening(original)[-2:])
        self.assertEqual(arm[-2]["cmdblocks"][0][-1]["code"],"::Rokugan.craneDepart();")
        arm.pop(3)
        with self.assertRaises(ValueError):scene.stage({"M214":expected})

    def test_departure_recordings(self):
        # Both short clips end in the original pause before the solo sentence.
        from pack_voices import key
        root=h.PROJECT/"resource/voice_en"
        index=json.loads((root/"index.json").read_bytes())["lines"]
        room=json.loads((h.PROJECT/"data/map.json").read_bytes())["M214"]
        branches=scene.opening(room)[-2]["cmdblocks"][0][1]["cmdblocks"]
        self.assertEqual(len(branches),2)
        for branch,person,low,high in zip(branches,("Natsuko","Goro"),(4.75,4.50),(5.61,5.45)):
            group,solo=branch[1]["cmdblocks"]
            short=f"At the camp's edge, Hiruma {person} peels away toward the Crab lines."
            for lines,text in ((group,short),(solo,short+" Rensei goes on alone.")):
                line,=lines
                self.assertEqual((line["name"],line["text"]),("",text))
                pack,offset,size=index[key("",text)]
                with (root/f"voice{pack:02}.pak").open("rb") as stream:
                    stream.seek(offset)
                    data=stream.read(size)
                self.assertEqual(len(data),size)
                self.assertTrue(data.startswith(b"OggS"))
                end=data.rindex(b"OggS")
                self.assertTrue(data[end+5]&4)
                rate=data.index(b"\x01vorbis")+12
                secs=int.from_bytes(data[end+6:end+14],"little")/int.from_bytes(data[rate:rate+4],"little")
                if lines is group:self.assertTrue(low<secs<high,secs)
                else:self.assertGreater(secs,high)

    def test_awnings(self):
        index=h.table("native_environment/index.json")["M214"]
        posts=[(o[1],o[3]) for o in index["placements"] if o[0]=="scorp2_v_quarry_tent"]
        flap=h.mesh("native_environment/scorp2_v_quarry_tent")[0]
        nearest=art.OFFSET+flap.points[:,2].min()
        self.assertGreater(nearest,1.49)
        self.assertEqual(len(set(art.TENTS)),4)
        terrain=h.mesh("native_environment/"+index["terrain"])[0].points
        for x,z in art.TENTS:
            self.assertIn((x,z),posts)
            sub=terrain[(abs(terrain[:,0]-x)<1.92) & (terrain[:,2]>z-5.) & (terrain[:,2]<z-1.)]
            self.assertGreater(len(sub),100)
            np.testing.assert_allclose(sub[:,1],2.)
        self.assertLess(art.TENTS[-1][1],10.)
        self.assertTrue(all(z>10. for x,z in art.TENTS[:3]))

    def test_clearance(self):
        # The thresholds have no solid cloth within ±.55 m of center and
        # the central ridge pole is behind the dark panel, 1.438 m inside.
        for i in range(4):
            who="side_miyubi" if i==3 else "side_miyako"
            meshes=[h.mesh(v["path"])[0] for v in h.game_person(who)]
            pairs=[(m,m.weights()) for m in meshes]
            for f in range(art.N):
                x,z,angle=art.at(i,f/12.)
                keys=h.frame(art.WALK,i*art.N+f)
                u,y,v=(np.vstack([h.skin(m.points,w,m.bones,keys)
                       for m,w in pairs])*art.SCALES[int(i==3)]).T
                px=x+u*sin(angle)-v*cos(angle)
                pz=z+u*cos(angle)+v*sin(angle)
                y+=.00473
                self.assertGreater(y.min(),0.)
                self.assertLess(y.min(),.001)
                self.assertLess(pz.max(),1.25)
                if f==0:self.assertLess(pz.max(),-1.)
                if f==72:self.assertGreater(pz.min(),.51)
                threshold=abs(pz)<.104
                if np.any(threshold):
                    moment=122.+f*1670./72.
                    self.assertTrue(732.<moment<1516.,(i,f))
                    self.assertLess(abs(px[threshold]).max(),.50)
                    self.assertLess(y[threshold].max(),1.214)


def launch(label,k):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    lead,extra,split=CASES[k]
    tag=f"night_{label}_{k}"
    flags=("G060=12,G300,G301,G321,G346,G347,G348,G371,G377,G378,G351,G1649,G1660,"
           "G1227=25,G352,G379,G353="+str(split))
    if k=="prior":flags+=",G380"
    if k=="past":flags+=",G354"
    if k in ("split","escort"):flags+=",G1660=0"
    if k=="rear":flags+=",G1363,G608"
    steps=["wait 3600",TRACE,"warp M214 25 20","wait 6880","hold right 815","wait 2510",
           "untilmap M214 39500","wait 935",TRACE,"shot "+tag+"_end","wait 424"]
    if k=="together":
        steps+=["warp M903 27 22","wait 2920","warp M214 25 20","wait 6156",
                "hold right 815","wait 2493","untilmap M214 15341","wait 950",TRACE]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=lead,party=extra,vars_=flags,
        lv="62",hidden=True,laptop=True,quiet=True,fast=True,
        extra=[tag,"clock 12.5","clockspeed 0","encinc 0"],secs=137)
    assert not late


def verify(label,k):
    tag=f"night_{label}_{k}"
    folder=OUT/tag
    text=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in text and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|field unavailable|cast unavailable",text)
    idle=[s.split()[1:] for s in text.splitlines() if s.startswith("[CANVAS-IDLE]")]
    shots=[s.split()[1:] for s in text.splitlines() if s.startswith("[CANVAS]")]
    part=[s.split()[1:] for s in text.splitlines() if s.startswith("[CANVAS-SPLIT]")]
    assert len(idle)==2+(k=="together"),idle
    active=k not in ("prior","guest","past")
    lead,extra,route=CASES[k]
    split=active and route==1
    crew=idle[0][5][1:].split(",")
    if k=="eight":assert sorted(crew)==[f"P{n}" for n in range(100,108)] and crew[0]==lead
    else:assert crew==[lead,*extra.split(",")] if extra else crew==[lead]
    kept=crew.copy()
    absent="P100" if "P100" in crew else "P123"
    if split:kept.remove(absent)
    assert text.count("Rensei goes on alone.")==int(split and kept==["P101"])
    for row in idle[1:]:
        assert row[:3]==["M214","V1","A0"],idle
        assert row[3:]==["G"+str(int(active or k=="prior"))+str(int(k=="past"))+"0",
                         "S"+str(route),"C"+",".join(kept),"P"+(absent if split else "-")],idle
    assert text.count("Night. Shadows move between the tents.")==int(active)
    assert text.count("peels away toward the Crab lines.")==int(split)
    if split:
        assert part==[["A0","V1","G0",idle[0][5]]],part
        assert ("Hiruma Natsuko peels" if absent=="P100" else "Hiruma Goro peels") in text
    else:assert not part
    expected=[f"step{i+1}_{t}" for i in range(4) for t in MARKS] if active else []
    if k=="cut":expected=expected[:9]
    assert [s[0] for s in shots]==expected,shots
    for row in shots:
        key,t,owner,tally,flag,team,count,actor,hour,x,y,z,width=row
        i=int(key[4])-1
        assert [owner,tally,flag,team]==["O1","V1","G0",idle[0][5]],row
        assert abs(float(hour[1:])-22.)<.02,row
        local=float(t)-i*2110.
        if local>=1860.:assert (count,actor)==("A5","P-"),row
        else:
            assert count=="A6" and actor==("Pside_miyubi" if i==3 else "Pside_miyako"),row
            dx,dz,_=art.at(i,6.*min(1.,max(0.,(local-122.)/1670.)))
            tx,tz=art.TENTS[i]
            np.testing.assert_allclose([float(x),float(y),float(z)],[tx+dx,2.00473,tz-art.OFFSET+dz],atol=.00025)
        if key.endswith("_1972"):assert float(width)<.001,row
        if 910.<local<1516.:assert float(width)>1.,row
        assert (folder/f"{tag}_{key}.png").stat().st_size>4096
    print(tag,len(shots),idle[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for k in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],k)
            verify(sys.argv[2],k)
    else:unittest.main()
