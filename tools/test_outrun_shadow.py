"""Two junctions, four ways to Hiruto's door, and the separate Phoenix pursuit."""
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import human_fit as fit
import outrun_shadow_assets as art

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
MARKS={"wall":(471,2223),"tiles":(807,1316,2035),"screens":(732,1145,1903),
       "stair":(563,1247,1972),"vault":(608,1160,1779),"door":(390,1580),
       "uncle":(783,),"still":(881,),"pursuit":(475,1334,2566)}


def fitted(model):
    # Cache bind-space vertices for a sweep of both the whole body and
    # the coat. Apply the field's fitted width before the root transform.
    obj=fit.mesh(model)[0]
    weights=obj.weights()
    rest=fit.bind()
    verts=np.column_stack((obj.points,np.ones(len(obj.points))))
    groups=[]
    for i,b in enumerate(obj.bones):
        active=np.flatnonzero(weights[:,i])
        if len(active) and b in rest:
            v=(verts[active]@np.linalg.inv(rest[b]))*weights[active,i,None]
            groups.append((b,active,v))
    def sample(world):
        out=np.zeros_like(obj.points)
        for b,idx,v in groups:
            m=world.get(b,rest[b]).copy()
            if b in fit.STRETCH:m[:3,0::2]*=1.045
            m[3,0::2]*=1.045
            out[idx]+=v@m[:,:3]
        return out*(art.SHIZUE/[1.045,1.,1.045])
    return sample


class Sprint(unittest.TestCase):
    def test_shipped(self):
        for name,data in art.assets():
            self.assertEqual(data,fit.read("resource/native_environment/"+name),name)

    def test_crossings(self):
        for model in ("native_human/trav_shizue","native_tailoring/L_shizue"):
            sample=fitted(model)
            for key in ("stair","vault"):
                land=[]
                for i in range(97):
                    world=fit.frame(art.BANK,art.TRACKS.index(key)*97+i)
                    x,y,z=sample(world).T
                    x+=art.stride(key,i/12.)
                    if key=="stair":
                        risers=np.clip(np.floor((x+.013)/.29+6.5),0,12)
                        contact=np.min(y+.00035-.09*risers)
                        self.assertGreater(contact,0.,(model,i))
                        if i%12==0:land.append(contact)
                    else:
                        self.assertGreater(y[np.abs(x+.045)<.034].min(initial=9.),.465)
                        for post in (-.795,.265):
                            below=np.abs(x+.045)<.081
                            self.assertGreater(y[below&(np.abs(z-post)<.08)].min(initial=9.),1.107)
                            cap=(np.abs(x-.0015)<.0445)&(np.abs(z-post)<.063)
                            gap=y[cap].min(initial=9.)-1.130
                            self.assertGreater(gap,0.,(model,i,post))
                            if i in (46,47) and post>0 and "human" in model:
                                self.assertLess(gap,.001)
                if key=="stair" and "tailoring" in model:
                    self.assertLess(max(land),.0013)

    def test_haruki_sandals(self):
        # Haruki's sandals are part of his model, not the travelling robe.
        obj=fit.mesh("native_human/trav_haruki")[0]
        weights=obj.weights()
        feet=[i for i,b in enumerate(obj.bones) if b.startswith("foot")]
        mask=weights[:,feet].sum(1)>.3
        p,w=obj.points[mask],weights[mask]
        for i in range(97):
            v=fit.skin(p,w,obj.bones,fit.frame(art.BANK,679+i))
            height=np.min(v[:,1])*art.HARUKI[1]-.0021
            self.assertGreater(height,0.)
            if i%12==0:self.assertLess(height,.0008)

    def test_chain_grip(self):
        # The jade stays in the right hand, including as the other
        # hand catches the post. In the Phoenix account Haruki carries it.
        for name,scale,width,keys,offset in (
            ("trav_shizue",art.SHIZUE,1.045,art.TRACKS[:6],[.046,.001,0.]),
            ("trav_haruki",art.HARUKI,1.,("phoenix",),[.051,-.003,0.])):
            ref=fit.mesh("native_human/"+name)[0]
            weights=ref.weights()
            fingers=[i for i,bone in enumerate(ref.bones) if bone=="handN" or
                     bone.startswith(art.FINGERS) and bone[-2]=="N"]
            chosen=weights[:,fingers].sum(1)>.5
            pos,w=ref.points[chosen],weights[chosen]
            for key in keys:
                base=97*art.TRACKS.index(key)
                for i in (0,17,38,46,47,55,76,96):
                    world=fit.frame(art.BANK,base+i)
                    vertices=fit.skin(pos,w,ref.bones,world,width)*(scale/[width,1.,width])
                    cord=world["handN"][3,:3]*scale+offset
                    delta=vertices-cord
                    gap=np.linalg.norm(delta[np.abs(delta[:,2])<.046,:2],axis=1).min()-.0057
                    self.assertTrue(0.<gap<.0002,(key,i,gap))

    def test_wall_and_tiles(self):
        # All three shadow layers and both claws come from the same EP134.
        for name in ("spirit","near","far"):
            vertices=fit.mesh("native_environment/outrun_"+name)[0].points/32.
            self.assertGreater(np.ptp(vertices[:,1]),.53)
            self.assertLess(np.ptp(vertices[:,2]),.002)
        plate=fit.mesh("native_environment/outrun_slip")[0].points/32.
        self.assertGreater(plate[:,0].min()-.224,-.374)
        self.assertLess(plate[:,0].max(),.146)


