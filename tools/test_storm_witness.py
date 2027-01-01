"""The two Crane witnesses at Osano-Wo and the sea gate, on both save histories."""
from copy import deepcopy
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

import numpy as np

import human_fit as h
import orochi_return
from pack_voices import key
import shrine_routes
import storm_witness as sw
import storm_witness_assets as art
from test_hoshi_gifts import heights
from test_orochi_return import active
from test_shrine_rider import FIRST, CLEAR


ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"_art/preview/bot"
PROJ=h.PROJECT
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FOLDER=ROOT/".git/traveler-local/next514/hall"
CASES=("solo","journey","legacy","eight","calm","before","cut","heard")
LAND="jade619 jade1310 eyes572 eyes1178 eyes1721 eyes2411 master476 master1721 master2868".split()
WATER="turn482 turn1374 turn2300 turn3310 turn3872".split()


@lru_cache(None)
def rooms():
    world=json.loads((PROJ/"data/map.json").read_bytes())
    return {k:world[k] for k in sw.CUES}


def asset(name):
    path="resource/native_environment/"+art.ROOT+name
    if h.exists(path):return h.read(path)
    return (FOLDER/path).read_bytes()


def motion():
    import motfile
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"witness.mot"
        path.write_bytes(asset("ashore.mot"))
        bones=motfile.load(path)["parts"]
    for i in range(art.N*2):
        by_id,pose={},{}
        for b in bones:
            k=b["keys"][min(max(i-b["start"],0),len(b["keys"])-1)]
            mat=h.matrix(k)
            if b["parent"]>=0:mat=mat@by_id[b["parent"]]
            by_id[b["id"]]=pose[b["name"]]=mat
        yield pose


