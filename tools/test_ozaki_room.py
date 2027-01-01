"""Ozaki's room. Inspect either discovery and keep the old negative routes.

python tools/test_ozaki_room.py --engine LABEL dinner duel first loss borrowed leave cut
Use --verify with the same arguments to inspect the archived visits.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import sleeve_clues as scene

ROOT=Path(__file__).resolve().parents[1]
MAP=ROOT/"_tools/rpgcobo-tool/project/data/map.json"
OUT=ROOT/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
CASES=("dinner","duel","first","loss","borrowed","leave","cut")
BANK="native_environment/ozaki_search"


def calls(block):
    return [c["code"] for c in block if c.get("code","").startswith(scene.ROOM)]


class RoomTests(unittest.TestCase):
    def test_order_and_script(self):
        from pack_voices import key
        room=json.loads(MAP.read_bytes())["M245"]
        src=scene.original(room,"M245")
        trial={"M245":deepcopy(src)}
        scene.stage(trial)
        once=deepcopy(trial)
        scene.stage(trial)
        self.assertEqual(trial,once)
        self.assertEqual(scene.original(trial["M245"],"M245"),src)
        old,new=[r["event"]["#7#"]["page"] for r in (src,trial["M245"])]
        self.assertEqual(old[1:],new[1:])
        d,e,no=new[0]["cmdblock"][1]["cmdblocks"]
        self.assertEqual(no,[])
        self.assertEqual(d[3]["gid"],50)
        self.assertEqual(d[5]["lvar"],"G460")
        for i,slot in ((2,None),(4,-1)):
            a,b=d[i]["cmdblocks"][0]
            self.assertEqual((a["playerid"],a["slot"],b["lvar"],b["rvar"]),("P132",slot,"G609",i==2))
        win,loss=d[-1]["cmdblocks"]
        raw,meal=old[0]["cmdblock"][1]["cmdblocks"][:2]
        self.assertEqual(d[:-1],raw[:-1])
        self.assertEqual(loss,raw[-1]["cmdblocks"][1])
        self.assertEqual([c["time"] for c in e[:4]],[1200,1200,1600,1800])
        self.assertEqual(e[-1],{"cmd":"cmd_screenfxoff","sfxbits":7,"time":900})
        for block,base,at,labels in ((win,raw[-1]["cmdblocks"][0],2,("order","accuse","end")),
                                     (e,meal,4,("screen","chest","think","end"))):
            self.assertEqual(calls(block),[scene.ROOM+'"'+k+'");' for k in labels])
            self.assertEqual([c for c in block if not calls([c])],base)
            self.assertEqual(block[:at],base[:at])
            self.assertEqual(block[at:at+2*len(labels):2],[c for c in block if calls([c])])
            guard=block[at+2*len(labels)-1]
            self.assertEqual(guard["reqs"],[{"lvar":"G450","op":"==","rvar":False}])
            clue=guard["cmdblocks"][0]
            self.assertEqual([(m["lvar"],m["op"],m["rvar"]) for m in clue[:2]],[("G450","=",True),("G453","+=",1)])
            self.assertEqual(clue[3]["reqs"],[{"lvar":"G453","op":"==","rvar":2},{"lvar":"G454","op":"==","rvar":False}])
        voice=lambda b:[key(c.get("name",""),c["text"]) for c in b if "text" in c]
        self.assertEqual(voice(new[0]["cmdblock"])+voice(d)+voice(win)+voice(loss)+voice(e)+voice(new[1]["cmdblock"]),
            "982814937 943807184 -1054438527 -2030685752 -1239706464 1659259018 -2084011121 -1945959654 138119371 -1250930512 -1656012675".split())

    def test_hands_and_feet_on_packed_motion(self):
        import numpy as np
        import human_fit as fit
        import ozaki_room_assets as a
        data,errors=a.movement()
        self.assertEqual(fit.read("resource/"+BANK+".mot"),data)
        self.assertLess(max(errors)[0],.0002)
        shoes=fit.mesh(fit.person("trav_shizue",runtime=True)[1]["path"])[0]
        use=shoes.points[:,1]<3.
        soles=shoes.points[use],shoes.weights()[use],shoes.bones
        scale=a.rig()[2]
        for f in range(a.LAST+1):
            pose=fit.frame(BANK,f)
            floor=fit.skin(*soles,pose)[:,1].min()*scale[1]+a.BASE-1.
            self.assertTrue(0.<floor<.001,(f,floor))
            if f not in a.SLIDE and f not in a.LIFT:continue
            # NativeChara yaw +pi/2 maps forward to +Z and lateral to -X.
            p=fit.skin(*a.hand_vertices(),pose)*scale*[1.,1.,-1.]
            if f in a.SLIDE:
                off=[a.SCREEN-.042-a.PLAYER[1],1.845-a.BASE,a.panel_x(f)+.055-a.PLAYER[0]]
                close=p[(abs(p[:,2]-off[2])<.028)&(abs(p[:,1]-off[1])<.0795)]
                gap=off[0]-close[:,0].max()
            else:
                off=a.pull(f)-[a.OPEN[1],a.BASE,a.OPEN[0]]
                close=p[(-.062<p[:,2]-off[2])&(p[:,2]-off[2]<.061)]
                gap=np.linalg.norm(close[:,:2]-off[:2],axis=1).min()-a.HANDLE
            self.assertTrue(0.<gap<.001,(f,gap))


def launch(label,case):
    import playbot
    tag="oztest_"+label+"_"+case
    flags=["G442","G443","G444","G446","G1162=1"]
    if case in ("dinner","duel"):flags+=["G451","G453=1"]
    if case=="borrowed":flags.append("G608")
    choice="0" if case in ("duel","loss","borrowed") else "2" if case=="leave" else "1"
    party="P104" if case=="dinner" else "P132" if case=="borrowed" else ""
    warp="warp M245 30 12.9"
    attempt=["face 30 15","wait 692",TRACE,"hold z 119"]
    steps=["wait 3381",TRACE,warp,"wait 3755",*attempt]
    if case=="leave":steps+=["wait 4131",TRACE]
    elif case=="loss":steps+=["until G460 102000","untilmap M245 54000","wait 2120",TRACE]
    else:
        steps+=["until G450 104000","untilmap M245 58000","wait 2120",TRACE,
                "warp M903 27 22","wait 1947",warp,"wait 3334",*attempt,"wait 3106",TRACE]
    lv="70" if case in ("duel","borrowed") else "1" if case=="loss" else "37"
    _,late=playbot._launch(tag,"M903",27,22,steps,lead="P103",lv=lv,party=party,
        vars_=",".join(flags),choice=choice,hidden=True,laptop=True,fast=True,quiet=True,
        secs=242,extra=[tag,"clock 13","clockspeed 0","encinc 0"])
    assert not late


def check_wrist(log,shots):
    """Compare the delivered pose to the actual transformed native hand."""
    import human_fit as fit
    import ozaki_room_assets as a
    import numpy as np
    frames={row[0]:float(row[7]) for row in shots}
    arms=re.findall(r"^\[COFFER-ARM\] (\S+) W(\S+) L(\S+) R(\S+) Y(\S+) C(\S+)$",log,re.M)
    assert [row[0] for row in arms]==list(frames)
    for name,*vectors in arms:
        wrist,x,z,y,c=[np.fromstring(i,sep=",") for i in vectors]
        mat=(np.stack([x,y,z])-c)/20
        if not name.startswith("accuse"):
            np.testing.assert_allclose(mat,np.diag(a.rig()[2])@np.array(
                [[0,0,1],[0,1,0],[-1,0,0]]),atol=1.e-7)
        f=frames[name]
        hand=lambda i:fit.frame(BANK,i)["handN"][3,:3]@mat+c
        p=hand(int(f))*(1.-f%1)+hand(min(a.LAST,int(f)+1))*(f%1)
        assert np.linalg.norm(p-wrist)<.001,(name,wrist,p)


def check_visible(path,kind):
    """A visible flag alone cannot detect the plaster wall between camera and cast."""
    from PIL import Image
    import numpy as np
    with Image.open(path) as image:
        r,g,b=np.asarray(image.convert("RGB"),dtype=float).transpose(2,0,1)
    # Haruki's red robe and Shizue's gold armour exchange sides at the exit.
    robe=(r>44.)&(g<.39*r)&(b<.39*r)
    gold=(r>52.)&(g>.42*r)&(g<.8*r)&(b<.24*r)
    left,right=(robe,gold) if kind=="wake" else (gold,robe)
    h,w=r.shape
    for mask,x1,x2 in ((left,.225,.5),(right,.505,.717)):
        area=mask[int(.305*h):int(.83*h),int(x1*w):int(x2*w)]
        assert area.mean()>.013,(path,area.mean())


def check(label,case):
    import math
    import ozaki_room_assets as a
    tag="oztest_"+label+"_"+case
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|Exception in thread|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable",log)
    team=re.search(r"^\[COFFER-ENTER\] T(\S+)",log,re.M)[1]
    assert team=={"dinner":"P103,P104","borrowed":"P103,P132"}.get(case,"P103"),team
    report=case in ("dinner","duel")
    success=case not in ("loss","leave")
    battle=case in ("duel","borrowed","loss")
    dinner=success and not battle
    prior=int(report)
    before="0000",str(prior),"1","0",team
    after=f"{int(success)}{int(battle)}0{prior}",str(prior+int(success)),"1","0",team
    states=re.findall(r"^\[COFFER-STATE\] M245 D(-?\d+) G(\d+) N(\d+) F(\d) B(\d) T(\S+)$",log,re.M)
    assert len(states)==(4 if success else 2) and states[0]==("7",*before),states
    assert all(s[1:]==after for s in states[1:]),states
    assert not success or states[2][0]=="7",states
    duels=re.findall(r"^\[COFFER-DUEL\] (\S+) T(\S+) Y(\d)$",log,re.M)
    assert len(duels)==int(battle),duels
    if battle:assert duels[0][1:]==("P103",str(int(case=="borrowed"))),duels
    for text,want in (("My room is my room",1),("Then I'll be a clerk.",battle and success),
                      ("In Ozaki's room: a looted statue",battle and success),
                      ("Dinner. Ozaki's room stands empty",dinner),("In a chest: a looted statue",dinner),
                      ("Peace makes clerks. Go and clerk.",case=="loss"),
                      ("A clue: Ozaki's looted statue",success),("You'll regret this, cousin",success),
                      ("Scouts ride in through the gate.",report),("Crane banners. Three ri.",report),
                      ("[COFFER-EXIT] V0 P0 T"+team,success)):
        assert log.count(text)==int(want),(text,want)
    if dinner:assert re.findall(r"\[COFFER-BLACK\] B(\d)",log)==["1","0"]
    if case=="cut":assert "[COFFER-CUT] H1 B0 O0" in log
    if case=="loss":assert log.count("[COFFER-INJURED] P103 H1")==1
    shots=re.findall(r"^\[COFFER\] (\w+) P(\d+) H(\d) O(\d) G(\d+) N(\d+) B(\d) F(\S+) A(\S+) T(\S+)$",log,re.M)
    screen=[f"screen{i}" for i in (535,1262,1815,2481,3132)]
    opening=[("order" if battle else "chest")+str(i) for i in (546,1176,1624,2117,2661,3811)]
    expect=[] if not success else (opening+["accuse430","accuse1447"] if battle else
        screen+opening[:3] if case=="cut" else screen+opening+["think510","think1632"])
    assert [s[0] for s in shots]==expect,shots
    check_wrist(log,shots)
    for k,p,h,o,g,n,b,f,pos,t in shots:
        assert (p,h,o,g,n,b,t)==("2","1",str(int(battle)),f"0{int(battle)}0",str(prior),"0",team),(k,p,h,o,g,n,b,t)
        assert (folder/(tag+"_"+k+".png")).stat().st_size>4096
        f=float(f)
        handle=(a.panel_x(f)+.055,1.845,a.SCREEN-.042) if k in screen else a.pull(f)[::-1]
        assert math.dist(list(map(float,pos.split(","))),handle)<.0001,(k,f,pos,handle)
    door=re.findall(r"^\[COFFER-SCOUTS\] (\w+) B(\d) N(\d+) V(\d+) L(\S+) F(\S+) A(\S+)$",log,re.M)
    assert [m[0] for m in door]==(["wake","sill"] if report else []),door
    for k,b,n,v,l,h,a in door:
        assert (b,n,v)==("0","2","11" if dinner else "10"),door
        lion,fire=(list(map(float,val.split(","))) for val in (l,h))
        for x,y,z in [lion,fire] if dinner else [lion]:
            assert 0<=y-1.<.002 and (14.6<x<15.5 if k=="wake" else 3.74<x<4.1),door
        if k=="wake":assert float(a)==-132.,door
        if dinner:
            assert math.dist(lion,fire)>.62,door
            check_visible(folder/(tag+"_"+k+".png"),k)
        assert (folder/(tag+"_"+k+".png")).stat().st_size>4096
    print(tag,len(shots),states[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        label=sys.argv[2]
        assert re.fullmatch("[a-z0-9]+",label)
        for case in sys.argv[3:]:
            assert case in CASES
            if sys.argv[1]=="--engine":launch(label,case)
            check(label,case)
    else:unittest.main()
