"""Kyuden Hida, both seasons. Use --engine [cases] for normal-speed dialogue or --check for existing logs."""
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
ACTOR = "Hida Veteran"
OFFER, JOIN, PRICE = "1680278268", "-1993337281", "1645447008"
WIN, LOSS, SNOW = "1002726269", "106086798", "1385783296"
ACTING = {OFFER: "neutral", JOIN: "determined", PRICE: "determined",
          WIN: "happy", LOSS: "happy", SNOW: "neutral"}
SPOTS = {"M141": "#21#", "M151": "#15#"}
CUE = "My knees say it'll snow."
ROAD = "My knees say it'll snow. They say that in summer, too."


def read(path):
    return json.loads(path.read_bytes())


def spoken(node):
    if isinstance(node, dict):
        if node.get("cmd") == "cmd_showmsg" and node["name"] == ACTOR:
            yield node
        for sub in node.values():
            yield from spoken(sub)
    if isinstance(node, list):
        for sub in node:
            yield from spoken(sub)


def replies(node):
    return [key(ACTOR, c["text"]) for c in spoken(node)]


class TestHidaVeteran(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = read(P / "data/map.json")
        cls.index = read(VO / "index.json")["lines"]

    def test_role_and_routes(self):
        skill = read(P / "data/skill.json")["S178"]
        self.assertEqual([skill[f] for f in ["rt_hire", "rt_hname", "rt_hmdl", "rt_hcharges"]],
                         [6, ACTOR, "EP392", 2])
        self.assertTrue((P / "resource/bust/npc_hida_veteran/neutral.png").is_file())
        self.assertIn('["Hida Veteran"] = "npc_hida_veteran"',
                      (P / "plugin/rokugan/RokuganBustData.sk").read_text("utf8"))
        cast = read(ROOT / "tools/voice_recorder/cast.json")
        self.assertIn("hida_veteran", cast["voices"])
        for mapping in (cast["map"], read(ROOT / "tools/_speaker_voices.json")):
            self.assertEqual([n for n, role in mapping.items() if role == "hida_veteran"], [ACTOR])
        emotions = read(ROOT / "tools/bust_emotions.json")
        seen = Counter()
        for mid, area in self.maps.items():
            for event, row in area.get("event", {}).items():
                for cmd in spoken(row):
                    self.assertEqual(SPOTS.get(mid), event)
                    k = key(ACTOR, cmd["text"])
                    self.assertEqual(cmd["emo"], ACTING[k])
                    self.assertEqual(cmd["emo"], emotions[ACTOR + "\t" + cmd["text"]])
                    self.assertNotIn(key("@hire/6/" + ACTOR, cmd["text"]), self.index)
                    seen[k] += 1
        self.assertEqual(seen, Counter({OFFER: 2, JOIN: 6, PRICE: 2, WIN: 4, LOSS: 4}))
        # This other EP392 can stand at the wedding gate at the same time.
        gate = self.maps["M151"]["event"]["#91#"]
        self.assertEqual(gate["mdlid"], "EP392")
        self.assertIn("Hida gatekeeper", str(gate))
        self.assertNotIn("G293", str(gate["reqs0"]))

    def test_choices_and_outcomes(self):
        import gen_maps
        for mid, event in SPOTS.items():
            person = self.maps[mid]["event"][event]
            self.assertEqual(person["mdlid"], "EP392")
            self.assertEqual(person["reqs0"], [dict(lvar="G293", op="!=", rvar=6)])
            greet, menu = person["page"][0]["cmdblock"]
            self.assertEqual(replies(greet), [OFFER])
            hire, match, quick, leave = menu["cmdblocks"]
            self.assertFalse(leave)
            self.assertEqual(menu["text0"], "Hire (800 zeni, 2 uses).")
            self.assertEqual(hire[0]["reqs"], [dict(lvar="MONEY", op=">=", rvar=800)])
            paid, short = hire[0]["cmdblocks"]
            self.assertEqual(replies(paid), [JOIN])
            self.assertEqual(replies(short), [PRICE])
            self.assertEqual(len(short), 1)
            self.assertEqual(paid[0], dict(cmd="cmd_moneyop", op=1, amount=800))
            self.assertIn("fieldSumai", str(match))
            self.assertIn("::Rokugan.roll( 30)", quick[1]["code"])
            for bout in (match, quick):
                win, loss = bout[-1]["cmdblocks"]
                self.assertNotIn("cmd_moneyop", str(bout))
                self.assertEqual(replies(win), [WIN, JOIN])
                self.assertEqual(replies(loss), [LOSS])
                self.assertEqual([c for c in loss if c["cmd"] == "cmd_compute"],
                                 [dict(cmd="cmd_compute", lvar="G060", op="-=", rvar=1)])
                for grant in (paid, win):
                    self.assertEqual([(c["lvar"], c["rvar"]) for c in grant if c["cmd"] == "cmd_compute"],
                                     [("G293", 6), ("G294", 2)])
            self.assertEqual(replies(gen_maps.make(mid)[1].ev), replies(person))

    def test_follower(self):
        hits = set()
        for mid, town in self.maps.items():
            for row in town.get("event", {}).values():
                if row.get("moveaction") == "rt_follow" and row.get("mdlid") == "EP392":
                    self.assertEqual(row["role"], "villager")
                    self.assertEqual(row["msg"], CUE)
                    self.assertEqual(row["reqs0"], [dict(lvar="G293", op="==", rvar=6)])
                    hits.add(mid)
        self.assertTrue(hits.issuperset(SPOTS))
        self.assertGreater(len(hits), 500)
        plug = (P / "plugin/rokugan/RokuganVoice.sk").read_text("utf8")
        self.assertIn('[6] = { model = "EP392", name = "Hida Veteran", emo = "neutral",\n'
                      '\t\tcue = "' + CUE + '", text = "' + ROAD + '" }', plug)
        self.assertEqual(plug.count(ROAD), 1)
        self.assertEqual(key(ACTOR, ROAD), SNOW)
        self.assertNotIn(key("@hire/6/" + ACTOR, ROAD), self.index)

    def test_pack(self):
        self.assertEqual({k for k, line in self.index.items() if line[0] == 77}, set(ACTING))
        # Existing recordings stay addressable even after these two responses change.
        self.assertTrue({"-919990958", "-661599212"} <= self.index.keys())
        data = (VO / "voice77.pak").read_bytes()
        self.assertEqual(sha256(data).hexdigest(), "cc5a5943242a2c8d57d4328a7a0df205b0196c8bbe34c541c3257e4e6dee0a4b")
        cursor = 0
        for k in ACTING:
            _, off, size = self.index[k]
            self.assertEqual(off, cursor)
            clip = data[off:off+size]
            self.assertEqual(clip[:4], b"OggS")
            self.assertEqual(clip[28:35], b"\x01vorbis")
            self.assertEqual(int.from_bytes(clip[40:44], "little"), 24000)
            cursor += size
        self.assertEqual(len(data), cursor)


# Use real offers, menu branches, and X012, without calling the player directly.
CASES = {
    "short": ("M141", "0", 799, [OFFER, PRICE]),
    "paid": ("M151", "0", 800, [OFFER, JOIN]),
    "leave": ("M141", "3", 800, [OFFER]),
    "win": ("M141", "1", 799, [OFFER, WIN, JOIN]),
    "lose": ("M151", "1", 800, [OFFER, LOSS]),
    "quick": ("M151", "2", 799, None),
    "cold": ("M141", "", 0, [SNOW]),
    "warm": ("M151", "", 0, [SNOW]),
}
FOLLOW = r"""
local st = ::rpgstage;
local h = st.events.find(@(v) v.data["mdlid"] == "EP392" && v.data["moveaction"] == "rt_follow");
if(!h || !h.rp3d || ::rpgvar["G293"] != 6) throw "missing veteran";
newthread().start(function(){
    st.mainevent = h;
    h.runCommandBlock(::conf.macro.X012.cmdblock, {W = h.data.msg, X = 0, Y = 0, Z = 0});
    if (st.mainevent == h) st.mainevent = null;
    printf("[VETERAN] follower closed\n");
});
"""
PROBE = r"""
printf("[VETERAN] money %d hire %d uses %d honor %d\n",
    int(::rpgstat.money), int(::rpgvar["G293"] || 0), int(::rpgvar["G294"] || 0), int(::rpgvar["G060"]));
"""


def native(case, check=False):
    name = "hida_veteran_" + case
    mid, choice, money, wanted = CASES[case]
    if not check:
        import playbot
        with TemporaryDirectory() as folder:
            before, after = Path(folder)/"start.sk", Path(folder)/"end.sk"
            before.write_text(f"::rpgstat.money = {money};\n" + ("" if choice else FOLLOW), encoding="utf8")
            after.write_text(PROBE, encoding="utf8")
            flags = "G100,G101,G102,G286,G1230,G060=5" + ("" if choice else ",G293=6,G294=2")
            steps = ["wait 2300", "evalf " + str(before)]
            if choice:
                steps += ["talkto 88 37"]
            steps += ["wait 1200", "shot " + name + "_scene"]
            if choice == "1":
                steps.append("until G1231 120000")
            steps += ["wait 30000" if choice else "wait 6400", "evalf " + str(after)]
            extra = ["hear", "clock 14", "mini lose" if case == "lose" else "mini win"]
            _, late = playbot.launch(name, mid, 88, 35, steps, vars_=flags, lead="P100", lv="30",
                                     choice=choice, fast=False, quiet=True, hidden=True, secs=185, extra=extra)
            assert not late, case
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|Exception in thread|BOT threw |NOT set|missing scene actor|\[RT\] voice:", log)
    if not choice:
        assert log.count("[VETERAN] follower closed") == 1
    if case == "quick":
        assert "[RT] roll " in log and "vs 30" in log
        wanted = [OFFER, WIN, JOIN] if "HEAR SAY " + WIN in log else [OFFER, LOSS]
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in ACTING]
        assert heard == ([] if tag == "CUT" else wanted), (case, tag, heard)
    hired = JOIN in wanted or SNOW in wanted
    wallet = 0 if case == "paid" else money
    state = f"money {wallet} hire {6 if hired else 0} uses {2 if hired else 0} honor {4 if LOSS in wanted else 5}"
    assert "[VETERAN] " + state in log, (case, state)
    print(case, wanted, state, flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            native(case, sys.argv[1] == "--check")
    else:
        unittest.main()