class StormWitness(unittest.TestCase):
    def test_byte_inverse(self):
        import gen_maps as gm
        fresh={mid:{"event":gm.make(mid)[1].ev} for mid in sw.CUES}
        orochi_return.stage(fresh)
        shrine_routes.stage(fresh)
        original={mid:sw.original(room,mid) for mid,room in rooms().items()}
        for mid in sw.CUES:
            for eid,ix in sw.STOPS[mid][0]:
                event=f"#{eid}#"
                self.assertEqual(fresh[mid]["event"][event]["page"][ix],
                                 original[mid]["event"][event]["page"][ix])
        encode=lambda x:json.dumps(x,ensure_ascii=False).encode()
        for data in (original,fresh):
            data["M464"]={"event":{}}
            copy=deepcopy(data)
            sw.stage(copy)
            self.assertEqual(encode(copy).count(sw.CALL.encode()),16)
            before=encode(copy)
            sw.stage(copy)
            self.assertEqual(encode(copy),before)
            self.assertEqual(encode({m:sw.original(v,m) for m,v in copy.items()}),encode(data))
            for mid in sw.CUES:
                if data is original and sw.CALL in str(rooms()[mid]):
                    self.assertEqual(encode(copy[mid]),encode(rooms()[mid]))
                partial={mid:deepcopy(data[mid])}
                a,b=(partial[mid]["event"][f"#{i}#"]["page"][j] for i,j in sw.STOPS[mid][0])
                b["cmdblock"]=a["cmdblock"]
                for _ in range(2):sw.stage(partial)
                self.assertEqual(partial[mid],copy[mid])
                a["cmdblock"][0]["cmdblocks"][1].pop(0)
                with self.assertRaises(ValueError):sw.stage(partial)

    def test_both_histories(self):
        data=deepcopy(rooms())
        pristine={m:sw.original(v,m) for m,v in data.items()}
        sw.stage(data)
        for bits in product((False,True),repeat=5):
            flags=dict(zip(("G1207","G1801","G1220","G1221","G1222"),bits))
            cleared,journey,_,calm,_=bits
            for mid,n,allowed in (("M445",21,cleared),("M445",501,journey and not cleared),
                                  ("M491",6,cleared or journey)):
                earlier=active(pristine[mid],n,flags)
                here=active(data[mid],n,flags)
                if not allowed:
                    self.assertEqual(here,earlier)
                    continue
                if mid=="M445":
                    before=deepcopy(earlier)
                    before[-1]["cmdblocks"][0].insert(-1,sw.cue("passage"))
                    earlier=before
                if calm:
                    self.assertEqual(here,earlier)
                    continue
                self.assertEqual([c for c in here if c["cmd"]=="cmd_showmsg"],earlier[:-1])
                self.assertEqual([c for c in here if c.get("code")],[sw.cue(k) for k in sw.CUES[mid]])
                self.assertEqual(here[-1],earlier[-1])
                self.assertEqual(here[-1]["cmdblocks"][1],[])
                self.assertEqual(here[-1]["cmdblocks"][0][-1]["dest"]["mapid"],sw.STOPS[mid][-1])

    def test_unpriced_upgrade_and_repeated_install(self):
        copy=deepcopy(rooms()["M445"])
        for n in (21,501):
            for branch in copy["event"][f"#{n}#"]["page"][0]["cmdblock"][0]["cmdblocks"]:
                self.assertEqual(branch[-1]["cmdblocks"][0].pop(-2),sw.cue("passage"))
        for _ in range(2):
            sw.stage({"M445":copy})
            self.assertEqual(copy,rooms()["M445"])
        for branch in copy["event"]["#21#"]["page"][0]["cmdblock"][0]["cmdblocks"]:
            branch[-1]["cmdblocks"][0].insert(-1,sw.cue("passage"))
        with self.assertRaises(ValueError):sw.stage({"M445":copy})

    def test_spoken_lines(self):
        clips=json.loads((PROJ/"resource/voice_en/index.json").read_bytes())["lines"]
        for mid,n in (("M445",501),("M491",6)):
            for c in active(rooms()[mid],n,dict(G1207=False,G1801=True,G1221=False)):
                if c["cmd"]!="cmd_showmsg":continue
                ident=key(c["name"],c["text"])
                if c["text"]==shrine_routes.SAIL:
                    self.assertNotIn(ident,clips)
                    continue
                part,at,size=clips[ident]
                with (PROJ/"resource/voice_en"/f"voice{part:02d}.pak").open("rb") as f:
                    f.seek(at)
                    self.assertEqual(f.read(4),b"OggS")
                    self.assertGreaterEqual(f.seek(0,2),at+size)

    def test_floor_and_handoff(self):
        index=h.table("native_environment/index.json")["M445"]
        feet=[(x+dx,z+dz) for x,z in [(53.074,8.491),(53.953,8.52)]
              for dx in (-.15,.15) for dz in (-.15,.15)]
        np.testing.assert_allclose(list(heights(index["terrain"],feet)),2.018555,atol=.0001)
        clips=list(motion())
        for i,role in enumerate(art.ROLES):
            body,outfit=[h.mesh(t["path"])[0] for t in h.game_person(role)[:2]]
            w=body.weights()
            glove=w[:,[n=="handN" or (n.startswith(art.FINGERS) and n[-2]=="N")
                        for n in body.bones]].sum(axis=1)>.55
            for f,p in enumerate(clips[art.N*i:art.N*(i+1)]):
                for hand,side in (("handN",-1),("handF",1)):
                    wrist=p[hand][3,:3]*art.SCALE[i]+art.Y*art.LIFT[i]
                    np.testing.assert_allclose(wrist,art.wrist(i,f,side)[0],atol=.0006)
                if f%24==0:
                    shell=h.skin(outfit.points,outfit.weights(),outfit.bones,p)*art.SCALE[i]
                    self.assertLess(abs(shell[:,1].min()+art.LIFT[i]),.0005)
                if i:continue
                palm=h.skin(body.points[glove],w[glove],body.bones,p)
                offsets=(palm-p["handN"][3,:3])*art.SCALE[i]-art.PALM
                x,y,z=offsets.T
                self.assertLess(abs(y[(abs(x)<.061)&(abs(z)<.039)].max()),.00035)

    def test_sea_and_charm(self):
        for stem in art.MODELS:
            self.assertIn((art.ROOT+stem+".mdl").encode(),asset(stem+".pm"))
            shape=h.Mesh(asset(stem+".mdl")).points/32.
            self.assertTrue(np.isfinite(shape).all())
            if stem=="jade":
                self.assertLess(abs(shape[:,1].min()),.0001)
            elif stem=="coil":
                self.assertGreater(shape[:,1].max(),.41)
                self.assertLess(shape[:,1].min(),-.15)
                self.assertLess(np.linalg.norm(shape[:,::2],axis=1).max(),4.15)
            else:
                self.assertGreater(np.ptp(shape[:,0]),30.)
                self.assertLess(shape[:,1].min(),-.35)


def crew(case):
    if case=="eight":return ["P106","P100","P107","P104","P103","P102","P105","P101"]
    return ["P101"] if case not in ("legacy","cut") else ["P100"]


def launch(label,case):
    import playbot
    assert case in CASES and re.fullmatch("[a-z0-9]+",label)
    tag=f"witness_{label}_{case}"
    party=crew(case)
    clear=case in ("legacy","eight","cut","solo")
    flags=(CLEAR if clear else FIRST).replace("=12","=13")
    if case in ("legacy","solo","before"):flags=flags.replace("G1801,","")
    if case in ("calm","legacy"):flags+=",G1220"
    if case=="calm":flags+=",G1221,G1222"
    if case=="eight":flags+=",G1363,"+",".join(f"G{i}" for i in range(1234,1242))
    extra=[tag,"clock 12.375","clockspeed 0","encinc 0"]
    if case=="heard":extra.append("hear")
    face=["face 107 17","wait 1137",TRACE]
    talk=["hold z 138","wait 2015"]
    steps=["wait 4029",TRACE,"warp M445 107 19","wait 7926",*face,"shot "+tag+"_field"]
    if case=="solo":
        for i in range(2):
            if i:steps+=face
            steps+=talk+["untilmap M445 46500","wait 819",TRACE]
        choices="1,1"
    else:
        if case=="before":
            steps+=["warp M491 46 22"]
        else:
            steps+=talk
        steps+=["untilmap M491 62100","wait 3736",TRACE,"pos","hold down 1770","wait 2788"]
        cross=case in ("legacy","calm")
        steps+=["untilmap "+("M464" if cross else "M491")+" 36100","wait 1075",TRACE]
        choices="0,0" if cross else "0,1"
    steps+=["vars G1207 G1801 G1220 G1221 G1222","pos","shot "+tag+"_end"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=party[0],party=",".join(party[1:]),
        vars_=flags,lv="95",choice=choices,hidden=True,laptop=True,quiet=True,fast=case!="heard",
        extra=extra,secs=169)
    assert not late


