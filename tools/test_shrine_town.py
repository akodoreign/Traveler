"""Optional aid on the pilgrim road. Run --engine LABEL CASE ... for native controls."""
from pathlib import Path
import json
import re
import unittest
from copy import deepcopy
import sys

from test_ronin_route import OUT, CHAPTER4, PROJECT

OBSERVE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))


SHORTCUTS=("stairs","ledge","visitorpass","gatecut")


class ShrineTown(unittest.TestCase):
    def test_local_and_reversible(self):
        import shrine_town as scene
        import gen_maps as gm
        maps=json.loads((PROJECT/"data/map.json").read_bytes())
        for mid,ids in {"M438":{"#13#","#15#"},"M442":{"#5#","#7#"}}.items():
            for fresh in (False,True):
                before={"event":gm.make(mid)[1].ev} if fresh else scene.original(maps[mid],mid)
                data=deepcopy({mid:before})
                scene.stage(data)
                after=json.dumps(data[mid])
                self.assertEqual({e for e,ev in data[mid]["event"].items() if before["event"][e]!=ev},ids)
                self.assertEqual(after.count(scene.PREFIX),11 if mid=="M438" else 6)
                scene.stage(data)
                self.assertEqual(after,json.dumps(data[mid]))
                self.assertEqual(json.dumps(before),json.dumps(scene.original(data[mid],mid)))
                if not fresh:self.assertEqual(data[mid],maps[mid])

    def test_one_press_and_actual_cast(self):
        import shrine_town as scene
        import shrine_town_assets as art
        maps=json.loads((PROJECT/"data/map.json").read_bytes())
        town=maps["M438"]["event"]
        pics=json.loads((PROJECT/"resource/enemy_pic.json").read_bytes())
        for i,expected in [(13,art.OLD),(14,art.DAUGHTER),(15,art.PRIEST)]:
            self.assertEqual(Path(pics[town[f"#{i}#"]["mdlid"]]["pic3d"]).stem,expected)
        for i,flag in [(13,"G1136"),(15,"G1137")]:
            rows=town[f"#{i}#"]["page"][0]["cmdblock"]
            self.assertEqual(rows[0]["reqs"],[scene.flag(flag)])
            self.assertEqual(rows[1:],[scene.CLEAR] if i==13 else [])
            done,new=rows[0]["cmdblocks"]
            self.assertNotIn(flag,json.dumps(done))
            self.assertNotIn("mostly sky",json.dumps(done))
            self.assertNotIn("has fainted",json.dumps(done))
            self.assertEqual(json.dumps(new).count(flag),1)
        for arm in scene.doors(maps["M442"]):
            self.assertEqual(arm[:1],[scene.cue("gate")])
            self.assertEqual([i["lvar"] for i in arm[-2:]],["G1148","G1150"])

    def test_ground(self):
        import human_fit as h
        import numpy as np
        from test_hoshi_gifts import heights
        index=h.table("native_environment/index.json")
        # Keep points ahead of the pitched temple roof when taking the
        # uppermost surface. Each post must stand on the actual paving.
        stone=[(27.538,10.539),(28.439,10.5),(28.702,10.995),
               (28.77,10.241),(29.246,10.686),(52.346,11.387),(51.65,11.387)]
        stone.extend((x,z) for x in (50.825,53.175) for z in (10.231,11.523))
        np.testing.assert_allclose(list(heights(index["M438"]["terrain"],stone)),2.0186,atol=.0001)
        for x,y in [(28.,2.5488),(50.,3.5488)]:
            pts=[(x-.56,9.228),(x,8.626),(x,10.374)]
            np.testing.assert_allclose(list(heights(index["M442"]["terrain"],pts)),y,atol=.0001)

    def test_wrist_marks(self):
        import shrine_town_assets as art
        import numpy as np
        import motfile
        from tempfile import TemporaryDirectory
        import human_fit as h
        motion="resource/native_environment/shrine_town_hands.mot"
        raw=h.read(motion)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"proof.mot"
            path.write_bytes(raw)
            bones=motfile.load(path)["parts"]
        starts={}
        frame=0
        for track,actor,count in art.TRACKS:
            starts[track,actor]=frame
            frame+=count
        def sample(track,actor,f):
            by_id,world={},{}
            for bone in bones:
                j=starts[track,actor]+f-bone["start"]
                m=h.matrix(bone["keys"][min(max(j,0),len(bone["keys"])-1)])
                if bone["parent"]>=0:m=m@by_id[bone["parent"]]
                by_id[bone["id"]]=world[bone["name"]]=m
            return world
        def head(actor,pose,wear=None):
            for item in h.game_person(actor,wear):
                if item["role"] not in ("hat","face","accessory"):continue
                model,materials=h.mesh(item["path"])
                fit=item.get("fit") or [1.,1.,1.,0.,0.,0.]
                vertices=h.skin(model.points*fit[:3]+fit[3:],model.weights(),model.bones,pose,1.,True)
                yield vertices*art.SCALE[actor],model,materials
        mother=sample("mother",art.OLD,91)
        patient=[]
        for vertices,body,materials in head(art.OLD,mother):
            contact=vertices*[-1.,1.,-1.]+[.901,.0038,-.039]
            patient.append(contact)
            for indices,material in zip(body.faces,materials):
                if material["name"]=="mouth":
                    mouth=contact[np.unique(indices).astype(int)].mean(0)
        # The brim must clear the entire head and tied scarf.
        sayo=art.TRAVELERS[7]
        hat=head(sayo,sample("kneel",sayo,91),dict(body="A100",head="A102"))
        self.assertGreater(np.vstack(patient)[:,0].min()-max(v[:,0].max() for v,m,t in hat),.025)
        for f in (0,15,45,59,118,167):
            priest=sample("priest",art.PRIEST,f)
            def joint(k):return priest[k][3,:3]*art.SCALE[art.PRIEST]
            center=joint("handN")+[.043,0.,.021]
            self.assertLess(joint("thumbN2")[0],center[0])
            self.assertGreater(joint("middleN2")[0],center[0]+.013)
            self.assertLess(joint("middleN1")[2],center[2]-.013)
            self.assertGreater(joint("middleN3")[2],center[2]+.013)
            self.assertAlmostEqual(center[1],.749,delta=.0005)
        for actor in art.TRAVELERS:
            for track,f,s in [("donate",22,-1),("donate",78,-1),("gate",40,-1),
                              ("kneel",68,1),("kneel",91,-1)]:
                pose=sample(track,actor,f)
                sc=art.SCALE[actor]
                name="N" if s<0 else "F"
                aim,_,_=art.wrist(track,f,s,pose["upper"+name][3,:3]*sc)
                mark=pose["hand"+name][3,:3]*sc
                np.testing.assert_allclose(aim,mark,atol=.0005)
                if track=="kneel" and f==91:
                    np.testing.assert_allclose(mark+[.126,.018,0.],mouth,atol=.001)
                if track=="gate":
                    np.testing.assert_allclose(mark+[.056+.134-.56,-.017,-.272],
                                               [-.076,.748,-.464],atol=.0005)
                if track=="donate":
                    priest=sample("priest",art.PRIEST,60+f)
                    other=priest["handF"][3,:3]*art.SCALE[art.PRIEST]
                    np.testing.assert_allclose(mark+[.06,.0,.0],
                        [.696-.06,.0,.0]+other*[-1.,1.,-1.],atol=.0005)


