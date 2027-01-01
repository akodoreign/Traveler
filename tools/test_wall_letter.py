"""Watch the return from both chapter endings and the Kaiu summons in M101."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import human_fit as h
from pack_voices import key
import wall_letter as scene
import wall_letter_assets as art

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
ALL="P101,P102,P103,P104,P105,P106,P107"
CASES={"arrival":"P123,P124","lost":"P123,P124","east":"P123,P122","eight":ALL,
       "cut":"","letter":"","early":"","done":"P123,P124"}
MARKS="road652 road2195 road2864 road4172 early620 rest600 eye898 hard632 seal837 seal1488 seal2386 runner905 castle758 leave713 fortune838 nobody1033 me997".split()


class LetterTests(unittest.TestCase):
    def test_script(self):
        live=json.loads((h.PROJECT/"data/map.json").read_bytes())["M101"]
        plain=scene.original(live,"M101")
        stock=scene.body(plain)
        self.assertEqual(len(stock),18)
        self.assertEqual([i for i,c in enumerate(stock) if c.get("lvar")=="G054"],[0,16])
        self.assertEqual(stock[13]["text"],"Oh... Huh. That would be me.")
        self.assertEqual(stock[-1]["text"],scene.COAST)
        for raw,hint in ((False,True),(True,True),(True,False)):
            room=deepcopy(plain)
            block=scene.body(room)
            if raw:
                for c in block:c.pop("emo",None)
                if not hint:block.pop()
                block.pop(8)
            scene.stage({"M101":room})
            scene.stage({"M101":room})
            self.assertEqual(room,live)
        staged=scene.body(live)
        self.assertEqual([c for c in staged if c["cmd"]!="cmd_script"],stock)
        self.assertEqual(staged[-5:],[scene.cue("end"),*stock[-4:]])
        self.assertEqual(sum("wallLetter(" in c.get("code","") for c in staged),13)
        self.assertEqual(staged[0],stock[0])
        self.assertEqual([i for i,c in enumerate(stock) if c.get("name")=="Runner"],[7])
        vo=h.PROJECT/"resource/voice_en"
        actors=json.loads((vo/"events.json").read_bytes())
        runner=actors["M101"]["31"]["0"]["Runner"]
        self.assertEqual(runner,"kaiu_runner")
        lines=json.loads((vo/"index.json").read_bytes())["lines"]
        for c in stock[1:16]:
            uid=key(c["name"],c["text"],npc_id=runner if c["name"]=="Runner" else None)
            if c["name"]=="Runner":self.assertEqual(uid,"848289697")
            part,start,size=lines[uid]
            with (vo/f"voice{part:02d}.pak").open("rb") as src:
                src.seek(start)
                self.assertEqual(src.read(4),b"OggS")
                self.assertGreaterEqual(src.seek(0,2),start+size)

    def test_skin(self):
        # All vertices just under her eye belong to facial skin. The dress,
        # hair and lashes have their own independent draw calls.
        source=(h.PROJECT/"plugin/rokugan/RokuganWallLetter.sk").read_text()
        limit=int(re.search(r"local skinEnd=(\d+);",source)[1])
        expected=int(re.search(r"if\(count!=(\d+)\)",source)[1])
        for suffix in ("","_hat","_tied","_ring"):
            mesh=h.Mesh(h.read("resource/native_human/trav_natsuko_modelled_portrait_face"+suffix+".mdl"))
            x,y,z=mesh.points.T
            dist=((y-106.05+.071*(z-2.18))/.42)**2+((z-2.18)/1.02)**2
            selected=np.where((x>3)&(dist<1))[0]
            active=selected[selected<limit]
            np.testing.assert_array_equal(np.unique(mesh.faces[0])[:limit],np.arange(limit))
            self.assertEqual(len(active),expected)
            np.testing.assert_array_equal(active,np.intersect1d(selected,mesh.faces[0]))
            self.assertTrue(np.all(mesh.weights()[active,mesh.bones.index("head")]==1.))
            self.assertEqual(mesh.data[9],7)
            self.assertEqual(mesh.face_offsets[0]-5,14+7*14+46*len(x))
            color=56+18*len(x)
            self.assertEqual(mesh.data[color:color+4*len(x)],mesh.stream[h.COLOR].tobytes())

    def test_case_straps(self):
        # Raycast both tails of each leather loop through the backs of
        # the shoulder plates, even at the deepest nod, mid-step and turn.
        mesh=h.mesh(h.game_person(art.ROLES[0])[1]["path"])[0]
        tri=np.concatenate(mesh.faces)
        rear=mesh.points[tri].mean(1)
        faces=tri[(rear[:,0]<0)&(rear[:,1]>58)&(rear[:,1]<97)&(abs(rear[:,2])<14)]
        indices,local=np.unique(faces,return_inverse=True)
        weights=mesh.weights()[indices]
        for resource,frames in ((art.BANK,(0,16,35,65,106,128)),("native_chara/town",range(2153,2186,4))):
            for frame in frames:
                pose=h.frame(resource,frame)
                skin=h.skin(mesh.points[indices],weights,mesh.bones,pose)
                points=(skin-pose["spine"][3,:3])*art.SCALE[0]
                a,b,c=points[local.reshape(-1,3)].transpose(1,0,2)
                u=b-a
                v=c-a
                det=u[:,1]*v[:,2]-u[:,2]*v[:,1]
                for k in (.235,.772):
                    for side in (-1,1):
                        x,y,z=art.START+art.AXIS*k
                        dy=y+.004*side-a[:,1]
                        dz=z+.019*side-a[:,2]
                        with np.errstate(invalid="ignore",divide="ignore"):
                            s=(dy*v[:,2]-dz*v[:,1])/det
                            t=(dz*u[:,1]-dy*u[:,2])/det
                            hit=(s>=0)&(t>=0)&(s+t<=1)
                        back=(a[hit,0]+s[hit]*u[hit,0]+t[hit]*v[hit,0]).min()
                        self.assertTrue(.044<back-x<art.LOOP,(frame,k,side,back-x))

    def test_letter(self):
        body=h.mesh(h.game_person(art.ROLES[2])[0]["path"])[0]
        weights=body.weights()
        for sign,k in zip((-1,1),"NF",strict=True):
            hands=[n=="hand"+k or n.startswith(art.FINGERS) and n[-2]==k for n in body.bones]
            mask=weights[:,hands].sum(axis=1)>.55
            for f in range(art.LENGTH):
                w=h.frame(art.BANK,f+2*art.LENGTH)
                pts=h.skin(body.points[mask],weights[mask],body.bones,w)*art.SCALE[2]+art.HEIGHT[2]*art.Y
                wrist=w["hand"+k][3,:3]*art.SCALE[2]+art.HEIGHT[2]*art.Y
                np.testing.assert_allclose(wrist,art.palms(f,sign),atol=.00045)
                c,y,_=art.paper(f)
                gap=np.maximum.reduce([abs(pts[:,0]-c)-.073,abs(pts[:,2])-.105,y-.009-pts[:,1]]).min()
                self.assertTrue(-.00022<gap<.00068,(f,k,gap))


def launch(label,k):
    import playbot
    from test_egg_return import FLAGS
    assert re.fullmatch("[a-z0-9]+",label)
    tag=f"summons_{label}_{k}"
    flags=FLAGS+",G049,G051,G1227=10"
    if k=="lost":flags+=",G050,G1849"
    else:flags+=",G048"
    if k!="early":flags+=",G053"
    if k=="done":flags+=",G054"
    steps=["wait 4379",TRACE]
    if k=="east":
        steps+=["warp M101 117 7","wait 8476","goto 93 8 19044"]
    else:steps+=["warp M101 92 8"]
    steps+=["wait 4249","untilmap M101 88000","wait 1469",TRACE,"shot "+tag+"_end"]
    if k in ("arrival","east"):
        steps+=["warp M903 27 22","wait 3590","warp M101 92 8","wait 5521","untilmap M101 27000","wait 664",TRACE]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead="P100",party=CASES[k],vars_=flags,
        lv="9",hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"clock 13","clockspeed 0","encinc 0"],secs=186)
    assert not late


def verify(label,k):
    tag=f"summons_{label}_{k}"
    folder=OUT/tag
    t=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in t and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|field unavailable|cast unavailable",t)
    stops=[s.split()[1:] for s in t.splitlines() if s.startswith("[GATE31]")]
    marks=[s.split()[1:] for s in t.splitlines() if s.startswith("[WALL31]")]
    play=k not in ("early","done")
    team="CP100"+(","+CASES[k] if CASES[k] else "")
    assert len(stops)==2+int(k in ("arrival","east")),stops
    for j,row in enumerate(stops):
        assert row==["M101" if j else "M903","V1","T1","B0",
                "G00" if k=="early" else "G11" if j or k=="done" else "G10",team],row
    wanted=MARKS[:7 if k=="cut" else 12 if k=="letter" else 17] if play else []
    assert [m[0] for m in marks]==wanted,marks
    for i,(keyname,ms,ok,flags,cast,items,bruise,member) in enumerate(marks):
        assert ok=="O1" and flags=="G11" and member==team and bruise=="T1",keyname
        assert (cast,items)==(("B1110" if i<4 else "B1100","A10") if i<8 else ("B1101","A11")),keyname
        assert (folder/f"{tag}_{keyname}.png").stat().st_size>4096
    grips=[s.split()[1:] for s in t.splitlines() if s.startswith("[SEAL]")]
    assert len(grips)==max(0,len(wanted)-8),grips
    for name,*figures in grips:
        center,n,f=np.array(figures,float).reshape(3,3)
        for sign,p in ((-1,n),(1,f)):
            a,b=np.sin(2.571),np.cos(2.571)
            np.testing.assert_allclose(p-center,
                [-.078*a-.047*sign*b,-.0385,-.078*b+.047*sign*a],atol=.0015,err_msg=name)
    for line in ("Hiruma Natsuko returns:","You're back early!","A Runner in Kaiu colours",
                 "A summons from Kaiu Takakana","A karo is a lord's chief steward",
                 "Oh... Huh. That would be me.",'"Eggs and Shadows" - complete.',
                 "Sent on leave against her will","Word on the road: new creatures"):
        assert t.count(line)==int(play),line
    print(tag,len(marks),stops[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            verify(sys.argv[2],case)
    else:unittest.main()
