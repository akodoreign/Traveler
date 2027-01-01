"""Pleasant Eaves. Check both paid readings and their return to the same inn."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import numpy as np

import human_fit as h
import village_sake as scene
import village_sake_assets as art

TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
CASES={"named":("P101",""),"rear":("P104","P101"),"guest":("P104",""),"eight":("P103",""),
       "prior":("P101",""),"short":("P101",""),"leave":("P104",""),"cut":("P102","")}
MARKS=(447,1076,1617,2008,2368,2898,3618,4096,4341,4988,5624,6139,6894)
MOT="native_environment/eaves_sake"


class VillageSake(unittest.TestCase):
    def test_inverse(self):
        room=json.loads((h.PROJECT/"data/map.json").read_bytes())["M202"]
        old=scene.original(room,"M202")
        self.assertEqual(old,scene.original(old,"M202"))
        copy={"M202":deepcopy(old)}
        for _ in range(2):
            scene.stage(copy)
            self.assertEqual(copy["M202"],room)
        expected=deepcopy(old)
        for tag,arm in zip(scene.KEYS,scene.paid(expected)):
            arm[:]=[scene.cue(tag),*arm,scene.cue("end")]
        self.assertEqual(expected,room)
        inn=room["event"]["#16#"]
        self.assertEqual(inn["pos"],[33,4,24,2])
        intro,prompt=inn["page"][1]["cmdblock"]
        buy,leave=prompt["cmdblocks"]
        self.assertEqual(leave,[])
        self.assertEqual(buy[0]["cmdblocks"][1][0]["text"],"Not enough coin.")
        self.assertEqual(scene.paid(old)[0][0]["text"],scene.LINES[0])
        scene.paid(copy["M202"])[0].pop(0)
        with self.assertRaises(ValueError):scene.stage(copy)

    def test_necks_cups_and_cuffs(self):
        # Compare the actual skinned hands and sleeves with the turned
        # profiles of both the jar and the existing lacquer bowl.
        for j,who in enumerate(art.ROLES):
            body,coat=[h.mesh(x["path"])[0] for x in h.game_person(who)[:2]]
            w,cw=body.weights(),coat.weights()
            hands=[w[:,[n.startswith("hand"+s) or n.startswith(art.FINGERS) and s==n[-2]
                        for n in body.bones]].sum(axis=1)>.55 for s in "NF"]
            for f in (0,15,26,35,54,65,79,90,101,123,136,154,171,182):
                pose=h.frame(MOT,art.N*j+f)
                def skin(obj,weights):
                    return h.skin(obj.points,weights,obj.bones,pose)*art.SCALES[j]+[0.,art.OFFSETS[j],0.]
                palms,suit=skin(body,w),skin(coat,cw)
                self.assertLess(abs(suit[:,1].min()),.00025)
                for side,hand in zip((-1,1),hands):
                    def clearance(points):
                        if not j:
                            point,tilt=art.serve(f,side)
                            x,y,z=((points-point)@art.matrix(art.Y,side*art.YAW)@art.matrix(art.Z,tilt)).T
                            ys=[-.109,-.106,-.097,-.092,-.073,-.069,-.063,-.055,-.047,-.041,-.036,-.033,.038,.042,.075,.079,.084]
                            rs=[.032,.036,.041,.042,.043,.042,.04,.036,.026,.018,.017,art.RAD,art.RAD,.017,.016,.019,.019]
                        else:
                            x,y,z=(points-art.center(f,j)).T
                            ys=[0,.009,.014,.037,.049,.052]
                            rs=[.023,.026,.042,.061,.064,.061]
                        outer=np.hypot(x,z)-np.interp(y,ys,rs)
                        return np.maximum(outer,np.maximum(ys[0]-y,y-ys[-1])).min()
                    touch=clearance(palms[hand])
                    self.assertTrue(0.<touch<.0012,(who,f,side,touch))
                    self.assertGreater(clearance(suit),.006,(who,f,side))

    def test_cuffs_at_salute(self):
        # Check the exposed side of each forearm at the final 19 degree angle.
        for j in (1,2):self.check_sleeves(j)

    def check_sleeves(self,j):
        meta=h.game_person(art.ROLES[j])
        body=h.mesh(meta[0]['path'])[0].under(h.read(meta[0]['under']))
        cloth=h.mesh(meta[1]['path'])[0]
        point=body.points
        mask=np.zeros(len(point),bool)
        mask[np.unique(np.vstack(body.faces))]=True
        w=body.weights(); cw=cloth.weights()
        s='N' if j==1 else 'F'
        active=(w[:,body.bones.index('fore'+s)]+w[:,body.bones.index('upper'+s)])>.49
        near=mask & active & (point[:,1]>(67 if j==1 else 72)) & (point[:,1]<86)
        wall=np.vstack(cloth.faces)
        arm=cw[:,cloth.bones.index('fore'+s)]+cw[:,cloth.bones.index('upper'+s)]
        wall=wall[arm[wall].max(axis=1)>.06]
        indices,ch=np.unique(wall.ravel(),return_inverse=True)
        wall=ch.reshape(-1,3)
        yaw=np.pi*.5 if j==1 else -np.pi*.5
        delta=np.deg2rad(12.)-yaw
        toward=np.array([-np.cos(delta),np.tan(np.deg2rad(19.)),np.sin(delta)])
        toward/=np.linalg.norm(toward)
        right=np.cross(toward,[0.,1.,0.])
        proj=np.stack([right,np.cross(right,toward),toward],axis=1)
        self.assertGreater(near.sum(),150)
        for f in (0,132,139,145,146,147,150,156,165,175):
            pose=h.frame(MOT,j*art.N+f)
            skin=(h.skin(point[near],w[near],body.bones,pose)*art.SCALES[j])@proj
            clothpos=(h.skin(cloth.points[indices],cw[indices],cloth.bones,pose)*art.SCALES[j])@proj
            tris=clothpos[wall];lo=tris.min(1);hi=tris.max(1)
            missed=[]
            for k,p in enumerate(skin):
                hits=(lo[:,0]<=p[0])&(lo[:,1]<=p[1])&(hi[:,0]>=p[0])&(hi[:,1]>=p[1])&(hi[:,2]>=p[2])
                u,v,t=tris[hits].transpose(1,0,2)
                x0,y0,z0=(v-u).T
                x1,y1,z1=(t-u).T
                x,y,z=(p-u).T
                det=x0*y1-y0*x1
                a0=(x*y1-y*x1)/(det+1e-11)
                a1=(y*x0-x*y0)/(det+1e-11)
                covers=(a0>=-.001)&(a1>=-.001)&(a0+a1<=1.001)&(z0*a0+z1*a1>z)
                if not np.any(covers):missed.append(point[near][k][1])
            self.assertFalse(missed,(j,f,missed))

    def test_stream_contacts_both_bowls(self):
        # The same physical arc is reflected about the server's center.
        from math import cos,sin
        for j,side in ((1,-1),(2,1)):
            for i in (26,35,41,48):
                f=i+(j-1)*64
                (reach,height,lateral),tilt=art.serve(f,side)
                along=art.RIM*sin(tilt)+.012*cos(tilt)+.034
                water=np.array([lateral+side*sin(art.YAW)*along,.443-reach-cos(art.YAW)*along])
                bowl=np.array([side*(.621-art.center(f,j)[0]),.11])
                self.assertLess(np.linalg.norm(water-bowl),.012)
                self.assertGreater(height+art.RIM*cos(tilt)-.012*sin(tilt),.97)
                self.assertEqual(art.toast(f,j),0.)


def launch(label,k):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    leader,extra=CASES[k]
    tag=f"jar_{label}_{k}"
    money=49 if k=="short" else 68 if k in ("guest","eight") else 50
    flags="G060=12,G300,G301,G302,G303,G305,G307,G308,G328,G309,G310,G312,G313,G315,G316,G319=3,G320,G321,G334,G335"
    flags+=",G330="+("1" if k=="prior" else "0")
    if k=="guest":flags+=",G1160=2"
    approach=["warp M202 33 21.88","wait 8210"]
    if k=="eight" or extra:
        approach=["warp M202 29 21.64","wait 8660","goto 32.99 22.82 7235","wait 513"]
    steps=["wait 3400",TRACE,*approach,"face 33 24","wait 864",TRACE]
    for _ in range(1 if k in ("short","leave","prior") else 2):
        steps+=["hold z 215","wait 2580","untilmap M202 28310","wait 1072",TRACE]
    steps+=["shot "+tag+"_end","wait 520"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=leader,party=extra,vars_=flags,
        lv="42",hidden=True,laptop=True,quiet=True,fast=True,choice="1" if k=="leave" else "0",
        extra=[tag,"money "+str(money),"clock 13.4","clockspeed 0","encinc 0"],secs=118)
    assert not late


def check_fit(text,expected):
    from math import sin,cos
    marks=[line for line in text.splitlines() if line.startswith("[JAR-FIT]")]
    assert len(marks)==len(expected)
    for line in marks:
        t,*coords=map(float,line.split()[2:])
        f=max(0.,min(art.N-1,(t-872.)*182./6024.))
        raw,near,far=np.array(coords).reshape(3,3)-np.array([16.5,20.,12.])
        (reach,height,lateral),tilt=art.serve(f,-1)
        lip=np.array([lateral-art.RIM*sin(art.YAW)*sin(tilt),height+art.RIM*cos(tilt),
                      .443-reach-art.RIM*cos(art.YAW)*sin(tilt)])
        assert np.linalg.norm(raw-lip)<.00012,line
        # Pose samples and moving prop matrices must agree in the same frame.
        mat=h.frame(MOT,int(f))
        end=h.frame(MOT,min(182,int(f)+1))
        for joint,measured in (("handN",near),("handF",far)):
            pos=mat[joint][3,:3]
            x,y,z=(pos+(end[joint][3,:3]-pos)*(f-int(f)))*art.SCALES[0]
            assert np.linalg.norm(measured-[z,y+.0045,.443-x])<.00055,line


def verify(label,k):
    tag=f"jar_{label}_{k}"
    folder=OUT/tag
    text=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in text and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|field unavailable|cast unavailable",text)
    idle=[s.split()[1:] for s in text.splitlines() if s.startswith("[JAR-IDLE]")]
    shots=[s.split()[1:] for s in text.splitlines() if s.startswith("[JAR]")]
    paid=k not in ("short","leave","prior")
    assert len(idle)==3+paid and idle[1][1]=="D16",idle
    team=idle[0][-1][1:].split(",")
    lead,other=CASES[k]
    if k=="eight":assert sorted(team)==[f"P{i}" for i in range(100,108)] and team[0]==lead
    else:assert team==([lead,other] if other else [lead])
    named="P101" in team
    assert all(row[-1]==idle[0][-1] for row in idle)
    money=49 if k=="short" else 68 if k in ("guest","eight") else 50
    standing=int(k=="prior")
    for i,row in enumerate(idle):
        assert row[2:4]==["V1","H0"],idle
        if i:
            after=paid and i>1
            assert row[0]=="M202"
            assert row[4:6]==[f"Z{money-50*after}",f"G{3 if after else standing}"],idle
    assert text.count("The village talks about the Crane")==int(k!="prior")
    assert text.count("Not enough coin.")==int(k=="short")
    assert text.count("One room. One futon. Crane eat last.")==int(k=="prior" or paid)
    assert text.count(scene.LINES[0])==int(paid and named)
    assert text.count(scene.LINES[1])==int(paid and not named)
    prefix="rensei" if named else "guest"
    expected=MARKS[:8] if k=="cut" else MARKS if paid else ()
    assert [s[0] for s in shots]==[prefix+str(t) for t in expected],shots
    who="trav_rensei" if named else "trav_haruki" if lead=="P104" else "trav_gendo"
    for key,own,coin,rep,party,cast,active,flow in shots:
        assert (own,coin,rep,party,active)==("O1",f"Z{money-50}","G3",idle[0][-1],"V5"),shots
        assert cast=="A"+who+"side_innkeeperside_porterside_merchant",cast
        assert (folder/f"{tag}_{key}.png").stat().st_size>4096
    if paid:
        assert shots[3][-1]=="W1010" and shots[7][-1]=="W0111",shots
        if k!="cut":assert shots[-1][-1]=="W0011"
    check_fit(text,expected)
    print(tag,len(shots),idle[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for k in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],k)
            verify(sys.argv[2],k)
    else:unittest.main()
