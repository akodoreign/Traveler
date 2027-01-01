"""Shizue earns a day. Check the repeated script, the motion and the native cast."""
import json
import re
import sys
from pathlib import Path
import unittest

import numpy as np

import guest_answer_assets as a
import human_fit as fit

ROOT=Path(__file__).resolve().parents[1]
MAP=ROOT/"_tools/rpgcobo-tool/project/data/map.json"
HELD=("chains","day","honor","truth","test","stand")
AFTER=("verdict","listen","other","grandfather","ask","dead","used")
KEYS=HELD+AFTER
BINDINGS="""-395548898 1394043483 1593381695 1410933223 -2104987208 1953963787
-1508553479 -1902199685 1151796946 -222424071 -643096839 436375005 997698923
948795660 407571931 1011508588 -654956031 -1629608852""".split()


def pull(seq):
    for c in seq:
        if c.get("reqs")==[{"lvar":"G453","op":"==","rvar":4},{"lvar":"G457","op":"==","rvar":False}]:
            yield c["cmdblocks"][0]
        for branch in c.get("cmdblocks",()):
            yield from pull(branch)


def at(joint,frame):
    t=max(0.,min(frame,a.CLIPS["used"][1]))
    left=int(t)
    right=min(left+1,a.CLIPS["used"][1])
    return (fit.frame(a.BANK,left)[joint][3,:3]*(1.-t%1.)+
            fit.frame(a.BANK,right)[joint][3,:3]*(t%1.))


class GuestTests(unittest.TestCase):
    def test_all_witnesses_same_testimony(self):
        from pack_voices import key
        maps=json.loads(MAP.read_bytes())
        sites=[]
        for mid in ("M242","M243","M245","M246"):
            for eid,e in maps[mid]["event"].items():
                for page in e.get("page",()):
                    for cmds in pull(page.get("cmdblock",())):
                        sites.append((mid,eid))
                        speech=[c for c in cmds if c["cmd"]=="cmd_showmsg"]
                        self.assertEqual([key(c["name"],c["text"]) for c in speech[:18]],BINDINGS)
                        self.assertEqual([c["name"] for c in speech[4:10]],[
                            "Isawa Kamasari","Akodo Shizue","Isawa Kamasari","Akodo Shizue",
                            "Shiba Ashimita","Shiba Ashimita"])
                        self.assertEqual([speech[7][k] for k in ("emo","act","zoom")],["determined","rei",True])
                        self.assertEqual([(c["gid"],c["losefunc"]) for c in cmds if c["cmd"]=="cmd_battle1"],
                                         [(49,0),(52,1)])
                        duel=next(i for i,c in enumerate(cmds) if c.get("gid")==52)
                        self.assertEqual(cmds[duel-1]["code"],'::Rokugan.soloBegin( "P103");')
                        self.assertEqual(cmds[duel+1]["code"],'::Rokugan.soloEnd();')
                        self.assertEqual(cmds[duel-2]["reqs"],[{"lvar":"W","op":"==","rvar":True}])
                        self.assertEqual(cmds[duel+2]["reqs"],[{"lvar":"G609","op":"==","rvar":True}])
                        for index,number in ((duel-2,None),(duel+2,-1)):
                            m,g=cmds[index]["cmdblocks"][0]
                            self.assertEqual((m["playerid"],m["slot"],g["lvar"],g["rvar"]),
                                             ("P132",number,"G609",number is None))
                        last=cmds.index(speech[17])
                        self.assertTrue(all(c["cmd"]!="cmd_if" for c in cmds[duel+3:last]))
                        self.assertEqual([c["lvar"] for c in cmds[last:] if c["cmd"]=="cmd_compute"],["G462","G232"])
                        self.assertEqual(cmds[-1]["cmd"],"cmd_choices")
        self.assertEqual(sorted(sites),[("M242","#13#"),("M242","#16#"),("M243","#6#"),
                                      ("M245","#5#"),("M245","#7#"),("M245","#7#"),("M246","#3#")])

    def test_challenge_cuff(self):
        # Project the advancing arm against both layers of the brocade.
        # A pale cuff is intentional. No lining above it should cross the coat.
        coat=fit.mesh("native_tailoring/L_ashimita")[0]
        w=coat.weights()
        joint=w[:,coat.bones.index("foreF")]
        forearm=joint+w[:,coat.bones.index("upperF")]
        outer=np.vstack(coat.faces[:2])
        outer=outer[forearm[outer].max(axis=1)>.05]
        inside=np.unique(coat.faces[2])
        inside=inside[(joint[inside]>.5)&(coat.points[inside,1]>65.5)]
        self.assertGreater(len(inside),100)
        vertices,ix=np.unique(np.r_[inside,outer.ravel()],return_inverse=True)
        lining=ix[:len(inside)]
        wall=ix[len(inside):].reshape(-1,3)
        yaw=-1.312
        h,p=np.deg2rad([10.,15.])
        toward=np.array([-np.cos(h-yaw),np.tan(p),np.sin(h-yaw)])
        toward/=np.linalg.norm(toward)
        side=np.cross(toward,[0.,1.,0.])
        side/=np.linalg.norm(side)
        projection=np.stack([side,np.cross(side,toward),toward],axis=1)
        for f in range(174,206):
            pose=fit.frame(a.BANK,f)
            pos=(fit.skin(coat.points[vertices],w[vertices],coat.bones,pose)*a.SCALE)@projection
            triangles=pos[wall]
            lo,hi=triangles.min(1),triangles.max(1)
            for point in pos[lining]:
                hits=(lo[:,0]<point[0])&(lo[:,1]<point[1])&(hi[:,0]>point[0])&(hi[:,1]>point[1])&(hi[:,2]>point[2])
                u,v,t=triangles[hits].transpose(1,0,2)
                x0,y0,z0=(v-u).T
                x1,y1,z1=(t-u).T
                x,y,z=(point-u).T
                det=x0*y1-y0*x1
                a0=(x*y1-y*x1)/(det+1e-11)
                a1=(y*x0-x*y0)/(det+1e-11)
                covered=(a0>=-.001)&(a1>=-.001)&(a0+a1<=1.001)&(z0*a0+z1*a1>z)
                self.assertTrue(covered.any(),(f,point))

    def test_bow_and_steps(self):
        self.assertEqual(fit.read("resource/"+a.BANK+".mot"),a.bank())
        head=at("head",71)
        self.assertGreater(at("head",102)[0]-head[0],19.)
        self.assertLess(at("head",102)[1]-head[1],-6.)
        np.testing.assert_allclose(at("head",121),head,atol=.001)
        boot=fit.mesh("native_tailoring/L_ashimita")[0]
        w=boot.weights()
        low=boot.points[:,1]<14.
        shoes=[w[low,boot.bones.index(k)]>.93 for k in ("footF","footN")]
        cloth=w[:,[j for j,k in enumerate(boot.bones) if k.startswith("skirt")]].sum(axis=1)>.9
        centres=[[],[]]
        for f in range(122,174):
            pose=fit.frame(a.BANK,f)
            hem=fit.skin(boot.points[cloth],w[cloth],boot.bones,pose)[:,1]*a.SCALE[1]+.0054
            self.assertTrue(0.<hem.min() and hem.max()<.67,(f,hem.min(),hem.max()))
            p=fit.skin(boot.points[low],w[low],boot.bones,pose)*a.SCALE+[a.stride(f),.0054,0.]
            self.assertTrue(0.<p[:,1].min()<.001,(f,p[:,1].min()))
            for i,(x,y) in enumerate(a.landings(f)):
                sole=p[shoes[i]]
                centres[i].append(sole[:,0].mean()-x)
                self.assertLess(abs(sole[:,1].min()-y),.001)
        self.assertLess(np.ptp(centres,axis=1).max(),.001)
        self.assertAlmostEqual(a.stride(122),0.)
        self.assertAlmostEqual(a.stride(173),a.TRAVEL)


