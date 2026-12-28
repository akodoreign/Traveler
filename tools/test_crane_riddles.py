"""Yosai at the Crane port and the Asahina temple. Use --engine then --check."""
import re
import sys
import unittest

from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load
from test_yosai_voice import ACCEPT, DECLINE, FULL, SPEAKER, speech
from test_yasuki_riddle import REPLIES, RIDDLE
from hashlib import sha256

INNS = {"M220": (104, 83, 18, "516577721"), "M223": (80, 107, 22, "1880494024")}
ORIGINAL = {'1965576025': 'b048357ed843674e0c598b952218d213b0c840a54121b97b9bc2919150d7c3c5', '-1966906151': '8af5f0af43b158c573c9649af5cc70e7f0671b22f87a3ba5a3294830dc944251', '1120233708': '6fb0206a27f12a8cb23eb85f8b930b065f8b2bcab7eac59719083d6232df0307'}
CASES = {"pass": ("M220", DECLINE), "join": ("M223", ACCEPT), "full": ("M220", FULL)}


class CraneRiddles(unittest.TestCase):
    def test_inns(self):
        import gen_maps as gm
        maps = load(PROJECT / "data/map.json")
        routes = load(VO / "events.json")
        all_keys = [key(SPEAKER, c["text"]) for c in speech(maps)]
        gates = [gm.flag("G607")] + [gm.flag(v, False) for v in ("G608", "G759", "G1352")]
        for mid, (number, x, z, clue) in INNS.items():
            with self.subTest(mid=mid):
                ev = maps[mid]["event"][f"#{number}#"]
                self.assertEqual((ev["mdlid"], ev["pos"][::2]), ("EP309", [x, z]))
                self.assertNotIn(SPEAKER, routes.get(mid, {}).get(str(number), {}).get("1", {}))
                self.assertEqual(all_keys.count(clue), 1)
                src = gm.Events(None)
                src.pos = lambda *a: ev["pos"]
                gm.yosai_inn(src, x, z, mid)
                gm.party_npc_pass(src)
                for host in [ev, src.ev["#1#"]]:
                    first, page = host["page"]
                    self.assertEqual((host["reqs0"], first["reqs"], page["reqs"]), (gates, gates, gates))
                    self.assertEqual(first["cmdblock"], [])
                    line, members, choice = page["cmdblock"]
                    self.assertEqual(line["text"], gm.YOSAI_SAYS[mid])
                    self.assertEqual(key(line["name"], line["text"]), clue)
                    self.assertIn("n < 4", members["code"])
                    room, full = choice["cmdblocks"]
                    yes, no = room[0]["cmdblocks"]
                    for branch, wanted in [(yes, ACCEPT), (no, DECLINE), (full, FULL)]:
                        self.assertEqual([key(SPEAKER, c["text"]) for c in speech(branch)], [wanted])
                    self.assertEqual(sum(c.get("playerid") == "P132" for c in yes), 1)
                    self.assertEqual(sum(c.get("lvar") == "G608" for c in yes), 1)
                    self.assertTrue(all("playerid" not in c and "lvar" not in c for c in no + full))

    def test_shared_recordings(self):
        check_pack(self, 127, "ea24230596884d5d06a1290c0bc4e8986f6abbc0cc588ef8af26f054f363eb03", [v[3] for v in INNS.values()])
        index = load(VO / "index.json")["lines"]
        self.assertIn(RIDDLE, ORIGINAL)
        for k, digest in (ORIGINAL | REPLIES).items():
            pack, pos, size = index[k]
            with (VO / f"voice{pack:02d}.pak").open("rb") as f:
                f.seek(pos)
                self.assertEqual(sha256(f.read(size)).hexdigest(), digest)


def run(case, check):
    mid, answer = CASES[case]
    _, x, z, clue = INNS[mid]
    name = "crane_ink_" + case
    shot = name + "_scene"
    if not check:
        import playbot
        probe = str(ROOT / "tools/test_crane_riddles.sk")
        steps = ["wait 6500", "vars G608", "evalf " + probe, "wait 3400", "shot " + shot,
                 "wait 27000", "vars G608"]
        _, late = playbot.launch(name, mid, x, z + 2, steps, lead="P101", lv="37",
                                 party="P101,P100,P102,P104" if case == "full" else "P101",
                                 vars_="G607", choice="1" if case == "pass" else "0",
                                 extra=["hear", "clock 13"], fast=False, hidden=True, quiet=True, secs=95)
        assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (shot + ".png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|Exception in thread|BOT threw |\[RT\] voice:", log)
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall(r"HEAR " + tag + r" (-?\d+)", log) if k == clue or k in REPLIES]
        assert heard == ([] if tag == "CUT" else [clue, answer]), (case, tag, heard)
    assert f"[RIDDLE] {mid} joined={int(case == 'join')}" in log
    assert re.findall("BOT var G608 = (true|false)", log) == ["false", "true" if case == "join" else "false"]
    print(case, "ok", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            run(case, sys.argv[1] == "--check")
    else:
        unittest.main()