def shortcut(label,case):
    import playbot
    side=1 if case in ("stairs","visitorpass") else 2
    x=49 if side==1 else 93
    leader="P103" if case=="visitorpass" else "P107"
    flags=CHAPTER4+f",G1137,G1144={side},G1145,G1146,G1147,G1227=172"
    if side==2:flags+=",G1148,G1149"
    tag="town_"+label+"_"+case
    steps=["wait 3201",OBSERVE,f"warp M442 {x} 19","wait 3483","hold right 987",
           "until G1150 28410","untilmap M442 17802","wait 1678",OBSERVE,
           "vars G1137 G1148 G1149 G1150 G1151 G1227",f"warp M442 {x} 19",
           "wait 3109","hold right 993","wait 2088",OBSERVE,"pos","wait 433"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=leader,lv="75",vars_=flags,
                           extra=[tag,"clock 4.1","clockspeed 0","encinc 0"],
                           hidden=True,laptop=True,quiet=True,fast=True,secs=111)
    assert not late


def visit(label,case):
    if case in SHORTCUTS:return shortcut(label,case)
    import playbot
    assert case in ("given","poor","later","decline","party","west","visitor","guest","hire","recruit","cut")
    hear=case in ("party","west")
    team="P104,P102,P100,P103,P105,P101,P107" if hear or case=="recruit" else ""
    flags="G444,G1227=146" if case=="visitor" else CHAPTER4+",G1039=1"
    lead="P106" if team else "P103" if case in ("visitor","guest") else "P107"
    if case=="later":flags+=",G1136,G1137"
    money=799 if case=="poor" else 2200 if case in ("hire","recruit") else 800
    args=["town_"+label+"_"+case,"clock 10","clockspeed 0","money "+str(money)]
    if hear:args+=["hear"]
    if case not in ("poor","later"):args+=["item I418x1"]
    steps=["wait 3268",OBSERVE]
    if case=="recruit":
        steps+=["warp M438 51.9 16","wait 10348","hold right 217","wait 775",
                "face 56 17","wait 784","pos",OBSERVE,"vars G293 G294","hold z 172",
                "wait 2630","untilmap M438 21183","wait 1765",OBSERVE,"vars G293 G294"]
    for x,z,direction,dest in [(56,24.85,"down",21),(104,22.15,"up",26)]:
        if case=="recruit":break
        approach=f"warp M438 {x} {z}"
        if case=="west" and x==56:
            approach,direction="warp M438 51.95 21","right"
        steps+=[approach,"wait 11255" if team else "wait 9734",f"hold {direction} 246","wait 927",
                f"face {x} {dest}","wait 942","pos",OBSERVE,"shot "+args[0]+f"_before{x}"]
        if case=="visitor" and x==56:continue
        for _ in range(2):
            steps+=["hold z 158","wait 2621","untilmap M438 62318" if team else "untilmap M438 29520","wait 1320",
                    OBSERVE,f"face {x} {dest}","wait 624"]
        steps+=["shot "+args[0]+f"_after{x}"]
        if case=="hire":
            steps+=["goto 52 21 3712","goto 52 16 3149","goto 54.4 16 2415",
                    "face 56 17","wait 565","pos",OBSERVE,"vars G293 G294","hold z 172",
                    "wait 2630","untilmap M438 21183","wait 1765",OBSERVE,"vars G293 G294"]
            break
    steps+=["vars G1132 G1134 G1136 G1137 G1143 G1145 G1148 G1154 G1227","pos","shot "+args[0]+"_end","wait 320"]
    _,late=playbot._launch(args[0],"M903",27,22,steps,lead=lead,party=team,
                           lv="85",vars_=flags,choice="1,1,1,1" if case=="decline" else "0,0,0,0",
                           extra=args,hidden=True,laptop=True,quiet=True,fast=not hear,secs=205)
    assert not late


