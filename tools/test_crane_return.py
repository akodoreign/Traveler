"""Continue the actual X169 fight through all four independent Crane histories."""
from pathlib import Path
import json
import re
import sys
import unittest

from test_pearl_road import OUT,PROJ,check
import test_last_orbit as choice

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
# Omit the untouched mixed save, the prior clear pair and the independent pilot.
PAIRED="old swapped firstcancel backout six sixcancel stop".split()
MASKS=dict(zip(PAIRED,[15,12,9,8,13,10,6]))
MASKS.update(zip((f"echo{i:02}"for i in range(9)),[0,1,2,3,4,5,7,11,14]))
FLAGS=(429,433,311,316)
FRAMES={"litter":(535,1851),"family":(647,),"proud":(596,),"again":(453,),
        "house":(821,),"lights":(511,1774),"merchant":(339,1272,2186)}

def run_name(k):
    return k if k in PAIRED else "all"

def answers(k):
    return tuple((MASKS[k]>>i)&1 for i in (3,2,1,0))

def engine(k):
    bits=answers(k)
    print("Arrival",k,run_name(k),MASKS[k],bits,flush=True)
    flags="".join(f",G{g}" for g,state in zip(FLAGS,bits) if state)
    choice.engine(run_name(k),(k,flags,TRACE))
    verify(k)

def verify(k):
    choice.verify(run_name(k),k)
    s=check("orbit_"+k)
    mask="".join(map(str,answers(k)))
    sedan,praise,lamps,merchant=answers(k)
    groups=["litter"if sedan else"family"]+(["proud","again"]if praise else["house"])
    if lamps:groups+=["lights"]
    if merchant:groups+=["merchant"]
    messages=["Lady Sanae, on a palanquin.","Lady Sanae and Kakita Masanori, side by side.",
              "Brave. Foolish. Correct.","For the House, then.",'Imuro and the forest "bandits"',
              "A cloaked Scorpion merchant slips away"]
    counts=[sedan,1-sedan,praise,1-praise,lamps,merchant]
    for phrase,n in zip(messages,counts):
        found=[line for line in s.splitlines()if line.startswith("[RT] MSG ") and phrase in line]
        assert len(found)==n*(2 if k=="old" else 1),(phrase,found)
        if k=="old":
            recordings=re.findall(r"^\[RT\] HEAR SAY (-?\d+) .*?"+re.escape(json.dumps(phrase,ensure_ascii=False)[1:-1]),s,re.M)
            assert len(recordings)==n
            for key in recordings:assert f"[RT] HEAR END {key} "in s
    rows=re.findall(r"^\[ECHO\] (\w+) (\S+) G(\d+) K(\d+) O\d+ B(\d+) A(\d+) P(\d+) W(\d+) U(\d+) E(\d+)$",s,re.M)
    hinge=re.findall(r"^\[ORBIT\] hinge M453 G1111\d0 .*? A0 W0 P0 L0 D0 R0 U0 E0$",s,re.M)
    assert len(hinge)==1
    seq=[tag for tag,*rest in rows]
    assert seq==[label for g in groups for label in [g]+[g+str(d)for d in FRAMES[g]]]+["release","final"],seq
    actors={}
    for tag,mapid,hist,phase,party,a,p,w,u,e in rows:
        assert hist==mask and e==w=="0" and mapid=="M453",(tag,hist,mask)
        assert phase==("11"if tag=="final"else"10"),(phase,tag)
        if tag in ("release","final"):
            assert a==p==u=="0"
            continue
        assert u=="1"
        g=tag.rstrip("0123456789")
        if g!=tag:assert s.count("bot_orbit_"+k+"_"+tag+".raw")==1
        cast={name:float(hdg)for name,hdg in re.findall(
            r"^\[ECHO-ACT\] "+tag+r" (\S+) \S+ \S+ \S+ \S+ (\S+)$",s,re.M)}
        objects=set(re.findall(r"^\[ECHO-PROP\] "+tag+r" (\S+) ",s,re.M))
        assert len(cast)==int(a)and len(objects)==int(p)
        actors[tag]=cast
        if g=="lights":
            assert set(cast)=={"imuro","one","two","three"} and objects=={"lamp"+str(i)for i in range(4)}
        elif g=="merchant":
            assert set(cast)=={"P101","P100","P102","depura"} and objects=={"cloak"}
        elif sedan:
            assert set(cast)=={"sanae"} and objects=={"sheet","norimono","hibachi","tongue0","tongue1","tongue2"}
        else:
            assert set(cast)=={"sanae","masanori"} and not objects
    if merchant:
        for actor in ("P100","P101","P102"):
            first=actors["merchant339"][actor]
            last=actors["merchant2186"][actor]
            assert (abs(first-last)>.9)==(actor=="P101"),actor
    print("Returned",k,mask,*seq,flush=True)

class Return(unittest.TestCase):
    def test_all(self):
        import crane_return as c
        import flight_road
        import plum_field
        room=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        import votive_road,valley_road,last_roads,falling_glaze,morning_root
        room=plum_field.original(votive_road.original(valley_road.original(last_roads.original(falling_glaze.original(morning_root.original(room))))))
        room=flight_road.original(room)
        earlier=c.original(room)
        assert room!=earlier
        self.assertEqual(c.route(room)[:66],c.route(earlier)[:66])
        self.assertEqual(c.route(room)[71:],c.route(earlier)[70:])
        self.assertCountEqual(MASKS.values(),range(16))
        for i,g in enumerate(FLAGS):
            self.assertEqual(c.route(room)[66+i]["reqs"],[dict(lvar=f"G{g}",op="==",rvar=True)])
        test={"M453":earlier}
        for _ in range(2):
            c.stage(test)
            self.assertEqual(test["M453"],room)

if __name__=="__main__":
    if "--engine"in sys.argv:
        for k in sys.argv[2:]:engine(k)
    else:unittest.main()
