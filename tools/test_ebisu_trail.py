"""Check the native route, branches, hand placement and the return to Ebisu."""
from copy import deepcopy
from pathlib import Path
from ast import literal_eval
from math import sin,cos
import json
import re
import sys
import unittest

import numpy as np

import human_fit as h
import ebisu_trail as scene
import ebisu_trail_assets as art

TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
CASES={"named":("P101",""),"rear":("P104","P101"),"guest":("P104",""),"eight":("P103",""),
       **{k:("P101","") for k in ("prior","senta","talk","leave","refuse","fail","retry","cut")}}
MARKS=(583,1038,1456,1892,2426,2911,3576,3982,4593,5094,5416,5750,6360,6906)
MOT="native_environment/ebisu_draw"
WINS={"named","rear","eight","retry","cut"}


class Trail(unittest.TestCase):
    def test_scope(self):
        room=json.loads((h.PROJECT/"data/map.json").read_bytes())["M202"]
        old=scene.original(room,"M202")
        self.assertEqual(scene.original(old,"M202"),old)
        maps={"M202":deepcopy(old)}
        for _ in range(2):
            scene.stage(maps)
            self.assertEqual(maps["M202"],room)
        expected=deepcopy(old)
        win=scene.success(expected)
        win[1:2]=[scene.DRAW,win[1],scene.END]
        for page in expected["event"]["#9#"]["page"]:
            page["cmdblock"].append(dict(cmd="cmd_script",code="::rpgstage.searchpush = 0;",desc="SCRIPT"))
        self.assertEqual(room,expected)
        self.assertEqual(room["event"]["#9#"]["pos"],[88,4,17,2])
        menu=room["event"]["#9#"]["page"][0]["cmdblock"][1]["cmdblocks"][0][0]
        self.assertEqual([menu[f"text{i}"] for i in range(3)],["Talk","Charm (70%)","Leave"])
        self.assertEqual(menu["cmdblocks"][2],[])
        guard,=menu["cmdblocks"][1]
        loss=guard["cmdblocks"][1][-1]["cmdblocks"][1]
        self.assertEqual(loss[1],dict(cmd="cmd_compute",lvar="G330",op="-=",rvar=1))
        win.pop(1)
        with self.assertRaises(ValueError):scene.stage({"M202":expected})

    def test_waypoints(self):
        src=(h.PROJECT/"plugin/rokugan/RokuganEbisuTrail.sk").read_text()
        trail=literal_eval(src.split("local path=")[1].split(";")[0])
        np.testing.assert_allclose(trail,art.PATH)
        self.assertEqual(len(trail),34)
        ground=np.array([v[1:] for v in trail if v[2]==0.])
        # South approach, west bend, north leg, circle, three falls.
        self.assertGreater(ground[3,2]-ground[0,2],.11)
        self.assertGreater(ground[3,0]-ground[6,0],.10)
        self.assertGreater(ground[9,2]-ground[6,2],.099)
        np.testing.assert_array_equal(ground[12],ground[19])
        self.assertTrue(np.all(ground[-6::2,2]>ground[-5::2,2]))
        rho=((ground[:,0]+.211)/.397)**2+((ground[:,2]+.411)/.295)**2
        self.assertLess(rho.max(),.34)

    def test_clay_on_road(self):
        # South of z=7.75 the embankment starts to slope. All rendered
        # clay and both performers sit on the level part of the road.
        street=h.mesh("native_environment/m202_crane_exterior")[0].points
        path=street[(street[:,0]>=43.) & (street[:,0]<=44.5) &
                    (street[:,2]>=7.75) & (street[:,2]<=8.75)]
        self.assertGreaterEqual(len(path),35)
        np.testing.assert_allclose(path[:,1],art.FLOOR)
        clay=h.mesh("native_environment/ebisu_mud")[0]
        ids=np.unique(np.vstack(clay.faces))
        pos=clay.points[ids]/32.+[44.,art.FLOOR,8.5]
        for j in (0,2):
            self.assertGreaterEqual(pos[:,j].min(),path[:,j].min())
            self.assertLessEqual(pos[:,j].max(),path[:,j].max())
        self.assertLess(abs(pos[:,1].min()-art.FLOOR),.001)
        bottom=h.mesh("native_environment/ebisu_stick")[0].points[:,1].min()/32.
        self.assertLess(abs(bottom),.0002)

    def test_grip(self):
        body,coat=[h.mesh(o["path"])[0] for o in h.game_person("side_ebisu")[:2]]
        w,cw=body.weights(),coat.weights()
        hand=w[:,[n=="handN" or (n.startswith(art.FINGERS) and n[-2]=="N") for n in body.bones]].sum(axis=1)>.55
        for f in range(art.N):
            keys=h.frame(MOT,f)
            x,y,z=art.tip(f)
            root=np.array([-z,y-art.OFFSET,x])
            def gap(points):
                u,j,v=((points-root)@art.matrix(art.Z,-art.TILT)).T
                return np.maximum(np.hypot(u,v)-art.RADIUS,np.maximum(-j,j-art.LENGTH)).min()
            skin=h.skin(body.points[hand],w[hand],body.bones,keys)*art.SCALE
            cloth=h.skin(coat.points,cw,coat.bones,keys)*art.SCALE
            error=gap(skin)
            self.assertTrue(-.0002<=error<.00116,(f,error))
            self.assertGreater(gap(cloth),.002)
            self.assertGreater(cloth[:,1].min()+art.OFFSET,0.)
            self.assertGreaterEqual(y,art.HEIGHT)


