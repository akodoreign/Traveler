"""Trace the ward and island deliveries, the old-save path and the paid repeat."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np

import human_fit as h
import island_return as scene
import island_return_assets as art
from pack_voices import key
SITE="evalf "+str(Path(__file__).with_name("test_island_find.sk").resolve())
CASES=("salt","lamp","sickle","dispatch","pattern","muster","pilgrim","treaty","candles",
       "ledger","foxglove","mask","basket","clapper","rose","notebook","bridle","pigment",
       "bandage","lye","rice","box","lunch","net","incense","chart","seal","bell","notes",
       "tube","feather","wicks","hook","flute")

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
EXTRA={"legacy":7,"eight":0,"cut":5,"done":3,"decline":2,"accept":2,"waiting":2,"journey":0}
MARKS=("offer561","offer1246","offer1782","take516","take1178","take1522","take2267","take3018")


class IslandDelivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps=json.loads((h.PROJECT/"data/map.json").read_bytes())

    def test_inverse_and_voices(self):
        voice=h.PROJECT/"resource/voice_en"
        voices=json.loads((voice/"index.json").read_bytes())["lines"]
        routes=json.loads((voice/"events.json").read_bytes())
        for n,(name,ep,prep,place,reply) in enumerate(scene.JOBS):
            mid,giver=scene.site(n)
            keyid=f"#{giver}#"
            x=self.maps[mid]
            old=scene.original(x,mid)
            y=deepcopy(old)
            q=y["event"][keyid]
            self.assertFalse(mid in routes and keyid[1:-1] in routes[mid])
            spoken=[(p["cmdblock"][2 if i==1 else 0]) for i,p in enumerate(q["page"])]
            self.assertEqual([c["name"] for c in spoken],[name]*5)
            for m in spoken:
                part,at,size=voices[key(name,m["text"])]
                with (voice/f"voice{part:02d}.pak").open("rb") as f:
                    f.seek(at)
                    self.assertEqual(f.read(4),b"OggS")
                    self.assertGreaterEqual(f.seek(0,2),at+size)
            for prefix in (prep,"in the"):
                raw=deepcopy(y)
                pages=raw["event"][keyid]["page"]
                pages[1]["cmdblock"][1]["text"]=f"{name}, who lives {prefix} {place}, has a small local errand."
                scene.stage({mid:raw})
                scene.stage({mid:raw})
                self.assertEqual(raw,x,mid)
                give=pages[3]["cmdblock"]
                a,b,end=scene.CALLS
                self.assertEqual(give[:3],[a,spoken[3],b])
                self.assertEqual(give[3],dict(spoken[3],name="",text=reply))
                self.assertEqual(give[4],end)
                give[:5]=[give[1]]
                self.assertEqual(pages[1]["cmdblock"].pop(),scene.CLEAR)
                self.assertEqual(len(pages[1]["cmdblock"]),4)
                self.assertEqual(raw,old,mid)
        self.assertEqual(len({r[4] for r in scene.JOBS}),34)

    def test_all_finds_rest_on_the_cloth(self):
        wrap=h.mesh("native_environment/island_cloth")[0].points/32.
        half=np.array([.146,.076])
        # Stay inside the rolled edges. Every article must actually
        # rest on the flat top, including the fishhook and the feather.
        self.assertTrue(np.all(np.max(abs(wrap[:,::2]),axis=0)>half))
        self.assertGreaterEqual(len(wrap[wrap[:,1]==0.]),4)
        for i in range(len(scene.JOBS)):
            name=f"native_environment/island_i{537+i}"
            points=h.mesh(name)[0].points/32.
            # Only the raised ties can sink half a millimetre into
            # the 10 mm linen. The rigid load still touches the top.
            ties={
                539:[(-.120+.006*j,-.049) for j in range(12)],
                542:[(s*x,z) for s in (-1,1) for x in (.088,.096) for z in (-.034,0.,.034)],
                548:[(s*x,z) for s in (-1,1) for x,z in ((.077,0.),(.113,-.026))],
            }.get(537+i)
            if ties:
                self.assertGreaterEqual(points[:,1].min(),-.0005,name)
                self.assertTrue((points[:,1]==0.).any(),name)
                for x,_,z in points[points[:,1]<0.]:
                    self.assertTrue((np.max(abs(np.array(ties)-[x,z]),axis=1)<.00013).any(),name)
            else:self.assertLess(abs(points[:,1].min()),.0002,name)
            self.assertTrue(np.all(np.max(abs(points[:,::2]),axis=0)<half),name)

    def test_ground(self):
        for n in range(len(scene.JOBS)):
            mid=scene.site(n)[0]
            target=surface(mid)
            np.testing.assert_allclose(supporting_heights(mid,target),target[1],atol=.00063,err_msg=mid)

    def test_fitted_bank(self):
        # Runtime hand joints precede the model's separate X/Z width pass.
        for i in range(len(art.ROLES)):
            scale=art.SCALE[i]*[art.WIDTH[i],1,art.WIDTH[i]]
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
                for f in (range(55) if i<8 else range(43,art.N)):
                    v=h.skin(body.points[sel],weights[sel],body.bones,h.frame(art.BANK,i*art.N+f),art.WIDTH[i])
                    x,y,z=(v*art.SCALE[i]+art.Y*art.LIFT[i]).T
                    hx,hy,_=art.parcel(f)
                    x-=.413+(hx if i<8 else -hx)
                    gap=np.maximum.reduce([abs(x)-.146,abs(z)-.076,hy-.01-y]).min()
                    self.assertTrue(-.00035<gap<.0012,(role,f,k,gap))


def number(case):
    if case in CASES:return CASES.index(case),case
    if case=="market":return 12,"journey"
    if case.startswith("town"):
        mode=case[4:]
        # Use the alternate #79 market position for a full party.
        return (12 if mode=="eight" else EXTRA[mode]),mode
    return 23+EXTRA[case],case


def launch(tag,case):
    import playbot
    assert re.fullmatch("parcel_[a-z0-9]+_[a-z]+",tag)
    n,case=number(case)
    mid,giver=scene.site(n)
    g=1508+3*n
    fresh=case in ("decline","accept","journey")
    flags="G000" if fresh else f"G{g}" if case=="waiting" else f"G{g},G{g+1}"
    if case=="done":flags+=f",G{g+2}"
    extra=[tag,"clock 13.5","encinc 0","money 2200"]
    if not fresh and case not in ("done","legacy","waiting"):extra.append(f"item I{537+n}x1")
    lead=f"P{100+(n if n<23 else n-23)%8}"
    party=",".join(f"P{100+i}" for i in range(8) if f"P{100+i}"!=lead) if case=="eight" else ""
    start=(mid,60,25.58)
    steps=["wait 8074"]
    if party:
        start=("M903",27,22)
        steps=["wait 4174",f"warp {mid} 60 22.75","wait 8745","hold up 477","wait 1177"]
    face=["face 60 28","wait 858",TRACE]
    check=["hold z 125","wait 1766","untilmap "+mid+" 29880","wait 1086",TRACE]
    steps+=face+["shot "+tag+"_before"]
    if case=="journey":
        steps+=[SITE]+check+[SITE]
        steps+=[f"warp {mid} 89 44.58","wait 8000","face 89 47","wait 855",TRACE,SITE]+check+[SITE]
        steps+=[f"warp {mid} 60 25.58","wait 8000"]+face+check
    else:steps+=check
    if case not in ("done","decline","waiting"):
        steps+=["face 60 28","wait 790"]+check
    steps+=["shot "+tag+"_after","wait 500"]
    _,late=playbot._launch(tag,*start,steps,vars_=flags,lead=lead,party=party,
        choice="1" if case=="decline" else "0",lv="37",hidden=True,laptop=True,quiet=True,
        fast=True,extra=extra,secs=138 if case=="journey" else 79)
    assert not late


def supporting_heights(mid,centre):
    # Cast a vertical ray through each actor's footprint on the installed
    # visible surface. A collision sweep also intersects people and props.
    x,y,z=centre
    floor=float(round(y))
    name=h.table("native_environment/index.json").get(mid,{}).get("terrain")
    if not name:
        # M750..752 retain their original voxel floor.
        assert mid in ("M750","M751","M752")
        return np.array([floor])
    mesh=h.mesh("native_environment/"+name)[0]
    a,b,c=mesh.points[np.concatenate(mesh.faces).astype(int)].transpose(1,0,2)
    u,v=b-a,c-a
    det=u[:,0]*v[:,2]-v[:,0]*u[:,2]
    flat=abs(det)>1e-6
    det[~flat]=1
    tops=[]
    for off in (-.505,-.413,-.3,.3,.413,.505):
        for dz in (-.125,.125):
            dx=x+off-a[:,0]
            depth=z+dz-a[:,2]
            s=(dx*v[:,2]-depth*v[:,0])/det
            t=(depth*u[:,0]-dx*u[:,2])/det
            heights=a[:,1]+s*u[:,1]+t*v[:,1]
            hit=flat&(s>=-.0001)&(t>=-.0001)&(s+t<=1.0001)&(abs(heights-floor)<.55)
            tops.append(max(heights[hit],default=floor))
    return np.array(tops)


def surface(mid):
    heights={"M630":2.01465,"M753":2.07031,"M754":2.01855,"M757":2.00977,"M760":2.05014}
    return [30.,heights.get(mid,2.),13. if mid=="M760" else 14.]


def verify(tag,case):
    folder=OUT/tag
    t=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in t and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|field unavailable|cast unavailable",t)
    rows=[s.split()[1:] for s in t.splitlines() if s.startswith("[PARCEL]")]
    n,case=number(case)
    mid,giver=scene.site(n)
    speaker,model,_,_,note=scene.JOBS[n]
    post=case in ("done","waiting","accept","decline")
    count=int(not post and case!="legacy")
    expected=MARKS[:4] if case=="cut" else () if post else MARKS
    index=(n if n<23 else n-23)%8
    to={"EP340":8,"EP486":9,"EP379":10}[model]
    order=[index]+([i for i in range(8) if i!=index] if case=="eight" else [])
    team="C"+",".join(f"P{100+i}" for i in order)
    id=str(giver)
    price=120+10*(n%6)
    reward=2200+price
    new=("P1","T0","I0","Z2200","G000")
    pending=("P2","T3","I0","Z2200","G100")
    acquired=("P3","T0",f"I{count}","Z2200","G110")
    finished=("P4","T0","I0",f"Z{reward}","G111")
    done=("P4","T0","I0","Z2200","G111")
    states={"accept":[new,pending,pending],"decline":[new,new],"done":[done,done],
            "waiting":[pending,pending],"journey":[new,pending,pending,acquired,acquired,finished,finished]}
    route=states.get(case,[acquired,finished,finished])
    assert len(rows)==len(route),rows
    for j,(row,state) in enumerate(zip(rows,route)):
        assert row[0]==mid and row[4:6]==["A0","V1"] and row[10]==team,row
        assert tuple(row[6:10])==state[1:],(j,state,row)
        if case=="journey" and j in (2,3):
            # The distant giver may have despawned after crossing to
            # the shrine. Require P3 again on his actual reappearance.
            assert row[1]==(f"D{giver+2}" if j==2 else "D-1"),row
            assert row[2:4] in ([state[0],"E1"],["P-1","E0"]),row
        else:assert row[1:4]==["D"+id,state[0],"E1"],row
    seen=[s.split()[1:] for s in t.splitlines() if s.startswith("[CARRY]")]
    assert tuple(s[0] for s in seen)==expected,seen
    for name,ms,bound,visible,num,flag,a,b,*coords in seen:
        assert (bound,visible,num,flag)==("O1","A4","I"+str(count),"G0"),name
        assert (a,b)==(art.ROLES[index],art.ROLES[to]),(name,a,b)
        f=43.*np.clip((float(ms)-114.)/1610.,0,1) if name.startswith("offer") else 43.+76.*np.clip((float(ms)-346.)/2440.,0,1)
        delta,where,u,w=np.array(coords,float).reshape(4,3)
        np.testing.assert_allclose(delta,0.,atol=.00004)
        np.testing.assert_allclose(where,art.parcel(f)+surface(mid),atol=.00008)
        for i,got in ((index,u),(to,w)):
            # joint() reports the raw anchor before skin width is applied.
            np.testing.assert_allclose(got*[art.WIDTH[i],1.,art.WIDTH[i]],art.wrist(i,f,-1)[0],atol=.00132,err_msg=name)
        assert (folder/f"{tag}_{name}.png").stat().st_size>4096
    assert t.count("MSG "+speaker+": You found ")==int(not post)
    assert t.count("MSG : "+note)==int(not post)
    assert t.count("MSG : Handed over ")==int(not post)
    assert t.count(f"MSG : Got {price} zeni.")==int(not post)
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
        assert t.index("MSG : Odd job done: ")<t.rindex("hold,z,125")<t.index("MSG "+speaker+": Thanks again, traveler.")
    if case=="journey":
        import test_island_find as pickup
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
            tag="parcel_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
