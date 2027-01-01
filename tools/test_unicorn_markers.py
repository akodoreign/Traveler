"""Characterize each lead using the game's own pathfinder on a dry test map."""
from pathlib import Path
import re
import json
import sys
from test_unicorn_road import OUT

TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
TARGETS=dict(winter=(388,13),free=(372,2),free_near=(368,7),second=(371,7),
             third=(369,13),water=(371,7),free_last=(372,2),report=(369,11),
             bell=(374,4),flowers=(376,4),ridge=(378,2),testimony=(370,9),
             summer=(369,19),wax=(399,4),tower_entry=(400,3),tower=(401,6),
             cell=(402,4),woods=(403,8),army=(404,6),mine=(405,7),miners=(406,7),
             shaft=(407,5),march=(404,10),tunnel=(408,2),inside=(409,3),
             bridge=(410,7),stair=(411,9),storm=(412,4),battle=(412,4),
             end=(413,83),declined=(413,83))


def expected():
    path=Path(__file__).resolve().parents[1]/"_tools/rpgcobo-tool/project/data/map.json"
    data=json.loads(path.read_bytes())
    goals={"tracked":("M642",44.5,23.5)}
    for key,(mid,eid) in TARGETS.items():
        loc=data[f"M{mid}"]["event"][f"#{eid}#"]["pos"]
        goals[key]=(f"M{mid}",loc[0]/2,loc[2]/2)
    return goals


def illuminate(tag,engine):
    if engine:
        import playbot
        _,late=playbot._launch(tag,"M903",27,22,["wait 2784",TRACE,"wait 752"],
                    vars_="G967,G968,G972,G973,G974,G975=3,G978,G979,G980,G981,G982,G1227=135",
                    lead="P106",party="P140,P138",lv="34",hidden=True,laptop=True,quiet=True,
                    fast=True,secs=53,extra=[tag,"encinc 0"])
        assert not late
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search("AN ERROR|Exception in thread|threw|compile error",log)
    points={(k,int(read)):(goal,float(x),float(z)) for k,cur,goal,x,z,read in re.findall(
        r"^\[IDE-POINT\] (\w+) (M\d+) (\S+) (\S+) (\S+) ([01])",log,re.M)}
    want=expected()
    assert set(points)=={(k,r) for k in want for r in (0,1)},points
    bad={(k,r):(p,want[k]) for (k,r),p in points.items() if p!=want[k]}
    print(tag,len(points)-len(bad),"/",len(points),bad,flush=True)
    assert not bad
    assert re.findall(r"^\[IDE-OFF\] (\w+) 1",log,re.M)==["G967","G1363","G1801","G1197"]


if __name__=="__main__" and len(sys.argv)==3:
    illuminate("needle_"+sys.argv[2],sys.argv[1]=="--engine")
