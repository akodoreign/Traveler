"""Physical fit and optional joint native visits for the two paths out of the barracks."""
from pathlib import Path
import re
import sys
import unittest
import uuid

import numpy as np

from borders.mesh import pm,smdl
from court_frames import TEX
import custody_assets as a
from hojiki_watch import LINE
import human_fit as fit

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"_art/preview/bot"
SCRIPT="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
INTRO="evalf "+str(Path(__file__).with_name("test_bunk_pebble.sk").resolve())
SAVE="evalf "+str(Path(__file__).with_name("test_treaty_wicket.sk").resolve())
CASES=("chains","guard","old","resume","released","done","break","stray")


class Fit(unittest.TestCase):
    def test_asset_identity(self):
        self.assertEqual(fit.read("resource/"+a.BANK+".mot"),a.walk())
        data,lo,hi=smdl(a.precise(a.chain()),["ink"])
        self.assertEqual(fit.read("resource/native_environment/hojiki_cuffs.mdl"),data)
        self.assertEqual(fit.read("resource/native_environment/hojiki_cuffs.pm").decode("utf8").splitlines(),
                         pm("hojiki_cuffs",lo,hi,[("ink",.7,TEX["ink"])]).splitlines())

    def test_hands_and_floor(self):
        body=fit.mesh("native_human/side_hojiki")[0]
        coat=fit.mesh("native_tailoring/L_ward")[0]
        arms=[]
        for b in (body,coat):
            w=b.weights()
            pick=w[:,[j for j,k in enumerate(b.bones) if k.startswith(("fore","hand","upper"))]].sum(1)>.10
            arms.append((b.points[pick],w[pick],b.bones))
        low=coat.points[:,1]<14.
        soles=coat.weights()[low]
        for f in range(a.STEPS+1):
            pose=fit.frame(a.BANK,f)
            ankle=fit.skin(coat.points[low],soles,coat.bones,pose)*a.SCALE
            self.assertTrue(0.<ankle[:,1].min()+.0049<.001)
            centre=(pose["handF"][3,:3]+pose["handN"][3,:3])*.5*a.SCALE
            for n,arm in enumerate(arms):
                data=fit.skin(*arm,pose)*a.SCALE-centre
                for side,suffix in ((-1,"N"),(1,"F")):
                    wrist,axis,x,y=a.cuff_basis(side)
                    at=pose["hand"+suffix][3,:3]*a.SCALE
                    self.assertLess(np.linalg.norm(at-wrist-centre),.0008)
                    # Test both the shirt and the fitted skin in this cuff.
                    framed=(data-wrist)@np.stack([x,y,axis],axis=1)
                    radius=np.linalg.norm(framed[:,:2],axis=1)
                    ring=radius[(abs(framed[:,2]+.0115)<.0057)&(radius<.06)]
                    self.assertFalse(np.any((ring>.0169)&(ring<.0211)),(f,n,side))
                    if n==0:self.assertTrue(.013<ring.max()<.0169)
        np.testing.assert_allclose(a.feet(68),((a.TRAVEL,0.),(a.TRAVEL,0.)),atol=1e-9)


def launch(label,case):
    import playbot
    tag=f"bunk_{label}_{case}"
    choose=case in ("chains","guard","break")
    # First five pieces of evidence, then custody. Earlier-road G481 and
    # G484 are retained on the old Phoenix-first history.
    flags=["G441","G442","G443","G444","G446","G447","G448","G449","G450",
           "G451","G454","G455","G456","G457","G462","G463","G464","G453=5","G1162=1"]
    if case=="stray":
        flags=["G444","G469","G1162=1"]
    elif not choose:
        flags.extend(["G467","G468","G469","G481","G484","G1227=41"])
        if case=="released":flags.append("G487")
        if case=="done":flags.extend(["G486","G1668"])
    enter=["warp M245 11 14.85","wait 3469","face 11 17","wait 774"]
    press=["hold z 103","wait 3138",SCRIPT]
    trip=["wait 2885",SCRIPT]
    if choose:trip.append(INTRO)
    trip.extend(enter+[SCRIPT])
    if choose:
        trip.extend([INTRO,"hold z 103","until G467 90520","untilmap M245 39000","wait 2611",INTRO,SCRIPT])
    trip.extend(press)
    if case!="stray":
        trip.extend(["warp M246 30.05 15.98","wait 3324","face 29 18","wait 771",SCRIPT]+press)
        if case=="old":trip.append(SAVE)
        trip.extend(enter+[SCRIPT]+press)
    if case in ("chains","guard"):
        trip.extend(["warp M241 116 18","wait 3550","goto 145 19 20100","hold right 2380","untilmap M250 25000","wait 2350",SCRIPT])
    args=[tag,"clockspeed 0","encinc 0"]
    slot=None
    if case=="old":
        tmp=Path("tmp")/("custody_"+uuid.uuid4().hex+".bin")
        args.append("wicketsave "+tmp.as_posix()+" 1")
    if case=="resume":
        data=(OUT/f"bunk_{label}_old"/"state.bin").read_bytes()
        assert len(data)>1024
        flags=["G000"]
        trip=["untilmap M246 35000","wait 4600","face 29 18","wait 774",SCRIPT]+press+enter+[SCRIPT]+press
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        with slot.open("xb") as f:f.write(data)
    else:
        args.append("clock 13")
    try:
        _,late=playbot._launch(tag,"M903",27,22,trip,lead="P103",lv="70",
            vars_=",".join(flags),choice="1" if case=="guard" else "0",hidden=True,laptop=True,
            fast=True,quiet=True,secs=244,extra=args)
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


