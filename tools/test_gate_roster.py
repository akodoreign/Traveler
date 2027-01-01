"""Original stockade, forest and glade events must round trip including both heal arms and the seven battles."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

import gen_maps as g

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
SITES = {"M445": 17, "M446": 7, "M450": 10, "M452": 5}
ORIGINAL = "e0f33515767ac6ec5ca928b262c7db5593734038686c9d23a51de5d1ed64b534"


def active(commands, bits):
    output = []
    for cmd in commands:
        if cmd.get("reqs") == [g.flag("G1160", 0)]:
            output.extend(cmd["cmdblocks"][int(bool(bits))])
        else:
            output.append(cmd)
    return output


class GateRoster(unittest.TestCase):
    def test_roster_and_swaps(self):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        import forest_march
        maps["M446"] = forest_march.original(maps["M446"], "M446")
        import ram_road
        maps["M445"]["event"] = ram_road.original(maps["M445"]["event"])
        import shrine_relief
        maps["M445"]["event"] = shrine_relief.original(maps["M445"]["event"])
        from stockade_dusk import original
        maps["M445"]["event"] = original(maps["M445"]["event"])
        rooms = {m: {"event": {f"#{n}#": maps[m]["event"][f"#{n}#"]}} for m, n in SITES.items()}
        self.assertEqual(g.GATE_LABEL, '${::Rokugan.fBits() ? "Change the parties." : "Review travelers."}')
        self.assertEqual(g.GATE_REST["cmdblocks"][0], [g.narrate("(Rested. HP and MP restored.)")])
        self.assertEqual(g.LAST_SAVE[1]["cmdblocks"][0][4], g.GATE_REST)
        # Check the narrow M453 return. Restore the warning before the original roster digest.
        block = rooms["M452"]["event"]["#5#"]["page"][0]["cmdblock"]
        guard = maps["M453"]["event"]["#500#"]["reqs0"]
        self.assertEqual(guard, [g.flag("G1197"), g.flag("G1800"), g.flag("G1208", False)])
        self.assertEqual(block[0], g.LAST_SAVE[0])
        self.assertEqual(block[0]["reqs"], guard)
        quiet = maps["M452"]["event"]["#6#"]["page"][0]["cmdblock"][0]["cmdblocks"][0][0]
        self.assertEqual(block[0]["cmdblocks"][0], [quiet])
        self.assertEqual(quiet, g.narrate("The path returns to the quiet heart of the glade."))
        self.assertEqual(block[0]["cmdblocks"][1], [g.narrate("Beyond this, the Empress waits. You will not return until it's over.")])
        block[0] = block[0]["cmdblocks"][1][0]
        targets = 0
        for mid, n in SITES.items():
            for page, p in enumerate(rooms[mid]["event"][f"#{n}#"]["page"]):
                if mid == "M445" and page == 0:
                    continue
                menu = p["cmdblock"][1]
                take, party, leave = menu["cmdblocks"]
                self.assertEqual(menu["text1"], g.GATE_LABEL)
                self.assertEqual(party, g.GATE_MENU)
                self.assertEqual(leave, [])
                self.assertEqual(active(party, 0), [g.GATE_LIST])
                self.assertNotIn("fTrade", str(g.GATE_LIST))
                self.assertIn(".name", g.GATE_LIST["text"])
                for bits in range(1, 256):
                    self.assertEqual(active(party, bits), g.PARTY_MENU)
                menu["text1"] = "Change the parties."
                menu["cmdblocks"][1] = active(party, 240)
                if mid != "M445":
                    self.assertEqual(take[4], g.GATE_REST)
                    self.assertEqual(take[5]["key"], "menu_save")
                    self.assertEqual(active(take, 0)[:4], active(take, 240)[:4])
                    self.assertEqual(active(take, 0)[4], g.narrate("(Rested. HP and MP restored.)"))
                    take[:] = active(take, 240)
                elif page <= 6:
                    self.assertEqual(take[-1], g.wave_page(page)[1]["cmdblocks"][0][-1])
                    self.assertEqual(active(take, 0), take[:-1])
                    self.assertEqual(active(take, 240), take[:-1] + g.AFTER_WAVE)
                    swap = g.AFTER_WAVE[0]
                    self.assertNotIn(swap, active(take, 0))
                    self.assertEqual(active(take, 240).count(swap), 1)
                    take[:] = active(take, 240)
                else:
                    self.assertEqual(active(take, 0), active(take, 240))
                    self.assertNotIn("fSwapAll", str(take))
                targets += 1
        self.assertEqual(targets, 11)
        self.assertEqual(sha256(json.dumps(rooms, ensure_ascii=False, sort_keys=True,
                                           separators=(",", ":")).encode()).hexdigest(), ORIGINAL)


if __name__ == "__main__":
    unittest.main()
