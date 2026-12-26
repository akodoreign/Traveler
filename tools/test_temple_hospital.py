"""Run with Python 3.11. Use --engine road, ward, aisle, spell, alternate, hana, resume, west, ferry or town.

Run hana first to make the isolated save used by resume, west and ferry.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import temple_hospital as hospital

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS = "G651,G630,G1227=78,G650=2,G652,G655"


class TempleHospital(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads((PROJECT/"data/map.json").read_bytes())
        cls.maps = {mid: data[mid] for mid in ("M288", "M289", "M290", "M291")}
        cls.flags = json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_rebuild_and_party_proxy(self):
        import gen_maps
        fresh = {mid: gen_maps.make(mid)[1].ev for mid in self.maps}
        for pick in range(1 << len(fresh)):
            maps = deepcopy(self.maps)
            for n, mid in enumerate(maps):
                if pick & (1 << n):
                    maps[mid]["event"] = deepcopy(fresh[mid])
            # The castle pass moves town doors after gen_maps.make. Check each
            # actual input, including a partially regenerated town, in place.
            gates = {k: deepcopy(e) for k, e in maps["M288"]["event"].items() if e.get("dest")}
            hospital.apply(maps, self.flags)
            self.assertEqual(gates, {k: e for k, e in maps["M288"]["event"].items() if e.get("dest")})
            once = deepcopy(maps)
            hospital.apply(maps, self.flags)
            self.assertEqual(maps, once)
            if not pick:
                self.assertEqual(maps, self.maps)
            for eid in ("#201#", "#202#", "#203#"):
                town = deepcopy(maps["M288"]["event"][eid])
                self.assertEqual(town["pos"], [155, 4, 20, 2])
                town["pos"][0] = 89
                self.assertEqual(town, maps["M289"]["event"][eid])
            proxy = maps["M291"]["event"]["#121#"]
            self.assertIn(hospital.flag("G1348"), proxy["reqs0"])
            self.assertIn("G1992", str(proxy))
            self.assertEqual(maps["M289"]["event"]["#6#"]["page"][0]["cmdblock"][0]["name"], "Little Hana")
        for key in hospital.FLAGS:
            self.assertIs(self.flags[key]["defval"], False)

    def test_burner_cues_and_cast(self):
        road, ward = (self.maps[m]["event"] for m in ("M289", "M290"))
        old = road["#7#"]["page"]
        for ev in (road["#7#"], ward["#201#"], ward["#211#"]):
            self.assertEqual(ev["mdlid"], "EP462")
        self.assertEqual([pg["cmdblock"][0]["emo"] for pg in old], ["worried", "worried", "happy"])
        exchange = road["#205#"]["page"][0]["cmdblock"]
        self.assertEqual(exchange[0]["emo"], "determined")
        self.assertEqual(exchange[1], hospital.msg("Good. Walk with me.", "Isawa Haruki"))
        self.assertEqual(ward["#211#"]["page"][0]["cmdblock"], old[-1]["cmdblock"])
        cast = json.loads((ROOT/"tools/_speaker_voices.json").read_bytes())
        self.assertEqual(cast["Charcoal-burner"], "charcoal_burner")
        self.assertNotEqual(cast["Charcoal-burner"], cast["Old Ito"])

    def test_all_ten_bless_variants_and_legacy(self):
        ward = self.maps["M290"]["event"]
        for i, (mid, eid, mdl, who, done, repeat, _, _) in enumerate(hospital.PATIENTS):
            for alternate in ([False, True] if i == 2 else [False]):
                src = self.maps[mid]["event"]["#121#" if alternate else f"#{eid}#"]["page"]
                chosen = f"G199{i}"
                for pg in src:
                    self.assertIn(hospital.flag(chosen, False), pg["reqs"])
                self.assertIn(hospital.flag(done), src[-1]["reqs"])
                self.assertEqual(src[-1]["cmdblock"], [hospital.msg(repeat, who)])
                for pg in src[:2]:
                    ask = pg["cmdblock"][1]
                    for j, branch in enumerate(ask["cmdblocks"]):
                        if ask[f"text{j}"].startswith("Bless ("):
                            self.assertEqual(branch[-1], hospital.setv(chosen))
                            for key in (done, "G650", "G1227", "h.MP"):
                                self.assertNotIn(key, str(branch))
                        else:
                            self.assertNotIn(chosen, str(branch))
                n = 200 + i + (20 if alternate else 0)
                pg = ward[f"#{n}#"]["page"][0]
                self.assertIn(hospital.flag(chosen), pg["reqs"])
                self.assertIn(hospital.flag(done, False), pg["reqs"])
                admit, decline = pg["cmdblock"][0]["cmdblocks"]
                self.assertFalse(decline)
                for command in hospital.finish(done):
                    self.assertEqual(admit.count(command), 1)
                after = ward[f"#{n+10}#"]["page"][0]
                self.assertEqual(after["cmdblock"], src[-1]["cmdblock"])
                self.assertIn(hospital.flag(done), after["reqs"])
                self.assertIn(hospital.flag(chosen), after["reqs"])
                if alternate:
                    self.assertIn(hospital.flag("G1348"), after["reqs"])
                    self.assertEqual(ward[f"#{n+10}#"]["mdlid"], "CE000")
                else:
                    self.assertEqual(ward[f"#{n+10}#"]["mdlid"], mdl)

    def test_no_changed_spells_portals_or_journal(self):
        import gen_maps
        # The three original ward maps keep the chapter generator's portal IDs.
        for mid in ("M289", "M290", "M291"):
            before, after = gen_maps.make(mid)[1].ev, self.maps[mid]["event"]
            for eid, e in before.items():
                if e.get("dest"):
                    self.assertEqual(e["dest"], after[eid]["dest"])
            for src, eid, *_ in hospital.PATIENTS:
                if mid != src:
                    continue
                for old, new in zip(before[f"#{eid}#"]["page"][:2], after[f"#{eid}#"]["page"][:2]):
                    old, new = old["cmdblock"][1], new["cmdblock"][1]
                    for n, branch in enumerate(old["cmdblocks"]):
                        text = "text" + str(n)
                        self.assertEqual(new[text], old[text])
                        if not old[text].startswith("Bless ("):
                            if old[text].startswith("Remedy "):
                                # The shipped script has revised this rejection.
                                self.assertEqual([c["cmd"] for c in new["cmdblocks"][n]], ["cmd_showmsg"])
                                continue
                            target = deepcopy(new["cmdblocks"][n])
                            for item in target:
                                for block in item.get("cmdblocks", []):
                                    for nested in block:
                                        for sub in nested.get("cmdblocks", []):
                                            sub[:] = [v for v in sub if v.get("lvar") != "G1227"]
                            self.assertEqual(branch, target)
        marker = (PROJECT/"plugin/rokugan/RokuganMarker.sk").read_text(encoding="utf-8")
        self.assertIn(hospital.MARKER, marker)
        self.assertLess(marker.index("JOURNAL_QUESTS"), marker.index(hospital.MARKER))
        for eid in ("#4#", "#5#"):
            shape = self.maps["M290"]["event"][eid]["mdl"]["r"]
            self.assertLessEqual(shape[3], .45)
        healer = self.maps["M290"]["event"]["#3#"]
        self.assertEqual(healer["page"][0]["trigger"], 1)
        self.assertIn(hospital.setv("G681"), healer["page"][0]["cmdblock"])
        self.assertEqual(self.maps["M290"]["event"]["#4#"]["reqs0"], [hospital.flag("G681")])
        for n in (200, 201, 202, 203):
            x, _, z, _ = self.maps["M290"]["event"][f"#{n}#"]["pos"]
            self.assertIn(f'["M290", {x/2}, {z/2}]', hospital.MARKER)


def run(case, mid, x, z, steps, choices, flags=FLAGS, extra=None, party="", pinned=False):
    import playbot
    name = "ward_" + case
    launch = playbot._launch if pinned else playbot.launch
    _, late = launch(name, mid, x, z, steps+["wait 500"], choice=choices, vars_=flags, party=party,
                             lead="P104", lv="30", extra=["clock 11"]+(extra or []), hidden=True,
                             quiet=True, secs=200)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    rows = [line.split() for line in re.findall(r"\[FVR\] (.*)", log)]
    print(case, *rows, sep="\n")
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread", "NOT set", "NOT reached", " threw ", "BOT STUCK",
                                      "missing scene actor"))
    return log, rows


def road():
    steps = ["wait 1100", CHECK, "talkto 90 23", "until G1992 6500", "wait 700", CHECK, "shot ward_road_hat",
             "goto 102 20 10000", "talkto 102 23", "until G1993 6000", "wait 750", CHECK,
             "goto 79 20 10000", "wait 500", "shot ward_road_return", "goto 6 20 22000",
             "goto 1 20 6500", "untilmap M289 12000", "wait 950", CHECK,
             "goto 118 20 20000", "talkto 118 23", "until G1991 6000", "wait 1100", CHECK,
             "goto 104 20 10000", "wait 1000", "until G1994 4500", "shot ward_road_argument",
             "goto 89 20 10000", "goto 89 24 5000", "untilmap M290 9000", "wait 1100", CHECK,
             "shot ward_road_ward"]
    for x, z, key in [(18, 16, "G654"), (24, 16, "G657"), (7, 17, "G659")]:
        steps += [f"goto {x} 13 8000", f"talkto {x} {z}", f"until {key} 7500",
                  "untilmap M290 8000", "wait 950", CHECK, "shot ward_road_"+key]
    steps += ["goto 15 14 6500", "wait 800", "shot ward_road_final"]
    log, rows = run("road", "M291", 90, 20, steps, "1,0,0,0,0,0,0,0")
    assert [r[1] for r in rows] == ["2"]*6 + ["3", "4", "5"]
    assert rows[1][8] == "01" and "202" in rows[1][9:]
    assert set(rows[4][9:]) == {"201", "202", "203"}
    assert [r[4] for r in rows[-4:]] == ["0000", "0100", "0110", "0111"]
    assert rows[-1][2] == "81" and {"211", "212", "213"}.issubset(rows[-1][9:])
    assert rows[-2][5:8] == ["M290", "3.5", "8.5"]
    assert rows[-1][5:8] == ["M289", "14.5", "10.0"]
    assert "rest 1" not in log and "scroll 1" not in log


def ward():
    # Fresh load at the hospital door with all four accepted, no treatment
    # credit. Verify every repeat and the neighbouring scroll and rest.
    steps = ["wait 1350", CHECK, "shot ward_beds_before"]
    for x, z, key in [(10, 16, "G653"), (18, 16, "G654"), (24, 16, "G657"), (7, 17, "G659"),
                      (15, 17, "G681"), (21, 16, "G674")]:
        steps += [f"goto {x} 14 7500", f"talkto {x} {z}", f"until {key} 7000", "untilmap M290 9000",
                  "wait 700", CHECK]
    steps += ["goto 17 13 6000", "wait 900", "shot ward_beds_after"]
    log, rows = run("beds", "M290", 7, 14, steps, "0,0,0,0,0,0,0", FLAGS+",G1990,G1991,G1992,G1993")
    assert [r[1] for r in rows] == ["2", "3", "4", "5", "6", "6", "6"]
    assert [r[2] for r in rows] == ["78"]*3 + ["81"]*4
    assert [r[4] for r in rows[:5]] == ["0000", "1000", "1100", "1110", "1111"]
    assert rows[-1][5:8] == ["M289", "14.5", "10.0"]
    assert log.count("rest 0 scroll 0 journal 0") == 5
    assert "rest 1 scroll 1 journal 0" in log


def alternate():
    steps = ["wait 1050", CHECK, "talkto 90 23", "until G1992 6500", "wait 950", CHECK,
             "warp M290 24 14", "wait 1000", CHECK, "talkto 24 16", "until G657 6000",
             "wait 1400", CHECK, "shot ward_lion_party"]
    log, rows = run("lion", "M291", 90, 20, steps, "2,0,0", FLAGS+",G656,G681", party="P128")
    assert "121" in rows[0][9:] and all("202" not in r[9:] for r in rows)
    assert [r[8] for r in rows] == ["00", "01", "01", "00"]
    assert "222" in rows[2][9:] and "232" in rows[-1][9:]
    assert rows[-1][1:5] == ["3", "78", "0010", "0010"]
    assert "alternate 1" in log and "alternate 0" not in log


def aisle():
    # Two normal approaches which used to fall just short of the scroll,
    # handing the talk button to a resting patient more than two metres away.
    steps = ["wait 1100", CHECK]
    for x, z, dest in [(14.9, 15.8, 17), (15.0, 15.7, 17), (21.2, 14.6, 16)]:
        # botWarp offsets by half a tile and snaps to the nearest floor.
        steps += [f"warp M290 {x-.5:.1f} {z-.5:.1f}", f"face {int(round(x))} {dest}",
                  "wait 250", "tap z", "until G681 7000" if dest == 17 else "until G674 7000",
                  "untilmap M290 9000", "wait 950", CHECK]
    log, rows = run("aisle", "M290", 14, 13, steps, "0,0,0",
                    FLAGS+",G1990,G1991,G1992,G1993,G653,G654,G657,G659")
    assert len(rows) == 4
    before, reward, _ = log.partition("Got a Scroll: Hand of Jurojin.")
    assert reward and log.count(reward) == 1
    assert "Stubborn of you" not in before and "I deserted" not in before
    assert log.count("rest 0 scroll 1 journal 0") == 2
    assert "rest 1 scroll 1 journal 0" in log


def spell():
    steps = ["wait 1050", CHECK, "talkto 90 23", "until G657 6000", "wait 950", CHECK,
             "talkto 90 23", "wait 950", CHECK, "goto 102 20 9000", "talkto 102 23",
             "until G659 6500", "wait 950", CHECK]
    log, rows = run("spell", "M291", 90, 20, steps, "1,0,0", FLAGS+",G656,G681")
    mp = [int(v) for v in re.findall(r"\[WARD\] mp (\d+)", log)]
    assert mp == [mp[0], mp[0]-6, mp[0]-6, mp[0]-10]
    assert rows[-1][1:5] == ["4", "78", "0000", "0011"]


def hana():
    import playbot
    snap = Path("tmp") / ("ward_" + uuid.uuid4().hex + ".bin")
    steps = ["wait 1100", CHECK, "talkto 54 23", "until G1990 6000", "wait 850",
             "goto 70 20 10000", "wait 550", CHECK, "shot ward_hana_carry"]
    log, rows = run("hana", "M289", 54, 20, steps, "0", FLAGS, ["wardstate "+snap.as_posix()])
    assert "[WARD] saved escort" in log and rows[-1][8] == "10" and "6" not in rows[-1][9:]
    assert rows[0][5:8] == ["M289", "27.0", "11.5"]
    src = Path(playbot.TOOL)/snap
    (ROOT/"_art/preview/bot/ward_hana/state.bin").write_bytes(src.read_bytes())
    src.unlink()


def town():
    # All accepted patients, then the party variant of the Lion rider.
    for proxy in (False, True):
        case = "town_party" if proxy else "town"
        flags = FLAGS + ",G1990,G1991,G1992,G1993" + (",G1348" if proxy else "")
        log, rows = run(case, "M288", 148, 20, ["wait 2550", CHECK, f"shot ward_{case}_gate"],
                      "", flags, party="P128" if proxy else "")
        assert "[WARD-GOAL] 1 Carry Hana to the temple hospital." in log
        assert rows[0][1:9] == ["2", "78", "1111", "0000", "M290", "5.0", "8.0", "11"]
        assert set(rows[0][9:]) & {"201", "202", "203"} == ({"201", "203"} if proxy else {"201", "202", "203"})


def west():
    resume("west")


def ferry():
    resume("ferry")


def resume(case="reload"):
    # Use an exclusive slot and leave every existing player save untouched.
    import playbot
    tool = Path(playbot.TOOL)
    payload = (ROOT/"_art/preview/bot/ward_hana/state.bin").read_bytes()
    assert len(payload) > 1024
    savedata = tool/"savedata"
    savedata.mkdir(exist_ok=True)
    slot = next(i for i in range(90, 97) if not (savedata/f"save{i:03d}.bin").exists())
    dest = savedata/f"save{slot:03d}.bin"
    with dest.open("xb") as out:
        out.write(payload)
    try:
        detour, extra_maps = [], []
        if case == "west":
            detour = ["goto 6 20 17500", "goto 0 20 6500", "untilmap M288 12000",
                      "wait 1650", CHECK, "shot ward_west_carry", "goto 161 20 6500",
                      "untilmap M289 12000", "wait 1450", CHECK]
            extra_maps = ["M288", "M289"]
        elif case == "ferry":
            detour = ["goto 175 20 23000", "goto 181 20 5500", "untilmap M291 11500",
                      "wait 1600", CHECK, "goto 52 20 14700", "wait 650", CHECK,
                      "shot ward_ferry_landing", "goto 6 20 14100", "goto 0 20 6500",
                      "untilmap M289 12000", "wait 1450", CHECK]
            extra_maps = ["M291", "M291", "M289"]
        steps = ["untilmap M289 26000", "wait 2400", CHECK, f"shot ward_{case}_road", *detour,
                 "goto 89 20 24000", "goto 89 24 6000", "untilmap M290 12000", "wait 1250", CHECK,
                 "goto 7 12 6000", "untilmap M289 12000", "wait 1150", CHECK,
                 "goto 89 20 6000", "goto 89 24 6000", "untilmap M290 12000", "wait 1250", CHECK,
                 "goto 10 14 5000", "talkto 10 16", "until G653 6500", "untilmap M290 9000",
                 "goto 12 14 5500", "wait 1000", CHECK, f"shot ward_{case}_bed",
                 "talkto 10 18", "wait 950", CHECK]
        log, rows = run(case, "M903", 17, 11, steps, "0,0", "G000",
                        [f"loadsave {slot}"] + (["tank"] if detour else []), pinned=True)
        assert "LOADSAVE done on M289" in log
        hints = re.findall(r"\[WARD-GOAL\] (.*)", log)
        assert len(hints) == len(rows)
        for hint, row in zip(hints[:-2], rows[:-2]):
            assert hint == ("1 Lay Hana on the first mat near the entrance." if row[0] == "M290"
                            else "1 Carry Hana to the temple hospital.")
        assert all(h.startswith("0 ") for h in hints[-2:])
        assert [r[0] for r in rows] == ["M289", *extra_maps, "M290", "M289", "M290", "M290", "M290"]
        assert all(r[1:9] == ["2", "78", "1000", "0000", "M290", "5.0", "8.0", "10"] for r in rows[:-2])
        assert all(r[1:5] == ["3", "78", "1000", "1000"] and "210" in r[9:] for r in rows[-2:])
        assert rows[-1][5:8] == ["M290", "7.5", "8.5"]
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()


if __name__ == "__main__":
    if "--engine" in sys.argv:
        tests = {c.__name__: c for c in (road, hana, resume, west, ferry, town, ward, alternate, spell, aisle)}
        tests[sys.argv[-1] if sys.argv[-1] in tests else "road"]()
    else:
        unittest.main()
