"""Natsuko on the Coast Road. Run --engine or --check with any of the named CASES for normal-speed dialogue."""
from copy import deepcopy
import hashlib
from itertools import product
import json
import re
import sys
import unittest

from pack_voices import key
from test_gallery import PROJECT, ROOT, commands

ACTOR = "Hiruma Natsuko"
VO = PROJECT / "resource/voice_en"
MOUTH = PROJECT / "resource/native_human/expressions/trav_natsuko_speech.json"
# Each pair is the public text key and the rendered expression.
CLOSED = [("244417845", "neutral"), ("-2049551721", "neutral")]
ROAD = [(k, "neutral") for k in ("-1036461832", "-2018745881", "1521727503", "1480117335")]
NESTS = [("2020718172", "neutral")]
CART = [("-134042699", "neutral")]
DINNER = [("1192325753", "happy"), ("-2016276702", "happy"), ("-849567543", "determined"),
          ("1812464277", "happy")]
QUESTIONS = [("-435222840", "neutral"), ("-1496103686", "happy")]
GIFTS = [("-411381619", "happy"), ("340264575", "happy")]
CAVE = [("940882625", "happy"), ("-693301524", "happy"), ("-932619879", "neutral")]
PLACEMENT = {
    ("M102", "#89#", 0): CLOSED, ("M103", "#25#", 0): ROAD, ("M130", "#4#", 0): NESTS,
    ("M103", "#14#", 1): CART, ("M103", "#23#", 1): DINNER, ("M103", "#4#", 4): QUESTIONS,
    ("M103", "#4#", 1): GIFTS[:1], ("M103", "#7#", 1): GIFTS[1:],
    ("M130", "#12#", 0): CAVE[:2], ("M130", "#5#", 0): CAVE[2:],
}
TAKES = dict(pair for group in PLACEMENT.values() for pair in group)


def text_keys(block):
    return [key(ACTOR, c["text"]) for c in block if c.get("name") == ACTOR]


def matches(requirements, state):
    for req in requirements or []:
        actual = state.get(req["lvar"], False)
        if req["op"] == "==":
            if actual != req["rvar"]:
                return False
        elif req["op"] == "<":
            if actual >= req["rvar"]:
                return False
        else:
            raise AssertionError(req)
    return True


def follow(block, state):
    for cmd in block:
        if cmd["cmd"] == "cmd_if":
            side = 0 if matches(cmd["reqs"], state) else 1
            if side < len(cmd["cmdblocks"]):
                yield from follow(cmd["cmdblocks"][side], state)
        else:
            if cmd["cmd"] == "cmd_compute":
                assert cmd["op"] == "="
                state[cmd["lvar"]] = cmd["rvar"]
            yield cmd


