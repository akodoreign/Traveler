"""The Last Watch. Native interaction, save and reward probes."""
from pathlib import Path
import re
import sys
import uuid

import playbot

ROOT=Path(__file__).resolve().parents[1]
CHECK="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
# The wedding (#24) precedes G286. A partial G270 history triggers it
# automatically in the middle of the return Check in the audience hall.
FLAGS="G286,G255,G270,G054,G233,G234,G235,G236,G292,G1244=16,G1227=215,G271"


def run(case,mid,x,z,phase,steps,choices="",extra=None,lv="65"):
    name="watch_"+case
    flags=FLAGS+"".join(",G%d"%(1870+i) for i in range(phase))
    _,late=playbot._launch(name,mid,x,z,["wait 1200",CHECK,*steps,"wait 500","pos"],
                           vars_=flags,choice=choices,lead="P100",lv=lv,
                           extra=["clock 11"]+(extra or []),hidden=True,quiet=True,secs=230)
    text=(ROOT/"_art/preview/bot"/name/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[WATCH\] (.*)",text)]
    print(case,*rows,sep="\n",flush=True)
    assert not late and "BOT finished" in text
    assert "Summer at Kyuden Hida." not in text
    assert not any(s in text for s in ("Exception in thread","NOT set","NOT reached"," threw ","BOT STUCK","missing scene actor"))
    assert all(r[3]=="215" for r in rows)
    return text,rows


def hall():
    steps=["shot watch_hall_offer","talkto 52 55","wait 4100",CHECK,"talkto 52 55",
           "until G1870 15000","wait 1200",CHECK]
    log,rows=run("hall","M504",52,51,0,steps,"1,0")
    assert [r[1] for r in rows]==["0","0","1"]


def road():
    steps=["shot watch_road_sentry","talkto 73 22","until G1871 15000","wait 1000",CHECK,
           "goto 117 19 17000","shot watch_road_shelter","talkto 118 23","until G1872 12000",
           "wait 900",CHECK,"goto 131 19 14000","shot watch_road_mile","talkto 131 22","wait 1800",CHECK,
           "talkto 131 22","until G1873 130000","wait 1300",CHECK,"shot watch_road_clear"]
    log,rows=run("road","M140",73,19,1,steps,"0,1,0",["tank"],lv="78")
    assert [r[1] for r in rows]==["1","2","3","3","4"]


def defeat():
    steps=["shot watch_defeat_foes","goto 131 19 6500","talkto 131 22","wait 2300",
           "untilmap M140 70000","wait 1300",CHECK,"talkto 131 22","wait 2000",CHECK]
    log,rows=run("defeat","M140",126,19,3,steps,"0,1",["watchweak"],lv="1")
    assert "Back to the shelter" in log and "CHOICE 1: Fall back." in log
    assert [r[1:3] for r in rows]==[["3","0"]]*3
    assert int(rows[1][-1])>0


def exit_road():
    steps=["goto 1 19 13000","untilmap M151 20000","wait 1600",CHECK,
           "goto 159 39 18000","hold right 1350","untilmap M140 20000","wait 1200",CHECK]
    log,rows=run("exit","M140",22,19,2,steps)
    assert [r[0] for r in rows]==["M140","M151","M140"]
    assert all(r[1:7]==["2","0","215","M140","59.0","11.5"] for r in rows)


def claim():
    snap=Path("tmp")/("watch_"+uuid.uuid4().hex+".bin")
    steps=["talkto 52 55","until G1874 20000","wait 1200",CHECK,"shot watch_claim_complete",
           "talkto 52 55","wait 1800",CHECK]
    text,rows=run("claim","M504",52,51,4,steps,extra=["watchsave "+snap.as_posix()+" 5"])
    assert [r[1:3] for r in rows]==[["4","0"],["5","1"],["5","1"]]
    assert "[WATCH-SAVE] wrote 5" in text
    log,rows=load(snap,"reload",["untilmap M504 31000","wait 1500",CHECK,
                                "talkto 52 55","wait 2000",CHECK])
    assert "LOADSAVE done on M504" in log
    assert all(r[:3]==["M504","5","1"] for r in rows[-2:])
    assert "Go easy on the old man" in log


def midway():
    snap=Path("tmp")/("watch_"+uuid.uuid4().hex+".bin")
    steps=["talkto 73 22","until G1871 16000","wait 1100",CHECK]
    log,rows=run("midway","M140",71,19,1,steps,"0",["watchsave "+snap.as_posix()+" 2"])
    assert "[WATCH-SAVE] wrote 2" in log
    log,rows=load(snap,"resume",["untilmap M140 31000","wait 1700",CHECK,"goto 117 19 18000",
                               "talkto 118 23","until G1872 15000","wait 1100",CHECK])
    assert "LOADSAVE done on M140" in log
    assert [r[1:7] for r in rows[-2:]]==[["2","0","215","M140","59.0","11.5"],
                                          ["3","0","215","M140","65.5","11.0"]]


def load(snap,case,steps):
    src=Path(playbot.TOOL)/snap
    saves=Path(playbot.TOOL)/"savedata"
    saves.mkdir(exist_ok=True)
    data=src.read_bytes()
    assert len(data)>1024
    n=next(i for i in range(90,97) if not (saves/f"save{i:03d}.bin").exists())
    path=saves/f"save{n:03d}.bin"
    with path.open("xb") as fp:
        fp.write(data)
    try:
        return run(case,"M903",17,11,0,steps,extra=[f"loadsave {n}"])
    finally:
        for file in (src,path):
            if file.is_file() and file.read_bytes()==data:
                file.unlink()


if __name__=="__main__":
    for case in sys.argv[1:]:
        {"hall":hall,"road":road,"claim":claim,"defeat":defeat,"exit":exit_road,"midway":midway}[case]()
