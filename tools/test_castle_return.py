"""Trace sealed letters, temple bundles, training supplies and council records."""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np

import castle_return as scene
import castle_return_assets as art
import human_fit as h
import island_return_assets as shared
from pack_voices import key

SITE="evalf "+str(Path(__file__).with_name("test_castle_find.sk").resolve())
CASES={"journey":4,"incense":1,"watch":3,"goods":2,"folio":7,
       "legacy":31,"eight":26,"rider":26,"cut":14,"done":3,
       "decline":0,"accept":0,"waiting":1,"shrine":5}
OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
MARKS=("offer561","offer1246","offer1782","take516","take1178","take1522","take2267","take3018")


@lru_cache(None)
def maps():
    return json.loads((h.PROJECT/"data/map.json").read_bytes())


def position(n):
    mid,num,_=scene.SITES[n]
    return maps()[mid]["event"][f"#{num}#"]["pos"][:3]


def ground(n):
    x,y,z=np.array(position(n))*.5
    if n//4 in (0,1,2,3,5):
        y+=.05908 if y>4 else .01855
    elif y>4:
        z+=.30
    return np.array([x,y,z])


def receiver(n):
    return ((art,0),(shared,9),(art,1),(art,2))[n%4]


class CastleDelivery(unittest.TestCase):
    def test_inverse_and_voices(self):
        voice=h.PROJECT/"resource/voice_en"
        voices=json.loads((voice/"index.json").read_bytes())["lines"]
        routes=json.loads((voice/"events.json").read_bytes())
        for n,(mid,giver,action) in enumerate(scene.SITES):
            keyid=f"#{giver}#"
            x=maps()[mid]
            old=scene.original(x,mid)
            q=old["event"][keyid]
            self.assertFalse(mid in routes and keyid[1:-1] in routes[mid])
            spoken=[p["cmdblock"][1 if i==1 else 0] for i,p in enumerate(q["page"])]
            name=spoken[0]["name"]
            self.assertIn(name.split()[-1],action)
            self.assertEqual([c["name"] for c in spoken],[name]*5)
            for m in spoken:
                part,at,size=voices[key(name,m["text"])]
                with (voice/f"voice{part:02d}.pak").open("rb") as f:
                    f.seek(at)
                    self.assertEqual(f.read(4),b"OggS")
                    self.assertGreaterEqual(f.seek(0,2),at+size)
            for shipped in (True,False):
                raw=deepcopy(old)
                e=raw["event"][keyid]
                pages=e["page"]
                request=pages[1]["cmdblock"][1]
                if not shipped and 505+n in scene.SINGULAR:
                    request["text"]=request["text"].replace("left it in","left them in").replace("fetch it and","fetch them and")
                scene.stage({mid:raw})
                scene.stage({mid:raw})
                self.assertEqual(raw,x,mid)
                give=pages[3]["cmdblock"]
                a,b,end=scene.CALLS
                self.assertEqual(give[:3],[a,spoken[3],b])
                self.assertEqual(give[3],dict(spoken[3],name="",text=action))
                self.assertEqual(give[4],end)
                give[:5]=[give[1]]
                self.assertEqual(pages[1]["cmdblock"].pop(),scene.CLEAR)
                self.assertEqual(len(pages[1]["cmdblock"]),3)
                if mid=="M603":
                    rider=old["event"]["#8#"]
                    self.assertEqual(raw["event"]["#8#"],rider)
                    self.assertEqual(e["pos"],[50,4,22,2])
                    self.assertEqual(q["pos"],rider["pos"])
                    e["pos"]=q["pos"]
                self.assertEqual(json.dumps(raw),json.dumps(old),mid)
        self.assertEqual(len({r[2] for r in scene.SITES}),32)

    def test_courts(self):
        # Castle clerks, the temple, training court and the council
        # reception use different locations. The observer follows the
        # same event id as the actual caller.
        sources=[Path(__file__).with_suffix(".sk"),h.PROJECT/"plugin/rokugan/RokuganCastleReturn.sk"]
        expected={mid:(num,n) for n,(mid,num,_) in enumerate(scene.SITES)}
        for source in sources:
            rows=re.findall(r"(M\d+)=\[(\d+),(\d+)\]",source.read_text())
            self.assertEqual({mid:(int(a),int(b)) for mid,a,b in rows},expected)
        for n,(mid,num,_) in enumerate(scene.SITES):
            point=position(n)
            self.assertEqual(point,[50,4,22] if mid=="M603" else
                             [[58,4,22],[74,10,22],[56,4,22],[74,10,22]][n%4])
            self.assertFalse(any(e.get("pos",[])[:3]==point for k,e in
                                 maps()[mid]["event"].items() if k!=f"#{num}#"),mid)

    def test_all_finds_rest_on_the_cloth(self):
        wrap=h.mesh("native_environment/island_cloth")[0].points/32.
        half=np.array([.146,.076])
        self.assertTrue(np.all(np.max(abs(wrap[:,::2]),axis=0)>half))
        self.assertGreaterEqual(len(wrap[wrap[:,1]==0.]),4)
        for i in range(len(scene.SITES)):
            name=f"native_environment/castle_i{505+i}"
            points=h.mesh(name)[0].points/32.
            self.assertLess(abs(points[:,1].min()),.0002,name)
            self.assertTrue(np.all(np.max(abs(points[:,::2]),axis=0)<half),name)

    def test_ground(self):
        from test_island_return import supporting_heights
        for mid,n in scene.INDEX.items():
            target=ground(n)
            np.testing.assert_allclose(supporting_heights(mid,target),target[1],atol=.0001,err_msg=mid)

    def test_fitted_bank(self):
        # Runtime hand joints precede the model's separate X/Z width pass.
        for i in range(len(art.ROLES)):
            scale=art.SCALE[i]
            for f in range(art.N):
                world=h.frame(art.BANK,i*art.N+f)
                for sign,hand in ((1,"handF"),(-1,"handN")):
                    at=world[hand][3,:3]*scale+art.Y*art.LIFT[i]
                    self.assertLess(np.linalg.norm(at-art.wrist(i,f,sign)[0]),.00068,(i,f,hand))

    def test_palms(self):
        wrap=h.mesh("native_environment/island_cloth")[0].points/32.
        self.assertLess(abs(wrap[:,1].min()+.01),.00013)
        for i,role in enumerate(art.ROLES):
            body=h.mesh(h.game_person(role)[0]["path"])[0]
            weights=body.weights()
            for k in "NF":
                sel=weights[:,[n=="hand"+k or n.startswith(art.FINGERS) and n[-2]==k for n in body.bones]].sum(axis=1)>.55
                for f in range(43,art.N):
                    v=h.skin(body.points[sel],weights[sel],body.bones,h.frame(art.BANK,i*art.N+f),1.)
                    x,y,z=(v*art.SCALE[i]+art.Y*art.LIFT[i]).T
                    hx,hy,_=art.parcel(f)
                    x-=.413-hx
                    gap=np.maximum.reduce([abs(x)-.146,abs(z)-.076,hy-.01-y]).min()
                    self.assertTrue(-.00035<gap<.0012,(role,f,k,gap))


