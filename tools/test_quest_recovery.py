"""Check shipped saves. Add --engine [doors stranded incense resume library coast roads dawn ford letters pilgrim cliffs stair alternate ghost barracks] for live tests."""
import json
from pathlib import Path
import re
import sys
import unittest
import uuid
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"


# The serialized scene IDs already exist in released saves. The eight menus
# all have the same *first* destination, which is never a default choice.
MENUS = {4: "M151", 6: "M438", 8: "M413", 9: "M297", 11: "M529", 14: "M509",
         16: "M273", 18: "M379"}
MOVES = {1: ("M303", "M305"), 2: ("M240", "M242"), 3: ("M507", "M507"),
         5: ("M367", "M361"), 7: ("M586", "M588"), 10: ("M316", "M315"),
         12: ("M358", "M354"), 13: ("M274", "M276"), 15: ("M273", "M274"),
         17: ("M332", "M336"), 19: ("M373", "M352")}


def blocks(block):
    yield block
    for cmd in block:
        for branch in cmd.get("cmdblocks") or []:
            yield from blocks(branch)


class RecoveryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.scenes = {}
        for mid, item in cls.maps.items():
            for ev in ((item or {}).get("event") or {}).values():
                if "G1398" not in str(ev):
                    continue
                for page in ev.get("page") or []:
                    for block in blocks(page.get("cmdblock") or []):
                        for i, cmd in enumerate(block):
                            m = re.fullmatch(r'::rpgvar\["G1398"\] = ([1-9]\d*);', cmd.get("code", ""))
                            if m:
                                key = int(m[1])
                                if key in cls.scenes:
                                    raise AssertionError(f"Duplicate save marker {key}")
                                cls.scenes[key] = mid, block[i+1:]

    def test_tadanobu_requires_the_letters_before_dawn(self):
        event=self.maps["M274"]["event"]["#28#"]
        def active(*flags):
            for i,page in reversed(list(enumerate(event["page"]))):
                reqs=page.get("reqs") or event.get(f"reqs{i}") or []
                self.assertTrue(reqs and all(q["op"]=="==" for q in reqs))
                if all((q["lvar"] in flags)==q["rvar"] for q in reqs):
                    return i
        self.assertIsNone(active("G555"))
        self.assertEqual(active("G391"),0)
        self.assertEqual(active("G391","G555"),1)
        for carry in ([],["G391"]):
            self.assertEqual(active(*carry,"G555","G1677"),2)
            self.assertIsNone(active(*carry,"G555","G1676"))
            for outcome in ([],["G1676"],["G1677"]):
                self.assertIsNone(active(*carry,"G555","G561",*outcome))

    def test_shrine_race(self):
        # The higher page overrides reqs0. A second trip after the finale
        # would spend the road choice with no way through the champion.
        npc = self.maps["M439"]["event"]["#5#"]
        def page(*known):
            for i in (1, 0):
                rules = npc["page"][i]["reqs"] or npc["reqs" + str(i)]
                if all(q["op"] == "==" and (q["lvar"] in known) == q["rvar"] for q in rules):
                    return i
        self.assertIsNone(page())
        self.assertEqual(page("G1138"), 0)
        self.assertEqual(page("G1138", "G1143"), 1)
        self.assertIsNone(page("G1138", "G1143", "G1145", "G1152", "G1154", "G1158"))
        # Existing saves on either one-way map return to the exact original landing.
        final = self.maps["M443"]["event"]["#6#"]["page"][0]["cmdblock"]
        exits = [c["dest"] for b in blocks(final) for c in b if c["cmd"] == "cmd_mapmove"]
        self.assertEqual(exits, [{"mapid": "M438", "pos": [17.0, None, 9.5, 0.0]}])

    def test_save_continuations(self):
        for k, (mid, tail) in self.scenes.items():
            with self.subTest(k=k):
                self.assertIn("menu_save", str(tail[0]))
                self.assertEqual(tail[1]["code"], '::rpgvar["G1398"] = 0;')
                self.assertTrue(tail[2:])
                self.assertNotIn("menu_save", str(tail[2:]))
        for k, (mid, dest) in MOVES.items():
            source, tail = self.scenes[k]
            self.assertEqual((source, tail[-1]["dest"]["mapid"]), (mid, dest))
        self.assertIn("G561", str(self.scenes[13][1][2:]))
        self.assertIn("G556", str(self.scenes[13][1][2:]))
        for k in (3, 10):
            self.assertIn("G1227", str(self.scenes[k][1][2:]))

    def test_tea_checkpoint(self):
        from checkpoint_objectives import marker
        block = self.maps["M507"]["event"]["#15#"]["page"][4]["cmdblock"]
        self.assertEqual(block[36], marker(3))
        self.assertEqual(self.scenes[3], ("M507", block[37:]))
        prompt, clear, text, objective, move = block[37:]
        self.assertEqual(prompt["cmdblocks"][0][-1]["key"], "menu_save")
        self.assertFalse(prompt["cmdblocks"][1])
        self.assertEqual(clear, marker(0))
        self.assertEqual(text["cmd"], "cmd_showmsg")
        self.assertEqual(text["text"], "Objective: the archives - the keep's third floor. (Down from her rooms, then up the keep stair.)")
        self.assertEqual(objective, {"cmd": "cmd_compute", "lvar": "G1227", "op": "=",
                                     "rvar": 234, "desc": "RT objective"})
        self.assertEqual(move, {"cmd": "cmd_mapmove", "remap": True, "wipe": 1,
                                "dest": {"mapid": "M507", "pos": [37., None, 20., 0.]}})

    def test_stage_checkpoint(self):
        from itertools import product
        from checkpoint_objectives import marker
        block = self.maps["M233"]["event"]["#6#"]["page"][1]["cmdblock"]
        self.assertEqual(block[8], marker(1235))
        self.assertEqual(self.scenes[1235], ("M233", block[9:]))
        prompt, clear, guard = block[9:]
        self.assertEqual(prompt["cmdblocks"][0][-1]["key"], "menu_save")
        self.assertFalse(prompt["cmdblocks"][1])
        self.assertEqual(clear, marker(0))
        self.assertEqual(guard["cmd"], "cmd_if")
        variables = ("G425", "G426", "G434", "G1207")
        self.assertEqual(guard["reqs"], [{"lvar": k, "op": "==", "rvar": k == "G425"}
                                         for k in variables])
        ((text, objective),) = guard["cmdblocks"]
        self.assertEqual(text["cmd"], "cmd_showmsg")
        self.assertEqual(text["text"], "Objective: find out if the play works. The old kabuki stage in the castle's north garden, tonight.")
        self.assertEqual(objective, {"cmd": "cmd_compute", "lvar": "G1227", "op": "=",
                                     "rvar": 235, "desc": "RT objective"})
        for flags in product((False, True), repeat=4):
            state = dict(zip(variables, flags))
            unlocked = all(state[q["lvar"]] == q["rvar"] for q in guard["reqs"])
            recorded = [objective["rvar"]] if unlocked else []
            self.assertEqual(recorded, [235] if flags == (True, False, False, False) else [])

    def test_rest_checkpoint_ids(self):
        from checkpoint_objectives import apply, marker, OFFSET, PILGRIM, BRANCHES, WAR_CAMP
        from copy import deepcopy
        keys = {k: mid for k,(mid, _) in self.scenes.items() if k >= OFFSET}
        self.assertEqual(set(self.scenes) - set(keys), set(MENUS) | set(MOVES))
        self.assertGreaterEqual(len(keys), 44)
        # A partial rebuild can feed installed pages back through the generator.
        # Remove only the new markers and require both a fresh and a repeated
        # install to reproduce the file, even in reverse map order.
        maps = {mid: deepcopy(self.maps[mid]) for mid in sorted(set(mid for mid, _ in self.scenes.values()), reverse=True)}
        openings = {marker(k)["code"] for k in keys}
        for item in maps.values():
            for ev in (item.get("event") or {}).values():
                for page in ev.get("page") or []:
                    for block in blocks(page.get("cmdblock") or []):
                        for i in reversed(range(len(block))):
                            if block[i].get("code") in openings:
                                self.assertEqual(block[i+2], marker(0))
                                del block[i+2], block[i]
        self.assertEqual(apply(maps), keys)
        self.assertEqual(apply(maps), keys)
        self.assertTrue(all(maps[mid] == self.maps[mid] for mid in maps))
        alt = {v[0]: v[3] for v in BRANCHES.values()}
        self.assertEqual(set(alt), {2268, 2329, 2330, 2331})
        self.assertTrue(alt.keys() <= keys.keys())
        self.assertEqual(keys[2337], "M337")
        for k in keys:
            choice, clear, *tail = self.scenes[k][1]
            self.assertEqual(choice["cmdblocks"][0][-1]["key"], "menu_save")
            self.assertFalse(choice["cmdblocks"][1])
            if k == WAR_CAMP:
                self.assertEqual(keys[k], "M337")
                self.assertEqual(len(tail), 1)
                self.assertTrue(tail[0]["text"].startswith("Three fronts, in any order"))
            elif k == OFFSET + 235:
                self.assertEqual(keys[k], "M233")
                self.assertEqual(len(tail), 1)
                self.assertEqual(tail[0]["cmdblocks"][0][-1]["rvar"], 235)
            elif k in alt:
                self.assertEqual(tuple(b[-1]["rvar"] for b in tail[0]["cmdblocks"]), alt[k])
            else:
                self.assertEqual([c["rvar"] for c in tail if c.get("lvar") == "G1227"], [k-OFFSET])
        self.assertEqual(self.scenes[OFFSET+129][1][2]["code"], PILGRIM)

    def test_ghost_is_dismissed_before_clue_save(self):
        page = self.maps["M242"]["event"]["#16#"]["page"][1]
        rite, = [b for b in blocks(page["cmdblock"])
                 if any(c.get("lvar") == "G458" and c.get("rvar") is False for c in b)]
        clear = next(i for i,c in enumerate(rite) if c.get("lvar") == "G458")
        check = rite[clear+1]
        self.assertEqual(check["reqs"], [{"lvar": "G448", "op": "==", "rvar": False}])
        clues = check["cmdblocks"][0]
        self.assertEqual(clues[0]["lvar"], "G448")
        self.assertEqual(clues[1]["lvar"], "G453")
        # The fourth clue can offer a rest, but the five-clue objective
        # only becomes available on the next clue, even after a reload.
        fourth, fifth = clues[-2:]
        self.assertEqual(fourth["reqs"][0], {"lvar": "G453", "op": "==", "rvar": 4})
        self.assertIn("menu_save", str(fourth))
        self.assertEqual(fifth["reqs"][0], {"lvar": "G453", "op": ">=", "rvar": 5})
        self.assertIn("G463", str(fifth))

    def test_every_road_reopens_all_choices(self):
        for k, mid in MENUS.items():
            source, tail = self.scenes[k]
            self.assertEqual(source, mid)
            self.assertEqual(tail[2]["code"], "Y = true;")
            self.assertEqual(tail[3]["cmd"], "cmd_loop")
            options = tail[3]["cmdblocks"][0][-1]["cmdblocks"]
            self.assertEqual(len(options), 9)
            self.assertEqual(set(re.findall(r'pathBegin\( "(P\d+)"', str(options))),
                             {f"P{i}" for i in range(100, 108)})
            self.assertIn("pathFinale", str(options[-1]))

    def test_shrine_exits_and_attempts(self):
        ev = self.maps["M586"]["event"]
        self.assertEqual({e["dest"]["mapid"] for e in ev.values() if e["role"] == "portal"},
                         {"M583", "M585", "M589"})
        for i, flag in enumerate(("G834", "G835", "G836"), 11):
            self.assertIn(flag, str(ev[f"#{i}#"]["page"][0]))
        reqs = ev["#16#"]["page"][-1]["reqs"]
        self.assertEqual({r["lvar"] for r in reqs if r["rvar"]}, {"G834", "G835", "G836"})


