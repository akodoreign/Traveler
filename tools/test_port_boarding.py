"""Check Sanae's west pier invitation with and without her yojimbo."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import numpy as np

import human_fit as h
import port_boarding as scene
import port_boarding_assets as art
from crane_camp import access
from port_dispatch import BRING

TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
ACTIVE={"named","rear","eight","cut"}
CASES=ACTIVE|{"absent","ordinary","office","closed"}
MARKS=("fetch109","fetch445","fetch907","fetch1549","dignity746","dignity1548",
       "board452","board1187","board1986","board2791","board3129","board3594","board4238","board5024")


class Boarding(unittest.TestCase):
    def test_invitation_only(self):
        room=json.loads((h.PROJECT/"data/map.json").read_bytes())["M220"]
        old=scene.original(room,"M220")
        self.assertEqual(old,scene.original(old,"M220"))
        for mid in ("M217","M221"):self.assertEqual(scene.original(room,mid),room)
        new=deepcopy(old)
        c=new["event"]["#3#"]["page"][1]["cmdblock"]
        first,back,line,board,clear=c
        self.assertEqual(back,dict(cmd="cmd_compute",lvar="G1649",op="=",rvar=False,rtfx="c19cd11a2bf6"))
        c[:]=[*access(BRING),scene.CALLS[0],first,back,scene.CALLS[1],line,
              scene.CALLS[2],board,scene.CALLS[3],clear]
        self.assertEqual(room,new)
        actual=deepcopy(old)
        for _ in range(2):
            scene.stage({"M220":actual})
            self.assertEqual(actual,room)
        c.pop(4)
        with self.assertRaises((AssertionError,ValueError)):scene.stage({"M220":new})

    def test_gangway(self):
        # Use the packed rail profile and the soles from the live costumes.
        plank=h.mesh("native_environment/white_board")[0].points/32.
        top=plank[np.abs(plank[:,0])<.55]
        for z in art.PLANK:
            self.assertAlmostEqual(top[top[:,2]==z,1].max(),art.floor_y(z),places=6)
        for man,outfit in enumerate(("L_furisode","L_rensei")):
            m=h.mesh("native_tailoring/"+outfit)[0]
            foot=m.points[:,1]<17.
            points=m.points[foot]
            weights=m.weights()[foot]
            for f in range(art.N):
                bones=h.frame(art.NAME,man*art.N+f)
                if f in (0,art.N-1):
                    for side in ("N","F"):
                        knee,ankle=(bones[k+side][3,:3]*art.SCALE[man] for k in ("shin","foot"))
                        self.assertLess(abs(knee[0]-ankle[0]),.030)
                        self.assertLess(abs(ankle[0]),.001)
                t=np.clip((f-art.WALK)/10.,0.,17.)
                z=art.along(t,man)
                pos=h.skin(points,weights,m.bones,bones)*art.SCALE[man]
                gap=np.min(pos[:,1]+art.floor_y(z)-art.floor_y(z+pos[:,0]))
                self.assertTrue(.0001<gap<.0014,(man,f,gap))
                self.assertLess(np.abs(pos[:,2]).max()+.286,.721)

    def test_hem(self):
        m=h.mesh('native_tailoring/L_furisode')[0]
        w=m.weights()
        fabric=w[:,[k.startswith("skirt") for k in m.bones]].sum(axis=1)>.5
        tris=np.concatenate(m.faces)
        tiles=tris[fabric[tris].all(axis=1)&(m.points[tris,1].min(axis=1)<46.)]
        use=~fabric&(m.points[:,1]<19.)
        use[tiles.ravel()]=True
        iw=w[use]
        pts=m.points[use]
        tile=(np.cumsum(use)-1)[tiles]
        part=~fabric[use]
        samples=0
        for f in range(art.WALK,art.WALK+171,2):
            p=h.skin(pts,iw,m.bones,h.frame(art.NAME,f))*art.SCALE[0]
            t=min(17.,(f-art.WALK)/10.)
            z=art.along(t,0)
            y=p[:,1]+art.floor_y(z)-art.floor_y(z+p[:,0])
            # Only the backs of the moving sandals and stockings above the hem.
            foot=p[part&(p[:,0]<0.)&(y>.083)&(y<.185)]
            if not len(foot):continue
            # Sight line back and upward toward the aft camera.
            # Shear the frame so this ray runs parallel to local X.
            yaw,pitch=np.radians([42.,25.])
            ray=np.array([0.,np.tan(pitch)/np.cos(yaw),np.tan(yaw)])
            foot=foot+foot[:,0:1]*ray
            wall=(p+p[:,0:1]*ray)[tile]
            wall=wall[wall[:,:,0].min(axis=1)<0.]
            # Nearest rear-facing ankle witness in each 12 mm interval.
            _,k=np.unique((foot[:,1:]*85).astype(int),axis=0,return_inverse=True)
            best=np.full(k.max()+1,np.inf)
            np.minimum.at(best,k.ravel(),foot[:,0])
            cut=foot[foot[:,0]==best[k.ravel()]]
            A=wall[:,0]
            v=wall[:,1]-A
            u=wall[:,2]-A
            det=v[:,1]*u[:,2]-v[:,2]*u[:,1]
            det[abs(det)<1.e-12]=np.nan
            y=cut[:,None,1]-A[None,:,1]
            z=cut[:,None,2]-A[None,:,2]
            a=(y*u[:,2]-z*u[:,1])/det
            b=(z*v[:,1]-y*v[:,2])/det
            inside=(a>=0.)&(b>=0.)&(a+b<=1.)
            x=np.where(inside,A[:,0]+v[:,0]*a+u[:,0]*b,np.inf).min(axis=1)
            self.assertGreater(np.min(cut[:,0]-x),.015,f)
            samples+=len(x)
        self.assertGreater(samples,10000)

    def test_fan_grip(self):
        body=h.mesh("native_human/side_sanae")[0]
        weights=body.weights()
        used=[i for i,k in enumerate(body.bones) if "N" in k and k.startswith(("hand",)+art.FINGERS)]
        hand=weights[:,used].max(axis=1)>.001
        points,skin=body.points[hand],weights[hand]
        for f in range(art.N):
            bones=h.frame(art.NAME,f)
            wrist=bones["handN"][3,:3]
            xyz=(h.skin(points,skin,body.bones,bones)-wrist)*art.SCALE[0]
            wrap=np.linalg.norm(xyz[:,:2]-[.044,-.024],axis=1)
            self.assertTrue(.01225<wrap.min()<.0129,(f,wrap.min()))
            self.assertGreater(np.count_nonzero(wrap<.013),5)


def launch(label,k):
    from test_port_dispatch import BASE
    import playbot
    assert re.fullmatch("[a-z0-9]+",label) and k in CASES
    tag=f"passage_{label}_{k}"
    who="P104" if k in ("absent","rear","eight") else "P101"
    party={"rear":"P101","eight":"P107,P106,P105,P103,P102,P100,P101"}.get(k,"")
    flags=BASE.split(",G386")[0]+",G388,G389,G1227=33"
    if k!="ordinary":flags+=",G1649"
    if k in ("office","closed"):flags+=",G401,G415"
    if k=="closed":flags+=",G402,G403"
    # Approach directly from the quay. This keeps all seven followers
    # behind the leader, clear of the Check target.
    steps=["wait 8541"]
    if k=="eight":
        steps=["wait 4445","warp M220 39 18.6","untilmap M220 28500","wait 8670",
               "shot "+tag+"_quay","hold up 486","wait 840"]
    steps+=["face 39 24","wait 946",TRACE,"shot "+tag+"_start"]
    if k!="closed":
        steps+=["hold z 155","wait 1437","untilmap M220 49102","wait 1050",TRACE]
    if k=="named":
        # After the recall a second ordinary Check must still reach #3.
        steps+=["face 39 24","wait 933","hold z 146","wait 3021","untilmap M220 10845","wait 862",TRACE]
    if k=="rear":
        steps+=["warp M903 27 22","wait 2940","warp M220 39 21.7","wait 8264","face 39 24",
                "wait 928",TRACE,"hold z 146","wait 3021","untilmap M220 10928","wait 798",TRACE]
    steps+=["shot "+tag+"_end","wait 541"]
    start=("M903",27,22) if k=="eight" else ("M220",39,21.7)
    _,late=playbot._launch(tag,*start,steps,vars_=flags,lead=who,party=party,
                           lv="65",hidden=True,laptop=True,quiet=True,fast=True,
                           extra=[tag,"clock 14.5","clockspeed 0","encinc 0"],secs=108)
    assert not late


def verify(label,k):
    tag=f"passage_{label}_{k}"
    out=OUT/tag
    text=(out/"log.txt").read_text(errors="replace")
    assert "BOT finished" in text and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|field unavailable|cast unavailable",text)
    wait=[s.split()[1:] for s in text.splitlines() if s.startswith("[PIER-WAIT]")]
    seen=[s.split()[1:] for s in text.splitlines() if s.startswith("[PIER-STEP]")]
    assert len(wait)==2+(k=="named")+2*(k=="rear")-(k=="closed"),wait
    if k!="closed":assert wait[0][1]=="D3",wait
    active=k in ACTIVE
    crew={"rear":"CP104,P101","absent":"CP104","eight":"CP104,P107,P106,P105,P103,P102,P100,P101"}.get(k,"CP101")
    for j,row in enumerate(wait):
        assert row[0]=="M220" and row[2:4]==["V1","A0"] and row[7]==crew,row
        finished=k=="closed" or k=="office" and j>0
        g="G11111" if finished else "G11100" if k=="office" else "G10000"
        waiting=k!="ordinary" and (not j or k=="absent")
        page=-1 if finished else 2 if k=="office" else int(waiting)
        assert row[4:7]==[g,"W"+str(int(waiting)),"B"+str(int(not waiting and k!="absent"))],row
        assert row[8:]==["P"+str(page),"E"+str(int(not finished))],row
    assert text.count(BRING)==int(k=="absent"),tag
    assert text.count("The pirate captain's head, Rensei-san.")==int(k in ("named","ordinary","rear")),tag
    assert text.count("She reads Tadanobu's letters.")==int(k=="office"),tag
    for line in scene.LINES:assert text.count(line)==int(active),(tag,line)
    expected=MARKS[:9] if k=="cut" else MARKS if active else ()
    assert [x[0] for x in seen]==list(expected),seen
    for row in seen:
        key=row[0]
        # The original handoff follows the first line even when a fast
        # visit advances it before the camera has finished settling.
        fetch=text.index("[PIER-STEP] "+key+" ")<text.index(scene.LINES[0])
        if fetch:assert key=="fetch109",row
        ship=key.startswith("board")
        assert row[2:7]==["O1","A6" if ship else "A4","W1" if fetch else "W0","B0" if fetch else "B1",crew],row
        assert max(abs(float(x)) for x in row[7:10])<.0004,row
        if ship:
            t=np.clip((float(row[1])-82.)/4935.*18.8,0.,17.)
            z=art.along(t,0)
            np.testing.assert_allclose(list(map(float,row[10:])),
                [14.+art.floor_y(z),4.+z,14.+art.floor_y(z+.147),4.+z+.147],atol=.00035)
        assert (out/f"{tag}_{key}.png").stat().st_size>4096
    print(tag,len(seen),wait[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for k in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],k)
            verify(sys.argv[2],k)
    else:unittest.main()
