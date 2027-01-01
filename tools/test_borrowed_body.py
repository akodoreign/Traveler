"""Hiruto's hall on both roads and the first handoff to the battle."""
from copy import deepcopy
import itertools
import json
from pathlib import Path
import re
import sys
import unittest

import borrowed_body as story
from test_second_report import OUT, MAP

SCRIPT = "evalf "+str(Path(__file__).with_suffix(".sk").resolve())
CHASE_SCRIPT = "evalf "+str(Path(__file__).with_name("test_outrun_shadow.sk").resolve())
CHASERS = ("tiles", "stairs", "tilevault", "screenrail", "cut", "pursuit")
PHOENIX = ("phoenix", "north", "memory", "pursuit")
BIND = ("host", "forced", "stop", "phoenix", "north")
TRUCE = ("eight", "duel", "memory")
PRISON = ("eight", "forced", "stairs", "north")
MARKS = {"hall":[891,2782],
         "north":[891,2782],
         "question":[738],
         "whisper":[772],
         "borrow":[1244],
         "curse":[717],
         "three":[1195],
         "answer":[833],
         "consult":[833],
         "chooses":[751],
         "lend":[421,1961],
         "release":[851,1722],
         "truce":[538,1875,2374],
         "offer":[1556],
         "no":[553],
         "clean":[1016],
         "lash":[919],
         "recalled":[1880,3461,4962],
         "rise":[410,1371,2145,3101,4068],
         "lions":[1029],
         "war":[1154],
         "take":[672],
         "rebuke":[711],
         "priest":[711],
         "child":[1037],
         "cost":[979],
         "again":[1127]}


