"""Howl -> White Gravel. Run with python -E tools/test_phoenix_rendezvous.py.
Add --engine for a hidden end-to-end event run on the integrated game data.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

import phoenix_rendezvous as pr

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "_tools" / "rpgcobo-tool" / "project" / "data"


def commands(value):
    if isinstance(value, dict):
        if "cmd" in value:
            yield value
        for child in value.values():
            yield from commands(child)
    if isinstance(value, list):
        for child in value:
            yield from commands(child)


class PhoenixTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = json.loads((DATA / "map.json").read_bytes())
        cls.maps = {k: raw[k] for k in ("M297", "M940", "M653", "M302")}
        cls.vars = json.loads((DATA / "gvar.json").read_bytes())
        pr.apply(cls.maps, cls.vars)
        cls.town = cls.maps["M297"]["event"]
        cls.inn = cls.maps["M940"]["event"]

    def test_repeat_and_partial_rebuild(self):
        import gen_maps as gm
        for rebuild in ((), ("M297",), ("M940",), ("M297", "M940")):
            with self.subTest(rebuild=rebuild):
                copy = deepcopy(self.maps)
                for mid in rebuild:
                    copy[mid]["event"] = deepcopy(gm.make(mid)[1].ev)
                pr.apply(copy, self.vars)
                once = deepcopy(copy)
                pr.apply(copy, self.vars)
                self.assertEqual(copy, once)
                self.assertEqual(len([c for c in commands(copy) if "trialGuestJoin" in c.get("code", "")]), 1)
                self.assertEqual(len([c for c in commands(copy["M297"]) if c.get("itemid") == "I177"]), 1)

    def test_actors_and_gates(self):
        self.assertEqual(self.town["#93#"]["dest"]["mapid"], "M940")
        self.assertEqual(self.inn["#1#"]["dest"]["mapid"], "M297")
        self.assertEqual(self.town["#137#"]["mdlid"], self.maps["M653"]["event"]["#14#"]["mdlid"])
        self.assertEqual(self.inn["#4#"]["mdlid"], self.maps["M653"]["event"]["#15#"]["mdlid"])
        self.assertEqual(self.town["#139#"]["mdlid"], "EP504")
        self.assertEqual(self.inn["#2#"]["role"], "hotel")
        self.assertEqual(self.town["#14#"]["mdlid"], "EP438")
        for flag in pr.VARIABLES:
            self.assertIs(self.vars[flag]["defval"], False)
        for mid, key in (("M297", "#137#"), ("M297", "#140#"), ("M297", "#138#"), ("M940", "#5#")):
            event = self.maps[mid]["event"][key]
            self.assertEqual(event["page"][0]["reqs"], event["reqs0"])
            self.assertIn(pr.req("G1731", False), event["reqs0"])
            _, x, z, _ = event["pos"]
            self.assertGreater(x, 0)
            self.assertIn('"'+mid+'", %.1f, %.1f' % (event["pos"][0] / 2, z / 2), pr.MARKER)
        court = list(commands(self.maps["M653"]))
        self.assertTrue(any(c.get("lvar") == "G698" and c.get("rvar") is True for c in court))
        self.assertFalse(any(c.get("lvar") == "G698" for c in commands(self.town["#17#"])))

    def test_walk_lanes(self):
        import gen_maps as gm
        import exittour
        for mid, event, dest in (("M297", "#136#", 106), ("M297", "#139#", 88), ("M940", "#4#", 13)):
            m, ev = gm.make(mid)
            seen, blocked, heights = exittour.reach_map(m, ev)
            x, y, z, _ = self.maps[mid]["event"][event]["pos"]
            for i in range(min(x, dest), max(x, dest) + 1):
                self.assertTrue(seen[z, i] and not blocked[z, i] and heights[z, i] == y, (mid, i, z))

    def test_order_resume_wait_and_guest_outcomes(self):
        for legacy in (False, True):
            for join in (0, 1, 2):
                with self.subTest(legacy=legacy, join=join):
                    self.run_story(legacy, join)

    def run_story(self, legacy, join):
        state = {"G683": True, "G696": True, "G701": legacy, "G698": legacy}
        log = []
        hour = 6
        accept = False

        def active(conditions):
            import operator
            checks={"==":operator.eq,">=":operator.ge,"<=":operator.le}
            return all(checks[r["op"]](state.get(r["lvar"], False),r["rvar"]) for r in conditions or [])

        def run(block):
            nonlocal hour
            for cmd in block:
                k = cmd["cmd"]
                if k == "cmd_if":
                    blocks = cmd["cmdblocks"]
                    run(blocks[0] if active(cmd["reqs"]) else blocks[1] if len(blocks) > 1 else [])
                elif k == "cmd_choices":
                    run(cmd["cmdblocks"][0 if accept else 1])
                elif k == "cmd_compute":
                    state[cmd["lvar"]] = cmd["rvar"]
                elif k == "cmd_script":
                    code = cmd["code"]
                    if '::rpgvar["G1858"]' in code:
                        state["G1858"]=5 <= hour < 7 if "h>=5." in code else 6 <= hour < 7.5 or 18 <= hour < 19.5
                    elif "clock.hour" in code:
                        key, start, end = re.search(r'"(G\d+)".*>= ([\d.]+).*< ([\d.]+)', code).groups()
                        state[key] = float(start) <= hour < float(end)
                    elif "waitForSceneHour" in code:
                        hour = float(re.search(r"\(([\d.]+)\)", code)[1])
                    elif "trialGuestJoin" in code:
                        state["G1734"] = join
                log.append(cmd)

        def fire(event):
            if not active(event.get("reqs0")):
                return
            page = next((p for p in reversed(event["page"]) if active(p.get("reqs"))), None)
            if page:
                run(page["cmdblock"])

        def resume():
            nonlocal state
            state = json.loads(json.dumps(state))
            for event in (self.town["#17#"], self.town["#137#"], self.town["#138#"], self.inn["#5#"]):
                if event.get("memo") == pr.TAG and not state.get("G1731"):
                    continue
                fire(event)

        fire(self.town["#143#"])
        if not legacy:
            self.assertEqual(state["G1227"],397)
        fire(self.town["#17#"])
        resume()
        if not legacy:
            self.assertEqual(state["G1227"],394)
            fire(self.town["#141#"])
            fire(self.maps["M302"]["event"]["#78#"])
            resume()
            self.assertEqual(state["G1227"],395)
            fire(self.town["#142#"])
            resume()
            self.assertEqual(state["G1227"],396)
            fire(self.town["#136#"])
            resume()
        self.assertEqual(state["G1227"], 255)
        fire(self.town["#138#"])
        fire(self.inn["#5#"])
        self.assertFalse(state.get("G1921"))
        fire(self.town["#137#"])
        resume()
        self.assertEqual(state["G1227"], 259)
        fire(self.town["#138#"])
        self.assertFalse(state.get("G1921"))
        fire(self.town["#140#"])
        resume()
        self.assertEqual(state["G1227"], 256)
        self.assertFalse(state.get("G1730"))
        fire(self.town["#138#"])
        self.assertFalse(state.get("G1921"))
        self.assertEqual(hour, 6)
        # Natural arrival or an accepted wait.
        if legacy:
            hour = 15
        accept = True
        fire(self.town["#138#"])
        self.assertEqual(hour, 15 if legacy else 12)
        resume()
        self.assertEqual(state["G1227"], 257)
        self.assertFalse(state.get("G1730"))
        accept = False
        fire(self.inn["#5#"])
        self.assertFalse(state.get("G1731"))
        if legacy:
            hour = 22
        accept = True
        fire(self.inn["#5#"])
        resume()
        self.assertEqual(hour, 22 if legacy else 19)
        for step in (1, 2):
            self.assertEqual(state["G1755"], step)
            self.assertEqual(state["G1227"], 413 + step)
            self.assertTrue(state["G1923"])
            self.assertFalse(state.get("G1730") or state.get("G1731"))
            self.assertFalse(state.get("G1926"))
            fire(self.inn["#5#"])
            fire(self.inn[f"#{5 + step}#"])
            resume()
        self.assertEqual(state["G1755"], 0)
        self.assertTrue(state["G1926"])
        self.assertFalse(state["G1923"])
        self.assertEqual(hour, 22 if legacy else 19)
        self.assertTrue(state["G1730"] and state["G1731"])
        self.assertEqual(state["G698"], legacy)
        self.assertEqual(state["G1734"], join)
        self.assertEqual(state["G1227"], 246)
        self.assertEqual(sum("trialGuestJoin" in c.get("code", "") for c in log), 1)
        self.assertEqual(sum(c.get("itemid") == "I177" for c in log), int(not legacy))
        self.assertEqual(sum("sceneWalk" in c.get("code", "") for c in log), 3 if legacy else 5)


def engine():
    import playbot
    name = "phoenix_rendezvous"
    with tempfile.TemporaryDirectory() as d:
        report = Path(d) / "phoenix_check.sk"
        report.write_text('''local st = ::rpgstage, r = ::Rokugan, c = r.clock;
local g = r.mkGoal( st.mapid, r.mkRoad( st.mapid));
printf( "[PHX] %S %d %d %d %S %S %S %S\\n", st.mapid, int( ::rpgvar["G1227"] || 0),
    c.day(), int( c.hour()), g ? g[0] : "none", "" .. !!::rpgvar["G1730"],
    "" .. !!::rpgvar["G1731"], "" .. !!::rpgvar["G698"]);''', encoding="utf8")
        check = "evalf " + str(report)
        from test_camellia_dawn import READ, WATCH, REPORT, WALK
        dawn = [s.replace("@name",name) for s in READ+WATCH+REPORT+WALK if not s.startswith("evalf ")]
        steps = [*dawn,
                 "until G1924 35000", "untilmap M297", check,
                 "warp M297 106 6", "wait 700", "shot phoenix_rendezvous_jetty", "talkto 106 8",
                 "until G1920 22000", "untilmap M297", check,
                 "warp M297 94 19", "wait 700", "talkto 94 22",
                 "until G1925 13000", "untilmap M297", check,
                 "warp M297 90 18", "wait 700", "talkto 90 21", "wait 1300", "shot phoenix_rendezvous_rider",
                 "until G1921 18000", "untilmap M297", check,
                 "warp M940 14 11", "wait 700", "talkto 12 11", "wait 1100", "shot phoenix_rendezvous_gendo",
                 "untilmap M940 24500", "wait 920", check,
                 "goto 19 12.5 8700", "face 19 15", "wait 475", "hold z 110", "wait 1480",
                 "untilmap M940 18500", "wait 920", check,
                 "goto 16.6 11.5 7100", "goto 14 11 7400", "face 12 11", "wait 475", "hold z 110",
                 "until G1730 32000", "untilmap M940", check, "vars G1734 G1922 G1923", "wait 600"]
        _, late = playbot.launch(name, "M297", 80, 16, steps, vars_="G673,G683,G696", lead="P104", lv="44",
                                 hidden=True, quiet=True, choice="0,0", secs=355, extra=["clock 5.5"])
    log = (ROOT / "_art" / "preview" / "bot" / name / "log.txt").read_text(errors="replace")
    checks = re.findall(r"\[PHX\] (M\d+) (\d+) (\d+) (\d+) (\w+) (\w+) (\w+) (\w+)", log)
    print(checks)
    assert not late and "BOT finished" in log and "missing scene actor" not in log and "NOT set" not in log
    assert [(r[0], int(r[1]), int(r[3])) for r in checks] == [
        ("M297", 255, 6), ("M297", 259, 6), ("M297", 256, 6), ("M297", 257, 12),
        ("M940", 414, 19), ("M940", 415, 19), ("M940", 246, 19)]
    assert len({r[2] for r in checks}) == 1
    assert [r[4] for r in checks] == ["M297", "M297", "M297", "M940", "M940", "M940", "M628"]
    assert all(r[5:] == ("false", "false", "false") for r in checks[:-1])
    assert "var G1734 = 2" in log and "var G1923 = false" in log
    assert checks[-1][5:] == ("true", "true", "false")


if __name__ == "__main__":
    if "--engine" in sys.argv:
        engine()
    else:
        unittest.main()