def staged_tea():
    return "G1970" in str(json.loads((PROJECT / "data/map.json").read_bytes())["M588"]["event"])


def engine():
    import playbot
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))

    def selected(name):
        return len(sys.argv) == 2 or name in sys.argv[2:]

    def run(name, mid, x, z, lead, flags, steps, choice="0", extra=None):
        if not selected(name.split("_")[0]):
            return None
        # These are coordinates from the shipped maps, including padded/roamable
        # castles. Use an explicit start height and let the player settle.
        listen = name == "library"
        with patch.object(playbot, "start_pos", return_value=f"[{x/2},3.0,{z/2},0.0]"):
            _, late = playbot.launch("recovery_" + name, mid, x, z, steps, lead=lead,
                                     vars_=flags, lv="6", choice=choice, quiet=True, hidden=True,
                                     secs=480 if listen else 315 if name=="coast" else 130, fast=not listen,
                                     extra=extra, laptop=name.startswith("resume_"))
        log = (ROOT / "_art/preview/bot" / ("recovery_" + name) / "log.txt").read_text(errors="replace")
        print(name, re.findall(r"\[RECOVERY\] (.*)", log), flush=True)
        assert not late and "BOT finished" in log
        for error in ["NOT reached", "NOT set", "Exception in thread", "compile error", "EventRunner ERROR"]:
            assert error not in log, (name, error)
        return log

    for name, mid, x, z, lead, flags, oid in (
        ("pilgrim", "M379", 32, 19, "P105", "G936,G944,G1666,G1667,G1227=201", 129),
        ("cliffs", "M297", 80, 20, "P104", "G673,G683,G1227=192", 84),
    ):
        key = 1000 + oid
        log = run(name, mid, x, z, lead, flags + f",G1398={key}",
                  ["wait 5000", "vars G1398 G1227", check, "pos"])
        if log:
            assert log.count(f"Resume scene {key} on {mid} after save") == 1
            assert f"BOT var G1227 = {oid}" in log and "BOT var G1398 = 0" in log
            assert "HP and MP restored" not in log and "joins the party" not in log
            if name == "pilgrim":
                assert "[PILGRIM] A190" in log

    # A save from before checkpoint 1129 still contains the chapter heading.
    # Never force a later wardrobe change or re-run a completed shrine visit.
    for label, flag, old, expected in [
        ("letter", "", 201, 129), ("changed", "", 129, 129), ("shrine", ",G945", 201, 201)
    ]:
        log = run("pilgrim_" + label, "M379", 32, 19, "P105",
                  f"G936,G944,G1666,G1667,G1227={old}" + flag,
                  ["wait 5100", "vars G1398 G1227", check, "pos"])
        if log:
            due = label == "letter"
            assert log.count("Resume scene 1129 on M379 after save") == int(due)
            assert ("[PILGRIM] A190" in log) == due
            assert f"BOT var G1227 = {expected}" in log and "BOT var G1398 = 0" in log
            assert "HP and MP restored" not in log and "The box first." not in log

    for mid, x, z, lead, flags, goal in [
        ("M268", 53, 21, "P103", "G525,G527=1", 57),
        ("M268", 53, 21, "P103", "G525,G527=2", 58),
        *[(mid, 8, 14, "P102", "G771" + extra, goal)
          for mid in ("M329", "M330", "M331")
          for extra, goal in [(",G772", 98), ("", 100)]],
    ]:
        key = 2000 + int(mid[1:])
        log = run(f"alternate_{mid}_{goal}", mid, x, z, lead, flags + f",G1398={key}",
                  ["wait 3500", "vars G1398 G1227", check, "pos"])
        if log:
            assert log.count(f"Resume scene {key} on {mid} after save") == 1
            assert f"BOT var G1227 = {goal}" in log and "BOT var G1398 = 0" in log
            assert "HP and MP restored" not in log and "skip menu_save" not in log

    log = run("alternate_camp", "M337", 76, 20, "P102", "G798,G608,G1227=196,G1398=2337",
              ["wait 3800", "vars G1398 G1227", check, "pos"])
    if log:
        assert log.count("Three fronts, in any order") == 1 and "BOT var G1398 = 0" in log
        assert "BOT var G1227 = 196" in log and "rides to lead the relief" not in log
        assert "HP and MP restored" not in log and "skip menu_save" not in log

    # Declining the rite must leave the ghost in the courtyard. Performing
    # it must count the clue once and dismiss the ghost before escalation.
    ghost_state = "vars G448 G453 G458"
    log = run("ghost", "M242", 60, 19, "P103", "G442,G446,G444,G456,G458",
              ["wait 1300", "talkto 60 17", "wait 1650", ghost_state, "talkto 60 17",
               "until G448 10000", "wait 1300", ghost_state, "pos"], "1,0")
    if log:
        for flag, before, after in (("G448", "false", "true"), ("G453", "0", "1"),
                                    ("G458", "true", "false")):
            assert re.findall(r"BOT var " + flag + r" = (\w+)", log) == [before, after]
        assert log.count("A ghost that lies.") == 1

    # The guest wing clue is still available. The barracks are the
    # journal destination for both leads who share this investigation.
    for lead in ("P103", "P104"):
        log = run("barracks_" + lead, "M242", 35, 16, lead,
                  "G442,G444,G446,G447,G448,G449,G450,G451,G453=5,G454,G455,"
                  "G456,G457,G462,G463,G1227=37",
                  ["wait 1800", check, "vars G452 G463 G1227", "pos"])
        if log:
            assert "[RECOVERY] M242 M245 5.0,8.5 Akodo Hojiki" in log
            assert "BOT var G452 = false" in log and "BOT var G1227 = 37" in log

    def handoff(log):
        assert "BOT MAP M588" in log
        assert "var G837 = true" in log and "var G1398 = 0" in log
        # Older tea scenes immediately play to completion. The staged version
        # gives control back on the peninsula before the conversation.
        assert ("var G1970 = true" in log or
                ("BOT MAP M347" in log and "var G839 = true" in log))

    stats = "vars G833 G834 G835 G836 G837 G838 G839 G1398 G060 G1244"
    arrival = ["until G1970 23000"] if staged_tea() else ["untilmap M347 29000"]
    arrival += ["wait 1100", stats, "pos"]
    if staged_tea():
        arrival += ["vars G1970"]
    start = "G831,G832,G834,G833=1,G1227=197,G060=46,G1244=2"
    steps = ["wait 1300", "hold left 860", "wait 1600", "pos", check,
             "warp M586 100 9", "wait 1050", "hold down 1420", "wait 1400", "pos",
             "warp M586 74 73", "wait 950", "hold up 980", "wait 1200", "pos",
             "warp M586 57 13", "wait 650", "talkto 57 10", "wait 1150", check,
             "warp M586 62 13", "wait 650", "talkto 62 10"] + arrival
    log = run("doors", "M586", 6, 36, "P105", start, steps, "0,0,1,0")
    if log:
        assert set(re.findall(r"Memorial exit held toward (M\d+)", log)) == {"M585", "M583", "M589"}
        assert "M586 28.5,5.0 Listen to the Mantis" in log and "M586 31.0,5.0 Listen to the pale" in log
        assert "var G833 = 1" in log and "var G060 = 44" in log and "var G1244 = 2" in log
        assert log.count("ambience SE320 /resource/snd/rt_basin.ogg") == 1
        assert re.search(r"\[CLOCK\] M586 day 0 hour 8\.\d+ bgm MU142", log)
        handoff(log)

    log = run("stranded", "M585", 141, 36, "P105", start + ",G835",
              ["untilmap M586 12000", "wait 1200", check, stats, "pos"])
    if log:
        assert log.count("Restoring Mitsue") == 1 and "M586 31.0,5.0" in log
        assert "bgm MU142" in log and "ambience SE320" in log
        assert all("var " + x in log for x in ("G833 = 1", "G834 = true", "G835 = true",
                                                "G836 = false", "G060 = 46", "G1244 = 2"))
    log = run("incense", "M586", 50, 11, "P105", start + ",G835,G836,G837,G1398=7", arrival)
    if log:
        assert log.count("Resume scene 7 on M586") == 1 and "var G060 = 46" in log
        assert "Eavesdrop (" not in log
        handoff(log)

    if selected("resume"):
        # Use two independent launches and a real serialized snapshot. The
        # restored goals and rolls must come from the save, not launch flags.
        temp = Path("tmp") / ("memorial_" + uuid.uuid4().hex + ".bin")
        src = Path(playbot.TOOL) / temp
        try:
            log = run("resume_save", "M586", 57, 13, "P105", start,
                      ["wait 1250", check, "talkto 57 10", "until G835 12000",
                       "wait 1800", stats, check], extra=["memorialstate " + temp.as_posix()])
            assert log.count("[MEMORIAL] saved after second attempt") == 1
            assert "var G060 = 45" in log and "var G836 = false" in log
            snapshot = src.read_bytes()
            assert len(snapshot) > 1024
        finally:
            src.unlink(missing_ok=True)

        saves = Path(playbot.TOOL) / "savedata"
        saves.mkdir(exist_ok=True)
        slot = next(i for i in range(90, 97) if not (saves / f"save{i:03}.bin").exists())
        dest = saves / f"save{slot:03}.bin"
        with dest.open("xb") as file:
            file.write(snapshot)
        try:
            log = run("resume_load", "M903", 17, 11, "", "G000",
                      ["untilmap M586 25000", "wait 2200", stats, check,
                       "goto 62 13 10000", "talkto 62 10"] + arrival,
                      "0,1,0", extra=[f"loadsave {slot}"])
            assert "LOADSAVE done on M586" in log and "lead P105 track 2" in log
            assert "M586 31.0,5.0 Listen to the pale" in log
            assert "bgm MU142" in log and "ambience SE320" in log
            assert log.count("CHOICE 0: Eavesdrop") == 1
            assert re.findall(r"BOT var G060 = (\d+)", log) == ["45", "44"]
            assert re.findall(r"BOT var G836 = (\w+)", log) == ["false", "true"]
            assert log.count("var G833 = 1") == 2
            handoff(log)
        finally:
            if dest.exists() and dest.read_bytes() == snapshot:
                dest.unlink()

    if selected("library"):
        from pack_voices import key
        line = "Next: Howl. Take the south road from Kyuden Isawa to the coast. (Recommended level 41)"
        voice = key("", line)
        table = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]
        assert voice in table
        from test_sealed_library import through_library
        # Read both texts and attend the memorial before returning for the ledger.
        # The reward and voiced direction should each fire just once.
        state = ["wait 1400", "vars G672 G673 G1227 G1228 NUM_I174", check, "pos"]
        log = run("library", "M296", 14, 14, "P104",
                  "G630,G651,G650=6,G652,G653,G654,G655,G658,G660,G662,G664,G665,G669,G671",
                  [*through_library(), "until G673 213000", "until G1227 28000", *state,
                   "goto 6.45 15.32 13000", "wait 260", "hold down 1130", "untilmap M573 17000",
                   "wait 2200", "pos", "goto 47 42.6 11000", "hold up 936", "untilmap M296 17000", *state],
                  choice="0,0", extra=["hear"])
        assert log.count("HEAR END " + voice) == 1 and "HEAR CUT " + voice not in log
        # HEAR logs each command once. MSG can repeat while its box redraws.
        assert len(re.findall(r'HEAR (?:SAY|SILENT) -?\d+ \d+ \["","Got a Scroll: Dreamwalker\."\]', log)) == 1
        for item in ("G672 = true", "G673 = true", "G1227 = 83", "G1228 = 41", "NUM_I174 = 1"):
            assert log.count("BOT var " + item) == 2, item

    # The chapter starts on arrival. Keiki receives Haruki inside the
    # temple. Retracing the road must not repeat it or recruit Hayato twice.
    from test_scriptorium import coast_steps
    coast = ("G630,G651,G650=6,G652,G653,G654,G655,G658,G660,G662,"
             "G664,G665,G666,G667,G668,G669,G671,G673,G1227=83")
    coast_check = ["wait 1700", check, "vars G673 G683 G1244", "pos"]
    log = run("coast", "M288", 122, 8, "P104", coast,
              ["wait 4800", *coast_check, "hold down 1250", "untilmap M297 27000",
               "wait 1900", *coast_steps(), "until G683 12500", *coast_check,
               "goto 48 18 11200", "goto 81 18 21000", "goto 81 49 20800",
               "hold up 1200", "untilmap M288 14000",
               *coast_check, "goto 122 8 23000", "hold down 1250", "untilmap M297 14000",
               *coast_check], "1")
    if log:
        assert re.findall(r"\[CLOCK\] (M\d+) .*? bgm (MU\d+)", log) == [
            ("M288", "MU106"), ("M297", "MU107")] * 2
        assert log.count("var G673 = true") == log.count("lead P104 track 0") == 4
        assert re.findall(r"BOT var G683 = (\w+)", log) == ["false", "true", "true", "true"]
        assert log.count("Doji Hayato joins the party.") == log.count("CHAPTER 4 - Howl.") == 1
        assert re.findall(r"\[RECOVERY\] M\d+ (M\d+)", log) == ["M297", "M298", "M298", "M298"]
        assert "compass: route S M297 M297 on M288" in log
        assert log.count("compass: route E M298 M298 on M297") >= 2
        assert "Howl. Take the south road from Kyuden Isawa to the coast." in log
        assert log.count("Take the east cliff path from the coast temple town to the red torii.") >= 3

    log = run("roads", "M151", 58, 43, "P100", "G286,G1177,G1234,G1398=4",
              ["untilmap M200 22000", "wait 900", "pos", "vars G1398 G300 G1234 G1235"], "0,1,0,0")
    if log:
        assert log.count("Whose road next?") == 2 and "road begins: P101" in log
        assert "BOT MAP M100" not in log and "var G300 = true" in log and "var G1234 = true" in log
        assert "var G1398 = 0" in log

    log = run("stair", "M373", 6, 13, "P105", "G832,G837,G849,G1902,G1227=109,G1398=19",
              ["untilmap M352 18000", "wait 1500", "vars G1398 G849 G1901 G1227", check, "pos"])
    if log:
        assert log.count("Resume scene 19 on M373 after save") == 1
        assert "var G1398 = 0" in log and "var G849 = true" in log and "var G1227 = 109" in log
        assert "HP and MP restored" not in log and "The corridor." not in log

    # Match the clue scene, then approach the same tent twice. Evidence is
    # optional on this path, and a second interaction cannot award more honor.
    start = "G441,G551,G555,G548,G1244=2,G060=3"
    knock = ["face 62 16", "wait 400", "hold z 100"]
    state = ["wait 2100", "vars G391 G1676 G1677 G060"]
    for mode, result, answer in [("none", None, "0"), ("send", "G1676", "0"), ("hold", "G1677", "1")]:
        flags = start + (",G391" if result else "")
        ready = ["until " + result + " 33000"] if result else []
        log = run("letters_" + mode, "M274", 62, 13.6, "P103", flags,
                  ["wait 2600", *knock, *ready, *state, "warp M275 6 18",
                   "untilmap M275 23000", "wait 900", "warp M274 62 13.6",
                   "untilmap M274 23000", "wait 2200", *knock, *state], answer)
        if log:
            assert "BOT MAP M275" in log and log.count("BOT MAP M274") >= 2
            assert log.count("You've come to tell me those letters are forged.") == int(bool(result))
            # He gives the same assurance at the end of the bargain and on return.
            first, revisit = log.split("BOT MAP M275", 1)
            for visit in (first, revisit):
                assert visit.count("My men will hold. Don't come here again.") == int(mode == "hold"), mode
            for key in ("G391", "G1676", "G1677"):
                value = key == result or (key == "G391" and bool(result))
                assert log.count(f"BOT var {key} = {str(value).lower()}") == 2, (mode, key)
            assert log.count("BOT var G060 = " + ("4" if mode == "send" else "3")) == 2, mode

    lion = "G441,G551,G555,G558,G559,G579,G548,G1244=2"
    for name, mid, flag in [("dawn", "M274", ",G556=1,G1398=13"), ("ford", "M276", ",G556=3")]:
        log = run(name, mid, 32, 19, "P103", lion + flag,
                  ["until G561 9000", "wait 5800", "untilmap M276 12000", "wait 1000",
                   "vars G561 G562 G548 G556 G559 G1398", check])
        if log:
            assert log.count("Dawn. Mist on the water.") == 1 and "var G561 = true" in log
            assert log.count("hour: the story says 6.0") == 1
            assert re.search(r"\[CLOCK\] M276 day 1 hour 6\.\d+ bgm MU102", log)
            assert "var G1398 = 0" in log and "M276 23.0,9.5 Move east" in log
            if name == "ford":
                assert log.count("Akodo Hiruto joins the party.") == 1 and "var G548 = false" in log
                assert "lead P130" in log
            else:
                assert "Akodo Hiruto joins" not in log and "lead P103" in log


if __name__ == "__main__":
    if "--engine" in sys.argv:
        engine()
    else:
        unittest.main()