def mark_preflight(log,case):
    shots=dict(re.findall(r"^\[AID\] (\w+) (.+)$",log,re.M))
    states=re.findall(r"^\[AID-OUT\] (.+)$",log,re.M)
    assert states and all("L0 E0 V1" in x for x in states),states
    masks=re.findall(r"^\[AID-MASK\] (.+)$",log,re.M)
    expected=1 if case in SHORTCUTS else 2 if case in ("hire","visitor") else 4
    assert len(masks)==expected and all(m.endswith(" L0") for m in masks),masks
    assert "[AID-DRIFT]" not in log and "[AID-DUP]" not in log
    stops={"cut":["remedy2217","key822"],"gatecut":["unlock1403"]}
    assert re.findall(r"^\[AID-CUT\] (\w+)$",log,re.M)==stops.get(case,[])
    assert all(" V0 H1 " in row for row in shots.values())
    actor=3 if case in ("visitor","guest","visitorpass") else 7
    assert all(f" A{actor} " in row for row in shots.values())
    beds=case in SHORTCUTS
    relief=case in ("given","party","west","guest","hire","cut")
    # Exactly one lens change during a paid repair (the key close-up).
    # Opening a menu or starting the next line cannot restart a held shot.
    cams=re.findall(r"^\[AID-CAM\] (\w+) ",log,re.M)
    expected_cams=[]
    if beds:
        expected_cams=["gate"]
    else:
        if case!="visitor":
            expected_cams+=["walking" if case=="later" else "faint",
                            "walking" if relief or case=="later" else "faint"]
        if case!="hire":
            expected_cams+=["dry" if case=="later" else "sweep"]
            if relief or case=="visitor":expected_cams.append("key")
            expected_cams+=["dry" if relief or case in ("visitor","later") else "sweep"]
    assert cams==expected_cams,(cams,expected_cams)
    for label,row in shots.items():
        prop="000"
        if label.startswith("remedy") and label!="remedy4693":prop="100"
        if label.startswith("roof"):prop="010"
        if label.startswith(("key","gate","unlock")):prop="001"
        assert " P"+prop+" " in row,(label,row)
        assert row.endswith(" R1")==bool(case=="later" or label.startswith(("key","dry"))),(label,row)
    cards=[]
    if beds:
        cards=["gate710","unlock771","unlock1403"]
        if case!="gatecut":cards+=["unlock2144","unlock2826"]
    else:
        if case!="visitor":
            if case!="later":cards.append("faint473")
            if relief:
                cards+=["remedy578","remedy2217"]
                if case!="cut":cards+=["remedy2980","remedy4693"]
            if relief or case=="later":cards.append("walking1125")
        if case!="hire":
            if case!="later":cards+=["sweep906","sweep1845"]
            if relief or case=="visitor":
                cards+=["roof603","roof883","roof1514","key822"]
                if case!="cut":cards+=["key1108","key1823"]
            if relief or case in ("visitor","later"):cards.append("dry723")
    assert set(cards)==set(shots),(cards,shots)
    print("Frames verified",len(cards))

