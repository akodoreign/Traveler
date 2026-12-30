"""Check the eight travelers, Natsuko's walk and both post-battle answers."""
import json
from copy import deepcopy
from pathlib import Path
import re
import sys
import tempfile
import unittest
import uuid

import playbot
import morning_root as cue
import test_last_orbit as choice
from motfile import load
from test_pearl_road import CAMP,FULL,OUT,PROJ,check

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
PANELS={"dawn":True,"rest":False}
FULL_VISITS={"food":"all","campfire":"old"}
SHOTS="bellow691 bellow2177 bellow4065 daylight879 listen1020 meal624 sit377 sit1215 sit2301 starving620".split()

def rehearsal(room,k):
    assert k in PANELS
    sample=deepcopy(room)
    rows=cue.route(sample)
    rows[:]=[rows[0]]+rows[cue.FIRST:]
    return sample

def engine(k):
    if k in FULL_VISITS:
        choice.engine(FULL_VISITS[k],(k,"",TRACE))
    else:
        assert k in PANELS
        room=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        assert len(cue.route(room))==16,"Use the isolated final scene rehearsal"
        name="orbit_"+k
        temp=Path("tmp")/("morning_"+uuid.uuid4().hex+".bin")
        saved=Path(playbot.TOOL)/temp
        flags=CAMP+",G1178,G1179,G1180,G1181,G1183,G1184,G1187,G1190,G1191,G1192,G1193,G1194,G1196,G1227=179,G1189=8"
        steps=["wait 6722",TRACE,"warp M453 46 13","wait 9545","until G1197 87731","wait 1700",TRACE,"shot "+name+"_end","wait 581"]
        args=[name,"clock 13.0","encinc 0","morningtap "+temp.as_posix()]
        try:
            _,late=playbot._launch(name,"M452",50,19,steps,vars_=flags,lead="P100",party=FULL,lv="69",
                                   hidden=True,laptop=True,quiet=True,fast=True,
                                   extra=args,choice="0" if PANELS[k]else"1",secs=231)
            assert not late
            if PANELS[k]:
                raw=saved.read_bytes()
                assert len(raw)>1024
                (OUT/name/"state.bin").write_bytes(raw)
            else:assert not saved.is_file()
        finally:
            if saved.is_file():saved.unlink()
    verify(k)

def verify(k):
    name="orbit_"+k
    body=check(name)
    if k in FULL_VISITS:choice.verify(FULL_VISITS[k],k)
    else:assert "VICTORY!"not in body
    save=PANELS.get(k,False)
    expected=["before"]+[row[0] for row in cue.LINES]+["end"]+(["saved"]if save else[])+["final"]
    rows=re.findall(r"^\[MORNING\] (\w+) G1(\d) B(\d+) O179 A(\d+) J(\d+) W0 P0 U(\d) E0$",body,re.M)
    assert [v[0]for v in rows if not v[0][-1].isdigit()]==expected,rows
    assert [v[0]for v in rows if v[0][-1].isdigit()]==SHOTS,rows
    for tag,ended,mask,a,j,u in rows:
        assert int(ended)==int(tag in ("saved","final"))
        assert int(mask)==(15 if k=="campfire"else 0)
        live=tag not in ("saved","final","before","end")
        assert int(a)==int(j)==8*int(u)==8*int(live)
    walk=re.findall(r"^\[ROOT-WALK\] (\w+) ([\d.]+) ([\d.]+) ([\d.]+) ([-\d.]+) ([\d.]+) trav_natsuko$",body,re.M)
    assert [v[0]for v in walk]==[v[0]for v in rows if v[-1]=="1"]
    for tag,x,y,z,h,f in walk:
        if tag.startswith("bellow"):continue
        assert abs(float(x)-24.6)<.001 and abs(float(z)-10.4)<.001 and abs(float(y)-2.052)<.001
        if tag=="sit2301" or tag.startswith("starving"):assert 199.99<=float(f)<=235
    for tag in ("sit2301","starving620"):
        assert len(re.findall(r"^\[ROOT-JOINT\] "+tag+r" ",body,re.M))==4
    for tag in SHOTS:assert body.count("bot_"+name+"_"+tag+".raw")==1
    hits=[line for line in body.splitlines()if line.startswith("[RT] MSG ")]
    intended=["[RT] MSG "+speaker+": "+line for _,speaker,line in cue.LINES]
    if k=="campfire":
        for line in intended:assert hits.count(line)==2
    else:
        for line in intended:assert hits.count(line)==1
    if save:
        assert body.count("[ROOT-SAVE] M453 G1")==1
        assert body.index("Starving.")<body.index("[RT] CHOICE 0: Save.")<body.index("[ROOT-SAVE]")
        assert (OUT/name/"state.bin").stat().st_size>1024
    else:assert "[RT] CHOICE 1: Don't save."in body and "[ROOT-SAVE]"not in body
    print(k,"eight travelers,",len(SHOTS),"samples, saved" if save else "samples, declined")

class Root(unittest.TestCase):
    def test_reconstruction(self):
        room=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        stripped=cue.original(room)
        old=cue.route(stripped)
        rows=cue.route(room)
        self.assertEqual(rows[:cue.FIRST],old[:cue.FIRST])
        self.assertEqual(rows[cue.FIRST+1:cue.FIRST+12:2],old[cue.FIRST:cue.FIRST+6])
        self.assertEqual(rows[cue.FIRST+13:],old[cue.FIRST+6:])
        self.assertEqual(rows[-2]["lvar"],"G1197")
        self.assertEqual(rows[-1]["cmdblocks"][0][0]["key"],"menu_save")
        for k in PANELS:self.assertEqual(cue.route(rehearsal(room,k))[1:],rows[cue.FIRST:])
        trial={"M453":stripped}
        for _ in range(2):
            cue.stage(trial)
            self.assertEqual(trial["M453"],room)

    def test_root_motion(self):
        path=PROJ/"resource/native_environment/court_jade_root.mot"
        with tempfile.TemporaryDirectory()as folder:
            out=Path(folder)/"root.mot"
            out.write_bytes(path.read_bytes())
            motion=load(out)
        bones={p["name"]:p for p in motion["parts"]}
        self.assertEqual(len(bones["pelvis"]["keys"]),337)
        for k in ["pelvis","footN","footF","spine","thighN","thighF"]:self.assertIn(k,bones)
        frames=bones["pelvis"]["keys"]
        self.assertGreater(frames[130]["p"][1]-frames[200]["p"][1],36.)
        self.assertEqual(frames[200]["p"],frames[235]["p"])

if __name__=="__main__":
    if "--engine"in sys.argv:
        for key in sys.argv[2:]:engine(key)
    else:unittest.main()
