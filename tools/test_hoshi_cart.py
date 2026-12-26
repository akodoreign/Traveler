"""Exercise the escort on both sides of the Wall's coast exit."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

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


class Escort(unittest.TestCase):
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
