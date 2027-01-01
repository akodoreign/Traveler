"""M241 #3. Never suppress the original warning or write a new permission."""
from pathlib import Path
from copy import deepcopy
import json
import re
import sys
import unittest
import uuid

import numpy as np
import hiruto_gate_assets as art
import human_fit as fit
import shrine_gate

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"_tools/rpgcobo-tool/project"
OUT=ROOT/"_art/preview/bot"
SCRIPT="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
SAVE="evalf "+str(Path(__file__).with_name("test_treaty_wicket.sk").resolve())
LINE="The east gate: the road to the Phoenix lands. Lord Hiruto's orders: nobody leaves until this is settled."
CASES=("blocked","arrival","old","reload","eight","lion","phoenix","both")
GUARD="side_lionsergeant"
SCALE=.01125*np.array(fit.table("native_chara/roster.json")[GUARD]["proportions"])


class EastGate(unittest.TestCase):
    def test_warning_and_permissions(self):
        live=json.loads((PROJECT/"data/map.json").read_bytes())["M241"]
        base=shrine_gate.original(live,"M241")
        rooms={"M241":deepcopy(base)}
        for i in range(2):
            shrine_gate.stage(rooms)
            self.assertEqual(shrine_gate.original(rooms["M241"],"M241"),base)
            if i:self.assertEqual(rooms["M241"],once)
            once=deepcopy(rooms["M241"])
        event=once["event"]["#3#"]
        self.assertEqual(event["pos"],[122,4,19,2])
        self.assertEqual(event["page"][0]["trigger"],5)
        halt,warning,step,end=shrine_gate.body(once,3)
        self.assertEqual(warning["text"],LINE)
        self.assertEqual([warning,step],shrine_gate.body(base,3))
        self.assertEqual(step["pos"],[-2.,0])
        self.assertEqual((halt["code"],end["code"]),tuple(shrine_gate.GUARD+'"'+k+'");' for k in ("halt","end")))
        self.assertEqual(event["page"][1:],base["event"]["#3#"]["page"][1:])
        for i,name in enumerate(("G467","G585"),1):
            self.assertEqual(event["page"][i]["reqs"],[dict(lvar=name,op="==",rvar=True)])
            self.assertEqual(event["page"][i]["cmdblock"],[])

    def test_packing(self):
        for name,raw in art.assets():
            self.assertEqual(fit.read("resource/native_environment/"+name),raw,name)

    def test_paving_and_rope(self):
        g=fit.mesh("native_environment/m241_rs1_ground")[0].points
        lane=g[(abs(g[:,0]-61.5)<1.5)&(abs(g[:,2]-9.5)<1.3)]
        self.assertGreater(len(lane),40)
        np.testing.assert_allclose(lane[:,1],2.,atol=.0001)
        posts=fit.mesh("native_environment/hiruto_barrier")[0].points/32.+[61.,2.,9.5]
        for p in art.POSTS:
            near=np.linalg.norm(posts[:,::2]-p,axis=1)
            self.assertAlmostEqual(posts[near<.09,1].min(),2.,places=4)
        self.assertAlmostEqual(art.line(.5)[1],art.HEIGHT-.013)
        self.assertGreater(abs(art.POSTS[0][0]-art.POSTS[1][0]),.48)
        # Leave room for a traveler loaded at the very center of the trigger.
        self.assertGreater(np.linalg.norm(posts[:,::2]-[61.,9.5],axis=1).min(),.30)
        # The actual lane has two children passing between the posts and
        # sentry, and a visitor arriving and leaving from the southwest.
        street=json.loads((PROJECT/"plugin/rokugan/townlife/M241.json").read_bytes())
        for person in street["folk"]:
            def path(start,steps,end):
                route=[start,*steps,end]
                for p,q in zip(route,route[1:]):
                    a=np.array(p[:2])
                    b=np.array(q[:2])-a
                    if max(a[0],q[0])<60. or min(a[0],q[0])>63.:continue
                    for post in np.linspace(*art.POSTS,11):
                        v=post-a
                        d=v-b*np.clip(v@b/max(1e-10,b@b),0.,1.)
                        self.assertGreater(np.linalg.norm(d),.245,(person["name"],p,q))
            loops=person["loops"]
            for ring in loops:
                for a,b in zip(ring,ring[1:]+ring[:1]):
                    path(a["p"],a.get("w",[]),b["p"])
            for link,steps in person.get("links",{}).items():
                i,j=map(int,link.split(">"))
                path(loops[i][0]["p"],steps,loops[j][0]["p"])

    def test_palm_and_footing(self):
        east=61.+fit.mesh("native_environment/hiruto_barrier")[0].points[:,0].max()/32.
        for model in ("native_human/"+GUARD,"native_tailoring/A135"):
            obj=fit.mesh(model)[0]
            w=obj.weights()
            for i in range(81):
                m=fit.frame(art.MOTION,i)
                body=fit.skin(obj.points,w,obj.bones,m)*SCALE
                gap=body[:,1].min()+.001
                self.assertGreater(gap,0.,(model,i))
                if "tailoring" in model:self.assertLess(gap,.001)
                # Compare all dressed vertices, including the reaching palm,
                # against the easternmost edge of the post or rope.
                x=62.21+body[:,0]*np.sin(-1.866)-body[:,2]*np.cos(-1.866)
                self.assertGreater(x.min()-east,.218)
                if 31<=i<=47:
                    digit=m["middleF3"][3,:3]*SCALE
                    wrist=m["handF"][3,:3]*SCALE
                    self.assertGreater((digit-wrist)[1],.084)
                    self.assertGreater(wrist[1],1.02)


