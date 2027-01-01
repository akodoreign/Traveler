"""Live Quick throw outcome tests, with the full match left on its original branch."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import human_fit as h
import quick_throw as scene
import quick_throw_assets as art

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
PROBE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
EIGHT="P106,P101,P107,P102,P103,P104,P105,P100"
# Room, Check, lead approach, target, and expected contract (in the event of success).
CASES={
    "archer": ("M101",40,"52 14","52 16",1,3),
    "fish": ("M103",28,"53.6 15","56 15",5,2),
    "bead": ("M103",8,"48 24","48 26",0,0),
    "timber": ("M141",20,"66 35","66 37",3,3),
    "guard": ("M141",21,"88 35","88 37",6,2),
    "hammer": ("M151",14,"66 35","66 37",3,3),
    "ice": ("M151",15,"88 35","88 37",6,2),
    "scout": ("M172",11,"68 20","70 20",8,3),
    "sapper": ("M500",26,"66 26.1","66 28",10,2),
    "ring": ("M535",10,"52 12","52 14",0,0),
    "twin": ("M535",87,"52 12","52 14",0,0),
}
for other,base in {"cut":"fish","away":"timber","leave":"guard","stale":"bead",
                   "loss":"bead","friend":"ring","filed":"ring","replace":"archer"}.items():
    CASES[other]=CASES[base]
FORCE={"cut":"win","loss":"loss","friend":"win","filed":"loss","replace":"win",
       "guard":"loss","hammer":"win","ice":"win","timber":"loss","bead":"win","twin":"win"}


def team(case):
    if case in ("ice","scout"):return EIGHT
    if case=="twin":return "P100,P120,P123"
    if case=="away":return "P104"
    return "P100"


def launch(tag,case):
    import playbot
    mid,id,here,there,_,_=CASES[case]
    crew=team(case).split(",")
    flags="G100,G101,G102,G1230,G1450,G272,G060=5,G061="+("0" if case=="stale" else "4")
    if case in ("ice","scout"):flags+=",G1363"
    if case=="replace":flags+=",G293=5,G294=1"
    choice=3 if case=="leave" else 1 if mid=="M535" else 2
    steps=["wait 2166",PROBE,"warp "+mid+" "+here,"wait 6941","face "+there,"wait 1187",
           "pos","hold z 204","wait 8217","untilmap "+mid+" 42000","wait 1033",PROBE,"shot "+tag+"_settled"]
    extra=[tag,"clock 13.0","encinc 0"]
    if case in FORCE:extra.append("result"+FORCE[case])
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=crew[0],party=",".join(crew[1:]),lv="28",
            choice=str(choice),vars_=flags,laptop=True,fast=True,hidden=True,quiet=True,secs=76,extra=extra)
    assert not late


class QuickThrowChecks(unittest.TestCase):
    def test_results(self):
        maps=json.loads((h.PROJECT/"data/map.json").read_bytes())
        for mid in (*scene.TARGETS,"M104"):
            original=scene.original(maps[mid],mid)
            self.assertNotIn("::Rokugan.quickThrow(",str(original))
            world={mid:deepcopy(original)}
            expected=6*len(scene.TARGETS.get(mid,{}))
            self.assertEqual(str(maps[mid]).count("::Rokugan.quickThrow("),expected)
            for _ in range(2):
                scene.stage(world)
                self.assertEqual(world[mid],maps[mid])
            for n in scene.TARGETS.get(mid,{}):
                block=lambda r:r["event"][f"#{n}#"]["page"][0]["cmdblock"]
                (before,j),=scene.menu_rows(block(original))
                (after,i),=scene.menu_rows(block(maps[mid]))
                self.assertEqual(i,j)
                for k,a in enumerate(before["cmdblocks"]):
                    if k!=i:self.assertEqual(a,after["cmdblocks"][k])
                def outcome(menu):
                    arm=menu["cmdblocks"][i]
                    return arm[0]["cmdblocks"][1] if mid=="M103" and n==8 else arm
                raw=outcome(before)
                live=outcome(after)
                self.assertEqual(raw[:-1],live[:-1])
                for base,row in zip(raw[-1]["cmdblocks"],live[-1]["cmdblocks"],strict=True):
                    self.assertEqual([row[1],*row[4:]],base)
                    self.assertEqual(row[2:4],[scene.cue("recover"),scene.cue("end")])
        self.assertEqual(sum(map(len,scene.TARGETS.values())),11)

    def test_boot_placement(self):
        # The hem on the long robes reaches ground at the deepest part
        # of the crouch. Both legs must still support the actor.
        for j,(who,other,kind) in enumerate(art.layout()):
            if kind not in ("taker","wall") or (not who and other!=1):continue
            name=(art.SCOUT,*art.FOES)[who]
            cloth=h.mesh(h.game_person(name)[1]["path"])[0]
            sole=cloth.points[:,1]<3.
            w=cloth.weights()[sole]
            for f in range(50):
                frame=h.frame(art.NEW,j*art.COUNT+f)
                y=h.skin(cloth.points[sole],w,cloth.bones,frame)[:,1]*art.scale(who)[1]
                self.assertTrue(-.0001<y.min()<.001,(name,f,y.min()))

    def test_contact(self):
        from functools import lru_cache
        from types import SimpleNamespace
        from shrine_discovery_assets import cloth_front
        @lru_cache(None)
        def mesh(i,part):
            name=(art.SCOUT,*art.FOES)[i]
            m=h.mesh(h.game_person(name)[part]["path"])[0]
            return m,m.weights()
        def skinned(i,part,t):
            m,w=mesh(i,part)
            width=1. if i else 1.075
            if part:
                use=slice(None)
            else:
                ids=[n.startswith(("index","thumb","ring","middle","little","hand")) for n in m.bones]
                use=w[:,ids].sum(1)>.75
            return h.skin(m.points[use],w[use],m.bones,h.frame(art.NEW,t),width)*art.scale(i)/[width,1,width]
        # A grip pauses at frame 13 through 17. Project the fingertips
        # onto the closest actual outfit triangle at that height.
        count=0
        for j,(who,other,kind) in enumerate(art.layout()):
            if kind not in ("taker","bounce"):continue
            hands=skinned(who,0,art.COUNT*j+13)
            cloth=skinned(other,1,art.COUNT*(j^1)+13)
            m,_=mesh(other,1)
            tri=np.concatenate(m.faces).astype(int).reshape(-1,3)
            clip=cloth[tri][:,:,1]
            tri=tri[(clip.min(1)<hands[:,1].max())&(clip.max(1)>hands[:,1].min())]
            front=cloth_front(SimpleNamespace(faces=[tri]),cloth)
            for side in (-1,1):
                half=hands[hands[:,2]*side>0]
                tip=half[half[:,0]>half[:,0].max()-.022]
                gap=min(art.GAP-x-front(y,-z) for x,y,z in tip)
                self.assertTrue(-.0001<gap<.001,(j,side,gap))
                count+=1
        self.assertEqual(count,30)


def marks_for(case,key,log):
    locations={(mark,actor,n):np.array(coords.split(),dtype=float) for mark,actor,n,coords in
        re.findall(r"^\[THROW-MARK\] (\w+) (\w+) (\w+) (.+)$",log,re.M)}
    mid,id=CASES[case][:2]
    roster={"EP334":0,"EP387":1,"EP391":2,"EP389":3,"EP392":4,"EP393":5,"EP395":6}
    who=roster["EP334" if mid=="M535" else scene.TARGETS[mid][id][0]]
    first=28 if key=="rebound" else 4*who+2*int(key=="tumble")
    # sceneJoint reports the body translation before the actor's width pass.
    # Confirm both rigs reach their authored belt pose at the same instant.
    for i,role in enumerate(("scout","other")):
        scale=art.scale(0 if i==0 else who+1)/([1.075,1.,1.075] if i==0 else [1.,1.,1.])
        scale*=np.array([1.,1.,1.] if i==0 else [-1.,1.,-1.])
        pose=h.frame(art.NEW,art.COUNT*(first+i)+14)
        origins=[]
        for n in ("handN","handF","footN","footF","pelvis","head"):
            pos=locations[key+"725",role,n]
            origins.append(pos-pose[n][3,:3]*scale)
        assert np.max(np.ptp(origins,axis=0))<.0013,(role,origins)
        if i==0:base=origins[0]
        else:assert np.linalg.norm(origins[0]-base-[art.GAP,0.,0.])<.001,(origins[0],base)
    if case=="cut":return
    end=key+"1824"
    for role in ("scout","other"):
        y=locations[end,role,"head"][1]-base[1]
        down=(role=="scout" and key=="tumble") or (role=="other" and key=="throw")
        assert y<.27 if down else y>.88,(role,y)
        assert locations["recover1161",role,"head"][1]>base[1]+.88


def verify(tag,case):
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search("STUCK|NOT reached|NOT set|AN ERROR|Exception in thread| threw |compile error|field unavailable|cast unavailable",log)
    assert (folder/f"{tag}_settled.png").is_file()
    states=re.findall(r"^\[THROW-OUT\] (.+)$",log,re.M)
    keys=re.findall(r"^\[THROW\] (\w+) (.+)$",log,re.M)
    mid,id,_,_,contract,uses=CASES[case]
    crew=team(case)
    chance=scene.TARGETS[mid][id][1]
    prev,old=(5,1) if case=="replace" else (0,0)
    reputation=0 if case=="stale" else 4
    assert states[0]==f"M903 00 H5 R{reputation} J{prev} U{old} A100 O0 C0 T{crew}",states
    if case=="sapper":
        assert "Entrance reception." not in log and "Kaiu Naoki:" not in log
    assert log.count("CHOICE ")==1
    assert ("CHOICE 3: Leave." if case=="leave" else
            "CHOICE 1: Quick throw" if mid=="M535" else "CHOICE 2: Quick throw") in log
    assert "sumai match " not in log.lower() and "G1231 = 1" not in log
    active=case not in ("stale","leave")
    if case in FORCE:
        assert log.count(f"[THROW-ROLL] {chance} -rtresult{FORCE[case]}")==1
    else:
        assert len(re.findall(r"\[RT\] roll [\d.]+ vs "+str(chance),log))==int(active)
    if case=="stale":assert "Half the town has your footprints" in log
    winner="takes the veteran's belt" if mid=="M535" else "takes the belt, drops her hips"
    loser="Natsuko bounces off" if mid=="M535" else "ends up in the dust"
    won=winner in log
    assert int(won)+int(loser in log)==int(active)
    if case in FORCE:assert won==(FORCE[case]=="win")
    honor=5-int(active and not won and bool(contract))
    reputation-=int(active and not won and mid=="M103" and id==8)
    if contract and won:prev,old=contract,uses
    jade=int(won and mid=="M103" and id==8)
    filed=int(won and mid=="M535")
    join=filed and "P120" not in crew
    if join:crew+=",P120"
    assert log.count("[RT] MSG : Got the Old Jade Bead.")==jade
    assert log.count("[RT] MSG : Hida Sachiko joins the party.")==int(join)
    assert log.count("[RT] MSG : Your current hireling heads home.")==int(case=="replace")
    assert states[1:]==[f"{mid} {jade}{filed} H{honor} R{reputation} J{prev} U{old} A100 O0 C0 T{crew}"],states
    if active and case!="away":
        key="throw" if won else "rebound" if mid=="M535" else "tumble"
        names=[key+str(n) for n in (316,725,1055,1302,1824)]+["recover565","recover1161"]
        if case=="cut":names=names[:2]
        assert keys==[(n,f"{mid} D{id} O1 T{team(case)}") for n in names],keys
        assert log.count(f"[THROW-FREE] V0 P0 H1 O0 T{team(case)}")==1
        assert all((folder/f"{tag}_{n}.png").is_file() for n in names)
        marks_for(case,key,log)
    else:assert not keys and "[THROW-FREE]" not in log
    print(tag,len(keys),states[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="throw_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
