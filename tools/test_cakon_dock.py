"""Cakon docks, each school and both first draws. --engine LABEL CASE ..."""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

import numpy as np

import cakon_dock as dock
import cakon_dock_assets as art
import human_fit as h
from pack_voices import key
from test_hoshi_gifts import heights
from test_ronin_route import ROOT, PROJECT, OUT, walk, DOCK


OVERLAY=ROOT/".git/traveler-local/cakon517/hall"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
CASES={"wolf":0,"win":1,"loss":1,"guard":2,"cut":0,"done":0,"early":0,"eight":2}


def data(suffix):
    path="resource/native_environment/"+art.PREFIX+suffix
    if h.exists(path):
        return h.read(path)
    return (OVERLAY/path).read_bytes()


@lru_cache(None)
def tracks():
    import motfile
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/"wharf.mot"
        path.write_bytes(data("wharf.mot"))
        bones=motfile.load(path)["parts"]
    result={}
    frame=0
    for track,actor,count in art.TRACKS:
        result[track]=[]
        for f in range(count):
            by_id,pose={},{}
            for b in bones:
                k=b["keys"][min(max(frame-b["start"],0),len(b["keys"])-1)]
                mat=h.matrix(k)
                if b["parent"]>=0:
                    mat=mat@by_id[b["parent"]]
                by_id[b["id"]]=pose[b["name"]]=mat
            result[track].append(pose)
            frame+=1
    return result


