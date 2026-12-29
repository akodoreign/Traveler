"""Check the groom's two painting replies, dance, matches and courtyard greeting.

--engine runs normal speech and substitutes only bout results for repeatable losses.
--check verifies those logs again. Use test_gallery for the full playable tournament.
"""
import json
from pathlib import Path
import re
import sys
import unittest

from court_gallery import exchange
from test_gallery import INTERACT, PROJECT, ROOT, commands
from test_kaiu_mami import key

NAME = "Kaiu Yutaka"
ROLE = "kaiu_yutaka"
BUST = "npc_kaiu_yutaka"
WALL, JUDGES, WIN, LOSS, DANCE = 1891080987, -79047115, 894864625, 2106875616, 1803478191
QUESTION, FIRE, BIRD, YARD = -225293621, 334400742, -2032082276, -550511173
KEYS = [WALL, JUDGES, WIN, LOSS, DANCE, QUESTION, FIRE, BIRD, YARD]
LEGACY = -1121797565
PRIZE = "For spirit, Shizue-san. You earned it."
VO = PROJECT / "resource/voice_en"
BOUTS = ("bard", "matsu", "wall")
OUTCOMES = dict(early=(2,), middle=(1, 2), final=(1, 1, 2), win=(1, 1, 1))


def lines(block):
    return [c for c in commands(block) if c["cmd"] == "cmd_showmsg" and c["name"] == NAME]


def keys(block):
    return [key(NAME, c["text"]) for c in lines(block)]