def verify(label,case):
    tag="town_"+label+"_"+case
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(r"NOT reached|NOT set|AN ERROR|ERROR EventRunner|BOT evalf .* threw",log)
    if case=="recruit":
        assert "[AID]" not in log and "[AID-CAM]" not in log
        assert "[PILGRIMS] D24 Z2200 H1 K0 R0 P0 V1 C1" in log
        assert " Z0 H1 K0 R0 P0 V1 C1" in log
        assert "BOT var G293 = 69" in log and "BOT var G294 = 3" in log
        assert log.count("Hire (2200 zeni, 3 uses).")==log.count("Three arrows. Then I go back")==1
        print(tag,"passed",flush=True)
        return
    mark_preflight(log,case)
    if case in SHORTCUTS:
        assert log.count("Above the last bend:")==1 and "BOT MAP M896" not in log
        assert ("Sayo turns the old priest's key" in log)==(case!="visitorpass")
        assert ("You turn the priest's key." in log)==(case=="visitorpass")
        assert all("BOT var "+k+" = true" in log for k in ("G1137","G1148","G1150"))
        assert "BOT var G1151 = false" in log
        lock,=re.findall(r"\[AID-LOCK\] (.+)",log)
        assert abs(float(lock.split("X")[-1])+.076)<.002,lock
        print(tag,"passed")
        return
    if case!="hire":assert "Hire (2200 zeni, 3 uses)." not in log
    if case in ("party","west"):
        # Normal speed logs each line in both the runner and the UI.
        # The item notice is the only unvoiced line.
        from pack_voices import key
        assert "[RT] member 0 P106" in log
        allies=re.findall(r"^\[RT\] party \+ (.+?) LV85",log,re.M)
        assert len(allies)==7 and allies[-1]=="Sayo",allies
        messages=re.findall(r"^\[RT\] MSG (.*?): (.*)$",log,re.M)
        assert len(messages)==24 and messages[::2]==messages[1::2],messages
        clips=[key(w,t) for w,t in messages[::2] if t!="Got Back-gate Key."]
        assert len(clips)==11
        for action in ("SAY","END","CUT"):
            heard=re.findall("HEAR "+action+r" (-?\d+)",log)
            assert heard==([] if action=="CUT" else clips),(action,heard,clips)
        log="\n".join(f"{who}: {line}" for who,line in messages[::2])+"\n"+"\n".join(
            s for s in log.splitlines() if not s.startswith(("[RT] MSG ","[RT] HEAR ")))
    if case in ("guest","visitor"):
        assert "Sayo kneels" not in log and "For the roof. And a broom" not in log
        assert "You pay for the roof and a new broom." in log
    states=re.findall(r"^\[PILGRIMS\] (.+)$",log,re.M)
    assert re.findall(r"^\[AID-OUT\] M438 .*? R([01]) ",log,re.M)==[
        re.search(r" P([01]) ",s)[1] for s in states],states
    print(tag,states,flush=True)
    if case=="hire":
        assert len(states)==5 and states[0].startswith("D13 ") and states[3].startswith("D24 ")
        assert all("Z2200 H0 K0 R1 P0" in x for x in states[1:4])
        assert "Z0 H0 K0 R1 P0" in states[4]
        assert log.count("Hire (2200 zeni, 3 uses).")==1
        assert log.count("Three arrows. Then I go back")==1
        assert "BOT var G293 = 69" in log and "BOT var G294 = 3" in log
        assert log.count("Remedy-girl!")==1
        print(tag,"passed",flush=True)
        return
    if case=="visitor":
        assert len(states)==4 and not states[0].startswith("D13 ") and states[1].startswith("D15 ")
        assert all("Z800 H1 K0 R0 P0" in x for x in states[:2])
        assert all("Z0 H1 K1 R0 P1" in x for x in states[2:])
        assert all("BOT var "+k+" = false" in log for k in ("G1132","G1134","G1136","G1143","G1145","G1148","G1154"))
        assert "BOT var G1227 = 146" in log
        assert log.count("Got Back-gate Key.")==1
        print(tag,"passed",flush=True)
        return
    assert len(states)==6 and all(x.endswith(" V1 C1") for x in states)
    assert states[0].startswith("D13 ") and states[3].startswith("D15 ")
    if case in ("given","party","west","guest","cut"):
        assert "Z800 H1 K0 R0 P0" in states[0]
        assert all("Z800 H0 K0 R1 P0" in x for x in states[1:4])
        assert all("Z0 H0 K1 R1 P1" in x for x in states[4:])
        assert log.count("Got Back-gate Key.")==1
        assert log.count("Remedy-girl!")==int(case!="guest")
        assert log.count("Sayo kneels")==int(case!="guest")
        assert log.count("forgotten what dry sounds like")==1
        assert log.count("A knot of frightened pilgrims")==log.count("Forty years I've swept here.")==1
    else:
        expected=dict(poor="Z799 H0 K0 R0 P0",later="Z800 H0 K0 R1 P1",decline="Z800 H1 K0 R0 P0")[case]
        assert all(expected in x for x in states)
        assert "Got Back-gate Key." not in log
        assert log.count("A knot of frightened pilgrims")==log.count("Forty years I've swept here.")==(0 if case=="later" else 2)
    print(tag,"passed",flush=True)


if __name__=="__main__":
    if len(sys.argv)==1:unittest.main()
    if len(sys.argv)<4 or sys.argv[1] not in ("--verify","--engine"):
        raise SystemExit("Usage: --engine/--verify LABEL CASE ...")
    assert re.fullmatch("[a-z0-9]+",sys.argv[2])
    for name in sys.argv[3:]:
        if sys.argv[1]=="--engine":visit(sys.argv[2],name)
        verify(sys.argv[2],name)
