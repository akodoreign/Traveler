"""Akodo and Isawa readings of the morning after the third binding."""
import ast
from functools import lru_cache
from pathlib import Path
import sys
import unittest

import numpy as np

import court_embassy_assets as art
import human_fit as fit

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
NAMES={"escort":"side_ashimita","phoenix":"trav_haruki"}
ROAD=(658,1604,2427,3517,4412)
LION={"skull":(626,1776),"thanks":(1198,),"patience":(931,),"aside":(1213,),
      "word":(795,),"smile":(446,1765),"east":ROAD}
PHOENIX={"papers":ROAD,"remain":(737,1861)}


@lru_cache(None)
def scale(key):
    return .01125*np.array(fit.table("native_chara/roster.json")[NAMES[key]]["proportions"])


def vec(s):
    return np.fromstring(s[1:],sep=",")


def verify_embassy(tag):
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    def find(mark):
        return [row.split()[1:] for row in log.splitlines() if row.startswith("[CONVOY"+mark+"] ")]
    ph=tag.split("_")[-1] in ("phoenix","pursuit","north","memory")
    seq=PHOENIX if ph else LION
    messages=[row[9:] for row in log.splitlines() if row.startswith("[RT] MSG ")]
    morning=": Morning. The skull, wrapped in new jade, goes east with the Phoenix."
    lion=[morning,
          "Isawa Kamasari: The Phoenix... acknowledge your diligence.",
          "Akodo Shizue: The Lion acknowledge your patience.",
          "Shiba Ashimita: That's the nicest thing he's ever said to anyone.",
          'Miya Yachiko: Inconclusive. Write "inconclusive".',
          ": Akodo Shizue sees Miya Yachiko smile at the word.",
          ": (Isawa Haruki rides east with the skull and the Phoenix embassy.)"]
    phoenix=[morning+" Haruki rides at the back, carrying the papers.",
             ": (Akodo Shizue stays at her uncle's side.)"]
    assert [row for row in messages if row in lion+phoenix]==(phoenix if ph else lion)
    departure="[RT] crossover: "+("P103" if ph else "P104")+" leaves"
    if departure in log:
        assert log.index(morning)<log.index(departure)<log.index((phoenix if ph else lion)[-1])
    # After the actual crossover handoff only the authorized returning party
    # may appear in memory, even though the departing party is still on camera.
    journey=[line.split()[-1] for line in log.splitlines() if line.startswith("[GARDEN] ")]
    assert len(journey)==3 and journey[1]==journey[2],journey
    wanted=[k+str(i) for k in seq for i in seq[k]]
    expected=[]
    rows=find("")
    assert [row[0] for row in rows]==wanted,rows
    assert find("-OUT")==[["V0","P1"],["V0","P1"]],find("-OUT")
    for name,event,ok,visible,g,face,team in rows:
        ride=name.startswith(("papers","east"))
        remain=name.startswith("remain")
        assert (event,ok)==("E5" if ph else "E4","O1"),(name,event,ok)
        # Lion, Haruki, Kamasari, Ashimita, Yachiko, Hiruto, gold/bay/dun,
        # sealed skull, documents, road, chamber.
        mask="0111001111110" if ride else "1000010000001" if remain else "1011100101010"
        assert visible=="M"+mask,(name,visible,mask)
        assert g==("G1110" if name.startswith("east") else "G1000"),(name,g)
        assert face==("Fabsent" if ride or remain else "Flaugh" if name=="smile1765" else "Fstand"),(name,face)
        assert team==journey[int(remain or name.startswith("east"))],(name,team,journey)
        if not remain:expected.append((name,"escort"))
        if ride:expected.append((name,"phoenix"))
        assert (folder/(tag+"_"+name+".png")).stat().st_size>4096
    grips=find("-GRIP")
    assert [(row[0],row[1]) for row in grips]==expected
    for name,who,f,root,hand,parcel in grips:
        shift=[.05 if who=="escort" else .046,-.003,0.]
        np.testing.assert_allclose(vec(hand)+shift,vec(parcel),atol=.00013,err_msg=name)
        t=float(f[1:])
        i=int(t)
        at=lambda j:fit.frame(art.BANK,j)["handN"][3,:3]
        local=at(i)+(t-i)*(at(min(i+1,77))-at(i))
        np.testing.assert_allclose(vec(root)+scale(who)*local,vec(hand),atol=.0015,err_msg=name)
    road=np.array([vec(x) for name,x in find("-ROAD")])
    assert road.shape==(len(ROAD),3)
    np.testing.assert_allclose(np.diff(road,axis=1),-2.22,atol=.00015)
    assert np.min(np.diff(road,axis=0))>.5,road
    print(tag,len(wanted),"embassy samples",len(grips),"grips",flush=True)


