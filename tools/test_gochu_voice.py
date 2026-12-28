"""Gochu's two investigations and his return with the porters.

Static checks by default. Run --engine [case ...] in a playable checkout.
Use --check on the same cases to read the recorded logs without starting a game.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "_tools/rpgcobo-tool/project"
VO = P / "resource/voice_en"
ACTOR = "Gochu"
SWING, JOKE, CAMP, RIDGE, FOOD = "-773113540", "1841844214", "1077582441", "590505366", "-1012947958"
PLEA, BLOOD, SHAKE, LORDS, CARTS = "-1124360429", "-888376970", "-1046766016", "206108622", "-642885090"
EMOTIONS = {
    SWING: "worried", JOKE: "hurt", CAMP: "surprised", RIDGE: "determined",
    FOOD: "happy", PLEA: "worried", BLOOD: "worried", SHAKE: "worried",
    LORDS: "worried", CARTS: "determined",
}
# Unicorn investigation, autumn rice, starting zeni, choice, paid, expected speaker keys.
HILL = {
    "camp": (True, True, 0, None, 0, [SWING, JOKE, CAMP, RIDGE, BLOOD]),
    "rice": (True, False, 300, 0, 300, [SWING, JOKE, FOOD, RIDGE, BLOOD]),
    "short": (True, False, 299, 0, 0, [SWING, JOKE, PLEA, BLOOD]),
    "watch": (True, False, 300, 1, 0, [SWING, JOKE, BLOOD]),
    "coins": (False, False, 500, 0, 500, [SHAKE, JOKE, FOOD, RIDGE, BLOOD]),
    "empty": (False, False, 499, 0, 0, [SHAKE, JOKE, LORDS, BLOOD]),
    "listen": (False, False, 500, 1, 0, [SHAKE, JOKE, BLOOD]),
}
MINES = {"porters": True, "dragon": False}


def load(f):
    return json.loads(f.read_bytes())


def walk(commands, path=()):
    for n, c in enumerate(commands):
        if c["cmd"] == "cmd_showmsg" and c["name"] == ACTOR:
            yield path + (n,), key(ACTOR, c["text"]), c["emo"], c["text"]
        for branch, nested in enumerate(c.get("cmdblocks", ())):
            yield from walk(nested, path + (n, branch))


def visits(events):
    for event, row in events.items():
        for page, data in enumerate(row.get("page", ())):
            yield from walk(data["cmdblock"], (event, page))


def play(commands, state, choice=None):
    """Interpret just the branches and state changes used in these two scenes."""
    spoken = []
    for c in commands:
        cmd = c["cmd"]
        if cmd == "cmd_if":
            active = True
            for req in c["reqs"]:
                left, right = state.get(req["lvar"], False), req["rvar"]
                assert req["op"] in ("==", ">=")
                active &= left == right if req["op"] == "==" else left >= right
            index = 0 if active else 1
            if index < len(c["cmdblocks"]):
                spoken += play(c["cmdblocks"][index], state, choice)
        elif cmd == "cmd_choices":
            assert choice in (0, 1)
            spoken += play(c["cmdblocks"][choice], state)
        elif cmd == "cmd_compute":
            assert c["op"] == "="
            state[c["lvar"]] = c["rvar"]
        elif cmd == "cmd_moneyop":
            assert c["op"] == 1
            state["MONEY"] -= c["amount"]
        elif cmd == "cmd_itemop":
            assert c["op"] == 0
            state[c["itemid"]] = state.get(c["itemid"], 0) + c["num"]
        elif cmd == "cmd_showmsg":
            if c["name"] == ACTOR:
                spoken.append(key(ACTOR, c["text"]))
        else:
            raise AssertionError(cmd)
    return spoken


class TestGochu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = load(P / "data/map.json")
        cls.hill = cls.world["M374"]["event"]
        cls.mines = cls.world["M405"]["event"]
        cls.bell = cls.hill["#4#"]["page"][0]["cmdblock"]
        cls.graves = cls.mines["#3#"]["page"][1]["cmdblock"]

    def test_identity(self):
        self.assertEqual(self.hill["#3#"]["mdlid"], "EP671")
        self.assertEqual(load(P / "resource/enemy_pic.json")["EP671"]["name"]["en"], ACTOR)
        self.assertTrue((P / "resource/bust/npc_gochu/neutral.png").is_file())
        self.assertIn('["Gochu"] = "npc_gochu"', (P / "plugin/rokugan/RokuganBustData.sk").read_text("utf8"))
        cast = load(ROOT / "tools/voice_recorder/cast.json")
        self.assertIn("gochu", cast["voices"])
        for table in (cast["map"], load(ROOT / "tools/_speaker_voices.json")):
            self.assertEqual([n for n, v in table.items() if v == "gochu"], [ACTOR])
        routes = load(VO / "events.json")
        for mid, event, page in (("M374", "4", "0"), ("M405", "3", "1")):
            self.assertNotIn(ACTOR, routes.get(mid, {}).get(event, {}).get(page, {}))

    def test_all_appearances(self):
        table = load(ROOT / "tools/bust_emotions.json")
        found = Counter()
        for mid, area in self.world.items():
            for place, k, mood, text in visits(area.get("event", {})):
                expected = ("M405", "#3#", 1) if k == CARTS else ("M374", "#4#", 0)
                self.assertEqual((mid, *place[:2]), expected)
                self.assertEqual(mood, EMOTIONS[k])
                self.assertEqual(mood, table[ACTOR + "\t" + text])
                found[k] += 1
        self.assertEqual(found, Counter(EMOTIONS.keys()) + Counter([JOKE, RIDGE, RIDGE, FOOD, BLOOD]))

    def test_regeneration(self):
        import gen_maps
        for mid in ("M374", "M405"):
            _, builder = gen_maps.make(mid)
            self.assertEqual(list(visits(builder.ev)), list(visits(self.world[mid]["event"])))

    def test_payment_and_rumor_routes(self):
        for name, (unicorn, camp, money, choice, cost, expected) in HILL.items():
            with self.subTest(name=name):
                state = dict(G926=True, G967=unicorn, G970=camp, MONEY=money)
                self.assertEqual(play(self.bell, state, choice), expected)
                self.assertEqual(state["MONEY"], money-cost)
                self.assertTrue(state["G927"])
                self.assertEqual(state.get("G928", False), RIDGE in expected)
                self.assertEqual(state["I403"], 1)
                self.assertEqual(state["G1227"], 126)
                old = state.copy()
                self.assertEqual(play(self.bell, state), [])
                self.assertEqual(state, old)
        self.assertEqual(play(self.bell, {"G926": False}), [])

    def test_return_and_exits(self):
        for fed in (False, True):
            state = dict(G1004=True, G970=fed, G928=not fed)
            self.assertEqual(play(self.graves, state), [CARTS] if fed else [])
            self.assertTrue(state["G1006"])
            self.assertEqual(play(self.graves, state), [])
        self.assertEqual(play(self.graves, {"G970": True}), [])
        for events, dest, var in [(self.hill, "M375", "G927"), (self.mines, "M406", "G1007")]:
            [portal] = [e for e in events.values() if e.get("dest", {}).get("mapid") == dest]
            self.assertEqual(portal["reqs0"], [{"lvar": var, "op": "==", "rvar": True}])

    def test_pack(self):
        ix = load(VO / "index.json")["lines"]
        self.assertEqual({k for k, v in ix.items() if v[0] == 69}, set(EMOTIONS))
        blob = (VO / "voice69.pak").read_bytes()
        self.assertEqual(sha256(blob).hexdigest(), "d3296916b4ef93061b7a73fb54772aef37af9fc63f8f6e6cdc0b1e40e0d3623b")
        end = 0
        for k in EMOTIONS:
            _, start, n = ix[k]
            self.assertEqual(start, end)
            clip = blob[start:start+n]
            self.assertEqual(clip[:4], b"OggS")
            self.assertEqual(clip[28:35], b"\x01vorbis")
            self.assertEqual(clip[39], 1)
            self.assertEqual(int.from_bytes(clip[40:44], "little"), 24000)
            self.assertTrue(clip[clip.rindex(b"OggS")+5] & 4)
            end += n
        self.assertEqual(end, len(blob))


def engine(case, check=False):
    name = "gochu_voice_" + case
    shot = name + "_scene"
    mine = case in MINES
    if mine:
        camp = MINES[case]
        unicorn, money, choice, cost = True, 500, None, 0
        expected = [CARTS] if camp else []
        mid, x, z = "M405", 36, 10
        flags = ["G1004", "G927"]
        steps = ["wait 40400", "shot " + shot]
    else:
        unicorn, camp, money, choice, cost, expected = HILL[case]
        mid, x, z = "M374", 64, 19
        flags = ["G926"]
        steps = ["wait 1850", "goto 70 19 5000", "until G927 9000", "wait 14600", "shot " + shot]
    if unicorn:
        flags.append("G967")
    if camp:
        flags.append("G970")
    if not check:
        import playbot
        steps += [f"untilmap {mid} 115000", "wait 1300", "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))]
        _, late = playbot.launch(name, mid, x, z, steps, lead="P106" if unicorn else "P105",
                                 lv="60", party="" if mine else "P138", choice="" if choice is None else str(choice),
                                 vars_=",".join(flags), fast=False, hidden=True, quiet=True, secs=200,
                                 extra=["tank", "hear", "clock 14", f"money {money}"])
        assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (shot + ".png")).is_file()
    assert not any(x in log for x in (" threw ", "AN ERROR", "Exception in thread", "[RT] voice:", "NOT reached", "NOT set"))
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall(r"HEAR " + tag + r" (-?\d+)", log) if k in EMOTIONS]
        assert heard == ([] if tag == "CUT" else expected), (case, tag, heard)
    [after] = [s for s in log.splitlines() if "[GOCHU]" in s]
    assert f"[GOCHU] {mid} 1 {int(RIDGE in expected)} {int(mine)} " in after, after
    assert f" money={money-cost} " in after, after
    if not mine:
        assert "I403x1" in after, after
    print(case, expected, "complete")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or [*HILL, *MINES]:
            engine(case, sys.argv[1] == "--check")
    else:
        unittest.main()