def run(label,case):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label) and case in CASES
    tag=f"cord_{label}_{case}"
    ph=case in ("phoenix","both")
    flags=["G1162=1","G442","G444"]
    if ph:flags+=["G585","G598","G1662=104"]
    else:flags+=["G441","G1662=103"]
    if case in ("both","lion"):flags+=["G467","G468"]
    commands=["wait 3227",SCRIPT,"warp M241 120.50 19","wait 3464"]
    args=[tag,"clockspeed 0","encinc 0"]
    slot=None
    if case=="arrival":commands[2]="warp M241 122 19"
    if case=="blocked":
        commands[2]="warp M241 114 19"
        commands+=["shot "+tag+"_lane","wait 1300","shot "+tag+"_still",
                   "goto 118 19 5208","wait 708","shot "+tag+"_near",
                   "goto 120.6 19 3894","wait 853"]
    if case=="reload":
        flags=["G000"]
        data=(OUT/f"cord_{label}_old"/"state.bin").read_bytes()
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{i:03d}.bin" for i in range(90,97) if not (folder/f"save{i:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:])
        commands=["untilmap M241 20900","wait 2868",SCRIPT]
    else:args+=["clock 13"]
    if case=="old":
        tmp=Path("tmp")/("east_"+uuid.uuid4().hex+".bin")
        args.append("wicketsave "+tmp.as_posix()+" 1")
        commands.extend([SCRIPT,SAVE])
    else:
        if case in ("blocked","reload","eight"):
            commands+=["wait 749","shot "+tag+"_before","hold right 680"]
        if case in ("blocked","reload","eight","arrival"):
            commands+=["wait 4213","untilmap M241 17000","wait 886",SCRIPT,"shot "+tag+"_after"]
        if case in ("blocked","eight","arrival"):
            commands+=["warp M903 27 22","wait 2907","warp M241 120.50 19","wait 2860",SCRIPT]
        if case in ("lion","phoenix","both"):commands+=[SCRIPT,"shot "+tag+"_open"]
        if case in ("blocked","eight","lion","phoenix","both"):
            commands+=["goto 145 19 19200","hold right 2380","untilmap M250 25000","wait 2350",SCRIPT]
    if slot:
        with slot.open("xb") as f:f.write(data)
    try:
        _,late=playbot._launch(tag,"M903",27,22,commands,lead="P104" if ph else "P103",
            lv="55",vars_=",".join(flags),quiet=True,fast=True,laptop=True,
            hidden=True,secs=121,extra=args)
        assert not late
        if case=="old":
            packet=Path(playbot.TOOL)/tmp
            data=packet.read_bytes()
            assert len(data)>1024
            (OUT/tag/"state.bin").write_bytes(data)
            packet.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==data
            slot.unlink()


def visible_sentry(path,left,right):
    # The dark brown armor is distinct from the paving and the grass.
    # The near-transparent silhouette on the first rehearsal had <20 pixels.
    from PIL import Image
    with Image.open(path) as im:
        assert im.size==(960,540),im.size
        r,g,b=np.asarray(im.convert("RGB").crop((left,225,right,293)),int).T
    coat=(r<95)&(g<68)&(b<65)&(r*9>10*g)
    assert coat.sum()>80 and (coat.sum(axis=0)>=2).sum()>21,path


def check(label,case):
    tag=f"cord_{label}_{case}"
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and "EventRunner ERROR" not in log and "NOT reached" not in log
    state=[row.split()[1:] for row in log.splitlines() if row.startswith("[CORD] ")]
    assert state and all(row[3]=="P1" for row in state),state
    team=state[0][-1]
    assert len(team.split(","))==(8 if case=="eight" else 1),team
    assert all(row[-1]==team for row in state)
    blocked=case in ("blocked","arrival","reload","eight")
    assert log.count(LINE)==int(blocked),case
    rows=[row.split()[1:] for row in log.splitlines() if row.startswith("[CORD-SHOT] ")]
    assert [row[0] for row in rows]==(["halt473","halt1101","back240","back672"] if blocked else []),rows
    for k,g,d,shown,x,z,f,h,t in rows:
        assert (g,d,shown,t)==("G00","D1","V111",team)
        assert (folder/(tag+"_"+k+".png")).stat().st_size>4096
        if k=="halt1101":
            assert float(f[1:])>32 and np.fromstring(h[1:],sep=",")[1]>3.
    if blocked:
        dx=float(rows[0][4][1:])-float(rows[-1][4][1:])
        assert .8<dx<2.1,dx
    if case=="blocked":
        for key,x1,x2 in (("still",651,681),("near",651,681),("before",632,673)):
            visible_sentry(folder/f"{tag}_{key}.png",x1,x2)
    if case=="reload":
        assert "[CORD-LOAD] 5" in log
        visible_sentry(folder/f"{tag}_before.png",537,573)
    flags={"blocked":"10","lion":"10","eight":"01","phoenix":"01","both":"11"}
    if case in ("eight","blocked"):
        assert [r[0] for r in state]==["state","lift","state"]
        assert state[0][1:3]==["G00","V11"]
        assert state[1][4:6]==state[0][4:6]
    if case in flags:
        marked="G"+flags[case]
        assert all(r[1:3]==[marked,"V00"] for r in state[int(blocked):]),state
        assert f"[CORD-ROOM] M250 {marked} {team}" in log
    else:
        assert all(r[1:3]==["G00","V11"] for r in state)
        if case=="old":assert (folder/"state.bin").stat().st_size>1024
        if case=="reload":assert abs(float(state[0][4][1:])-60.25)<.15
        if case=="arrival":assert len(state)==2
    print(tag,len(rows),"gate samples",state,flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":run(sys.argv[2],case)
            check(sys.argv[2],case)
    else:unittest.main()