def launch(tag,case):
    import playbot
    assert re.fullmatch("castle_[a-z0-9]+_[a-z]+",tag)
    n=CASES[case]
    mid,giver,_=scene.SITES[n]
    g=scene.base(n)
    fresh=case in ("decline","accept","journey")
    flags=f"G{1450+n//4}"
    if not fresh:flags+=f",G{g}" if case=="waiting" else f",G{g},G{g+1}"
    if case=="done":flags+=f",G{g+2}"
    extra=[tag,"clock 13.5","encinc 0","money 2200"]
    if not fresh and case not in ("done","legacy","waiting"):extra.append(f"item I{505+n}x1")
    lead=f"P{100+n%8}"
    party=",".join(f"P{100+i}" for i in range(8) if f"P{100+i}"!=lead) if case=="eight" else ""
    x,_,z=position(n)
    face=[f"face {x} {z}","wait 858",TRACE]
    press=["hold z 125","wait 1766","untilmap "+mid+" 29880","wait 1086"]
    check=press+[TRACE]
    steps=["wait 8074"]
    start=(mid,x,z-2.42)
    if party:
        start=("M903",27,22)
        steps=["wait 4174",f"warp {mid} {x} {z-5.25}","wait 8745","hold up 477","wait 1177"]
    # Visit the riding master on both sides of the relocated job,
    # arriving on foot and turning down the course each time.
    ride=["goto 56.5 20.12 6900","face 56.5 22.5","wait 877",TRACE]+check
    if case=="rider":
        start=(mid,56.5,16.75)
        steps+=ride+["goto 53 17 7600","goto 50 19.58 6900"]
    steps+=face+["shot "+tag+"_before"]
    if case=="journey":
        steps+=check+["warp M551 56 19.58","wait 8000","face 56 22","wait 855",SITE,
                      "hold z 125","wait 1844","untilmap M551 29771","wait 953",SITE]
        steps+=[f"warp {mid} {x} {z-2.42}","wait 8000"]+face+check
    else:steps+=check
    if case not in ("done","decline","waiting"):
        steps+=[f"face {x} {z}","wait 790"]+check
    if case=="rider":steps+=["goto 53 17 7600"]+ride
    steps+=["shot "+tag+"_after","wait 500"]
    _,late=playbot._launch(tag,*start,steps,vars_=flags,lead=lead,party=party,
        choice="1,1" if case=="rider" else "1" if case=="decline" else "0",
        lv="37",hidden=True,laptop=True,quiet=True,
        fast=True,extra=extra,secs=146 if case in ("journey","rider") else 86)
    assert not late


