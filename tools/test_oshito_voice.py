"""O-Shito at the shrine and garden. --engine [cases] records proofs, --check reads their logs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest

from pack_voices import key

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "_tools/rpgcobo-tool/project"
VO = P / "resource/voice_en"
ACTOR = "Shinjo O-Shito"
SHRINE, JOKE, RIBBON, PROMISE, MEMORY = "1745610262", "1884097029", "-269685521", "923782533", "1992669244"
ACTING = {SHRINE: "worried", JOKE: "happy", RIBBON: "sad", PROMISE: "determined", MEMORY: "sad"}


def read(path):
    return json.loads(path.read_bytes())


def commands(node):
    if isinstance(node, dict):
        if "cmd" in node:
            yield node
        for v in node.values():
            yield from commands(v)
    elif isinstance(node, list):
        for v in node:
            yield from commands(v)


def matches(reqs, state):
    for r in reqs or ():
        a, b = state.get(r["lvar"], 0), r["rvar"]
        if not {"==": a == b, ">=": a >= b}[r["op"]]:
            return False
    return True


def talk(actor, state):
    if not matches(actor.get("reqs0"), state):
        return []
    page = next(p for p in reversed(actor["page"]) if matches(p["reqs"], state))
    block = page["cmdblock"]
    if block[0]["cmd"] == "cmd_if":
        block = block[0]["cmdblocks"][0 if matches(block[0]["reqs"], state) else 1]
    heard = []
    for c in block:
        if c["cmd"] == "cmd_showmsg":
            if c["name"] == ACTOR:
                heard.append(key(ACTOR, c["text"]))
        elif c["cmd"] == "cmd_itemop":
            assert c["itemid"] == "I123" and c["num"] == 1
            state["NUM_I123"] += {0: 1, 1: -1}[c["op"]]
        else:
            assert c["cmd"] == "cmd_compute"
            if c["op"] == "+=":
                state[c["lvar"]] += c["rvar"]
            else:
                assert c["op"] == "="
                state[c["lvar"]] = c["rvar"]
    return heard


class TestOShito(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = read(P / "data/map.json")
        cls.garden = cls.maps["M538"]["event"]
        cls.host = cls.garden["#12#"]

    def test_identity(self):
        self.assertTrue((P / "resource/bust/npc_shinjo_o_shito/neutral.png").is_file())
        self.assertIn('["Shinjo O-Shito"] = "npc_shinjo_o_shito"',
                      (P / "plugin/rokugan/RokuganBustData.sk").read_text("utf8"))
        cast = read(ROOT / "tools/voice_recorder/cast.json")
        self.assertIn("shinjo_o_shito", cast["voices"])
        for mapping in (cast["map"], read(ROOT / "tools/_speaker_voices.json")):
            self.assertEqual([n for n, role in mapping.items() if role == "shinjo_o_shito"], [ACTOR])
        emotions = read(ROOT / "tools/bust_emotions.json")
        actors, seen, writers = set(), Counter(), []
        for mid, area in self.maps.items():
            for event, row in area.get("event", {}).items():
                if row.get("mdlid") == "EP377":
                    actors.add((mid, event))
                for c in commands(row.get("page")):
                    if c["cmd"] == "cmd_compute" and c["lvar"] == "G210":
                        writers.append((mid, event, c["op"], c["rvar"]))
                    if c["cmd"] == "cmd_showmsg" and c.get("name") == ACTOR:
                        k = key(ACTOR, c["text"])
                        self.assertEqual((mid, event), ("M147", "#7#") if k == SHRINE else ("M538", "#12#"))
                        self.assertEqual(c["emo"], ACTING[k])
                        self.assertEqual(c["emo"], emotions[ACTOR + "\t" + c["text"]])
                        seen[k] += 1
        self.assertEqual(seen, Counter([*ACTING, MEMORY]))
        self.assertEqual(actors, {("M147", "#5#"), ("M501", "#17#"), ("M538", "#12#")})
        self.assertEqual(writers, [("M147", "#7#", "=", True)])

    def test_discovery_precedes_memory(self):
        events = self.maps["M147"]["event"]
        page = events["#7#"]["page"][1]
        guard = page["cmdblock"][0]
        self.assertEqual(page["trigger"], 6)
        self.assertEqual(guard["reqs"], page["reqs"])
        self.assertFalse(matches(page["reqs"], {}))
        self.assertTrue(matches(page["reqs"], {"G209": True}))
        self.assertFalse(matches(page["reqs"], {"G209": True, "G229": True}))
        scene = guard["cmdblocks"][0]
        self.assertEqual((scene[0]["lvar"], scene[0]["rvar"]), ("G229", True))
        dialogue = [c for c in scene if c["cmd"] == "cmd_showmsg"]
        self.assertIn("Keiyomi", dialogue[0]["text"])
        self.assertEqual(key(dialogue[1]["name"], dialogue[1]["text"]), SHRINE)
        self.assertLess(next(i for i, c in enumerate(scene) if "Wall mud" in c.get("text", "")),
                        next(i for i, c in enumerate(scene) if c.get("lvar") == "G210"))
        self.assertEqual(scene[-1]["dest"]["mapid"], "M504")
        for flag in (True, False):
            for ev in (events["#5#"], self.garden["#10#"]):
                self.assertEqual(matches(ev["reqs0"], {"G210": flag}), not flag)

    def test_garden_before_after_and_revisits(self):
        for ribbon in (0, 1):
            state = dict(G204=True, NUM_I123=0, G060=6)
            if ribbon:
                for _ in range(2):
                    talk(self.garden["#10#"], state)
                self.assertTrue(state["G231"])
            self.assertEqual(talk(self.host, state), [JOKE])
            self.assertEqual((state["NUM_I123"], state["G060"]), (ribbon, 6))
            state["G210"] = True
            self.assertEqual(talk(self.host, state), [RIBBON, PROMISE] if ribbon else [MEMORY])
            self.assertEqual(talk(self.host, state), [MEMORY])
            self.assertEqual((state["NUM_I123"], state["G060"], bool(state.get("G228"))), (0, 6+ribbon, bool(ribbon)))
        old = dict(G228=True, NUM_I123=1, G060=6)
        self.assertEqual(talk(self.host, old), [MEMORY])
        self.assertEqual(old, dict(G228=True, NUM_I123=1, G060=6))
        self.assertEqual(talk(self.host, dict(G1644=True)), [])

    def test_regeneration(self):
        import castle_after
        import gen_maps
        garden = gen_maps.make("M538")[1].ev
        # The castle visit pass runs after make(). It puts the siege guard
        # on explicit pages too, since they replace rather than extend reqs0.
        if hasattr(castle_after, "ribbon"):
            castle_after.ribbon(garden)
            self.assertEqual(self.garden["#105#"]["reqs0"], garden["#105#"]["reqs0"])
            for page in self.host["page"]:
                self.assertIn(dict(lvar="G1644", op="==", rvar=False), page["reqs"])
            state = dict(G204=True, G210=True, NUM_I123=0, G060=6)
            pickup = self.garden["#105#"]
            self.assertEqual(talk(self.host, state), [MEMORY])
            talk(pickup, state)
            talk(pickup, state)
            self.assertEqual(state["NUM_I123"], 1)
            self.assertNotIn("G231", state)
            self.assertEqual(talk(self.host, state), [RIBBON, PROMISE])
            talk(pickup, state)
            self.assertEqual(talk(self.host, state), [MEMORY])
            self.assertEqual((state["NUM_I123"], state["G060"], state["G228"]), (0, 7, True))
        generated = garden["#12#"]
        for k in ("page", "mdlid", "reqs0"):
            self.assertEqual(generated[k], self.host[k])
        scene = gen_maps.make("M147")[1].ev["#7#"]["page"]
        self.assertEqual([key(ACTOR, c["text"]) for c in commands(scene) if c.get("name") == ACTOR], [SHRINE])

    def test_pack(self):
        blob = (VO / "voice79.pak").read_bytes()
        self.assertEqual(sha256(blob).hexdigest(), "cbfe83fc1b9e8af239cedcb51e5fd30b0eeb0795889cfbfa9cbcecabd9f8387f")
        idx = read(VO / "index.json")["lines"]
        self.assertEqual({k for k, v in idx.items() if v[0] == 79}, set(ACTING))
        self.assertTrue({"797474724", "-1838529858", "1465180613"} <= idx.keys())
        offset = 0
        for k in ACTING:
            number, start, size = idx[k]
            self.assertEqual((number, start), (79, offset))
            self.assertEqual(blob[start:start+4], b"OggS")
            self.assertEqual(int.from_bytes(blob[start+40:start+44], "little"), 24000)
            offset += size
        self.assertEqual(offset, len(blob))


CASES = {
    "before": [JOKE],
    "early": [JOKE],
    "without": [MEMORY],
    "return": [RIBBON, PROMISE, MEMORY],
    "old": [MEMORY],
    "shrine": [SHRINE],
}
PROBE = r"""printf("[OSHITO] ribbons %d honor %d\n", ::rpgstat.countItems("I123", false), int(::rpgvar["G060"]));"""


def native(case, check=False):
    name = "oshito_" + case
    has_ribbon = case in ("early", "return", "old")
    if not check:
        import playbot
        with TemporaryDirectory() as folder:
            probe = Path(folder) / "end.sk"
            probe.write_text(PROBE, encoding="utf8")
            flags = "G100,G101,G054,G200,G201,G204,G608,G607,G060=6"
            if case == "shrine":
                start = ("M147", 65, 10)
                flags += ",G209"
                steps = ["wait 18000", "shot " + name + "_scene", "until G210 150000", "vars G210 G229"]
            else:
                start = ("M538", 59, 23)
                steps = ["wait 2300"]
                if has_ribbon:
                    flags += ",G231"
                    give = Path(folder) / "start.sk"
                    give.write_text('::rpgstat.addItemID("I123", 1);', encoding="utf8")
                    steps.append("evalf " + str(give))
                if case in ("without", "return"):
                    flags += ",G209,G229,G210"
                if case == "old":
                    flags += ",G228"
                steps += ["talkto 59 25", "wait 2000", "shot " + name + "_scene"]
                if case == "return":
                    steps += ["until G228 55000", "wait 1800", "talkto 59 25"]
                steps += ["wait 12500", "evalf " + str(probe)]
            _, late = playbot.launch(name, *start, steps, vars_=flags, lead="P100", lv="39", party="P132,P123",
                                     choice="0", fast=False, quiet=True, hidden=True, secs=195,
                                     extra=["hear", "tank", "clock 14"])
            assert not late, case
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|Exception in thread|BOT threw |NOT set|missing scene actor|\[RT\] voice:", log)
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in ACTING]
        assert heard == ([] if tag == "CUT" else CASES[case]), (case, tag, heard)
    if case == "shrine":
        assert "BOT var G229 = true" in log and "BOT var G210 = true" in log
    else:
        expected = f"[OSHITO] ribbons {int(has_ribbon and case != 'return')} honor {7 if case == 'return' else 6}"
        assert expected in log, (case, expected)
    print(case, CASES[case], flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            native(case, sys.argv[1] == "--check")
    else:
        unittest.main()