def expected(case):
    if case=="pursuit":return ["pursuit"]
    first="tiles" if case in ("tiles","tilevault","cut") else "screens"
    second="vault" if case in ("tilevault","screenrail") else "stair"
    return ["wall",first,second,"door","uncle","still"]


def verify_chase(tag):
    case=tag.split("_")[-1]
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    phrases={"wall":"A red shadow crawls across the courtyard wall, toward Lord Hiruto's chamber.",
        "tiles":"Tiles slide under Shizue's feet. She loses a step, and claws it back.",
        "screens":"Screens fly open. She loses a step, and claws it back.",
        "stair":"Shizue comes up the stair two steps at a time.",
        "vault":"Shizue goes over the rail and lands running.",
        "door":"Lord Hiruto's doorway. The red shadow, and Shizue a breath ahead of it.",
        "uncle":"Akodo Shizue: Uncle! Don't move!", "still":"Akodo Hiruto: I wasn't going to.",
        "pursuit":"Shizue is already running. Haruki runs after her with the chains."}
    keys=expected(case)
    for key,line in phrases.items():
        assert log.count(line)==int(key in keys),(key,line)
    assert [log.index(phrases[key]) for key in keys]==sorted(log.index(phrases[key]) for key in keys)
    if case!="pursuit":
        first="Cut across the roofs." if keys[1]=="tiles" else "Run the corridor."
        second="Take the servants' stair." if keys[2]=="stair" else "Vault the veranda rail."
        choices=re.findall(r"^\[RT\] CHOICE \d+: (.*)$",log,re.M)
        assert choices[:3]==["C - Protect my uncle.",first,second],choices
    rows=[line.split() for line in log.splitlines() if line.startswith("[CHASE] ")]
    wanted=[k+str(i) for k in expected(case) for i in MARKS[k]]
    if case=="cut":wanted=wanted[:4]
    assert [row[1] for row in rows]==wanted,rows
    assert log.count("[CHASE-OUT] V0 P1 I1")==1
    hems=re.findall(r"^\[CHASE-HEM\] (\w+) N(\d) D(\S+)$",log,re.M)
    assert [k for k,n,d in hems]==wanted,hems
    for shot,n,d in hems:
        close=shot.startswith(("door","uncle","still","pursuit"))
        assert int(n)==(4 if close else 2) and float(d)<.0002,(shot,n,d)
    assert log.count("[CHASE-HEMS] R1")==1
    for _,label,e,owner,chain,people,shade,f,root,wrist,jade,palm in rows:
        key=label.rstrip("0123456789")
        ph=case=="pursuit"
        end=key in ("door","uncle","still")
        assert (e,owner,chain)==("E5" if ph else "E4","O1","C11")
        assert people==("L110" if ph else "L101" if end else "L100")
        assert shade=="M"+str(int(ph or end or key=="wall"))
        xyz=lambda field:np.fromstring(field[1:],sep=",")
        p=xyz(root)
        h=xyz(wrist)
        c=p+(h-p)*([1,1,1] if ph else [1.045,1,1.045])
        c+=[.051,-.003,0.] if ph else [.046,.001,0.]
        assert np.linalg.norm(xyz(jade)-c)<.00015,(label,c,jade)
        if key!="wall":
            n=art.TRACKS.index("phoenix" if ph else "uncle" if key=="still" else key)
            v=float(f[1:])-97*n
            assert -.01<=v<=96.01,(key,v)
            at=lambda i:fit.frame(art.BANK,i)["handN"][3,:3]
            t=float(f[1:]);i=int(t)
            hand=at(i)+(t-i)*(at(min(775,i+1))-at(i))
            scale=art.HARUKI if ph else art.SHIZUE/[1.045,1.,1.045]
            assert np.linalg.norm(h-p-hand*scale)<.002,(label,h,p+hand*scale)
        assert (OUT/tag/(tag+"_"+label+".png")).stat().st_size>4096
    print(tag,len(wanted),"chase samples",flush=True)


if __name__=="__main__":
    if sys.argv[1:2]==["--verify"]:
        for tag in sys.argv[2:]:verify_chase(tag)
    else:unittest.main()
