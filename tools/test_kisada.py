"""The Last Watch."""
import json
from pathlib import Path
from copy import deepcopy
import subprocess
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "_tools/rpgcobo-tool"
PROJECT = TOOL / "project"
PREVIEW = ROOT / "_art/preview"


def db(name):
    return json.loads((PROJECT / "data" / (name + ".json")).read_bytes())


def battle():
    import engine_lock
    PREVIEW.mkdir(exist_ok=True, parents=True)
    log = PREVIEW / "watch-battle.txt"
    args = [str(TOOL / "rpgcobo.exe"), "-testplay", "-battle", "M001", "176", "-debuglv", "8",
            "-rtfast", "-rtlead", "P100", "-rtparty", "P100,P120", "-rtbot", "evalf,../../tools/test_kisada.sk"]
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    with log.open("w") as out:
        proc = engine_lock.launch(args, cwd=TOOL, stdout=out, stderr=subprocess.STDOUT, startupinfo=startup)
        try:
            end = time.monotonic() + 90
            while proc.poll() is None and time.monotonic() < end:
                text = log.read_text(errors="replace")
                if any(s in text for s in ("BOT finished", " threw ", "Exception in thread", "compile error")):
                    break
                time.sleep(.25)
        finally:
            engine_lock.stop(proc)
    text = log.read_text(errors="replace")
    print("\n".join(row for row in text.splitlines() if "[WATCH]" in row or "weak hit" in row))
    assert "[WATCH] complete" in text
    assert not any(x in text for x in (" threw ", "Exception in thread", "compile error"))


class Watch(unittest.TestCase):
    def test_access(self):
        import kisada
        import gen_maps as g
        maps=db("map")
        self.assertEqual(str(maps).count("W164"),1)
        self.assertIn("W164",str(maps["M504"]["event"]["#11#"]))
        for kind in ("store","enemy","player","item"):
            self.assertNotIn("W164",str(db(kind)))
        for fresh in (False,True):
            m={mid:dict(event=g.make(mid)[1].ev if fresh else maps[mid]["event"].copy()) for mid in ("M140","M504")}
            kisada.stage(m,g)
            kisada.stage(m,g)
            for mid, nums in [("M504",[11]),("M140",range(87,92))]:
                for n in nums:
                    key=f"#{n}#"
                    self.assertEqual(m[mid]["event"][key],maps[mid]["event"][key])
        flags={}
        kisada.variables(flags)
        gv=db("gvar")
        for k,v in flags.items():
            self.assertEqual(gv[k],v)
            self.assertIs(v["defval"],False)
        groups=[group for group in maps["M001"]["encount"] if group["gid"]==176]
        self.assertEqual(len(groups),1)
        self.assertEqual(groups[0]["mapid"],"M814")
        self.assertEqual(groups[0]["rate"],0)
        self.assertEqual([e["id"] for e in groups[0]["enemies"]],["E589","E588","E589"])

    def test_relief(self):
        road = db("map")["M140"]["event"]
        def visible(n, flags):
            event = road[f"#{n}#"]
            for i, page in reversed(list(enumerate(event["page"]))):
                rules = page.get("reqs") or event.get(f"reqs{i}") or []
                self.assertTrue(rules)
                self.assertTrue(all(r["op"] == "==" for r in rules))
                if all((r["lvar"] in flags) == r["rvar"] for r in rules):
                    return i
            return -1
        for phase, expected in enumerate([(-1, -1), (0, -1), (1, 0), (1, 1), (2, 2), (-1, -1)]):
            flags = {"G286", "G1320"} | {f"G{1870+i}" for i in range(phase)}
            for i, n in enumerate((87, 88)):
                self.assertEqual(visible(n, flags), expected[i])
                for key in ("G286", "G1320", "G1870"):
                    self.assertEqual(visible(n, flags - {key}), -1)

    def test_gear(self):
        import kisada
        w,s,e=db("weapon"),db("skill"),db("enemy")
        self.assertTrue(w["W164"]["rt_unsellable"])
        self.assertEqual(w["W117"]["price"],575)
        stores=db("store")
        for shop in ("R110","R113","R114"):
            available=[v["dataid"] for v in stores[shop]["items"] if not v["reqs"]]
            self.assertEqual(available.count("W117"),1)
        self.assertTrue(all(w["W164"]["PATK"]>item["PATK"] for k,item in w.items()
                            if k!="W164" and item and item.get("eqtype")==7))
        self.assertEqual([k for k,item in w.items() if item and item.get("skillid")=="S114"],["W164"])
        self.assertEqual(s["S114"]["elembits"],(1<<11)|(1<<3))
        self.assertEqual(s["S114"]["atknum"],[1,1])
        self.assertNotIn("rt_tainted_foe",e["E998"])
        for k in ("E588","E589"):
            self.assertTrue(e[k]["rt_tainted_foe"])
        for db_, fn in [(w,kisada.equip),(s,kisada.attack),(e,kisada.tag)]:
            clone=deepcopy(db_)
            fn(clone)
            self.assertEqual(db_,clone)


if __name__ == "__main__":
    if "--battle" in sys.argv:
        battle()
    else:
        unittest.main()
