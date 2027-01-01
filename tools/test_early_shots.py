"""Read-only camera telemetry inserted into established native fixtures.

Run --engine LABEL letter gate smith bow veteran eight, or --verify on
the retained captures. --report also accepts pre-fix logs and only
enforces the original game, scene and rendering checks.
"""
from contextlib import redirect_stdout
from importlib import import_module
from io import StringIO
from pathlib import Path
import itertools
import math
import re
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"_art/preview/bot"
PLUGIN=ROOT/"_tools/rpgcobo-tool/project/plugin/rokugan"
PROBE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
CASES={"letter":("wall_letter","summons","arrival"),"gate":("wall_dawn","gatefall","return"),
       "eight":("wall_dawn","gatefall","eight"),"friend":("wall_dawn","gatefall","friend"),
       "dawn":("wall_dawn","gatefall","named"),"smith":("wall_rites","rites","trade"),
       "bow":("wall_shore","shore","eight"),"veteran":("quick_throw","throw","bead")}


# Consecutive keys share one camera. Only the running messenger and the
# descent use continuous tracking. A deliberate cut starts a new group.
WAY_IN=("dawn name night kage priests",)
WAY_BACK=("steps alone sentries","arrive","line back volunteer order","jade go","finger")
GROUPS={
    "letter":("road","early rest eye hard","seal","runner","castle leave fortune nobody me"),
    "gate":WAY_BACK,
    "dawn":WAY_IN+WAY_BACK,
    "eight":WAY_IN+WAY_BACK,
    "friend":WAY_IN+WAY_BACK,
    "smith":("plan","work"),
    "bow":("ledge","descent","bow","bare"),
    "veteran":("throw recover",),
}
SLOTS=("wallLetter","dawn","wallRites","shore","quickThrow")


def camera_rows(text):
    for raw in text.splitlines():
        if not raw.startswith("[EARLY] "):
            continue
        _,time,mid,slot,key,t,index,*values=raw.split()
        if not slot.startswith(SLOTS):
            continue
        lens=list(map(float,values))
        assert len(lens)==12
        yield int(time),mid,slot,key,float(t),int(index),lens[:6],lens[6:]


def check_shots(tag,case,text,diagnostic=False):
    rows=list(camera_rows(text))
    assert rows,tag
    launches={int(i):int(fade) for i,fade in re.findall(r"^\[EARLY-OPEN\] (\d+) \w+ (\d)$",text,re.M)}
    releases={int(i) for i in re.findall(r"^\[EARLY-OUT\] (\d+)$",text,re.M)}
    cams=[]
    footprints=[]
    # Include time spent constructing a camera. Skip intervals where
    # control returned to the field, a menu, or another scene.
    gaps=[(b[0]-a[0],b[0],b[3],b[4]) for a,b in zip(rows,rows[1:])
          if b[0]-a[0]>60 and (a[5]==b[5] or a[5] not in releases)]
    errors=[]
    for index,group in itertools.groupby(rows,key=lambda r:r[5]):
        samples=list(group)
        frame=samples[0]
        _,_,slot,key,t,_,actual,_=frame
        keys=" ".join(k for k,_ in itertools.groupby(r[3] for r in samples))
        cams.append(keys)
        tracking=key=="arrive" or slot.startswith("shore")
        for i,new in enumerate(samples):
            if i:
                old=samples[i-1]
                length=math.dist(old[6][:3],new[6][:3])
                footprints.append((length,new[0],new[3],new[4]))
                # A tracking update can trail the authored target by a frame.
                # Never allow the eye to move discontinuously when the
                # corresponding stage mark has not moved.
                if tracking:
                    assert length<.24 or diagnostic,(tag,old,new)
                    offset=min(math.dist(new[6][:3],v[7][:3]) for v in (old,new))
                    errors.append((offset,new[0],key))
                else:
                    errors.append((math.dist(new[6][:3],actual[:3]),new[0],key))
            if not diagnostic:
                assert abs(new[6][3]-new[7][3])<1e-4
                assert max(abs(new[6][j]-math.radians(new[7][j])) for j in (4,5))<1e-4
                assert max(abs(new[6][j]-actual[j]) for j in (3,4,5))<1e-4
                if not tracking:
                    assert math.dist(new[6][:3],new[7][:3])<.001,(new[0],new[3],new[6],new[7])
        if not diagnostic:
            assert len(samples)>5 and t<200.,(tag,key,t)
            if key not in ("road","steps","finger","dawn","plan","ledge","descent","bare","throw"):
                assert launches[index]==0,(key,index)
    print(tag,len(rows),"sampled frames",len(cams),"cameras",cams,
          "largest step",max(footprints,default=0),"peak error",max(errors,default=0),
          "gaps over 60 ms",gaps,flush=True)
    if not diagnostic:
        assert tuple(cams)==GROUPS[case],(tag,cams)
        assert max(errors)[0]<.001,(tag,max(errors))