def launch(label,k):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    leader,extra=CASES[k]
    tag=f"trail_{label}_{k}"
    flags="G060=12,G300,G301,G302,G303,G305,G307,G308,G328,G309,G310,G312,G313,G315,G316,G319=3,G320,G321,G334,G335"
    flags+=",G330="+("0" if k=="refuse" else "3")
    if k in ("prior","senta"):flags+=",G322"
    if k=="guest":flags+=",G1160=2"
    approach=["warp M202 88 14.89","wait 8370"]
    if k=="eight" or extra:
        approach=["warp M202 84.3 15.08","wait 8690","goto 87.91 15.23 7440","wait 462"]
    steps=["wait 3400",TRACE,*approach,"face 88 17","wait 843",TRACE]
    for _ in range(1+int(k in WINS)+int(k=="retry")):
        steps+=["hold z 104","wait 2580","untilmap M202 32300","wait 1136",TRACE]
    if k=="senta":
        # The water carrier's authored 16:24-18:24 stop. Reach her from
        # Ebisu's street by walking, without moving a villager or event.
        steps+=["goto 82.11 18.02 7540","face 80.4 18.5","wait 497",TRACE,
                "hold z 104","wait 2520","untilmap M202 13340","wait 1190",TRACE]
    steps+=["shot "+tag+"_end","wait 509"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=leader,party=extra,vars_=flags,
        lv="42",hidden=True,laptop=True,quiet=True,fast=True,choice={"talk":"0","leave":"2","retry":"1,1"}.get(k,"1"),
        extra=[tag,"clock 17.0" if k=="senta" else "clock 13.4","clockspeed 0","encinc 0"],secs=116)
    assert not late


def check_fit(text,shots):
    rows=[line for line in text.splitlines() if line.startswith("[TRAIL-FIT]")]
    assert len(rows)==len(shots)
    for row,shot in zip(rows,shots):
        t,*coords=map(float,row.split()[2:])
        f=max(0.,min(192.,(t-661.)*192./5750.))
        foot,grip,hand=np.array(coords).reshape(3,3)-np.array([44.,art.FLOOR,8.5])
        assert np.linalg.norm(foot-art.tip(f))<.00014,row
        assert np.linalg.norm((grip-foot)-art.GRIP*np.array([0.,cos(art.TILT),sin(art.TILT)]))<.00014,row
        a=h.frame(MOT,int(f))["handN"][3,:3]
        b=h.frame(MOT,min(192,int(f)+1))["handN"][3,:3]
        x,y,z=(a+(b-a)*(f-int(f)))*art.SCALE
        assert np.linalg.norm(hand-[z,y+art.OFFSET,-x])<.00066,row
        n=sum(not s[2] and not u[2] and f-s[0]>.001*(u[0]-s[0]) for s,u in zip(art.PATH,art.PATH[1:]))
        assert shot[-1]==f"L{n}",(row,shot,n)


def verify(label,k):
    tag=f"trail_{label}_{k}"
    folder=OUT/tag
    text=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in text and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|field unavailable|cast unavailable",text)
    idle=[s.split()[1:] for s in text.splitlines() if s.startswith("[TRAIL-IDLE]")]
    shots=[s.split()[1:] for s in text.splitlines() if s.startswith("[TRAIL]")]
    rolls=[s.split()[1:] for s in text.splitlines() if s.startswith("[TRAIL-ROLL]")]
    won=k in WINS
    lost=k in ("retry","fail")
    assert len(idle)==3+won+(k=="retry")+2*(k=="senta") and idle[1][1]=="D9",idle
    team=idle[0][-1][1:].split(",")
    lead,other=CASES[k]
    if k=="eight":assert sorted(team)==[f"P{i}" for i in range(100,108)] and team[0]==lead
    else:assert team==([lead,other] if other else [lead])
    assert all(row[-1]==idle[0][-1] for row in idle)
    assert rolls==[["70","0"]]*lost+[["70","1"]]*won,rolls
    for i,row in enumerate(idle):
        assert row[2:4]==["V1","H0"],idle
        if i:
            done=int(k in ("prior","senta") or won and i>=2+int(k=="retry"))
            rep=(0 if k=="refuse" else 3)-int(lost and i>=2)
            assert row[0]=="M202" and row[4]==f"G{done}{rep}",idle
    assert text.count("Kind Crane. Kind. Show you!") == int(won)
    assert text.count("Ebisu draws the way in the mud") == int(won)
    assert text.count("Found it by the waterfall.") == int(won or k in ("talk","guest","prior","senta"))
    assert text.count("MSG Senta:")==int(k=="senta") and "MSG Tokichi:" not in text
    if k=="senta":
        assert idle[3][1]=="D1700001",idle
        assert "MSG Ayame:" not in text and "MSG Ume:" not in text
        assert text.index("MSG Ebisu: Found")<text.index("[TRAIL-IDLE] M202 D1700001")<text.index("MSG Senta:")
    assert text.count("Make amends at the inn.") == int(k=="refuse")
    assert text.count("Ebisu didn't steal!") == int(lost)
    expected=MARKS[:7] if k=="cut" else MARKS if won else ()
    assert [s[0] for s in shots]==["draw"+str(t) for t in expected],shots
    for key,owner,flags,crew,cast,bodies,count in shots:
        assert (owner,flags,crew,cast,bodies)==("O1",f"G0{3-int(lost)}",idle[0][-1],"Aside_ebisutrav_rensei","V11110"),shots
        assert (folder/f"{tag}_{key}.png").stat().st_size>4096
    check_fit(text,shots)
    print(tag,len(shots),idle[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for k in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],k)
            verify(sys.argv[2],k)
    else:unittest.main()