def branch(maps, n):
    return maps["M248"]["event"][f"#{n}#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def flatten(seq):
    for c in seq:
        yield c
        for arm in c.get("cmdblocks", []):
            yield from flatten(arm)


class Reception(unittest.TestCase):
    def setUp(self):
        live=json.loads(MAP.read_bytes())["M248"]
        self.old={"M248":story.original(live,"M248")}
        self.now=deepcopy(self.old)
        story.stage(self.now)
        self.assertEqual(self.now["M248"],live)

    def test_inverse(self):
        second=deepcopy(self.now)
        story.stage(second)
        self.assertEqual(second,self.now)
        self.assertEqual(story.original(self.now["M248"],"M248"),self.old["M248"])
        for n,a,b in ((4,28,9),(5,17,2)):
            v=branch(second,n)
            self.assertEqual(str(v).count(story.VISIT),a)
            self.assertEqual(str(v).count(story.CHASE),b)
            self.assertEqual(v[0]["lvar"],"G487" if n==4 else "G602")
            j=next(i for i,c in enumerate(v) if c.get("text","").startswith("Each time O-Tamai"))
            self.assertEqual(v[j-1]["code"],story.VISIT+'"end");')
            self.assertEqual(v[j:],branch(self.old,n)[14 if n==4 else 13:])
            self.assertEqual([c for c in flatten(v) if c["cmd"]=="cmd_showmsg"],
                [c for c in flatten(branch(self.old,n)) if c["cmd"]=="cmd_showmsg"])

    def test_routes(self):
        for n,other in ((4,"P104"),(5,"P103")):
            v=branch(self.now,n)
            for prior,host,member,road in itertools.product((0,1),(0,1),(0,1),range(3)):
                for first,last in itertools.product((0,1),repeat=2):
                    choices=[road,first,last]
                    state={"G1237":prior,"G1238":prior,"G469":host,"G482":n==5 and road==1,
                           "G483":n==5 and road==2}
                    cues=[];fights=[];reads=[]
                    def walk(seq):
                        for c in seq:
                            cmd=c["cmd"]
                            if cmd=="cmd_compute":state[c["lvar"]]=c["rvar"]
                            if cmd=="cmd_script":
                                text=c["code"]
                                if text.startswith("W = "):
                                    self.assertIn(other,text)
                                    reads.append(other)
                                    state["W"]=member
                                else:
                                    self.assertTrue(text.startswith((story.VISIT,story.CHASE)))
                                    cues.append(text.split('"')[1])
                            if cmd=="cmd_choices":walk(c["cmdblocks"][choices.pop(0)])
                            if cmd=="cmd_if":
                                passed=all(state.get(r["lvar"],False)==r["rvar"] for r in c["reqs"])
                                if passed or len(c["cmdblocks"])>1:
                                    walk(c["cmdblocks"][int(not passed)])
                            if cmd=="cmd_battle1":fights.append(c["gid"])
                    walk(v[:next(i for i,c in enumerate(v) if c.get("lvar")=="G484")])
                    self.assertEqual(fights,[79 if n==5 else 54+2*host+int(road==1 and not prior)])
                    self.assertEqual(reads,[other]*(1 if n==4 else 2))
                    self.assertEqual(cues[-1],"end")
                    self.assertEqual(cues.count("child"),int(n==5 or member))
                    self.assertEqual("chooses" in cues,n==4 and prior)
                    if n==4 and road==2 and not prior:
                        self.assertEqual(choices,[])
                        self.assertIn(("tiles","screens")[first],cues)
                        self.assertIn(("stair","vault")[last],cues)
                    if n==5:
                        self.assertEqual(len(choices),3)
                        self.assertIn("rebuke" if member else "priest",cues)
                        self.assertIn("pursuit" if road==2 and prior else
                                      "recalled" if road==1 and prior else "lend",cues)

    def test_oni(self):
        import borrowed_body_assets as asset
        import numpy as np
        parts=asset.motion("native_foe/EP134")
        i=next(i for i,b in enumerate(parts) if b["name"]=="arm1")
        for f in range(29,48):
            p=asset.prowl(parts,f)
            tip=np.array((15.2031,33.0186,-40.8154,1.))
            tip=tip@np.linalg.inv(parts[i]["bind"])@asset.local_matrix(p[i])
            self.assertLess(np.linalg.norm(tip[:3]-[.5,.15,-44.]),.001)


def launch(label,case,*,observers=(),return_steps=()):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    assert case in CHASERS+BIND+TRUCE
    ph=case in PHOENIX
    flags=["G442","G444","G446","G456","G464","G468","G470","G1162=1"]
    if ph:
        flags+=["G585","G598","G600","G601","G1661","G1662=104"]
        if case=="memory":flags+=["G1237","G482"]
        if case=="pursuit":flags+=["G1237","G483"]
    else:
        flags+=["G441","G467","G474","G479","G1662=103"]
        if case=="forced":flags+=["G1238","G481"]
    if case in PRISON:flags.append("G469")
    positions={"tiles":"2,0,0","stairs":"2,1,0","tilevault":"2,0,1","screenrail":"2,1,1","cut":"2,0,0"}
    choice=positions.get(case,"1" if case in TRUCE else "0")
    setup=[CHASE_SCRIPT] if case in CHASERS else []
    arrival="warp M248 22 "+("13" if ph else "12")
    dest="M253" if ph else "M242"
    # The full reunion takes eight actions per round even when only two
    # Travelers have equipment that can break this guard.
    budget=382000 if case=="eight" else 176000
    # The first observer reads the inventory at each stop. The optional
    # embassy watcher only needs installing once, before the first arrival.
    stops=[SCRIPT,*observers[:1]]
    commands=["wait 2774",*setup,*stops,*observers[1:],arrival,f"until G484 {budget}",
              f"untilmap {dest} 155000","wait 3868",*stops,*return_steps,arrival,"wait 5214",*stops]
    tag=f"body_{label}_{case}"
    _,late=playbot._launch(tag,"M903",27,22,commands,lead="P104" if ph else "P103",
        lv="54",vars_=",".join(flags),choice=choice,hidden=True,laptop=True,fast=True,quiet=True,
        secs=budget//1000+206,extra=[tag,"clock 22","clockspeed 0","encinc 0"])
    assert not late


def check(label,case):
    tag=f"body_{label}_{case}"
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|Exception in thread|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable|Script Compile Error",log)
    ph=case in PHOENIX
    guest=case in ("host","tiles","phoenix","pursuit")
    near=guest or case=="eight"
    rows=re.findall(r"^\[HALL\] (M\d+) G(\d+) F(\d) T(\S+)$",log,re.M)
    assert len(rows)==3 and all(s[2]=="1" for s in rows),rows
    team=rows[0][-1]
    lead="P104" if ph else "P103"
    guestid="P103" if ph else "P104"
    if case=="eight":
        assert set(team.split(","))=={f"P{i}" for i in range(100,108)} and len(team.split(","))==8
    else:
        assert team==lead+(","+guestid if guest else ""),rows
    end=team if not guest else lead
    route="100" if case in BIND else "010" if case in TRUCE else "001"
    won=route+("1001" if ph else "1110")
    assert rows[1:]==[("M253" if ph else "M242",won,"1",end),("M248",won,"1",end)],rows
    assert log.count("crossover: "+guestid+" leaves")==int(guest)
    if case in ("phoenix","pursuit"):
        assert re.findall(r"^\[SILENCE\] (M\d+) G(\d)$",log,re.M)==[
            ("M903","1"),("M836","1"),("M253","0"),("M248","0")]
    fights=re.findall(r"^\[HALL-FIGHT\] (M\d+) G(\d+) E(\S+) T(\S+)$",log,re.M)
    leader="E399" if ph else "E360" if case in PRISON else "E358"
    assert fights==[("M834" if not ph and case in TRUCE else "M836",
        route+("0001" if ph else "0010"),leader+",E359",team)],fights
    bindings=re.findall(r"^\[HALL-JADE\] (M\d+) C(\d) T(\S+)$",log,re.M)
    assert bindings==[(fights[0][0],str(i),team) for i in range(1,4)],bindings
    assert re.findall(r"\[RT\] jade (?:fastening (\d)|chain (\d)/3) on O-Tamai",log)==[
        pair for i in "123" for pair in ((i,""),("",i))]
    for i in range(1,4):
        assert (folder/f"{tag}_chain{i}.png").stat().st_size>4096
    for phrase in ("Everyone gathers:", "O-Tamai rises in a borrowed body", "Each time O-Tamai's guard breaks"):
        assert log.count(phrase)==1,phrase
    assert log.count("That's why I won't let you make anyone pay it again.")==int(ph or near)
    marks=["north","answer" if near else "consult"] if ph else ["hall","question","whisper","borrow","curse","three"]
    if case=="forced":marks+=["chooses"]
    if case in BIND:
        marks+=["lend"]
        if not ph and case in PRISON:marks+=["release"]
    elif case in TRUCE:
        marks+=["recalled"] if ph else ["truce","offer","no","clean","lash"]
    marks+=["rise","lions","war",("rebuke" if near else "priest") if ph else "take"]
    if ph or near:marks+=["child","cost","again"]
    expected=[k+str(ms) for k in marks for ms in MARKS[k]]
    if case=="stop":expected=expected[:expected.index("rise2145")+1]
    shots=re.findall(r"^\[HALL-SHOT\] (\w+) D(\d) G(\d+) H(\d) C(\d+) J(\d) B(\d) S(\d) A(\S+) T(\S+)$",log,re.M)
    assert [s[0] for s in shots]==expected,[s[0] for s in shots]
    assert re.findall(r"^\[HALL-OUT\] V0 P0 L0 T(\S+)$",log,re.M)==[team]*(2 if case in CHASERS else 3)
    for shot,eid,g,own,chain,iron,peace,shadow,actors,t in shots:
        names=set(actors.split(","))
        key=re.sub(r"\d+$","",shot)
        fighting=key in ("rise","lions","war","take","rebuke","priest","child","cost","again")
        duel=key in ("truce","offer","no","clean","lash","recalled")
        assert {"court","lord","prince","escort","ijako"}<=names,names
        assert names & {"phoenixGuard","lionGuard"}=={"phoenixGuard" if case in PRISON else "lionGuard"}
        assert ("lion" in names)==(not ph or near or duel),shot
        assert ("phoenix" in names)==(ph or near),shot
        assert ("brother" in names)!=fighting and ("crane" in names)==duel,shot
        assert ("oni" in names)==(fighting and shot!="rise410"),shot
        assert (chain,own,t,eid)==("11","1",team,"5" if ph else "4"),shot
        assert (iron,peace,shadow)==tuple(str(int(x)) for x in
            (not fighting and case in PRISON,duel,fighting)),shot
        assert (folder/(tag+"_"+shot+".png")).stat().st_size>4096
    if case in CHASERS:
        from test_outrun_shadow import verify_chase
        verify_chase(tag)
    print(tag,len(shots),fights[0],rows[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            check(sys.argv[2],case)
    else:unittest.main()