def verify(label,case):
    tag=f"witness_{label}_{case}"
    base=OUT/tag
    log=(base/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"NOT reached|NOT set|STUCK|EventRunner ERROR|AN ERROR|Exception in thread| threw |STORM-(DRIFT|MATRIX)",log)
    clear=case in ("legacy","eight","cut","solo")
    journey=case not in ("legacy","solo","before")
    calm=case=="calm"
    inactive=case=="before" or calm
    solo=case=="solo"
    eid="21" if clear else "501"
    flags="G"+"".join(str(int(x)) for x in (clear,journey,case in ("legacy","calm"),calm))
    party="C"+",".join(crew(case))
    states=[s.split()[1:] for s in log.splitlines() if s.startswith("[STORM-OUT]")]
    target="M464" if case in ("legacy","calm") else "M491"
    maps=["M445"]*4 if solo else ["M445","M491",target]
    assert [s[0] for s in states]==maps,states
    for mid,ok,d,visible,status,clock,crewtag in states:
        assert ok=="V1" and status==flags and crewtag==party,states
        if mid=="M445":
            assert d=="D"+eid if case!="before" else d not in ("D21","D501"),d
            assert visible==("F10" if clear else "F01" if journey else "F00"),states
    marks=[] if inactive else [LAND,LAND if solo else WATER]
    if case=="cut":marks=[LAND[:4],WATER[:2]]
    cams=[s.split()[1:] for s in log.splitlines() if s.startswith("[STORM-CAM]")]
    assert cams==[[str(i+1),"jade" if m[0].startswith("jade") else "turn"]
                  for i,m in enumerate(marks)],cams
    seen=[s.split()[1:] for s in log.splitlines() if s.startswith("[STORM]")]
    assert [(s[0],s[1]) for s in seen]==[(str(i+1),k) for i,m in enumerate(marks) for k in m],seen
    for n,k,ms,id_,cast,props,p in seen:
        assert p==party
        assert (base/f"{tag}_{n}_{k}.png").stat().st_size>3800
        assert (id_,cast,props)==(("D6","A000","S1111") if k.startswith("turn")
                                   else ("D"+eid,"A111","S0000"))
    wrist=[s.split()[1:] for s in log.splitlines() if s.startswith("[STORM-JADE]")]
    assert len(wrist)==sum(k in LAND for m in marks for k in m)
    sn,cs=np.sin(.393),np.cos(.393)
    for mark,x,y,z,vis,a,b in wrist:
        assert (vis,a,b)==("V000","Tside_shipmaster","side_sailor")
        np.testing.assert_allclose([float(n) for n in (x,y,z)],
            [.060*sn+.010*cs,.02051,.060*cs-.010*sn],atol=.0009)
    if not inactive and not solo and case!="cut":
        water=np.array([[float(v) for v in line.split()[2:]] for line in log.splitlines()
                        if line.startswith("[STORM-WATER]")])
        assert np.ptp(water[:,0])>.25 and np.ptp(water[:,3])>.7
    expected=[c for mid,id_ in ([("M445",int(eid))]*2 if solo else
              [("M491",6)] if case=="before" else [("M445",int(eid)),("M491",6)])
              for c in active(rooms()[mid],id_,dict(G1207=clear,G1801=journey,G1221=calm))
              if c["cmd"]=="cmd_showmsg"]
    msgs=[c["name"]+": "+c["text"] for c in expected]
    if case=="heard":
        msgs=[s for line in msgs for s in (line,line)]
        clips=[key(c["name"],c["text"]) for c in expected if c["text"]!=shrine_routes.SAIL]
        for action in ("SAY","END","CUT"):
            got=re.findall(r"HEAR "+action+r" (-?\d+)",log)
            assert got==([] if action=="CUT" else clips),(action,got,clips)
    assert re.findall(r"^\[RT\] MSG (.*)$",log,re.M)==msgs,msgs
    delta=float(states[1][5][1:])-float(states[0][5][1:])
    booked=not solo and case!="before"
    assert delta==(48. if booked else 0.),states
    if target=="M491" or solo:
        assert float(states[-1][5][1:])==float(states[1][5][1:]),states
    else:
        # M464 has always set the deck to ten o'clock on the arrival night.
        assert float(states[-1][5][1:])==70.,states
    ticks=re.findall(r"^\[STORM-DAY\] (.*)$",log,re.M)
    assert ticks==(["2 12.37500"] if booked else []),ticks
    print(tag,len(seen),states[-1],"hours",delta,flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            verify(sys.argv[2],case)
    else:unittest.main()
