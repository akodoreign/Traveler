"""A Lion's accusation, the reprieve, both duels and all seven clue branches."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import guest_wing as wing
import chapel_cry
from test_second_report import SITES, OUT, MAP

SCRIPT="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
ANSWER="evalf "+str(Path(__file__).with_name("test_guest_answer.sk").resolve())


class GuestWing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        current=json.loads(MAP.read_bytes())
        cls.old={mid:wing.original(current[mid],mid) for mid in wing.SITES}
        cls.play=deepcopy(cls.old)
        wing.stage(cls.play)
        cls.live={mid:current[mid] for mid in cls.old}

    def test_sites(self):
        built=deepcopy(self.play)
        chapel_cry.stage(built)
        wing.stage(built)
        self.assertEqual(self.play,built)
        if wing.VISIT in str(self.live["M245"]):
            self.assertEqual(self.play,self.live)
        self.assertEqual(self.old,{mid:wing.original(data,mid) for mid,data in built.items()})
        count=0
        for mid,room in built.items():
            for c in wing.conditions(room,mid):
                count+=1
                block=c["cmdblocks"][0]
                calls=[s["code"] for s in block if s.get("code","").startswith(wing.VISIT)]
                self.assertEqual(calls,[f'{wing.VISIT}"{k}");' for k in (*wing.PRE,*wing.FALL,*wing.RETURN)])
                for i,cmd in enumerate(block):
                    if cmd["cmd"]!="cmd_battle1":continue
                    if cmd["gid"]==52:
                        self.assertEqual(block[i-1]["code"].replace(" ",""),'::Rokugan.soloBegin("P103");')
                        self.assertEqual(block[i+1]["code"].replace(" ",""),'::Rokugan.soloEnd();')
                        self.assertEqual(block[i-2]["cmdblocks"][0][1]["lvar"],"G609")
                        self.assertEqual(block[i+2]["cmdblocks"][0][1]["lvar"],"G609")
                    else:
                        self.assertEqual(cmd["gid"],49)
                        self.assertEqual(block[i-1]["code"],wing.VISIT+'"end");')
                old=wing.plain(block)
                fights=[s for s in old if s["cmd"]=="cmd_battle1"]
                self.assertEqual([(s["mapid"],s["gid"],s["losefunc"]) for s in fights],
                                 [("M001",49,0),("M001",52,1)])
                n=old.index(fights[1])
                self.assertIn('playermap["P132"]',old[n-2]["code"])
                self.assertEqual([old[n+i]["cmdblocks"][0][0]["slot"] for i in (-1,1)],[None,-1])
                self.assertEqual([old[n+i]["cmdblocks"][0][1]["rvar"] for i in (-1,1)],[True,False])
                self.assertEqual(old[-1]["cmdblocks"][0][-1]["key"],"menu_save")
                self.assertEqual(old[-1]["cmdblocks"][1],[])
                self.assertEqual([s["rvar"] for s in old if s.get("lvar")=="G232"],[9])
        self.assertEqual(count,7)

    def test_common_source(self):
        work=deepcopy(self.old)
        sites=[c for mid,room in work.items() for c in wing.conditions(room,mid)]
        first=sites[0]["cmdblocks"][0]
        for c in sites:c["cmdblocks"]=[first]
        wing.stage(work)
        self.assertEqual(first,wing.plain(first))
        self.assertEqual(len({id(c["cmdblocks"][0]) for c in sites}),7)
        for i in range(7):
            for seen in (False,True):
                for c in sites:
                    v={"G453":i+1,"G457":seen}
                    self.assertEqual(all(v[k["lvar"]]==k["rvar"] for k in c["reqs"]),i==3 and not seen)

    def test_floor_and_hands(self):
        import numpy as np
        from human_fit import motion, mesh, skin, bind
        from guest_wing_assets import collapse
        parts=motion("native_environment/chapel_rite")
        outfit=mesh("native_tailoring/L_matsu_lion")[0]
        for f in (0,13,19,24,34,48,55,67,70,91,106,122,154):
            _,body=collapse(parts,f)
            points=skin(outfit.points,outfit.weights(),outfit.bones,body)
            self.assertLess(abs(points[:,1].min()*.01024+.0045),.002)
            if f<67:continue
            to_head=np.linalg.inv(body["head"])@bind()["head"]
            for side,sign in (("F",1),("N",-1)):
                pos=body["hand"+side]@to_head
                np.testing.assert_allclose(pos[3,:3],[8.673-.178*sign,99.7,4.12*sign],atol=.03)

# Use the seven genuine clue sites. The two interrupted shots are
# production-release drills on the well and dinner routes.
SOURCES={"sleeve":"legacy","loss":"bath","cut":"well","altar":"altar","eight":"wound",
         "duel":"duel","late":"dinner","well":"well","dinner":"dinner","bath":"bath"}
BEFORE={"bath":(447,448,451),"well":(447,449,451),"altar":(449,450,451),
        "wound":(447,448,449),"duel":(447,448,449),"dinner":(447,448,449),"legacy":(447,448,449)}
SHOTS=("steel592 steel1713 steel2566 red832 jade825 collapse421 collapse1066 collapse1782 "
       "collapse2572 collapse3047 chains804 day733 honor621 truth261 truth1198 test326 test1034 "
       "test1848 stand872 verdict794 listen608 other906 grandfather1197 ask749 dead825 used883 used1810").split()


def launch(label,case):
    import playbot
    source=SOURCES[case]
    mid,eid,x,z,tx,tz,clue,_=SITES[source]
    flags=["G442","G443","G444","G446","G454","G455","G456","G464","G232=8","G453=3","G1162=1"]
    flags.extend("G"+str(k) for k in BEFORE[source])
    if source=="well":flags.append("G458")
    assert re.fullmatch(r"[a-z0-9]+",label)
    tag=f"guest_{label}_{case}"
    if case=="eight":z=12.3
    warp=f"warp {mid} {x} {z}"
    walk=["goto 17 16.2 4884"] if case=="eight" else []
    visit=[warp,"wait 3755",*walk,f"face {tx} {tz}","wait 692",SCRIPT]
    route=["wait 3381",ANSWER,SCRIPT,*visit,"hold z 119","until G462 256000",
           f"untilmap {mid} 74000","wait 3514",SCRIPT,"warp M903 27 22","wait 1819",*visit]
    if mid in ("M245","M246"):
        route+=["hold z 119","wait 3406",SCRIPT]
    rest="0" if case in ("sleeve","loss") else "1"
    choice=("0," if source in ("well","altar","duel") else "1," if source=="dinner" else "")+rest
    party="P104" if source=="altar" else "P132" if case in ("loss","well") else ""
    _,late=playbot._launch(tag,"M903",27,22,route,lead="P103",lv="1" if case=="loss" else "70",
        party=party,vars_=",".join(flags),choice=choice,hidden=True,laptop=True,fast=True,quiet=True,
        secs=397,extra=[tag,"clock "+("2" if source=="well" else "13"),"clockspeed 0","encinc 0"])
    assert not late


def check(label,case,*,mixed_win=False):
    source=SOURCES[case]
    mid,eid,*_=SITES[source]
    tag=f"guest_{label}_{case}"
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|Exception in thread|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable",log)
    states=re.findall(r"^\[WING\] (M\d+) D(-?\d+) G(\d+) N(\d+) J(\d+) I(\d+) C(\d) T(\S+)$",log,re.M)
    assert len(states)==4+int(mid in ("M245","M246")),states
    team=states[0][-1]
    if case=="eight":
        assert set(team.split(","))=={f"P{n}" for n in range(100,108)} and len(team.split(","))==8
    else:assert team=={"loss":"P103,P132","well":"P103,P132","altar":"P103,P104"}.get(case,"P103")
    first=("000","3","8",str(int(source!="bath")),"1",team)
    assert states[0][2:]==states[1][2:]==first and states[1][:2]==(mid,str(eid)),states
    assert all(s[0]==mid and s[2:]==("101","4","9","1","1",team) for s in states[2:]),states
    if mid in ("M245","M246"):
        assert states[-2][1]==str(eid),states
        assert log.count({3:"Diligent, aren't you?",5:"Don't tell my brother.",7:"You'll regret this, cousin."}[eid])==1
    retainer=case in ("loss","well")
    fights=re.findall(r"^\[WING-FIGHT\] G(\d+) T(\S+)$",log,re.M)
    assert fights==[("000",team)]*int(case=="duel")+[("100",team),("110" if retainer else "100","P103")],fights
    # A roster snapshot alone cannot prove which actors took turns.
    duel=log.split("A duel: first blood, no seconds.",1)[1].split("Win or lose, Shiba Ashimita grants",1)[0]
    pair={"Akodo Shizue","Shiba Ashimita"}
    if not mixed_win:
        assert duel.count("solo fight P103: companions sit out")==1
        restored=len(team.split(","))-int(retainer)
        assert duel.count(f"solo fight over: {restored} members back")==1
    order=re.findall(r"order (?:now|next): ([^\r\n]+)",duel)
    assert order and all(sorted(t.strip().rstrip(">").split(">"))==sorted(pair) for t in order),order
    actions=re.findall(r"EXEC SkillCommand src=(.*?) skill=",duel)
    assert actions and set(actions)<=pair,actions
    # Pre-injury fixture: Shizue gained two levels from Nagai and won.
    # Keep that result separate from the required first-blood loss.
    if mixed_win:
        assert case=="loss" and "VOID CRIT Akodo Shizue" in log
    defeated=case=="loss" and not mixed_win
    assert log.count("[WING-INJURED]")==int(defeated)
    if defeated:assert re.search(r"\[WING-INJURED\] P103 L\d+ HP1$",log,re.M)
    assert log.count("DEFEATED")==int(defeated)
    assert log.count("VICTORY!!!!")==len(fights)-int(defeated)
    assert log.count("(Rested. HP and MP restored.)")==int(case in ("sleeve","loss"))
    for phrase in ("Matsu Nagai, a Lion guest","Matsu Nagai collapses","first blood, no seconds.",
                   "Win or lose, Shiba Ashimita grants","Your grandfather?","Dead before I was born.",
                   "Shiba Ashimita will answer your call","(A clue:"):
        assert log.count(phrase)==1,phrase
    release=re.findall(r"^\[WING-OUT\] V0 E0 B0 P0 T(\S+)$",log,re.M)
    # This tick can observe the immediately following no-seconds command.
    # Assert actual M834 membership independently above.
    solo=log.find("solo fight P103: companions sit out")
    middle=log.find("[WING-OUT]",log.index("[WING-OUT]")+1)
    assert release==[team,team,team] or ((retainer or 0<=solo<middle) and release==[team,"P103",team]),release
    assert log.count("[WING-CUT] C1 H1")==int(case in ("cut","late"))
    shots=re.findall(r"^\[WING-SHOT\] (\w+) (M\d+) D(\d+) A(\d) R(\d) E(\d) B(\d) H(\d) G(\d+) N(\d) T(\S+)$",log,re.M)
    expected=SHOTS[:2]+SHOTS[5:] if case=="cut" else SHOTS[:20] if case=="late" else SHOTS
    assert [s[0] for s in shots]==expected,shots
    for k,*data in shots:
        i=SHOTS.index(k)
        active=str(int(i<5))
        assert data==[mid,str(eid),"4" if i<19 else "3","1",active,active,"1","100","4",team],(k,data)
        assert (folder/(tag+"_"+k+".png")).stat().st_size>4096
    print(tag,len(shots),fights,states[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2]==["--verify-mixed-win"]:
        check(sys.argv[2],"loss",mixed_win=True)
    elif sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            check(sys.argv[2],case)
    else:
        unittest.main()
