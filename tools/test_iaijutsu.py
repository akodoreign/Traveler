"""Exercise the real battle runner, release windows and victory/defeat exits."""
from pathlib import Path
import subprocess
import sys
import time
import engine_lock

ROOT=Path(__file__).resolve().parents[1]
TOOL=ROOT/"_tools/rpgcobo-tool"
OUT=ROOT/"_art/preview/iaijutsu"


def probe(gid,mode,controller=0,level=None):
    from playbot import convert_shots
    assert gid in (27,31,32,47,177,178,179,180)
    pc="P107" if gid in (177,180) else "P101"
    hard=mode.startswith("hard-")
    mode=mode.removeprefix("hard-")
    slip=mode.startswith("slip-")
    mode=mode.removeprefix("slip-")
    level=level or {27:1,31:8,32:8,47:45,177:1,178:25,179:12,180:28}[gid]
    tag=f"draw{gid}p{controller}"
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/(tag+".log")
    args=[str(TOOL/"rpgcobo.exe"),"-testplay","-battle","M001",str(gid),"-debuglv",str(level),
          "-rt","lead "+pc+(";equip P101+0+W102" if gid==32 else ";equip P107+3+A220" if gid==180 and mode=="yellow" else "")+f";mini {mode};minishot {tag}","-rt-laptop","-rtauto"]
    if slip:args[-3]+=";minislip"
    if hard:args[-3]+=";minihard"
    if controller:args[-3]+=f";fakepad {controller}"
    info=subprocess.STARTUPINFO()
    info.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow=subprocess.SW_HIDE
    with path.open("wb") as log:
        proc=engine_lock.launch(args,cwd=TOOL,stdout=log,stderr=subprocess.STDOUT,startupinfo=info)
        try:
            end=time.monotonic()+105
            while proc.poll() is None and time.monotonic()<end:
                text=path.read_text(errors="replace")
                if any(m in text for m in ("rt_victory.ogg","VICTORY!!!","DEFEATED","FORCE END","compile error","AN ERROR",
                                           "Exception in thread","FAILED","mini-game iaijutsu: error")):
                    time.sleep(.45)
                    break
                time.sleep(.3)
        finally:
            engine_lock.stop(proc)
    text=path.read_text(errors="replace")
    for line in text.splitlines():
        if "[IAI]" in line or "ERROR" in line or "error:" in line:print(line[:190],flush=True)
    convert_shots(tag,str(OUT))
    loss=mode=="lose"
    assert text.count(f"[IAI] resolved X{gid} "+("LOSS" if loss else "WIN")+" actor"+pc)==1,path
    assert "AN ERROR" not in text and "[IAI] FAILED" not in text
    if loss:assert "FORCE END" in text and "VICTORY!!!" not in text
    elif gid>=177:assert "FORCE END" in text
    else:assert "VICTORY!!!" in text or "rt_victory.ogg" in text
    if gid==47:assert ("Masanori yields" in text)!=loss
    expected={"win":"red","lose":"green","yellow":"yellow"}
    assert text.count("[IAI] touch span")==len(mode.split(","))
    for m in mode.split(","):assert "[IAI] strike "+expected[m] in text
    assert ("River Wind Kimono awarded" in text)==(gid==180 and mode=="win" and hard)
    assert f"hard{int(hard)}" in text
    assert text.count("[IAI] misstep")==int(slip)*len(mode.split(",")),path
    if gid==32:assert "short1" in text


def dock():
    import playbot
    name="iai_dock"
    _,late=playbot._launch(name,"M415",12,9,["wait 42000","pos"],vars_="G060=12,G1038,G1062",
                           lead="P107",lv="15",choice="1,1",mini="lose",hidden=True,laptop=True,
                           quiet=True,fast=True,secs=175)
    text=(ROOT/"_art/preview/bot"/name/"log.txt").read_text(errors="replace")
    assert not late and "Exception in thread" not in text and "BOT finished" in text
    assert text.count("[IAI] resolved X177 LOSS actorP107")==1 and "Your point." in text
    assert text.count("BOT MAP M883")>=2 and "BOT MAP M000" not in text
    print("First blood lost, dock ambush continued.")


if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="dock":
            dock()
            continue
        g,m,p=job.split("/")
        probe(int(g),m,int(p))