def check(tag):
    folder=ROOT/"_art/preview/bot"/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log
    rows=re.findall(r"^\[PLEA\] (\S+) (\w+) (\w+) (\w+) T(\S+) F(\S+) D(\S+) G(\d+) P(\S+) H(\S+) R(\S+)$",log,re.M)
    # A cut during Nagai's draw releases only that pre-battle scene.
    # The collapse and appeal obtain a fresh owner after X049.
    expected=KEYS[:7] if tag.endswith('_late') else KEYS
    if tag.endswith(('_cut','_late')):
        assert log.count("[WING-CUT] C1 H1")==1
    assert list(dict.fromkeys(row[1] for row in rows))==list(expected)
    assert len(rows)==(30 if tag.endswith('_late') else 51)
    for i in range(0,len(rows),3):
        assert {r[2] for r in rows[i:i+3]}==set(a.ROLES)
    deviations=[]
    for label,key,id,face,t,f,d,flags,p,h,w in rows:
        assert flags=="100",(id,key,t,flags)
        if key=="truth" and id=="lion":assert face=="rei"
        centre=np.fromstring(p,sep=",")
        scale=.01125*np.array(fit.table("native_chara/roster.json")[a.ROLES[id]]["proportions"])
        yaw=float(d)
        sin,cos=np.sin(yaw),np.cos(yaw)
        for joint,xyz in (("handN",w),("head",h)):
            x,y,z=at(joint,float(f))*scale
            expected=centre+[x*sin-z*cos,y,x*cos+z*sin]
            actual=np.fromstring(xyz,sep=",")
            error=np.linalg.norm(expected-actual)
            deviations.append(error)
            assert error<.002,(key,id,f,joint,expected,actual)
    print(tag,len(rows),"poses, maximum joint error",round(max(deviations)*1000,3),"mm")


if __name__=="__main__":
    if sys.argv[1:2]==["--verify"]:
        for tag in sys.argv[2:]:check(tag)
    else:unittest.main()