class Convoy(unittest.TestCase):
    def test_delivery(self):
        for name,content in art.assets():
            self.assertEqual(fit.read("resource/native_environment/"+name),content,name)

    def test_horses(self):
        # Sweep the same weighted hoof vertices as the mounted models, including
        # the bay's idle movement during the spoken morning exchange.
        source=(OUT.parents[2]/"_tools/rpgcobo-tool/project/plugin/rokugan/RokuganCourtEmbassy.sk").read_text()
        values=lambda name:ast.literal_eval(source.split("local "+name+"=")[1].split(";")[0])
        shoes,idle=values("shoes"),values("idle")
        corrections=np.interp(np.arange(60)/4,np.arange(16),idle)/1000.
        rest=[[-.0021],corrections,[.0012]]
        bank="native_steed/horse"
        inv={b["name"]:np.linalg.inv(b["bind"]) for b in fit.motion(bank)}
        extents=[]
        for i,color in enumerate(("gold","bay","dun")):
            tail,nose=0.,0.
            obj=fit.Mesh(fit.read("resource/native_steed/horse_"+color+".mdl"))
            weights=obj.weights()
            points=np.column_stack((obj.points,np.ones(len(obj.points))))
            groups=[]
            for k,bone in enumerate(obj.bones):
                at=np.flatnonzero(weights[:,k])
                if at.size:groups.append((bone,at,(points[at]@inv[bone])*weights[at,k,None]))
            landed=0
            for start,heights in ((0,rest[i]),(90,shoes[i])):
                for j,dy in enumerate(heights):
                    frame=fit.frame(bank,start+j)
                    positions=np.zeros_like(obj.points)
                    for bone,at,v in groups:positions[at]+=v@frame[bone][:,:3]
                    positions*=.0155
                    tail=min(tail,positions[:,0].min())
                    nose=max(nose,positions[:,0].max())
                    gap=positions[:,1].min()+dy+.001
                    self.assertGreater(gap,0.,(color,start,j,gap))
                    if not start:self.assertLess(gap,.0016)
                    elif gap<.0018:landed+=1
            self.assertGreaterEqual(landed,7)
            extents.append((tail,nose))
        # Compare the full tail sweep of each lead horse to the muzzle of
        # its follower across every phase, including the standing endpoints.
        for lead,follow in zip(extents,extents[1:]):
            self.assertGreater(2.22+lead[0]-follow[1],.12)

    def test_grip(self):
        for who,offset,radius in [("phoenix",.046,.00649),("escort",.050,.00674)]:
            obj=fit.mesh("native_human/"+NAMES[who])[0]
            w=obj.weights()
            ids=[i for i,b in enumerate(obj.bones) if b=="handN" or
                 b.startswith(art.FINGERS) and b[-2]=="N"]
            mask=w[:,ids].sum(axis=1)>.5
            pos,weights=obj.points[mask],w[mask]
            for i in range(78):
                m=fit.frame(art.BANK,i)
                wrist=m["handN"][3,:3]*scale(who)
                verts=fit.skin(pos,weights,obj.bones,m)*scale(who)
                delta=verts-wrist-[offset,-.003,0.]
                gap=np.linalg.norm(delta[np.abs(delta[:,2])<.068,:2],axis=1).min()-radius
                self.assertTrue(0.<gap<.0006,(who,i,gap))


if __name__=="__main__":
    if sys.argv[1:2]==["--verify"]:
        for tag in sys.argv[2:]:verify_embassy(tag)
    else:unittest.main()