class EarlyShots(unittest.TestCase):
    def test_road_camera_ownership(self):
        for name in ("WallLetter","WallDawn","WallRites","WallShore","QuickThrow"):
            with self.subTest(name=name):
                code=(PLUGIN/f"Rokugan{name}.sk").read_text(encoding="utf8")
                self.assertRegex(code,r"steadyCuts\s*=\s*true")
                self.assertNotRegex(code,r"\.(?:re)?setCamerawork\s*\(")
                self.assertNotRegex(code,r"\.camwork\s*=")
                self.assertRegex(code,r"q\.aim\s*=")

    def test_pause_is_separate_from_camera_jump(self):
        def trace(jump=0.,reset=0):
            rows=["[EARLY-OPEN] 1 throw 1","[EARLY-OPEN] 2 recover 0"]
            for i in range(14):
                tick=17*i+(100 if i>=3 else 0)
                k="throw" if i<7 else "recover"
                cam=1+reset*(i>=7)
                y=2.-(jump if i==3 else 0.)
                rows.append(f"[EARLY] {tick} M103 quickThrow8 {k} {i*17} {cam} 0 {y} 0 2 0 0 0 2 0 2 0 0")
            return "\n".join(rows)
        with redirect_stdout(StringIO()) as out:
            check_shots("sample","veteran",trace())
            self.assertIn("(117, 151, 'throw'",out.getvalue())
            with self.assertRaises(AssertionError):
                check_shots("sample","veteran",trace(jump=.4))
            with self.assertRaises(AssertionError):
                check_shots("sample","veteran",trace(reset=1))


def run(label,case,launch,diagnostic):
    import playbot
    module,prefix,visit=CASES[case]
    harness=import_module("test_"+module)
    tag=f"{prefix}_{label}_{visit}"
    key=label if prefix in ("summons","rites") else tag
    if launch:
        original=playbot._launch
        def watch(name,mid,x,z,steps,**options):
            steps=list(steps)
            i=next(i for i,s in enumerate(steps) if s.startswith("evalf "))
            steps.insert(i,PROBE)
            if case=="bow":
                # This fixture starts directly on M102. Let the complete
                # party settle before the original face and Check inputs.
                steps.insert(1,"wait 4935")
            return original(name,mid,x,z,steps,**options)
        with patch.object(playbot,"_launch",watch):
            harness.launch(key,visit)
    text=(OUT/tag/"log.txt").read_text(errors="replace")
    harness.verify(key,visit)
    assert "BOT finished" in text and not re.search(
        r"compile error|Exception in thread|BOT evalf .* threw|NOT reached|STUCK|AN ERROR",text)
    check_shots(tag,case,text,diagnostic)

if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"],["--report"]):
        for case in sys.argv[3:]:
            run(sys.argv[2],case,sys.argv[1]=="--engine",sys.argv[1]=="--report")
    else:unittest.main()