class Dock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        world=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.maps={m:world[m] for m in ("M001","M201","M214","M415","M424")}

    def test_fresh_and_persisted(self):
        import gen_maps as gm
        import iaijutsu_advice
        fresh=deepcopy(self.maps)
        fresh["M415"]={"event":gm.make("M415")[1].ev}
        iaijutsu_advice.stage(fresh)
        installed=deepcopy(self.maps)
        installed["M415"]=dock.original(installed["M415"],"M415")
        for data in (fresh,installed):
            before=json.dumps(data)
            dock.stage(data)
            after=json.dumps(data)
            self.assertEqual(after.count(dock.CALL),13)
            dock.stage(data)
            self.assertEqual(json.dumps(data),after)
            self.assertEqual(json.dumps({mid:dock.original(room,mid) for mid,room in data.items()}),before)
            cmds=data["M415"]["event"]["#2#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
            choice=next(c for c in cmds if "Wind Technique" in c.get("text1",""))
            for i,arm in enumerate(choice["cmdblocks"]):
                self.assertEqual([c["gid"] for c in walk(arm) if "gid" in c],[177] if i==1 else [])
                self.assertEqual(json.dumps(arm).count(dock.CALL),4 if i==1 else 0)
            self.assertEqual([(c["itemid"],c["num"]) for c in cmds if "itemid" in c],[("I418",2),("I421",2)])
            self.assertEqual(cmds[cmds.index(next(c for c in cmds if c.get("gid")==132))-1],dock.cue("end"))
            cmds.remove(dock.cue("leap"))
            with self.assertRaises(ValueError):
                dock.stage(data)

    def test_voice_keys_and_original_branch(self):
        clips=json.loads((PROJECT/"resource/voice_en/index.json").read_bytes())["lines"]
        lines=[c for c in walk(self.maps["M415"]["event"]["#2#"]["page"][1]["cmdblock"]) if c["cmd"]=="cmd_showmsg"]
        voiced=[key(c["name"],c["text"]) for c in lines if key(c["name"],c["text"]) in clips]
        self.assertGreaterEqual(len(voiced),12)
        for ident in voiced:
            part,at,size=clips[ident]
            with (PROJECT/"resource/voice_en"/f"voice{part:02d}.pak").open("rb") as stream:
                stream.seek(at)
                self.assertEqual(stream.read(4),b"OggS")
                self.assertGreaterEqual(stream.seek(0,2),at+size)

    def test_stage_roles_resolve_to_field_rigs(self):
        # The equivalent battle pictures have different keys, which causes
        # islandRoad.prepare to leave the entire cast unavailable.
        plugin=(PROJECT/"plugin/rokugan/RokuganCakonDock.sk").read_text()
        roles=dict(re.findall(r'(\w+)="(EP\d+)"',plugin))
        pics=json.loads((PROJECT/"resource/enemy_pic.json").read_bytes())
        actual={role:Path(pics[key]["pic3d"]).stem for role,key in roles.items()}
        self.assertEqual(actual,dict(boat=art.MAN,bushi=art.BUSHI,fish=art.FISH,
                                     left=art.THUG,right=art.THUG))
        self.assertIn('sayo="P107"',plugin)

    def test_river_surfaces_and_clearance(self):
        level=h.table("native_environment/index.json")["M415"]
        boat=next(p for p in level["placements"] if p[0]=="cakon_river_barge")
        _,x,origin_y,z,scale,yaw=boat
        self.assertEqual((scale,yaw),(1.,0.))
        top=lambda a,b:origin_y+next(heights(boat[0],[(a-x,b-z)]))
        self.assertAlmostEqual(top(18.95,4.61),art.DECK,delta=.0005)
        self.assertAlmostEqual(top(18.18,4.318),1.76714,delta=.0005)
        points=[(18.95,6.26),(19.768,6.304),(24.38,5.812),(24.38,6.11),(23.692,6.11)]
        np.testing.assert_allclose(list(heights(level["terrain"],points)),art.BOARDS,atol=.0001)
        self.assertAlmostEqual(next(heights(level["water"],[(24.38,5.012)])),art.WATER,delta=.0002)
        self.assertAlmostEqual(next(heights(level["terrain"],[(24.38,5.23)])),art.BED,delta=.0002)
        for f in range(25,32):
            y,z0=art.parabola(f)
            self.assertGreater(y,max(art.BOARDS,top(18.95,5.34))+.085)
            self.assertGreater(z0,5.1)
        self.assertAlmostEqual(art.parabola(38)[0],art.BOARDS)

    def test_actual_wrist_targets(self):
        for name,actor,count in art.TRACKS:
            for f,p in enumerate(tracks()[name]):
                for s,hand in ((-1,"handN"),(1,"handF")):
                    v=p[hand][3,:3]*art.SCALE[actor]+art.Y*art.LIFT[actor]
                    np.testing.assert_allclose(v,art.wrist(name,f,s)[0],atol=.0007,err_msg=f"{name} {hand} {f}")
        # When the ownership flips both palms meet the same rigid loop.
        for n,f,offset,which in (("hand",26,.054,"take"),("herb",128,.054,"climb")):
            a=art.wrist(n,f,-1)[0]
            b=art.wrist(which,f,1)[0]
            self.assertAlmostEqual(a[0]+offset,.688-b[0]-offset,delta=.0005)
            if n=="hand":
                self.assertAlmostEqual(a[1],b[1])
                self.assertAlmostEqual(a[2]-.046,-b[2]+.046)
            else:
                self.assertAlmostEqual(a[1]-.021,b[1]+.022)
                self.assertAlmostEqual(a[2],-b[2])
        # Front edge of the wharf under both hands during the first pull.
        for f in range(40):
            level,z=art.climb(f)
            for s in (-1,1):
                forward,up,_=art.wrist("climb",f,s)[0]
                self.assertAlmostEqual(up+level,art.BOARDS+.036)
                self.assertAlmostEqual(forward+z,5.52)

    def test_climb_support(self):
        outfit=h.mesh(h.game_person(art.FISH)[1]["path"])[0]
        hem=outfit.points[:,1]<62.
        verts=outfit.points[hem]
        weights=outfit.weights()[hem]
        for f,p in enumerate(tracks()["climb"][:87]):
            level,z=art.climb(f)
            base=np.array([z,level+art.LIFT[art.FISH],0.])
            cloth=h.skin(verts,weights,outfit.bones,p)*art.SCALE[art.FISH]+base
            self.assertFalse(((cloth[:,0]>5.50)&(cloth[:,1]<art.BOARDS-.0005)).any(),f)
            if f<=39:
                for hand in ("handN","handF"):
                    v=p[hand][3,:3]*art.SCALE[art.FISH]+base
                    np.testing.assert_allclose(v[:2],[5.52,art.BOARDS+.036],atol=.0008)
            if 39<=f<=65:
                planted=p["footN"][3,:3]*art.SCALE[art.FISH]+base
                self.assertAlmostEqual(planted[0],5.604,delta=.0006)
                self.assertAlmostEqual(planted[1]-6.*art.SCALE[art.FISH][1]-art.LIFT[art.FISH],
                                       art.BOARDS,delta=.0006)


def engine(label,case):
    import playbot
    tag=f"dock_{label}_{case}"
    assert re.fullmatch("[a-z0-9]+",label)
    flags="G1038,G060=12"
    if case!="early":
        flags+=",G1062"
    if case=="done":
        flags+=",G1040,G1039=1"
    party=["P107"] if case!="eight" else ["P104","P105","P102","P100","P106","P101","P103","P107"]
    steps=["wait 2940",TRACE,"warp M415 38 13"]
    if case not in ("early","done"):
        steps+=["until G1039 46100","wait 1587","untilmap M415 108000"]
    steps+=["wait 4260",TRACE,"vars "+DOCK,"pos","shot "+tag+"_end","wait 539"]
    mini=case if case=="win" else "lose" if case=="loss" else None
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=party[0],party=",".join(party[1:]),lv="15",
                           vars_=flags,choice=f"{CASES[case]},1",mini=mini,hidden=True,laptop=True,quiet=True,
                           fast=True,extra=[tag,"clock 11.5","clockspeed 0","encinc 0"],secs=204)
    assert not late


