"""White Wing stern. Walk in from the wharf, never call the director directly."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import gen_maps as gm
import playbot
import port_cargo as cargo
from test_first_voyage import BASE, OUT, PROJ

TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
CASES={"crew","again","guest","eight","cut","before","wait","depart","return"}
SHOTS=[478,1218,1970,2264,2833,3561,4418,5301]


MOTION="native_environment/port_lift"


def joint_world(j,frm,n):
    from human_fit import frame
    import port_cargo_assets as a
    u=frm%1.
    lo=frame(MOTION,int(frm))[n][3,:3]
    hi=frame(MOTION,int(frm)+1)[n][3,:3] if u else lo
    d=1.-2*j
    return ((1.-u)*lo+u*hi)*a.SCALES[j]*(d,1.,d)+a.ORIGINS[j]


class Loading(unittest.TestCase):
    def test_both_boat_pages(self):
        live=json.loads((PROJ/"data/map.json").read_bytes())["M220"]
        for room in (live,{"event":gm.make("M220")[1].ev}):
            before=cargo.original(room,"M220")
            work=deepcopy(before)
            for _ in range(2):
                cargo.stage({"M220":work})
                self.assertEqual(cargo.original(work,"M220"),before)
                self.assertEqual(cargo.page(work),[cargo.START,*cargo.page(before),cargo.END])
                self.assertEqual(work["event"]["#14#"]["page"][1],before["event"]["#14#"]["page"][1])
            if room is live:self.assertEqual(work,live)

    def test_real_deck(self):
        import numpy as np
        from human_fit import Mesh,read
        import port_cargo_assets as a
        d=json.loads(read("resource/native_environment/index.json"))["M220"]
        self.assertIn(["crane_white_wing",23.5,2.,4.25,1.,0.],d["placements"])
        base="resource/native_environment/"
        boat=Mesh(read(base+"crane_white_wing.mdl"))
        tri=boat.points[np.concatenate(boat.faces).astype(int).reshape(-1,3)]+[23.5,2.,4.25]
        p=tri[:,0]
        e,g=tri[:,1]-p,tri[:,2]-p
        det=e[:,0]*g[:,2]-e[:,2]*g[:,0]
        det[abs(det)<1e-10]=np.nan
        support=[(19.207,a.BOARD,4.492),(20.388,a.DECK,4.492)]
        # Support all four corners of every leg on its own surface.
        for center,height in ((19.857,a.BOARD),(20.025,a.DECK)):
            for z in (4.371,4.613):
                support.extend((center+dx,height,z+dz) for dx in (-.02,.02) for dz in (-.025,.025))
        for x,y,z in support:
            u=((x-p[:,0])*g[:,2]-(z-p[:,2])*g[:,0])/det
            v=((z-p[:,2])*e[:,0]-(x-p[:,0])*e[:,2])/det
            h=p[:,1]+u*e[:,1]+v*g[:,1]
            surface=h[(u>=0)&(v>=0)&(u+v<=1)&(h<2.1)]
            self.assertAlmostEqual(max(surface),y,places=5)
        stack=Mesh(read(base+"port_load_stand.mdl"))
        crate=Mesh(read(base+"port_lading.mdl"))
        self.assertAlmostEqual(a.DECK+stack.points[:,1].max()/32,
                               a.cargo(150)[1]+crate.points[:,1].min()/32,places=3)

    def test_palm_support(self):
        import numpy as np
        from human_fit import frame,mesh,person,skin
        import port_cargo_assets as a
        for j,role in enumerate(a.ROLES):
            body,coat=[mesh(meta["path"])[0] for meta in person(role,runtime=True)[:2]]
            w,cw=body.weights(),coat.weights()
            hands=[w[:,[n.startswith("hand"+s) or n.startswith(a.FINGERS) and s==n[-2]
                       for n in body.bones]].sum(axis=1)>.55 for s in "NF"]
            for f in (0,16,30,44,48,51,56,62,67,74,95,109,120,129,150):
                pose=frame(MOTION,f+j*a.COUNT)
                axis=a.SCALES[j]*(1.-2*j,1.,1.-2*j)
                load=a.cargo(f)
                suit=skin(coat.points,cw,coat.bones,pose)*axis+a.ORIGINS[j]
                self.assertLess(abs(suit[:,1].min()-(a.DECK if j else a.BOARD)),.0007)
                sleeve=suit-load
                self.assertFalse(np.any((np.abs(sleeve[:,0])<.193)&(np.abs(sleeve[:,2])<.167)&
                    (sleeve[:,1]>=a.LEDGE)&(sleeve[:,1]<.265)),(role,f))
                if (48<=f<=120 if j else f<=62):
                    skinpts=skin(body.points,w,body.bones,pose)*axis+a.ORIGINS[j]-load
                    for hand in hands:
                        pts=skinpts[hand]
                        surface=pts[(np.abs(pts[:,0])>=.099)&(np.abs(pts[:,0])<=.193)&
                                    (np.abs(pts[:,2])<.169)]
                        self.assertLess(abs(surface[:,1].max()-a.LEDGE),.0007,(role,f))


def launch(tag,case):
    assert case in CASES
    lead="P104" if case in {"eight","guest"} else "P101"
    team="P100,P106,P107,P105,P103,P102,P101" if case=="eight" else ""
    flags=BASE
    choice=""
    if case!="before":flags+=",G385,G1649,G1227=29"
    if case in ("wait","depart","return"):
        flags=flags.replace("G1227=29","G1227=30,G388,G389,G1399=1")
        choice="1" if case=="wait" else "0"
    if case=="return":flags+=",G386"
    # Walk east on the quay before turning toward the moored ship so that
    # followers file in from the side and leave the gangway clear.
    lane=28.8 if case=="eight" else 36.5
    seq=["wait 7950"]
    if case=="eight":seq+=["goto 35.5 16.2 4110","wait 490"]
    seq+=["goto 36.5 8.50 8010","wait 706",TRACE]
    for i in range(2 if case=="again" else 1):
        if i:seq+=["face 36.5 8.5","hold left 1482","wait 831",TRACE]
        seq+=["face 43 8.5","hold right 1440","wait 534"]
        if case in ("return","depart"):
            seq+=["untilmap M221 53500","wait 3992"]
        else:seq+=["untilmap M220 29000","wait 1209"]
        seq.append(TRACE)
    seq.append("shot "+tag+"_end")
    _,late=playbot._launch(tag,"M220",lane,16.2,seq,lead=lead,party=team,vars_=flags,
        lv="40",choice=choice,hidden=True,laptop=True,quiet=True,fast=True,
        extra=[tag,"clock 11.5","encinc 0"],secs=140)
    assert not late


def verify(tag,case):
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|BOT STUCK|NOT reached|\(auto\):|field unavailable|cast unavailable",s)
    rows=re.findall(r"^\[DOCK\] (\w+) F1 V0 G(\d{4}) X(\S+) Z(\S+) P(\S+)$",s,re.M)
    assert len(rows)==(4 if case=="again" else 2),rows
    assert all(r[-1]==rows[0][-1] for r in rows),rows
    # The controls must actually pass through the stern trigger.
    assert all(float(r[2])<19. and 4.<=float(r[3])<=5. for r in rows[::2]),rows
    if case=="before":assert float(rows[-1][2])>22.5 and 4.<=float(rows[-1][3])<=5.
    if case=="eight":assert sorted(rows[-1][-1].split(","))==[f"P{j}" for j in range(100,108)]
    else:assert rows[-1][-1]==("P104" if case=="guest" else "P101")
    load=case in {"crew","again","guest","eight","cut"}
    assert s.count("Your ship. The crew are still loading.")==(2 if case=="again" else int(load))
    assert s.count("The deck of your ship.")==int(case in ("wait","depart","return"))
    assert rows[-1][0]==("M221" if case in ("depart","return") else "M220")
    seed={"before":"0000","wait":"1011","return":"1111","depart":"1011"}.get(case,"1000")
    assert all(r[:2]==("M220",seed) for r in rows[:-1]),rows
    assert rows[-1][1]==("1111" if case=="depart" else seed),rows
    assert s.count("Mostly the bits underneath, captain.")==int(case=="depart")
    if case=="wait":assert "CHOICE 1: Not yet." in s
    if case in ("return","depart"):
        assert "CHOICE 0: Go aboard." in s
        assert tuple(map(float,rows[-1][2:4]))==(28.,8.)
    marks=re.findall(r"^\[STEVEDORE\] pass(\d+) O1 T(\S+) X(\S+) Y(\S+) Z(\S+) P(\S+)$",s,re.M)
    expected=SHOTS[:4] if case=="cut" else SHOTS if load else []
    assert [int(a[0]) for a in marks]==expected,marks
    if marks:
        import port_cargo_assets as art
        import numpy as np
        bones=re.findall(r"^\[DOCK-BONE\] pass(\d+) (\w+) V1 F(\S+) (\w+) (.+)$",s,re.M)
        assert len(bones)==len(marks)*8,bones
        for mark,ms,x,y,z,team in marks:
            assert team==rows[0][-1],(mark,team)
            f=min(150.,(float(ms)-155.)/35.)
            assert np.linalg.norm(np.array([x,y,z],float)-art.cargo(f))<.0001,(mark,f)
            for j,id in enumerate(("porter","sailor")):
                points=[(float(t),n,np.fromstring(pt,sep=" ")) for m,p,t,n,pt in bones if m==mark and p==id]
                assert [n for _,n,_ in points]==["handN","handF","footN","footF"]
                for t,n,pt in points:
                    assert abs(t-f-art.COUNT*j)<.0002,(mark,t,f)
                    error=np.linalg.norm(pt-joint_world(j,t,n))
                    assert error<.0009,(mark,id,n,error)
    for mark in expected:
        assert (folder/(tag+"_pass"+str(mark)+".png")).stat().st_size>4096
    print(tag,len(marks),rows[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="dockwork_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
