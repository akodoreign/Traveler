"""Both landfalls, a saved departure, and Yosuke's original X037 storm."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
import sea_squall as sea
from test_yosuke_storm import BASE, TRACE as DECK, OUT, PROJ, SAVE

TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
FIRST={"east","west","cut","resume"}
PASSED={"repeat","westagain"}
CASES=FIRST|PASSED|{"stay","closed"}
MARKS=[433,1392,2227,3181,3977,4479]


class Sea(unittest.TestCase):
    def test_storm_front(self):
        from human_fit import Mesh,read
        from sea_squall_assets import NAMES
        for stem in NAMES:
            path="resource/native_environment/"+stem
            self.assertIn(f'modeldata = "{stem}.mdl"',read(path+".pm").decode())
            model=Mesh(read(path+".mdl"))
            self.assertGreater(len(model.points),0)
            self.assertTrue(any(len(face) for face in model.faces))

    def test_both_charts(self):
        import gen_maps
        data=json.loads((PROJ/"data/map.json").read_bytes())
        for i,mid in enumerate(sea.CHARTS):
            for room in (data[mid],{"event":gen_maps._crane_sea(bool(i))[1].ev}):
                raw=sea.original(room,mid)
                first=sea.approach(raw)
                self.assertEqual(len(first),2)
                rebuilt=deepcopy(raw)
                for _ in range(2):
                    sea.stage({mid:rebuilt})
                    self.assertEqual(sea.original(rebuilt,mid),raw)
                    self.assertEqual(sea.approach(rebuilt),[sea.cue("rise"),first[0],sea.cue("end"),first[1]])
                if room is data[mid]:self.assertEqual(room,rebuilt)
        before=deepcopy(data["M224"])
        sea.stage(data)
        self.assertEqual(data["M224"],before)


def launch(label,case):
    assert case in CASES
    tag="squall_cross_"+label+"_"+case
    start=("M490" if case in ("west","westagain") else "M491",122,35)
    flags=BASE
    if start[0]=="M490":flags=flags.replace(",G392","")
    if case in PASSED:flags+=",G395,G413"
    if case=="closed":flags=flags.replace(",G394","")
    plan=["wait 4742"]
    args=[tag,"item I144x1,A119x1","money 107","clock 16.21","encinc 0"]
    temp=Path("tmp")/("fall_"+uuid.uuid4().hex+".bin")
    source=Path(playbot.TOOL)/temp
    slot=None
    if case=="stay":
        args.append("wicketsave "+temp.as_posix()+" 1")
        plan += [SAVE,"wait 699"]
    if case=="resume":
        raw=(OUT/("squall_cross_"+label+"_stay")/"state.bin").read_bytes()
        assert len(raw)>1024
        print("Resume",sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not(folder/f"save{n:03d}.bin").exists())
        args=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        start=("M903",17,11)
        flags="G000"
        plan=["untilmap M491 48000","wait 6162"]
    plan += [DECK,TRACE,"face 122 31","hold down 1290"]
    land=case in FIRST|PASSED
    plan+=["untilmap M225 193000" if land else "wait 3526","wait 2894",TRACE,DECK,"shot "+tag+"_end"]
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,*start,plan,lead="P101",party="P104" if case=="west" else "",
            vars_=flags,choice="1" if case=="stay" else "0",hidden=True,quiet=True,laptop=True,
            fast=True,lv="56",extra=args,secs=265)
        assert not late
        if case=="stay":
            saved=source.read_bytes()
            assert len(saved)>1024
            (OUT/tag/"state.bin").write_bytes(saved)
    finally:
        if source.exists():source.unlink()
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()


def verify(label,case):
    tag="squall_cross_"+label+"_"+case
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search(
        r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT STUCK|NOT reached|EventRunner ERROR|\(auto\):|Forest (cast|field) unavailable",s)
    first=case in FIRST
    chart="M490" if case in ("west","westagain") else "M491"
    crew="P101,P104" if case=="west" else "P101"
    g="000" if case=="closed" else "111" if case in PASSED else "100"
    assert f"[CROSS-START] {chart} G{g} V1 T{crew}" in s
    assert s.count(sea.LINE)==int(first)
    assert s.count("A pale island far out on the deep water.")==int(case=="closed")
    assert s.count("Landfall: the Isle of the Heavenly Sheen.")==int(case!="closed")
    assert s.count("[RT] CHOICE 0: Go ashore.")==int(case not in {"closed","stay"})
    assert s.count("[RT] CHOICE 1: Keep sailing.")==int(case=="stay")
    frames=re.findall(r"^\[CROSS-FRAME\] swell(\d+) E0 O1 W1 Y(\S+) Z(\S+) H(\S+) D(\S+) R(\d)$",s,re.M)
    expected=MARKS[:3] if case=="cut" else MARKS if first else []
    assert [int(f[0]) for f in frames]==expected,frames
    land=first or case in PASSED
    target="M225" if land else chart
    assert f"[CROSS-RETURN] {target} G{'111' if land else g} F1 V1 T{crew}" in s
    if case=="resume":assert "LOADSAVE done" in s
    if first:
        assert f"[CROSS-END] {chart} H1 C1 W1 V1 A0 F1 G00 T{crew}" in s
        assert s.index("[CROSS-END]")<s.index("Night. A storm.")<s.index("BOT MAP M830")
        assert s.count("BOT MAP M830")==s.count("No, captain. Usually it's worse.")==1
        assert "M830 G110" in s and "M830 G111" not in s and "M225 G111" in s
        assert s.count("victory bonus:")==1
        for pose in ("coil","point","wave","sail","bold","scatter","spent","answer","sand"):
            assert "[STORM-ACT] "+pose in s,pose
        assert float(frames[0][4])>float(frames[-1][4])+5.
        assert float(frames[-1][3])>float(frames[0][3])*4.
        assert [int(f[5]) for f in frames]==[int(t>1790) for t in expected]
        assert all(float(a[2])>float(b[2]) for a,b in zip(frames,frames[1:]))
        for t in expected:assert (folder/(tag+"_swell"+str(t)+".png")).stat().st_size>4096
    else:
        assert "[CROSS-END]" not in s and "BOT MAP M830" not in s and "[STORM-ACT]" not in s
        assert "BOT MAP M224" not in s and "victory bonus:" not in s
    print(tag,len(expected),target,crew,flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            verify(sys.argv[2],case)
    else:unittest.main()