class TestYutaka(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.index = json.loads((VO / "index.json").read_bytes())["lines"]
        cls.hall = cls.world["M511"]["event"]["#11#"]["page"]
        cls.take = cls.world["M511"]["event"]["#102#"]["page"][0]["cmdblock"]
        cls.watch = cls.world["M511"]["event"]["#103#"]["page"][0]["cmdblock"]
        cls.gallery = cls.world["M499"]["event"]["#20#"]
        cls.yard = cls.world["M560"]["event"]["#8#"]

    def test_actor(self):
        cast = json.loads((ROOT / "tools/voice_recorder/cast.json").read_bytes())
        self.assertIn(ROLE, cast["voices"])
        for table in [cast["map"], json.loads((ROOT / "tools/_speaker_voices.json").read_bytes())]:
            self.assertEqual([n for n, a in table.items() if a == ROLE], [NAME])
        found = set()
        for mid, area in self.world.items():
            for eid, ev in area.get("event", {}).items():
                if ev.get("mdlid") == "EP570":
                    found.add((mid, eid))
                if lines(ev):
                    self.assertIn((mid, eid), (("M499", "#20#"), ("M511", "#104#"), ("M511", "#102#")))
        self.assertEqual(found, {("M499", "#20#"), ("M560", "#8#"), ("M511", "#104#"), ("M511", "#102#"),
                                 ("M511", "#115#")})
        dinner=self.world["M511"]["event"]["#115#"]["page"]
        self.assertEqual([(r["trigger"],r["cmdblock"]) for r in dinner],[(0,[])])
        self.assertTrue((PROJECT / "resource/bust" / BUST / "neutral.png").is_file())
        data = (PROJECT / "plugin/rokugan/RokuganBustData.sk").read_text("utf-8")
        self.assertIn('["Kaiu Yutaka"] = "npc_kaiu_yutaka",', data)
        sumai = (PROJECT / "plugin/rokugan/RokuganSumai.sk").read_text("utf-8")
        self.assertRegex(sumai, 'sumai_wall = .*"EP850".*face = "npc_kaiu_yutaka".*name = "Kaiu Yutaka"')
        moods = json.loads((ROOT / "tools/bust_emotions.json").read_bytes())
        for row in lines([self.gallery, self.hall, self.take]):
            self.assertEqual(row["emo"], moods[NAME + "\t" + row["text"]])

    def test_mami_neighbor(self):
        routes = json.loads((VO / "events.json").read_bytes())
        scoped = [(mid, event, page, name) for mid, events in routes.items()
                  for event, pages in events.items() for page, names in pages.items()
                  for name, actor in names.items() if actor == ROLE]
        self.assertEqual(scoped, [("M560", "8", "0", NAME)])
        self.assertEqual(routes["M560"]["9"]["0"], {"Kaiu Mami": "kaiu_mami"})
        msg = self.yard["msg"]
        self.assertEqual(key("@npc/" + ROLE, msg), YARD)
        for title in [NAME, ""]:
            self.assertNotIn(str(key(title, msg)), self.index)
        hook = (PROJECT / "plugin/rokugan/RokuganVoice.sk").read_text("utf-8")
        row = ROLE + ' = { model = "EP570", name = "Kaiu Yutaka", emo = "neutral",\n\t\ttext = ' + json.dumps(msg)
        self.assertEqual(hook.count(row), 1)

    def test_gallery_and_dance(self):
        import gen_maps
        block = self.gallery["page"][0]["cmdblock"]
        self.assertEqual(keys(block), [WALL, JUDGES, QUESTION, FIRE, BIRD])
        self.assertEqual(block[1]["reqs"], [gen_maps.flag("G1880", False)])
        self.assertEqual(lines(block[1]), lines(gen_maps.PAINT))
        ask, choice = block[2:4]
        fire, nest = (a[0] for a in choice["cmdblocks"])
        self.assertEqual(block[2:4], exchange(NAME, ask["text"], choice["text0"], fire["text"],
                                             choice["text1"], nest["text"], emotions=("neutral", "happy", "happy")))
        self.assertEqual(block[4]["lvar"], "G1880")
        dancers = [self.world["M511"]["event"][f"#{n}#"]["page"] for n in (104,105,106)]
        self.assertEqual(lines(dancers[0]), lines(gen_maps.DANCE))
        self.assertEqual([keys(c) for c in dancers], [[DANCE], [], []])
        self.assertEqual(keys(self.hall[5]), [])

    def test_all_results(self):
        import gen_maps
        invitation = self.hall[1]["cmdblock"][0]["cmdblocks"][0][1]
        self.assertEqual(invitation["cmdblocks"][1], [])
        bracket = invitation["cmdblocks"][0]
        self.assertEqual(lines(bracket), [])
        self.assertEqual(lines(self.take)[::-1], lines(gen_maps.BRACKET))
        self.assertEqual(keys(self.take), [LOSS, LOSS, LOSS, WIN])
        for route, results in OUTCOMES.items():
            with self.subTest(route=route):
                played, heard, items, flags = [], [], [], {}

                def run(block):
                    for cmd in block:
                        op = cmd["cmd"]
                        if op == "cmd_compute":
                            flags[cmd["lvar"]] = cmd["rvar"]
                        elif op == "cmd_script" and "sumai_" in cmd["code"]:
                            rival = re.search('sumai_([a-z]+)', cmd["code"]).group(1)
                            flags["G1231"] = results[len(played)]
                            played.append(rival)
                        elif op == "cmd_if":
                            condition, = cmd["reqs"]
                            self.assertEqual(condition["op"], "==")
                            branch = int(flags[condition["lvar"]] != condition["rvar"])
                            if branch < len(cmd["cmdblocks"]):
                                run(cmd["cmdblocks"][branch])
                        elif op == "cmd_itemop":
                            items.append((cmd["itemid"], cmd["num"]))
                        elif op == "cmd_showmsg" and cmd["name"] == NAME:
                            heard.append(cmd["text"])

                run(bracket)
                self.assertEqual((heard, items, flags["G1227"]), ([], [], 374))
                run(self.take)
                self.assertEqual((flags["G1788"], flags["G1227"]), (5, 375))
                run(self.watch)
                self.assertEqual(tuple(played), BOUTS[:len(results)])
                self.assertEqual(heard, ["You moved me. Nobody moves me." if route == "win" else PRIZE])
                self.assertEqual(items, [("W137", 1)])
                self.assertEqual(bool(flags.get("G494")), route == "win")
                self.assertTrue(flags["G491"])
                self.assertEqual(flags["G1227"], 359)

    def test_pack(self):
        data = (VO / "voice51.pak").read_bytes()
        self.assertEqual({int(k) for k, v in self.index.items() if v[0] == 51}, set(KEYS))
        self.assertEqual(self.index[str(LEGACY)][0], 1)
        pos = 0
        for k in KEYS:
            pack, offset, size = self.index[str(k)]
            self.assertEqual((pack, offset), (51, pos))
            self.assertEqual(data[pos:pos+4], b"OggS")
            pos += size
        self.assertEqual(pos, len(data))


def engine(case, verify=False):
    name = "yutaka_" + case
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    flags, answer, mid = "G489", "0", "M511"
    if case == "yard":
        mid, x, z = "M560", 54, 24
        steps = ["wait 2700", "talkto 54 26", "wait 1700", check, "shot " + name + "_speaker", "wait 5400"]
        expect = [YARD]
    elif case in ("fire", "bird"):
        x, z = 70, 60
        flags += ",G1875,G1876,G1877"
        if case == "bird":
            flags += ",G1880"
            answer = "1"
        steps = ["wait 2500", "warp M499 16 24", "wait 2300", "face 16 26", *INTERACT,
                 "until G1880 48000" if case == "fire" else "wait 13600", "wait 660", check]
        expect = [WALL, JUDGES, QUESTION, FIRE] if case == "fire" else [QUESTION, BIRD]
    elif case in OUTCOMES:
        x, z = 52, 31
        flags += ",G1875,G1876,G1877,G1878,G1879,G1880,G1881,G1882,G1883,G492=1"
        answer = "0,1"
        from test_gallery import receive_prize
        steps = ["wait 2500", check, "talkto 52 34", *receive_prize(), "wait 2400", check]
        expect = [WIN if case == "win" else LOSS]
    elif case == "dance":
        x, z = 52, 31
        flags += ",G491,G493,G495,G497,G498,G501"
        answer = "0,0,0"
        steps = ["wait 2500", "talkto 52 34", "until G1789 48000", "wait 550",
                 "goto 46 42 10500", "face 44 42", "wait 355", "hold z 106", "wait 23500"]
        expect = [DANCE]
    else:
        raise ValueError(case)
    if not verify:
        import playbot
        _, late = playbot.launch(name, mid, x, z, steps, lead="P103", vars_=flags, choice=answer,
                                 hidden=True, quiet=True, fast=False, secs=176, extra=["hear", "yutakacase " + case])
        assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not any(bad in log for bad in
        (" threw ", "NOT reached", "AN ERROR", "BOT STUCK", "Exception in thread", "NOT set", "[RT] voice:"))
    for kind in ("SAY", "END"):
        heard = [int(k) for k in re.findall(r"HEAR " + kind + r" (-?\d+)", log)]
        assert [k for k in heard if k in KEYS + [LEGACY]] == expect, (kind, heard, expect)
    assert not any("HEAR CUT " + str(k) in log for k in expect)
    if case in OUTCOMES:
        matches = re.findall(r"\[YUTAKA\] sumai_([a-z]+) (\d)", log)
        assert matches == list(zip(BOUTS, map(str, OUTCOMES[case]))), matches
        # The speech trace and both message frames log the same prize text.
        # Check the actual number of W137 items on either side of the bout.
        states = re.findall(r"\[YUTAKA\] M511 (\d+) (\d+) (\d+)", log)
        assert states == [("0", "0", "0"), ("1", "1", str(int(case == "win")))], states
        assert "Got the Jade Tanto." in log
    elif case == "yard":
        assert "[YUTAKA] visible " + BUST in log and (folder / (name + "_speaker.png")).is_file()
    elif case == "dance":
        assert "Then I'll dance like a siege." in log and "Got the Jade-inlaid War Fans." in log
    else:
        assert "[YUTAKA] M499 1" in log
    print(name, "PASS")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for test in sys.argv[2:] or ["early", "final", "middle", "win", "yard", "fire", "bird", "dance"]:
            engine(test, sys.argv[1] == "--check")
    else:
        unittest.main()
