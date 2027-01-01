"""The altar inspection and the subsequent empty place in the chapel.

Native logs are produced by the shared chapel visit. Supply complete
"beads_LABEL_CASE" names to --verify for visits that reach the inspection.
"""
import json
import re
import sys
import unittest
from pathlib import Path

import numpy as np
import human_fit as fit
import togawa_check_assets as a

ROOT=Path(__file__).resolve().parents[1]
MAP=ROOT/"_tools/rpgcobo-tool/project/data/map.json"
RITE="native_environment/togawa_prayer"


def commands(seq):
    for c in seq:
        yield c
        for block in c.get("cmdblocks",()):
            yield from commands(block)


def surface_gap(points,mesh,pose):
    """Signed height from each hand vertex to the highest face beneath it."""
    scale=.01125*np.array(fit.table("native_chara/roster.json")["side_togawa"]["proportions"])
    verts=fit.skin(mesh.points,mesh.weights(),mesh.bones,pose)*scale
    verts=verts[:,[2,1,0]]*[-1.,1.,1.]+[10.,19.,8.964]
    t=verts[np.concatenate(mesh.faces)]
    foot=t[:,:,[0,2]]
    xz=points[:,[0,2]]
    overlap=(foot.min(axis=1)<=xz.max(axis=0))&(foot.max(axis=1)>=xz.min(axis=0))
    t=t[overlap.all(axis=1)]
    if not len(t):return np.full(len(points),np.inf)
    p,b,c=t.transpose(1,0,2)
    b=b-p
    c=c-p
    det=b[:,0]*c[:,2]-c[:,0]*b[:,2]
    inv=1./np.where(abs(det)>1.e-11,det,1.)
    out=[]
    for i in range(0,len(points),64):
        sample=points[i:i+64]
        dx,dz=sample[:,0,None]-p[:,0],sample[:,2,None]-p[:,2]
        u=(dx*c[:,2]-dz*c[:,0])*inv
        v=(dz*b[:,0]-dx*b[:,2])*inv
        surface=p[:,1]+u*b[:,1]+v*c[:,1]
        hit=(u>=0)&(v>=0)&(u+v<=1)&(abs(det)>1.e-11)
        out.extend(sample[:,1]-np.where(hit,surface,-np.inf).max(axis=1))
    return np.asarray(out)


class PulseTests(unittest.TestCase):
    def test_shared_third_clue_and_beads(self):
        from pack_voices import key
        maps=json.loads(MAP.read_bytes())
        count=0
        for mid in ("M242","M243","M245","M246"):
            for event in maps[mid]["event"].values():
                for page in event.get("page",[]):
                    for c in commands(page.get("cmdblock",[])):
                        if c.get("reqs")!=[{"lvar":"G453","op":"==","rvar":3},
                                           {"lvar":"G455","op":"==","rvar":False}]:continue
                        count+=1
                        v=c["cmdblocks"][0]
                        self.assertEqual(v[0],{"cmd":"cmd_compute","lvar":"G455","rvar":True,"op":"="})
                        self.assertEqual([(x["name"],key(x["name"],x["text"])) for x in v if x.get("cmd")=="cmd_showmsg"],
                                         [("","169990891"),("Akodo Ijako","-422838045")])
        self.assertEqual(count,7)
        events=maps["M243"]["event"]
        self.assertEqual(events["#4#"]["reqs0"],[{"lvar":"G455","op":"==","rvar":False}])
        before,after=events["#7#"]["page"]
        self.assertEqual(after["reqs"],[{"lvar":"G455","op":"==","rvar":True}])
        for page,voice in ((before,"195400042"),(after,"474630084")):
            self.assertEqual([key(c["name"],c["text"]) for c in page["cmdblock"] if "text" in c],[voice])
            self.assertTrue(all(c["cmd"] in ("cmd_showmsg","cmd_script") for c in page["cmdblock"]))

    def test_packed_transition_and_contact(self):
        data,error=a.bank()
        self.assertLess(error,.00055)
        self.assertEqual(fit.read("resource/"+a.BANK+".mot"),data)
        start=fit.frame(a.BANK,0)
        kneel=fit.frame(a.KNEEL,43)
        for joint in ("handN","handF","head","pelvis","footF","footN"):
            np.testing.assert_allclose(start[joint],kneel[joint],atol=.0001)
        still=fit.frame(a.BANK,29)
        for f in range(30,51):
            self.assertTrue(np.array_equal(still["handN"],fit.frame(a.BANK,f)["handN"]))
        m=fit.mesh("native_human/side_ijako")[0]
        ids=[i for i,n in enumerate(m.bones) if n=="handN" or n.startswith(a.FINGERS) and n[-2]=="N"]
        weights=m.weights()
        hand=weights[:,ids].sum(1)>.8
        points=fit.skin(m.points[hand],weights[hand],m.bones,still)*a.SCALE*[-1.,1.,-1.]+a.ROOT
        self.assertGreater(points[:,1].min(),19.006)
        pose=fit.frame(RITE,83)
        wrist=surface_gap(points,fit.mesh("native_human/side_togawa")[0],pose)
        cuff=surface_gap(points,fit.mesh("native_tailoring/L_ward")[0],pose)
        self.assertGreater(min(wrist.min(),cuff.min()),0.)
        for name in ("indexN3","middleN3"):
            gap=wrist[weights[hand,m.bones.index(name)]>.25].min()
            self.assertTrue(0.<gap<.001,(name,gap))


