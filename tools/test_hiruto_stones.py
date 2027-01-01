"""Native post-battle handoffs with the same actors who fought O-Tamai."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np

import hiruto_stones as story
import hiruto_stones_assets as art
import test_borrowed_body as prior
from test_second_report import MAP,OUT
from human_fit import frame, motion, mesh, read, skin

BANK="native_environment/hiruto_gift"
CASES=("host","eight","phoenix","cut","stop","pursuit")
MARKS={"spring":[492,1593,2285],
       "later":[961],
       "shame":[803],
       "truth":[818],
       "reward":[935],
       "stones":[347,1128,1984,2794,3624],
       "black":[743],
       "noticed":[821],
       "habit":[1066],
       "messenger":[513,1596,2531],
       "junior":[640],
       "whole":[1018]}
SCRIPT="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
EMBASSY_SCRIPT="evalf "+str(Path(__file__).with_name("test_court_embassy.sk").resolve())


class Stones(unittest.TestCase):
    def test_authoring_before_objectives(self):
        import gen_maps
        rooms={"M248":{"event":gen_maps.make("M248")[1].ev}}
        prior.story.stage(rooms)
        raw=story.original(rooms["M248"],"M248")
        story.stage(rooms)
        once=deepcopy(rooms)
        prior.story.stage(rooms)
        story.stage(rooms)
        self.assertEqual(once,rooms)
        self.assertEqual(story.original(rooms["M248"],"M248"),raw)
        for i in (4,5):
            v=story.wins(rooms["M248"],i)
            j,=(j for j,x in enumerate(v) if "crossLeave" in x.get("code",""))
            self.assertEqual(v[j+1]["code"],story.EMBASSY+('"east");' if i==4 else '"remain");'))

    def test_exact_two_paths(self):
        live=json.loads(MAP.read_bytes())["M248"]
        base=story.original(live,"M248")
        rooms={"M248":deepcopy(base)}
        for _ in range(2):
            prior.story.stage(rooms)
            story.stage(rooms)
            self.assertEqual(rooms["M248"],live)
        for i in (4,5):
            seq=story.wins(live,i)
            old=story.wins(base,i)
            # Keep all authored messages, two branches, combat, ownership,
            # transitions and the exact one accessory grant on the Lion road.
            self.assertEqual(story.plain(seq),old)
            j=next(j for j,c in enumerate(old) if c.get("lvar")=="G484")
            self.assertEqual(seq[:j+1],old[:j+1])
            def names(p):
                return [c["code"].split('"')[1] for c in seq if c.get("code","").startswith(p)]
            self.assertEqual(names(story.GARDEN),["spring","end"]+(
                list(MARKS)[1:]+["end"] if i==4 else []))
            self.assertEqual(names(story.EMBASSY),["skull","thanks","patience","aside","word",
                "smile","end","east","end"] if i==4 else ["papers","end","remain","end"])
            self.assertEqual([c["itemid"] for c in seq if c["cmd"]=="cmd_itemop"],["A129"] if i==4 else [])
            for j,c in enumerate(seq):
                if "crossLeave" in c.get("code",""):
                    self.assertIn("P104" if i==4 else "P103",c["code"])
                    self.assertEqual(seq[j+1]["code"],story.EMBASSY+('"east");' if i==4 else '"remain");'))
                if c.get("lvar")=="G485":
                    self.assertEqual(seq[j-1]["code"],story.GARDEN+'"end");')
                    self.assertEqual(seq[j+1]["itemid"],"A129")
            self.assertEqual(seq[-1]["dest"]["mapid"],"M242" if i==4 else "M253")

    def test_hands_and_lacquer(self):
        reach={f:[] for f in (53,60,72)}
        for lord in (0,1):
            body=mesh("native_human/"+("side_hiruto" if lord else "trav_shizue"))[0]
            ids=[i for i,n in enumerate(body.bones) if n.startswith(("hand",)+art.FINGERS)]
            weights=body.weights()
            use=weights[:,ids].sum(1)>.66
            scale,width=art.DRESS[lord]
            for f in ((0,19,44,53,60,72) if lord else (53,60,72,85,97,112,118)):
                w=frame(BANK,135*lord+f)
                local=skin(body.points[use],weights[use],body.bones,w,width)*scale
                _,y,z=art.bowl(f)
                x,h,s=(local-[art.SEAT+z*(1-2*lord),y,0.]).T
                if f in reach:
                    reach[f].append(x.max())
                for side in (-1.,1.):
                    surface=h[(s*side>0.) & (np.hypot(x,s)<.069)]
                    self.assertTrue(-.00045<surface.max()<.00085,(lord,f,side,surface.max()))
        # Both pairs of hands carry the bowl at the midpoint. Leave space
        # between the fingertips where they approach from opposite sides.
        for f,(giving,receiving) in reach.items():
            self.assertTrue(.015<-(giving+receiving)<.055,f)

    def test_packed_bank(self):
        parts=motion("native_chara/town")
        rows=(art.present(parts,f,lord)[0] for lord in (False,True) for f in range(135))
        self.assertEqual(art.bank(parts,rows),read("resource/"+BANK+".mot"))


def check_contact(log,expected):
    rows=re.findall(r"^\[BOWL\] (stones\d+) P(\d) F(\S+) B(\S+) L(\S+) R(\S+)$",log,re.M)
    assert [(x[0],x[1]) for x in rows]==[(k,str(i)) for k in expected if k.startswith("stones") for i in (0,1)]
    for name,index,f,b,left,right in rows:
        lord=int(index)
        n=float(f)
        j=int(n)
        a=frame(BANK,j)
        c=frame(BANK,j+1)
        np.testing.assert_allclose(np.fromstring(b,sep=","),art.bowl(n-135*lord)+[11,19,8],atol=.00012)
        # m.joint returns the native source transforms, before the extra
        # render-time widening covered by the skinned-palm test.
        scale,_=art.DRESS[lord]
        root=np.array([11.,19.,8.+art.SEAT*(2*lord-1)])
        for actual,k in ((left,"handN"),(right,"handF")):
            x,y,z=((1.+j-n)*a[k][3,:3]+(n-j)*c[k][3,:3])*scale
            match=root+[z*(2*lord-1),y,x*(1-2*lord)]
            np.testing.assert_allclose(np.fromstring(actual,sep=","),match,atol=.0008)


def check(label,case):
    from test_court_embassy import verify_embassy
    prior.check(label,case)
    tag=f"body_{label}_{case}"
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    ph=case in ("phoenix","pursuit")
    rows=re.findall(r"^\[GARDEN\] (M\d+) G(\d+) I(\d+) O(-?\d+) F(\d) T(\S+)$",log,re.M)
    assert len(rows)==3 and all(r[4]=="1" for r in rows),rows
    _,g,initial,obj,_,team=rows[0]
    assert g==("0001" if ph else "0000") and initial=="0",rows[0]
    assert [r[:3] for r in rows[1:]]==[(mid,"1000" if ph else "1110","0" if ph else "1")
        for mid in ("M253" if ph else "M242","M248")],rows
    if not ph:
        assert all(r[3]=="221" for r in rows[1:]),rows
    else:
        take=case=="phoenix"
        n=str(int(take))
        greeting=re.findall(r"^\[FOLD\] (M\d+) G(\d+) N(\d+) J(-?\d+)$",log,re.M)
        assert len(greeting)==3 and greeting[0][:3]==("M903","11"+n+"00",n),greeting
        assert greeting[1:]==[("M253","11"+n+"10",n,"366"),("M248","11"+n+"11",n,"367")],greeting
        assert "CHAPTER 1 - The Silent Kami." not in log
        assert (folder/f"{tag}_desk.png").stat().st_size>4096
        assert log.count("The study is cleaned. Isawa Hoju's desk is bare.")==1
        assert log.count("He sits at the empty desk and takes the folded paper")==int(take)
        assert log.count("He sits at the empty desk. He counts on his fingers.")==int(not take)
    assert log.count("Got Hiruto's Go Stones.")==int(not ph)
    assert log.count("A messenger: Shizue is to join")==int(not ph)
    assert log.count("a kami in the garden starts humming again.")==1
    assert log.count("Morning. The skull, wrapped in new jade")==1
    expected=[k+str(t) for k,v in MARKS.items() for t in v if not ph or k=="spring"]
    if case=="stop":expected=expected[:expected.index("stones1984")+1]
    shots=re.findall(r"^\[MAT\] (\w+) E(\d) O(\d) G(\d+) I(\d+) L(\d+) B(\d+) R(\d) T(\S+)$",log,re.M)
    assert [s[0] for s in shots]==expected,[s[0] for s in shots]
    for shot,eid,active,state,count,people,board,ring,who in shots:
        key=re.sub(r"\d+$","",shot)
        assert (eid,active,state,count,who)==("5" if ph else "4","1","1000","0",team),shot
        assert people==("000" if key=="spring" else "111" if key in ("messenger","junior","whole") else "110"),shot
        assert board==("00" if key=="spring" else "11")
        assert ring==str(int(shot in ("spring1593","spring2285"))),shot
        assert (folder/f"{tag}_{shot}.png").stat().st_size>4096
    assert re.findall(r"^\[MAT-OUT\] V0 P0 G1000 I0 T(\S+)$",log,re.M)==[team]*(1 if ph else 2)
    check_contact(log,expected)
    verify_embassy(tag)
    print(tag,len(shots),rows[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            assert case in CASES
            if sys.argv[1]=="--engine":
                desk=[]
                if case in ("phoenix","pursuit"):
                    desk=["goto 16 12.7 7800","face 16 15","wait 335","hold z 105",
                          "wait 2050",f"shot body_{sys.argv[2]}_{case}_desk","until G1893 18200","wait 2470"]
                prior.launch(sys.argv[2],case,observers=(SCRIPT,EMBASSY_SCRIPT),return_steps=desk)
            check(sys.argv[2],case)
    else:
        unittest.main()
