"""Complete the wolf encounter through the live trigger and revisit the lit post."""
from pathlib import Path
import json
import re
import sys
from uuid import uuid4
import unittest
import playbot
from test_garden_night import OUT,PROJ,SAVE

BASE="G060=12,G300,G301,G302,G303,G305,G307,G308,G328,G309,G310,G312,G313,G315,G316,G319=3,G320,G321,G2512"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
ACTIVE={"escort","reserve","rear","stop"}
SHOTS="eyes610 eyes1757 wick631 wick1427 wick2767 wick4069 wick4486 wick5583 wick6449".split()


def engine(k):
    tag="wick_"+k
    if k=="loaded":
        field=Path(playbot.TOOL)/"savedata"
        src=OUT/("wick_"+"escort")/"state.bin"
        buf=src.read_bytes()
        assert len(buf)>1024
        slot=next(field/f"save{n:03d}.bin"for n in range(90,97)if not(field/f"save{n:03d}.bin").exists())
        with slot.open("xb")as f:f.write(buf)
        try:
            _,late=playbot._launch(tag,"M903",17,11,["untilmap M203 65000","wait 7344",TRACE,"shot "+tag+"_return","wait 1060"],
                vars_="G000",lead="P101",lv="63",hidden=True,laptop=True,quiet=True,fast=True,
                extra=[tag,"encinc 0","loadsave "+slot.stem[4:7]],secs=125)
            assert not late
        finally:
            assert slot.read_bytes()==buf==src.read_bytes()
            slot.unlink()
        verify(k)
        return
    assert k in ACTIVE|{"later","before","legacy"}
    flags=BASE+("" if k=="before" else ",G2529")+(",G2530" if k=="later" else "")
    if k=="legacy":flags=BASE+",G2530"
    if k=="reserve":flags+=",G1160=2"
    lead="P104" if k in ("reserve","rear") else "P101"
    args=[tag,"encinc 0","clock 19.1"]
    visit=["warp M203 90 24","wait 2593"]
    command=["wait 7131",TRACE]+visit
    if k in ACTIVE:command+=["until G2530 113000","wait 1530",TRACE,"warp M202 64 28","wait 2903"]+visit
    command+=["wait 2600",TRACE,"shot "+tag+"_return","wait 1245"]
    tmp=Path("tmp")/("wick_"+uuid4().hex+".bin")
    if k=="escort":
        args.append("wicketsave "+tmp.as_posix()+" 1")
        command.extend([SAVE,"wait 819"])
    _,late=playbot._launch(tag,"M202",64,28,command,vars_=flags,lead=lead,party="P101" if k=="rear" else "",
            lv="63",hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=172)
    assert not late
    if k=='escort':
        loc=Path(playbot.TOOL)/tmp
        payload=loc.read_bytes()
        assert len(payload)>1024
        with (OUT/tag/'state.bin').open('xb')as f:f.write(payload)
        loc.unlink()
    verify(k)


def verify(k):
    tag="wick_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished" in s
    active=k in ACTIVE
    assert s.count("Yellow eyes around the lantern post.")==int(active)
    assert s.count("The old woman fills the lantern") == int(active)
    assert s.count("You step aside. The old woman fills") == int(k=="reserve")
    assert s.count("Rensei steps aside. The old woman fills") == int(active and k!="reserve")
    assert s.count(": Grey Wolf, Grey Wolf")==s.count("rt_victory.ogg")==int(active)
    rows=[l.split("[WICK] ")[1]for l in s.splitlines()if "[WICK] " in l]
    expected=SHOTS if active else []
    if k=="stop":expected=SHOTS[:-1]
    poses=[l for l in rows if not l.startswith(("read ","stop "))]
    assert [x.split()[0] for x in poses]==expected,rows
    actor="trav_haruki" if k=="reserve" else "trav_rensei"
    for i,(label,line)in enumerate(zip(expected,poses)):
        assert " M0 U1 A2 " in line,line
        if i>=2:assert line.endswith(actor+" side_fishwife"),line
        power=float(re.search(r" L([\d.]+)",line)[1])
        assert (power>0)==(i>=6),line
        assert (folder/(tag+"_"+label+".png")).stat().st_size>4096
    assert s.count("[WICK] stop ")==int(k=="stop")
    checks=[l for l in rows if l.startswith(("read ","stop "))]
    assert sum(l.startswith("read ") for l in checks)==1+int(active)
    assert all(" M1 U0 A0 P0 L0.000 - -"in l for l in checks),checks
    assert " G"+("001" if k=="before" else "110" if k=="reserve" else "011"if k=="legacy"else "111")+" "in rows[-1]
    observed=re.findall(r"\[WICK-COUNT\] (\w+) G(\d\d) T(\d) A(\d) B(\d)",s)
    assert len(observed)==len(rows)
    for label,g,t,a,b in observed:
        assert a==b==g[1]and int(t)+int(a)<=1,(label,g,t,a,b)
        if label in ('wick4486','wick5583','wick6449'):assert t=="1"
    assert s.count("[WICK-ROOF]")==int(active)
    if k=="escort":assert "[WICKET-SAVE] M203"in s
    if k=="loaded":assert "LOADSAVE done on M203"in s
    print(tag,len(poses),"poses",checks[-1],flush=True)


class Wick(unittest.TestCase):
    def test_original(self):
        import hana_post as e
        room=json.loads((PROJ/"data/map.json").read_bytes())["M203"]
        original=e.original(room)
        loc=original["event"]["#87#"]
        self.assertEqual(loc["pos"][:3],[90,4,24])
        self.assertEqual(loc["reqs0"],[dict(lvar="G2529",op="==",rvar=True),dict(lvar="G2530",op="==",rvar=False)])
        a=e.story(original)
        self.assertEqual(a[1]["gid"],6)
        self.assertEqual(a[2]["reqs"],[dict(lvar="RESULT",op="==",rvar=1)])
        win,=a[2]["cmdblocks"]
        self.assertEqual([r[0]["text"].split()[0] for r in win[0]["cmdblocks"]],["Rensei","You"])
        self.assertEqual(win[-1]["lvar"],"G2530")
        e.stage({"M203":original})
        self.assertEqual(original,room)
        e.stage({"M203":original})
        self.assertEqual(original,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
