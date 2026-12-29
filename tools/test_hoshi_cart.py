"""Exercise the escort on both sides of the Wall's coast exit."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import hoshi_cart

ROOT=Path(__file__).resolve().parents[1]
CHECK="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))


def escort():
    import playbot
    name="hoshi_escort"
    steps=["wait 2270",CHECK,"goto 101 22 10300","goto 111 22 8400","wait 750",CHECK,
           "shot hoshi_escort_wall","goto 124 22 9400","untilmap M102 16500","wait 2630",CHECK,
           "goto 19 23 10300","goto 29 23 8500","wait 750",CHECK,"shot hoshi_escort_road","wait 460"]
    _,late=playbot._launch(name,"M101",89,22,steps,choice="0,0",vars_="G100,G010,G011",
        lead="P100",lv="10",extra=["clock 14"],quiet=True,hidden=True,secs=140)
    log=(ROOT/"_art/preview/bot"/name/"log.txt").read_text(errors="replace")
    rows=[s.split() for s in re.findall(r"\[ESCORT\] (.*)",log)]
    print(*rows,sep="\n")
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread","NOT reached","STUCK","AN ERROR"))
    assert [r[0] for r in rows]==["M101","M101","M102","M102"]
    for first,last in ((rows[0],rows[1]),(rows[2],rows[3])):
        assert last[1]==("38" if last[0]=="M101" else "9")
        assert first[2]==last[2] and last[-1]=="2"
        assert float(last[3])-float(first[3])>3.
        assert float(last[5])-float(first[5])>3.
        assert float(last[7])-float(first[7])>3.


def market():
    import playbot
    name="hoshi_market"
    path=Path("tmp")/("market_"+uuid.uuid4().hex+".bin")
    check="evalf "+str(Path(__file__).resolve().with_name("test_hoshi_market.sk"))
    steps=["wait 1420","goto 188 22 7400","goto 193 22 6400","untilmap M103 16300",
           "wait 2320",check,"shot hoshi_market_west","goto 16 30 8200","goto 23 29 9000",
           "until G012 17800","wait 1270",check,"shot hoshi_market_parked","wait 760"]
    _,late=playbot._launch(name,"M102",178,22,steps,choice="0,0",vars_="G100,G010,G011",
        lead="P100",lv="10",extra=["clock 14","hoshisave "+path.as_posix()],quiet=True,hidden=True,secs=150)
    log=(ROOT/"_art/preview/bot"/name/"log.txt").read_text(errors="replace")
    rows=[s.split() for s in re.findall(r"\[MARKET\] (.*)",log)]
    print(*rows,sep="\n")
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread","NOT reached","STUCK","AN ERROR","NOT set","missing scene actor"))
    assert rows[0][1]=="0" and rows[-1][1:3]==["1","3"]
    assert "[WHEELS]" in log and "[BUYERS]" in log
    assert log.count("MSG Cart Driver:")==2 and log.count("MSG Merchant:")==2
    assert "[MARKET-SAVE] M103" in log and rows[0][-2:]==["11.5","14.5"]
    src=Path(playbot.TOOL)/path
    (ROOT/"_art/preview/bot"/name/"state.bin").write_bytes(src.read_bytes())
    src.unlink()


def resume():
    import playbot
    name="hoshi_resume"
    check="evalf "+str(Path(__file__).resolve().with_name("test_hoshi_market.sk"))
    payload=(ROOT/"_art/preview/bot/hoshi_market/state.bin").read_bytes()
    assert len(payload)>1024
    saves=Path(playbot.TOOL)/"savedata"
    saves.mkdir(exist_ok=True)
    slot=next(n for n in range(90,97) if not (saves/f"save{n:03d}.bin").exists())
    dest=saves/f"save{slot:03d}.bin"
    with dest.open("xb") as out:
        out.write(payload)
    try:
        steps=["untilmap M103 24000","wait 2270",check,"goto -1 30 8400",
               "untilmap M102 14300","wait 1750","goto 193 22 8400","untilmap M103 15600",
               "wait 2020",check,"goto 16 30 8200","goto 23 29 9000","until G012 16800",
               "wait 1340",check,"goto 16 30 7200","goto 23 29 7400","wait 910",check]
        _,late=playbot._launch(name,"M903",17,11,steps,choice="0,0",vars_="G000",
            lead="P100",lv="10",extra=[f"loadsave {slot}"],quiet=True,hidden=True,secs=185)
        log=(ROOT/"_art/preview/bot"/name/"log.txt").read_text(errors="replace")
        rows=[s.split() for s in re.findall(r"\[MARKET\] (.*)",log)]
        print(*rows,sep="\n")
        assert not late and "BOT finished" in log and "LOADSAVE done on M103" in log
        assert not any(s in log for s in ("Exception in thread","NOT reached","STUCK","AN ERROR","NOT set","missing scene actor"))
        assert [r[1] for r in rows]==["0","0","1","1"] and rows[-1][2]=="3"
        assert log.count("MSG Cart Driver:")==2 and log.count("MSG Merchant:")==2
        assert log.count("[MARKET-ACTOR] 21 cart")==log.count("[MARKET-ACTOR] 186 cart")==2
    finally:
        if dest.exists() and dest.read_bytes()==payload:
            dest.unlink()


class Escort(unittest.TestCase):
    def test_market_rebuild(self):
        import gen_maps
        raw={m:{"event":gen_maps.make(m)[1].ev} for m in ("M102","M103")}
        arrival=raw["M103"]["event"]["#14#"]["page"][1]
        block=arrival["cmdblock"][0]["cmdblocks"][0]
        if block[-1]["cmd"]=="cmd_showmsg":
            block.append(dict(cmd="cmd_compute",lvar="G1227",op="=",rvar=3))
        before=[c for c in block if c["cmd"]=="cmd_showmsg"]
        hoshi_cart.market(raw)
        once=deepcopy(raw)
        hoshi_cart.market(raw)
        self.assertEqual(once,raw)
        staged=arrival["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual(before,[c for c in staged if c["cmd"]=="cmd_showmsg"])
        self.assertEqual(staged[-3],hoshi_cart.setv("G012"))
        self.assertEqual(staged[-1]["rvar"],3)
        self.assertEqual(raw["M103"]["event"]["#186#"]["lead"],185)
        self.assertEqual(raw["M103"]["event"]["#185#"]["reqs0"],
                         raw["M102"]["event"]["#9#"]["reqs0"])

    def test_source_and_shipped(self):
        import gen_maps
        path=ROOT/"_tools/rpgcobo-tool/project/data/map.json"
        shipped=json.loads(path.read_bytes())
        for mid in ("M101","M102"):
            for events in (gen_maps.make(mid)[1].ev,shipped[mid]["event"]):
                cart_id,=[k for k,e in events.items() if e.get("mdlid")=="EP350" and e.get("lead")]
                driver=events["#%s#"%events[cart_id]["lead"]]
                self.assertEqual(driver.get("mdlid"),"EP341")
                self.assertEqual(driver.get("moveaction"),"rt_follow")
                broken=deepcopy(events)
                broken[cart_id]["lead"]=int(cart_id[1:-1])
                hoshi_cart.hitch(broken)
                hoshi_cart.hitch(broken)
                self.assertEqual(events,broken)

    def test_no_self_followers(self):
        maps=json.loads((ROOT/"_tools/rpgcobo-tool/project/data/map.json").read_bytes())
        for mid,m in maps.items():
            for key,e in m.get("event",{}).items():
                if e.get("moveaction")=="rt_follow" and e.get("lead"):
                    leader="#%s#"%e["lead"]
                    self.assertNotEqual(leader,key,mid)
                    self.assertIn(leader,m["event"],mid)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--engine":
        globals()[sys.argv[2]]()
    else:
        unittest.main()