def verify(label,case):
    tag=f"bunk_{label}_{case}"
    path=OUT/tag
    log=(path/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|Exception in thread|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable|Script Compile Error",log)
    choose=case in ("chains","guard","break")
    phoenix=case in ("chains","break","old","resume")
    if case=="old":assert "[WICKET-SAVE] M246" in log
    if case=="resume":assert "LOADSAVE done on M246" in log
    states=re.findall(r"^\[STAY\] (M\d+) D(-?\d+) G(\d+) A(\d) P(-?\d+) R(-?\d+) N(\d+) J(\d+) F(\d) T(\S+)$",log,re.M)
    expect=["M903","M245"]+["M245"]*choose+["M245"]+["M246","M246","M245","M245"]*(case!="stray")
    if case in ("chains","guard"):
        expect.append("M250")
        for mid in ("M245","M246","M241","M250"):
            assert f"marker: M253 8.0 6.5 (on {mid})" in log,mid
    if case=="resume":expect=["M246","M246","M245","M245"]
    assert [row[0] for row in states]==expect,states
    for i,(mid,target,bits,actor,p,active,count,journal,free,party) in enumerate(states):
        assert (free,party)==("1","P103"),states
        if mid in ("M903","M250"):continue
        assert count==("0" if case=="stray" else "5")
        if choose and i==1:
            assert (target,bits,actor,p,active)==("4","000000","1","1","1"),states
            continue
        expected={"old":"111000","guard":"110000","released":"111100","done":"111011","stray":"001000"}
        assert bits==expected.get(case,"111000"),states
        if case!="stray":assert journal=="41",states
        inside=mid=="M246"
        here=phoenix==inside
        assert actor==str(int(here)) and p==active,states
        if here:
            assert active==("0" if inside or case=="stray" else "4" if case=="done" else "2"),states
            if i==0 or states[i-1][0]!=mid:assert target==("82" if inside else "4"),states
        else:assert active=="-1" and target not in ("82","4"),states
    assert log.count(LINE)==(1 if phoenix else 2 if case in ("guard","released") else 0),states
    assert log.count("On the wall at dawn, Shizue-sama. Both eyes.")==2*int(case=="done")
    assert log.count("I... haven't been sleeping well.")==int(case=="stray")
    if choose:
        from test_bunk_pebble import verify_intro
        verify_intro(tag)
    assert log.count("Hojiki goes to the Phoenix guest wing in chains")==int(choose and phoenix)
    assert log.count("Miya Yachiko smiles, a little too much.")==int(case=="guard")
    assert log.count("Lord Hiruto grants a truce ride.")==int(choose)
    assert log.count("Objective: Shiro no Kamatori, east along the shrine road.")==int(choose)
    shots=re.findall(r"^\[CUSTODY\] (\w+) G(\d+) C(\d+) P(\d) I(\d) T(\S+)$",log,re.M)
    expected=[]
    if choose:
        expected=(["summon784","chains431","chains1452"]+["chains2783"]*(case!="break") if phoenix else
                  ["guard998","smile371","smile1567","smile2111"])
        expected+=["truce395","truce1486","east811","east1867"]
    assert [row[0] for row in shots]==expected,shots
    for name,bits,actors,own,iron,party in shots:
        shared=name.startswith(("truce","east"))
        assert bits==str(int(phoenix))+("11" if shared else "00"),shots
        assert actors==("3" if shared else "2" if phoenix else "4")
        assert (own,iron,party)==("1",str(int(phoenix and not shared)),"P103")
        assert (path/(tag+"_"+name+".png")).stat().st_size>4096
    joints=re.findall(r"^\[CUFF\] (\w+) F(\S+) W(\S+) Y(\S+) P(\S+)$",log,re.M)
    assert len(joints)==sum(row[4]=="1" for row in shots)
    for name,f,a0,a1,anchor in joints:
        left,right,mid=[np.fromstring(s,sep=",") for s in (a0,a1,anchor)]
        assert abs(np.linalg.norm(left-right)-16.8*a.SCALE[2])<.002,(f,name,left,right)
        assert np.linalg.norm(mid-(left+right)*.5)<.0002,(mid,left,right)
    if case=="guard":
        faces=re.findall(r"^\[YACHIKO\] (\w+) (\w+) (-?\d+)$",log,re.M)
        assert [f[1] for f in faces]==["stand","laugh","laugh"],faces
        assert all(k in ("8","13","14") for _,_,k in faces[1:]),faces
    assert log.count("[CUSTODY-CUT] V0 P0 H1")==int(case=="break")
    # At fast speed the normal end call can already be waiting for the
    # travelling shot. Both that call and a forced release must see it clean.
    exits=re.findall(r"^\[CUSTODY-EXIT\] (.*)$",log,re.M)
    assert all(row=="V0 P0 TP103" for row in exits),exits
    if choose:
        early,late=log.split("[CUSTODY] truce395")
        assert late.count("[CUSTODY-EXIT]")==1
        assert early.count("[CUSTODY-EXIT]") in ((1,2) if case=="break" else (1,))
        if case=="break":assert "[CUSTODY-EXIT] V0 P0 TP103\n[CUSTODY-CUT] V0 P0 H1" in early
    else:assert not exits
    print(tag,len(shots),"shots",states[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        label=sys.argv[2]
        assert re.fullmatch(r"[a-z0-9]+",label)
        for case in sys.argv[3:]:
            assert case in CASES
            if sys.argv[1]=="--engine":launch(label,case)
            verify(label,case)
    else:unittest.main()