class TestClues(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.index = json.loads((VO / "index.json").read_bytes())["lines"]

    def block(self, mid, eid):
        return self.maps[mid]["event"][eid]["page"][0]["cmdblock"]

    def test_cave_knowledge(self):
        events = self.maps["M102"]["event"]
        gate, warning = events["#11#"], events["#89#"]
        self.assertEqual(gate["dest"]["mapid"], "M130")
        for heard, served, told, opened in product([False, True], repeat=4):
            state = dict(G1821=heard, G1822=served, G013=told, G024=opened)
            self.assertEqual(matches(gate["reqs0"], state), opened)
            self.assertEqual(matches(warning["reqs0"], state), not opened)
            if not opened:
                line = CLOSED[int(heard or served or told)][0]
                for _ in range(2):
                    self.assertEqual(text_keys(follow(self.block("M102", "#89#"), state)), [line])

    def test_quarry_clues_and_old_saves(self):
        warning = self.block("M103", "#25#")
        for count, heard, served, told, past in product(range(5), (0, 1), (0, 1), (0, 1),
                                                         (None, "G014", "G024", "G054")):
            state = dict(G019=count, G1821=heard, G1822=served, G013=told)
            if past:
                state[past] = True
            original = state.copy()
            wanted = ROAD[:2] if told else ROAD[3:] if heard or served else ROAD[2:3]
            if past or count >= 3:
                wanted = []
            for _ in range(2):
                branch = list(follow(warning, state))
                self.assertEqual(text_keys(branch), [k for k, _ in wanted])
                self.assertEqual([c["pos"] for c in branch if c["cmd"] == "cmd_move"],
                                 [[0, -2.5]] if wanted else [])
                self.assertEqual(state, original)

    def test_nests_without_kiyo(self):
        for told in (False, True):
            state = {"G013": told}
            branch = list(follow(self.block("M130", "#4#"), state))
            self.assertTrue(state["G057"])
            self.assertEqual(sum(c.get("name") == "" for c in branch), 1)
            self.assertEqual(text_keys(branch), [NESTS[0][0]] if told else [])
            self.assertEqual(list(follow(self.block("M130", "#4#"), state)), [])

    def test_generator(self):
        import gen_maps
        emotions = json.loads((ROOT / "tools/bust_emotions.json").read_bytes())
        for mid, eid in (("M102", "#89#"), ("M103", "#25#"), ("M130", "#4#")):
            generated = deepcopy(gen_maps.make(mid)[1].ev[eid]["page"][0]["cmdblock"])
            for cmd in commands(generated):
                if cmd.get("name") == ACTOR:
                    cmd.setdefault("emo", emotions[ACTOR + "\t" + cmd["text"]])
            self.assertEqual(generated, self.block(mid, eid))

    def test_single_speaker(self):
        self.assertEqual(json.loads((ROOT / "tools/_speaker_voices.json").read_bytes())[ACTOR], "natsuko")
        expected = [(at, k, emo) for at, group in PLACEMENT.items() for k, emo in group]
        found = []
        for mid, m in self.maps.items():
            for eid, event in m.get("event", {}).items():
                for p, page in enumerate(event.get("page", [])):
                    for c in commands(page):
                        if c.get("name") != ACTOR or c["cmd"] != "cmd_showmsg":
                            continue
                        k = key(ACTOR, c["text"])
                        self.assertNotEqual(k, "-1594745099")
                        if k in TAKES:
                            found.append(((mid, eid, p), k, c.get("emo")))
        self.assertCountEqual(found, expected)
        self.assertEqual(self.index["-253201007"], [5, 20958212, 8265])

    def test_packed_audio_and_mouth(self):
        data = (VO / "voice63.pak").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "f08727c6c28e339cbd1a5863edd2be092e5f128661769afb20de7f3598e57fc4")
        speech = json.loads(MOUTH.read_bytes())
        selected = {k: speech[k] for k in TAKES}
        raw = json.dumps(selected, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "323c2a37079213992e9b5be81d476fe24049de09dffd753348fb4acec5205108")
        rows = sorted((off, n, k) for k, (pack, off, n) in self.index.items() if pack == 63)
        self.assertCountEqual([k for off, n, k in rows], list(TAKES))
        total = 0
        for offset, n, k in rows:
            self.assertEqual(offset, total)
            cue = data[offset:offset+n]
            self.assertEqual(cue[28:35], b"\x01vorbis")
            self.assertEqual(int.from_bytes(cue[40:44], "little"), 24000)
            end = cue.rindex(b"OggS")
            samples = int.from_bytes(cue[end+6:end+14], "little")
            self.assertEqual(len(selected[k]), (samples + 959) // 960)
            self.assertEqual(selected[k][0] + selected[k][-1], "00")
            self.assertTrue(all(abs(int(a) - int(b)) <= 1 for a, b in zip(selected[k], selected[k][1:])))
            total += n
        self.assertEqual(total, len(data))


# Each probe starts independently and never writes a save.
# One approach only. The warning moves her back, so pursuing z67 again triggers another approach.
TRAIL = ["goto 55 67 2450", "wait 15500"]
CLOSED_CAVE = ["talkto 96 27", "wait 14000"]
NEST = ["goto 61 11 10000", "until G057 22000", "wait 12000"]
CASES = {
    "early": ("M102", 96, 25, "", CLOSED_CAVE, CLOSED[:1]),
    "back": ("M102", 96, 25, "G012,G013", CLOSED_CAVE, CLOSED[1:]),
    "hungry": ("M103", 55, 61, "G012", TRAIL, ROAD[2:3]),
    "heard": ("M103", 55, 61, "G012,G1821", TRAIL, ROAD[3:]),
    "clue": ("M103", 55, 61, "G012,G013,G019=2", TRAIL, ROAD[:2]),
    "old": ("M103", 55, 61, "G012,G013,G014", ["goto 55 67 11000", "wait 15500"], []),
    "cache": ("M130", 61, 7, "G012,G013,G024", NEST, NESTS),
    "unknown": ("M130", 61, 7, "G012,G024", NEST, []),
    "dine": ("M103", 109, 30, "G012,G1821", ["talkto 109 32", "until G1822 96000"], DINNER),
    "answers": ("M103", 113, 32, "G012,G1821,G1822", ["talkto 113 34", "until G013 89000"], QUESTIONS)
}


def engine(case, check):
    name = "natsuko_clues_" + case
    mid, x, z, flags, action, expected = CASES[case]
    if not check:
        import playbot
        steps = ["wait 2450", *action, "wait 1650", "shot " + name + "_scene", "vars G013 G019 G057 G1822"]
        _, late = playbot.launch(name, mid, x, z, steps, lead="P100", lv="30",
                                 vars_=("G100,G101,G010,G011," + flags).rstrip(","),
                                 quiet=True, hidden=True, fast=False, secs=160,
                                 extra=["hear", "clock 14"])
        assert not late, case
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (name + "_scene.png")).is_file()
    assert not any(s in log for s in ("AN ERROR", " threw ", "NOT reached", "NOT set",
                                      "Exception in thread", "[RT] voice:", "missing scene actor"))
    for tag in ("SAY", "END"):
        keys = re.findall(r"HEAR " + tag + r" (-?\d+)", log)
        assert [k for k in keys if k in TAKES] == [k for k, _ in expected], (case, tag, keys)
        if case == "dine":
            assert keys.count("2145344596") == 1
        if case == "answers":
            assert keys.count("-253201007") == 1
    if case in ("cache", "unknown"):
        assert "BOT var G057 = true" in log
        assert ("BOT var G013 = true" in log) == (case == "cache")
    if case == "dine":
        assert "BOT var G1822 = true" in log
    if case == "answers":
        assert "BOT var G013 = true" in log
    if action is TRAIL:
        end = re.search(r"BOT done M103 ([0-9.]+) ([0-9.]+) y", log)
        assert end and abs(float(end[1]) - x) < .5 and abs(float(end[2]) - z) < .5, case
    if case == "old":
        assert "BOT STUCK" not in log
    assert not set(re.findall(r"HEAR CUT (-?\d+)", log)) & (TAKES.keys() | {"-253201007", "2145344596"})
    print(case, len(expected), "complete")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for route in sys.argv[2:] or CASES:
            engine(route, sys.argv[1] == "--check")
    else:
        unittest.main()
