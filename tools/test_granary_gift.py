"""Walk up to the granary and its adjacent reward chest on the real map."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import gen_maps as gm
import granary_gift as gift
import playbot
from test_ronin_tea import BASE, OUT, PROJ, SAVE

TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
VISITS={"full":"s","again":"ss","collect":"scs","prior":"css","guest":"s","eight":"scs","cut":"s",
        "keep":"c","reload":"s","early":"s"}
OFFER=[660,1274,2119,2732,3668,4823,5376]
EMPTY=[664,2018]


class Granary(unittest.TestCase):
    def test_both_message_lanes(self):
        live=json.loads((PROJ/"data/map.json").read_bytes())["M205"]
        for room in (live,{"event":gm.green_ronin_village()[1].ev}):
            before=gift.original(room,"M205")
            work=deepcopy(before)
            for _ in range(2):
                gift.stage({"M205":work})
                self.assertEqual(gift.original(work,"M205"),before)
                self.assertEqual(work["event"]["#9#"],before["event"]["#9#"])
                rows=work["event"]["#10#"]["page"][0]["cmdblock"]
                self.assertEqual(rows[1]["cmdblocks"][0][1:],before["event"]["#10#"]["page"][0]["cmdblock"])
                self.assertEqual(rows[1]["cmdblocks"][1][1]["text"],gift.EMPTY)
            if room is live:self.assertEqual(work,live)

    def test_four_portions_and_imuro(self):
        from human_fit import mesh,person,frame,skin
        from granary_gift_assets import nest,RIM,SPOTS
        bin_=mesh("native_environment/granary_bin")[0].points/32
        rice=mesh("native_environment/granary_onigiri")[0].points/32
        self.assertAlmostEqual(bin_[:,1].max(),RIM,places=3)
        self.assertEqual(len(SPOTS),4)
        portions=0
        for x,z in SPOTS:
            pts=rice[(abs(rice[:,0]-x)<.11)&(abs(rice[:,2]-z)<.094)]
            portions+=len(pts)
            contact=min(b-nest(a,c) for a,b,c in pts)
            self.assertTrue(-.008<contact<=0.)
            self.assertGreater(max(pts[:,1]),RIM+.05)
        self.assertEqual(portions,len(rice))
        suit=mesh(person("side_imuro",runtime=True)[1]["path"])[0]
        for f in (0,28,41,66,75,91,123,126):
            world=frame("native_environment/granary_offer",f)
            points=skin(suit.points,suit.weights(),suit.bones,world)
            self.assertLess(abs(min(points[:,1])*.01125*1.171+.00562),.0003)


def launch(tag,case):
    flags=BASE.replace("G1227=20","G1227=21")+",G313,G341"
    if case=="early":flags=BASE.replace(",G312","")
    lead="P104" if case in ("eight","guest") else "P101"
    team="P100,P106,P107,P105,P103,P102,P101" if case=="eight" else ""
    plan=[]
    for j,k in enumerate(VISITS[case]):
        x,z,t=(67,21.7,24) if k=="s" else (63,18.6,21)
        # A stationary full party at the door can fill the approach.
        # Walk east from the chest, with the followers trailing behind.
        walk=case=="eight" and k=="s"
        start=65.32 if walk else x
        if not j and walk:
            spawn=("M903",17,11)
            plan+=["wait 4750",f"warp M205 {start} {z}"]
        elif not j:spawn=("M205",start,z)
        elif k!=VISITS[case][j-1]:
            plan+=["warp M903 17 11","wait 1500",f"warp M205 {start} {z}"]
        plan+=["wait 7980" if not j and not walk else "wait 3824"]
        if walk:plan+=["untilmap M205 24000","wait 3100","hold right 154","wait 947"]
        plan+=[f"face {x} {t}","wait 1280" if walk else "wait 865",TRACE,
               "hold z 119","wait 1335","untilmap M205 24000","wait 832",TRACE,f"shot {tag}_after{j}"]
    args=[tag,"clock 11.5","encinc 0"]
    slot=None
    if case=="keep":
        save=Path("tmp")/("granary_"+uuid.uuid4().hex+".bin")
        args.append("wicketsave "+save.as_posix()+" 1")
        plan.extend([SAVE,"wait 638"])
    if case=="reload":
        before=tag.rsplit("_",1)[0]+"_keep"
        verify(before,"keep")
        state=(OUT/before/"state.bin").read_bytes()
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not(folder/f"save{n:03d}.bin").exists())
        with slot.open("xb")as f:f.write(state)
        args=[tag,"loadsave "+slot.stem[4:7],"encinc 0"]
        spawn=("M903",17,11)
        flags="G000"
        plan[:1]=["untilmap M205 44500","wait 9610",TRACE,
                  "warp M903 17 11","wait 1500","warp M205 67 21.7","wait 3824"]
    try:
        _,late=playbot._launch(tag,*spawn,plan,lead=lead,party=team,vars_=flags,
            lv="26",hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=170)
        assert not late
        if case=="keep":
            path=Path(playbot.TOOL)/save
            state=path.read_bytes()
            assert len(state)>1024
            (OUT/tag/"state.bin").write_bytes(state)
            path.unlink()
            assert not path.exists()
            print("Captured and cleared",save.name,sha256(state).hexdigest(),flush=True)
    finally:
        if slot:
            assert slot.read_bytes()==state
            slot.unlink()
            assert not slot.exists()
            print("Cleared temporary",slot.name,sha256(state).hexdigest(),flush=True)


def verify(tag,case):
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|BOT STUCK|NOT reached|field unavailable|cast unavailable",s)
    flags="0020" if case=="early" else "1121"
    trace=re.findall(r"^\[RICE\] M205 D(-?\d+) F1 V0 A(\d) I(\d+) B(\d) C(\d) G"+flags+r" X(\S+) Z(\S+) P(\S+)$",s,re.M)
    assert len(trace)==2*len(VISITS[case])+int(case=="reload"),trace
    team=trace[0][-1]
    if case=="eight":assert sorted(team.split(","))==[f"P{i}" for i in range(100,108)]
    else:assert team==("P104" if case=="guest" else "P101")
    assert all(t[-1]==team for t in trace)
    assert all(t[3]=="1" and t[4]==str(int(case!="early")) for t in trace),trace
    opened=int(case=="reload")
    base=int(trace[0][2])-4*opened
    if case=="reload":
        seed=trace.pop(0)
        assert seed[1:3]==("1","4") and base==0
    expected=[]
    offers=empty=0
    for k,start,end in zip(VISITS[case],trace[::2],trace[1::2]):
        assert start[0]==("9" if k=="c" else "10"),start
        assert start[1:3]==(str(opened),str(base+4*opened)),start
        if k=="c":
            assert not opened
            opened=1
        else:
            assert start[3:]==end[3:],(start,end)
            if opened:empty+=1
            else:offers+=1
            prefix="again_" if (empty if opened else offers)==2 else ""
            for mark in (EMPTY if opened else OFFER[:4] if case=="cut" else OFFER):
                expected.append((prefix+("empty" if opened else "offer"),str(mark),str(opened),
                                 str(base+4*opened),str(1-opened),str(1-opened)))
        assert end[1:3]==(str(opened),str(base+4*opened)),end
    assert s.count(gift.INTRO)==s.count(gift.OFFER)==offers and s.count(gift.EMPTY)==empty
    assert s.count("Rice Ball x4!")==int("c" in VISITS[case])
    marks=re.findall(r"^\[GRANARY\] ((?:again_)?(?:offer|empty))(\d+) O1 B0 A(\d) I(\d+) N(\d) F(\d) X31.5000 Y2.0117 Z10.5000 P(\S+)$",s,re.M)
    assert [m[:-1] for m in marks]==expected and all(m[-1]==team for m in marks),marks
    for key,mark,*_ in marks:
        assert (folder/f"{tag}_{key}{mark}.png").stat().st_size>4096
    print(tag,len(marks),offers,empty,trace[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="granary_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
