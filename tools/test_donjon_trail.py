"""The real donjon. First clue, revisit, shortcut and catacomb crossing."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import human_fit as h
from pack_voices import key
import donjon_trail as scene
import donjon_trail_assets as art

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FULL="P106,P101,P107,P102,P103,P104,P105"
PARTY="P132,P123,P124"
ENTRANCE="trail405 trail1444 trail2761 trail4227 trail5661 file731 file1781 file3076".split()
RAT="squeak588 squeak1557 vent1047".split()
BARS="bars833 bars2057".split()
SAFE="stone823 stone1911 stone2308 stone3159 stone4078".split()
JADE="dust1130 point929 point1793".split()


def walk(seq):
    for c in seq:
        yield c
        for child in c.get("cmdblocks",[]):yield from walk(child)


class TrailTests(unittest.TestCase):
    def test_projection(self):
        live=json.loads((h.PROJECT/"data/map.json").read_bytes())
        voice=h.PROJECT/"resource/voice_en"
        lines=json.loads((voice/"index.json").read_bytes())["lines"]
        uids=[]
        for mid,hooks in zip(scene.MAPS,(8,6),strict=True):
            plain=scene.original(live[mid],mid)
            working=deepcopy(plain)
            for _ in range(2):
                scene.stage({mid:working})
                self.assertEqual(working,live[mid])
                self.assertEqual(json.dumps(scene.original(working,mid)),json.dumps(plain))
            page=[c for i in (3,4) for c in walk(scene.commands(working,i))]
            self.assertEqual(sum(c.get("code","").startswith(scene.PREFIX) for c in page),hooks)
            uids.extend(key(c["name"],c["text"]) for c in page if c["cmd"]=="cmd_showmsg")
            # Partial staging cannot silently orphan a camera or a branch.
            scene.commands(working,3)[0]["cmdblocks"][0].remove(scene.cue("end"))
            with self.assertRaises(ValueError):scene.stage({mid:working})
        self.assertEqual(len(set(uids)),10)
        for uid in uids:
            part,start,size=lines[uid]
            with (voice/f"voice{part:02d}.pak").open("rb") as f:
                f.seek(start)
                self.assertEqual(f.read(4),b"OggS")
                self.assertGreaterEqual(f.seek(0,2),start+size)

    def test_wire(self):
        # Closed links have no boundary edges. Broken links have just
        # two open rings, under their caps.
        from collections import Counter
        for cut in (True,False):
            g=art.Mesh()
            art.link(g,0.,0.,.4,0. if cut else 1.29,cut)
            pts,norm,_,_,faces,_=g.parts["ink"]
            triangles=faces[0]
            counts=Counter(tuple(sorted((a,b))) for t in triangles for a,b in zip(t,np.roll(t,1)))
            self.assertEqual(sum(n==1 for n in counts.values()),32 if cut else 0)
            p=pts[0][triangles]
            normals=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
            self.assertTrue(np.all((normals*norm[0][triangles[:,0]]).sum(axis=1)>0.))

    def test_filed_tip(self):
        body=h.mesh(h.game_person("trav_natsuko")[0]["path"])[0]
        weights=body.weights()
        mask=weights[:,body.bones.index("indexN3")]>.2
        pts=h.skin(body.points[mask],weights[mask],body.bones,h.frame(art.BANK,54))*art.SIZE+art.KNEE*art.Y
        x,y,z=pts[np.argmin(pts[:,1])]
        finger=np.array([29.27-z,1.521+y,11.355+x])
        link=h.mesh("native_environment/donjon_cell")[0].points/32.+[28.45,1.521,12.75]
        near=link[(np.abs(link[:,0]-finger[0])<.016)&(np.abs(link[:,2]-finger[2])<.007)]
        self.assertLess(np.min(np.linalg.norm(near-finger,axis=1)),.006)
        self.assertLess(abs(finger[1]-near[:,1].max()),.0015)

    def test_third_stone(self):
        level=1.521484375
        room=h.mesh("native_environment/m149_hida_caves_relief")[0]
        blocks=room.points[room.faces[7].ravel()]
        third=blocks[(abs(blocks[:,0]-30.75)<.2)&(abs(blocks[:,2]-8.234)<.05)]
        lo,hi=third.min(0),third.max(0)
        self.assertAlmostEqual(hi[1]-level,art.RISE)
        for piece in h.game_person("trav_natsuko")[:2]:
            body=h.mesh(piece["path"])[0]
            mask=body.points[:,1]<22.
            weights=body.weights()[mask]
            for f in range(73):
                pose=h.frame(art.BANK,f+103)
                pts=h.skin(body.points[mask],weights,body.bones,pose)*art.SIZE
                x=30.665-pts[:,2]
                z=7.588+f*art.STRIDE/12.+pts[:,0]
                step=(lo[0]<=x)&(x<=hi[0])&(lo[2]<=z)&(z<=hi[2])
                gap=pts[:,1]+art.WALK-step*art.RISE
                self.assertLess(abs(gap.min()),.0007)
                if 19<=f<=28:self.assertTrue(step[gap.argmin()])

    def test_buried_insets(self):
        room=h.mesh("native_environment/m149_hida_caves_relief")[0]
        blocks=room.points[room.faces[8].ravel()]
        blocks=blocks[abs(blocks[:,2]-12.734)<.05]
        self.assertEqual(len(blocks),108)
        powder=h.mesh("native_environment/donjon_dust")[0].points/32.+[30.75,1.521484375,12.734]
        for x,y,z in np.unique(blocks,axis=0):
            close=powder[(abs(powder[:,0]-x)<.017)&(abs(powder[:,2]-z)<.016)]
            self.assertGreater(close[:,1].max(),y+.005)


def launch(label,k):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    tag=f"donjon_{label}_{k}"
    flags="G100,G101,G054,G200,G201,G210,G230,G608,G607,G293=7,G294=3,G1227=231"
    flags+=",G211="+("1" if k in ("door","cut","bars") else "2" if k=="eight" else "3")
    if k in ("door","rat","cut","eight","prior"):flags+=",G051"
    if k in ("bars","prior","stone","dust","plain","abort","jade"):flags+=",G224"
    if k in ("stone","abort","prior"):flags+=",G234"
    if k in ("prior","dust","jade"):flags+=",G225"
    if k=="prior":flags+=",G226,G218"
    steps=["wait 4371",TRACE]
    def at(mid,x,z):
        steps.extend([f"warp M{mid} {x} {z}","wait 4245",f"untilmap M{mid} 69700","wait 1142",TRACE])
    def check(x,z):
        steps.extend([f"face {x} {z}","wait 887",TRACE,"hold z 163","wait 1823",
                      "untilmap M148 47361","wait 1310",TRACE,"pos"])
    if k in ("door","mud","cut","eight","rat","prior"):
        at(148,61,7)
        if k=="rat":
            at(148,57,8.28)
            check(57,10)
    if k in ("bars","door","prior"):
        at(148,56,20.3)
        check(56,22)
    if k in ("stone","plain","abort","prior"):
        at(149,61,14.2)
    if k in ("stone","plain","abort","prior","dust","jade"):
        at(149,61,23.3)
    steps+=["shot "+tag+"_end","wait 491"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead="P100",party=FULL if k=="eight" else PARTY,
        vars_=flags,lv="39",fast=True,hidden=True,laptop=True,quiet=True,choice="0",
        extra=[tag,"clock 22","clockspeed 0","encinc 0"],secs=184)
    assert not late


def verify(label,k):
    tag=f"donjon_{label}_{k}"
    folder=OUT/tag
    t=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in t and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|compile error|cast unavailable",t)
    rows=[s.split()[1:] for s in t.splitlines() if s.startswith("[DONJON]")]
    marks=[s.split()[1:] for s in t.splitlines() if s.startswith("[CELLS]")]
    team="CP100,"+(FULL if k=="eight" else PARTY)
    assert len(rows)>=2 and all(v[-1]==team for v in rows+marks)
    for room,dst,vis,hid,gate,flags,members in rows:
        assert (vis,hid)==("V1","H0") and gate==("A1" if room=="M148" else "A0"),(room,dst,vis,hid,gate)
    if k in ("door","bars","prior"):assert any(row[1]=="D4" for row in rows),rows
    if k=="rat":
        assert any(row[1]=="D11" for row in rows),rows
        assert "Squeak's rat-way: a crawlspace under the cells." in t
        assert rows[-1][1]=="D12" and "BOT pos M148 61.0 37.0" in t
    first=k in ("door","mud","eight","cut","rat")
    crossing=k in ("stone","plain","abort")
    dust=k in ("stone","plain","abort","dust","jade")
    expected=[]
    if first:
        expected+=ENTRANCE[:2] if k=="cut" else ENTRANCE
        if k in ("door","eight"):expected+=["doubt803"]
        if k in ("door","eight","rat"):expected+=RAT
    if k in ("door","bars","prior"):expected+=BARS
    if crossing:expected+=SAFE[:2] if k=="abort" else SAFE
    if k=="stone":expected+=["mai955"]
    if dust:expected+=JADE
    assert [s[0] for s in marks]==expected,marks
    powder=[s.split()[1:] for s in t.splitlines() if s.startswith("[POWDER]")]
    assert powder==[[name,"V1" if name in JADE else "V0"] for name in expected
                    if name in JADE+SAFE+["mai955"]],powder
    for name,ms,own,eid,state,bits,person in marks:
        assert own=="O1" and eid==("E4" if name in BARS+JADE else "E3"),(name,eid)
        if name in ENTRANCE[:3]:visible="V110110" if name!="trail405" else "V100110"
        elif name in ENTRANCE[3:5]+BARS:visible="V100000"
        elif name in RAT:visible="V111000"
        elif name in JADE:visible="V010000"
        elif name in SAFE or name=="mai955":visible="V010001"
        else:visible="V110000"
        assert bits==visible,(name,bits,visible)
        if name in ENTRANCE+RAT[:2]+["doubt803"]:assert state=="G1000",state
        if name in SAFE+["mai955"]:assert state=="G1010",state
        if name in JADE:assert state=="G1011",state
        assert (folder/f"{tag}_{name}.png").stat().st_size>4096
    if dust:
        from PIL import Image
        with Image.open(folder/f"{tag}_dust1130.png") as shot:
            r,g,b=np.asarray(shot.convert("RGB").resize((480,270)),int).transpose(2,0,1)
        # Continuous across the floor, with no exposed rock seam on the right.
        jade=(g-r>23)&(g-b>17)&(g>116)
        assert jade[85:192,10:-10].sum(axis=0).min()>23
        assert ((r>b+10)&(r>g+4))[19:244,462:].sum()<90
    passes=int(first)+int("bars833" in expected)+int(crossing)+int(dust)
    assert t.count("[DONJON-END] B0 V1")==passes
    for needle,num in (("Following the grey mud:",first),("Filed. Somebody",first),
                       ("The mud doesn't care.",k in ("door","cut","eight")),
                       ("Scout! Rat-ways",k in ("door","cut","rat","eight")),
                       ("The troll's cell. The door",k in ("bars","door","prior")),
                       ("Natsuko steps on the third stone",crossing),
                       ("Thank you, Yogo Mai.",k in ("stone","abort")),
                       ("Somebody stepped over it.",dust)):
        assert t.count(needle)==int(num),(needle,t.count(needle))
    contacts=re.findall(r"^\[CONTACT\] (\w+) (.*)$",t,re.M)
    assert [n for n,_ in contacts]==[n for n in expected if n.startswith(("file","stone"))]
    for name,xyz in contacts:
        p=np.fromstring(xyz,sep=" ")
        if name=="file1781":np.testing.assert_allclose(p,[29.447,1.675,11.794],atol=.0016)
        if name=="stone2308":np.testing.assert_allclose(p,[30.75,1.6218,8.18],atol=.002)
    end="G1"+str(int(k in ("door","eight","cut","rat","prior")))+("11" if dust or k=="prior" else "00")
    assert rows[-1][5]==end,(rows,end)
    print(tag,len(marks),rows[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            verify(sys.argv[2],case)
    else:unittest.main()