def verify(tag,case):
    folder=OUT/tag
    t=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in t and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|BOT STUCK|NOT reached|field unavailable|cast unavailable",t)
    rows=[s.split()[1:] for s in t.splitlines() if s.startswith("[PARCEL]")]
    n=CASES[case]
    mid,giver,note=scene.SITES[n]
    spoken=maps()[mid]["event"][f"#{giver}#"]["page"][3]["cmdblock"][1]
    speaker,thanks=spoken["name"],spoken["text"]
    post=case in ("done","waiting","accept","decline")
    count=int(not post and case!="legacy")
    expected=MARKS[:4] if case=="cut" else () if post else MARKS
    index=n%8
    order=[index]+([i for i in range(8) if i!=index] if case=="eight" else [])
    team="C"+",".join(f"P{100+i}" for i in order)
    price=150+50*(n%4)
    new=("P1","I0","Z2200","G000")
    pending=("P2","I0","Z2200","G100")
    acquired=("P3",f"I{count}","Z2200","G110")
    finished=("P4","I0",f"Z{2200+price}","G111")
    done=("P4","I0","Z2200","G111")
    states={"accept":[new,pending,pending],"decline":[new,new],"done":[done,done],
            "waiting":[pending,pending],"journey":[new,pending,acquired,finished,finished],
            "rider":[acquired]*3+[finished]*4}
    route=states.get(case,[acquired,finished,finished])
    assert len(rows)==len(route),rows
    herbs=int(rows[0][6][1:])
    for j,(row,state) in enumerate(zip(rows,route)):
        rider=case=="rider" and j in (0,1,5,6)
        assert row[0]==mid and row[4:6]==["A0","V1"] and row[10]==team,row
        assert row[6]=="H"+str(herbs+2*(state==finished)),row
        assert tuple(row[7:10])==state[1:],(j,state,row)
        assert row[1:4]==["D"+str(8 if rider else giver),state[0],"E1"],row
    if case=="rider":
        intro="MSG Iuchi Batu: Ride the course."
        assert t.count(intro)==2 and t.count("CHOICE 1: Not now.")==2
        assert t.index(intro)<t.index("MSG : Handed over ")<t.rindex(intro)
    seen=[s.split()[1:] for s in t.splitlines() if s.startswith("[CARRY]")]
    assert tuple(s[0] for s in seen)==expected,seen
    bank,to=receiver(n)
    for name,ms,bound,visible,num,flag,a,b,*coords in seen:
        assert (bound,visible,num,flag)==("O1","A4","I"+str(count),"G0"),name
        assert (a,b)==(shared.ROLES[index],bank.ROLES[to]),(name,a,b)
        f=43.*np.clip((float(ms)-114.)/1610.,0,1) if name.startswith("offer") else 43.+76.*np.clip((float(ms)-346.)/2440.,0,1)
        delta,where,u,w=np.array(coords,float).reshape(4,3)
        np.testing.assert_allclose(delta,0.,atol=.00004)
        np.testing.assert_allclose(where,art.parcel(f)+ground(n),atol=.00008)
        for body,i,width,got in ((shared,index,shared.WIDTH[index],u),(bank,to,1.,w)):
            # joint() reports the raw anchor before skin width is applied.
            np.testing.assert_allclose(got*[width,1.,width],body.wrist(i,f,-1)[0],atol=.00132,err_msg=name)
        assert (folder/f"{tag}_{name}.png").stat().st_size>4096
    assert t.count("MSG "+speaker+": "+thanks)==int(not post)
    assert t.count("MSG : "+note)==int(not post)
    assert t.count("MSG : Handed over ")==int(not post)
    assert t.count(f"MSG : Got {price} zeni.")==int(not post)
    assert t.count("MSG : Got Healing Herb x2.")==int(not post)
    assert t.count("MSG : Odd job done: ")==int(not post)
    assert t.count("legacy quest pickup already recorded:")==int(case=="legacy")
    assert t.count("MSG "+speaker+": Thanks again, traveler.")==int(not post or case=="done")
    reminder="MSG "+speaker+": Any luck?"
    assert t.count(reminder)==int(case in ("waiting","accept")),t.count(reminder)
    if case=="accept":
        assert len(re.findall(r"^\[RT\] BOT step \d+: hold,z,125$",t,re.M))==2
        assert t.index("MSG : Odd job taken: ")<t.rindex("hold,z,125")<t.index(reminder)
    if case=="decline":
        assert t.count('CHOICE 1: "Not now."')==1 and "MSG : Odd job taken:" not in t
    if not post:
        assert t.index("[CARRY] offer1782")<t.index("MSG : "+note)<t.index("[CARRY] take516")<t.index("MSG : Handed over")
        paid=t.index("MSG : Odd job done: ")
        fresh=t.index("hold,z,125",paid)
        assert paid<fresh<t.index("MSG "+speaker+": Thanks again, traveler.")
    if case=="journey":
        import test_castle_find as pickup
        assert "[FIND-SITE] M551 D81 V3 B0 C1 I0 G10" in t
        assert "[FIND-SITE] M551 D-1 V0 B0 C1 I1 G11" in t
        assert t.count("MSG : Odd job taken: ")==1 and t.count("MSG : Picked up ")==1
        assert t.index("MSG : Odd job taken: ")<t.index("MSG : Picked up ")<t.index("MSG : Handed over ")
        assert "[FIND-OUT] A0 H1 P0" in t
        marks=list(pickup.MARKS)
        grips=re.findall(fr"^\[FIND\] (\w+) O1 CP{100+index} I(\d) F(\d) TP{100+index}$",t,re.M)
        assert [k for k,_,_ in grips]==marks,grips
        assert all(a==b=="0" for _,a,b in grips[:4]),grips
        assert all((folder/f"{tag}_{k}.png").stat().st_size>4096 for k in marks)
        pickup.hands(t,index,marks)
    print(tag,mid,len(seen),team,route[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="castle_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