def verify(label,case):
    tag=f"dock_{label}_{case}"
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"NOT reached|NOT set|AN ERROR|ERROR EventRunner|EventRunner ERROR|BOT evalf .* threw|compile error|Exception in thread|DOCK-DRIFT|DOCK-DUP",log)
    assert "[DOCK-OUT] C1" in log
    cams=re.findall(r"^\[DOCK-CAM\] (\w+)",log,re.M)
    if case in ("early","done"):
        assert not cams and "[DOCK] " not in log and "BOT MAP M883" not in log
        if case=="done":
            assert "F011 E1 H0 W0 " in log and "BOT var G1039 = 1" in log
        else:
            assert "F101 E0 H0 W0 " in log
        assert not re.search("Who taught you to fight|Got Ginseng Root|Got Rice Wine",log)
        print(tag,"no trigger",flush=True)
        return
    for var,val in zip(DOCK.split(),("true","true",CASES[case]+1,"true",0,147)):
        assert f"BOT var {var} = {val}" in log
    duel=case in ("win","loss")
    post="handle" if case=="win" else "tie"
    expected=["leap"]+(["challenge",post] if duel else [])+["shove","climb"]
    assert cams==expected,(tag,cams)
    assert log.count("BOT MAP M883")==1+int(duel)
    assert log.count("[IAI] resolved X177 ")==int(duel)
    assert "F011 E1 H2 W2" in log
    assert re.search(r"^\[DOCK-COAT\] [1-9]\d*$",log,re.M)
    if case=="eight":
        assert "P104,P105,P102,P100,P106,P101,P103,P107" in log
    assert ("By the handle. Mind the eggs." in log)==(case=="win")
    assert ("Your point. Hold still" in log)==(case=="loss")
    names=[]
    for row in re.findall(r"^\[DOCK\] (.+)$",log,re.M):
        name=row.split()[0]
        names.append(name)
        assert " V0 " in row and " D2 " in row
        if name.startswith(("leap","call","reply")):
            assert " S110000 P11000 " in row and f"H{int(case!='guard')} " in row
        if name.startswith("shove"):assert "S000111" in row
        if name.startswith("herb"):assert "S100100 P11010" in row
    required=["leap252","leap998","shove805","shove1370","climb326","climb1254"]
    if case!="cut":
        required+=["leap1464","call620","reply864","shove1713","shove2719","climb2320","climb3186","herb950","herb1125","herb1777"]
    if duel:required+=["challenge1070",post+("931" if case=="win" else "1106")]
    if case=="win":required+=["handle740","handle1750"]
    if case=="loss":required+=["tie1721"]
    assert set(required)<=set(names),(tag,names)
    if case=="cut":assert names==required
    # Independent world-space readings from the animated hand and rigid
    # handle throughout takeoff, landing, the duel and the offered leaf.
    joints={row.split()[0]:list(map(float,row.split()[1:]))
            for row in re.findall(r"^\[DOCK-WRIST\] (.+)$",log,re.M)}
    for n in required:
        if n.startswith("leap"):
            np.testing.assert_allclose(joints[n],[0.,-.026,.054],atol=.0006)
    if case!="cut":
        np.testing.assert_allclose(joints["herb950"],[.054,-.021,0.],atol=.0006)
        np.testing.assert_allclose(joints["herb1777"],[-.054,.022,0.],atol=.0006)
    if case=="win":
        np.testing.assert_allclose(joints["handle740"],[.054,-.026,-.046],atol=.0006)
        np.testing.assert_allclose(joints["handle931"][:2],[-.054,-.026],atol=.0006)
        np.testing.assert_allclose(joints["handle1750"][:2],[-.054,-.026],atol=.0006)
    print(tag,cams,len(names),flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":engine(sys.argv[2],case)
            verify(sys.argv[2],case)
    else:unittest.main()