def check_visibility(folder,tag,shot):
    from PIL import Image
    with Image.open(folder/(tag+"_"+shot+".png")) as image:
        pix=np.asarray(image.convert("RGB").resize((480,270)),dtype=float)
    r,g,b=pix.transpose(2,0,1)
    gold=(r>40.)&(g>.34*r)&(g<.89*r)&(b<.34*r)
    ink=(r<39.)&(g<39.)&(b<39.)
    # Both costumes must be in view. Head and wrist checks exclude
    # the false positive where a beige partition covers the foreground.
    for roi in (gold[56:229,91:211],gold[38:175,243:363]):
        assert roi.mean()>.07,(shot,roi.mean())
    if shot=="examine417":
        assert ((r<30)&(g<30)&(b<30))[24:93,96:210].mean()>.067,shot
    if shot in ("examine2296","examine2511"):
        assert ink[127:201,210:273].sum()>90,shot
        # The wide eastern angle formerly let a solid plaster wedge
        # in from the lower left. Visible floorboards have a distinct grain.
        plaster=(r>147.)&(g>.79*r)&(g<.88*r)&(b>.57*r)&(b<.65*r)
        assert plaster[149:236,20:109].mean()<.06,shot


def check(tag):
    log=(ROOT/"_art/preview/bot"/tag/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[PULSE\] (\S+) T(\S+) F(\S+) V(\d+) O(\S+) H(\S+) I(\S+) K(\S+)$",log,re.M)
    assert "BOT finished" in log and rows and not re.search("AN ERROR|EventRunner ERROR|BOT evalf .* threw",log)
    shots=re.findall(r"^\[BEAD-SHOT\] (examine\d+) ",log,re.M)
    assert len(shots)==len(rows),shots
    for shot in shots:
        check_visibility(ROOT/"_art/preview/bot"/tag,tag,shot)
    samples=[]
    for name,t,f,visible,*points in rows:
        assert visible=="11",(t,visible)
        if not 29<=float(f)<=50 or float(t)<1900.:continue
        p,h,i,k=[np.fromstring(item,sep=",") for item in points]
        np.testing.assert_allclose(p,a.ROOT,atol=.0001)
        for joint,pos in (("head",h),("handN",i)):
            n=int(float(f))
            u=float(f)-n
            centre=fit.frame(a.BANK,n)[joint][3,:3]*(1.-u)+fit.frame(a.BANK,n+1)[joint][3,:3]*u
            expected=centre*a.SCALE*[-1.,1.,-1.]+a.ROOT
            np.testing.assert_allclose(pos,expected,atol=.0002)
        np.testing.assert_allclose(k,[10.29377,19.03272,9.36377],atol=.0003)
        samples.append(t)
    assert len(samples)>=2,samples
    print(tag,"contact samples",samples)


if __name__=="__main__":
    if sys.argv[1:2]==["--verify"]:
        for tag in sys.argv[2:]:check(tag)
    else:unittest.main()
