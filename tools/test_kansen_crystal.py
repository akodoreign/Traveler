"""Kudo counters. Run with --battle for the ritual or --chest for a save/reload."""
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "_tools/rpgcobo-tool"
PROJECT = TOOL / "project"
PREVIEW = ROOT / "_art/preview"


def db(name):
    return json.loads((PROJECT / "data" / (name + ".json")).read_bytes())


def battle():
    import engine_lock
    PREVIEW.mkdir(exist_ok=True, parents=True)
    log = PREVIEW / "kudo-battle.txt"
    args = [str(TOOL / "rpgcobo.exe"), "-testplay", "-battle", "M001", "113", "-debuglv", "8",
            "-rtfast", "-rtlead", "P105", "-rtparty", "P105,P136", "-rtbot", "evalf,../../tools/test_kansen_crystal.sk"]
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    with log.open("w") as out:
        proc = engine_lock.launch(args, cwd=TOOL, stdout=out, stderr=subprocess.STDOUT, startupinfo=startup)
        try:
            end = time.monotonic() + 90
            while proc.poll() is None and time.monotonic() < end:
                text = log.read_text(errors="replace")
                if any(s in text for s in ("BOT finished", " threw ", "Exception in thread", "compile error")):
                    break
                time.sleep(.25)
        finally:
            engine_lock.stop(proc)
    text = log.read_text(errors="replace")
    print("\n".join(row for row in text.splitlines() if "[KUDO]" in row or "weak hit" in row))
    assert "[KUDO] complete" in text and "Hana drops the box" in text
    assert not any(x in text for x in (" threw ", "Exception in thread", "compile error"))


def chest():
    import playbot
    check = "evalf " + str(Path(__file__).with_name("test_kudo_chest.sk").resolve())
    snap = Path("tmp") / ("reed-" + uuid.uuid4().hex + ".bin")

    def run(name, mid, x, z, flags, steps, extra, expect):
        _, late = playbot._launch(name, mid, x, z, steps + ["pos"], vars_=flags, lv="8", lead="P105",
                                  hidden=True, quiet=True, fast=False, extra=extra, secs=100)
        text = (PREVIEW / "bot" / name / "log.txt").read_text(errors="replace")
        assert not late and "BOT finished" in text
        assert not any(s in text for s in ("NOT reached", "Exception in thread", " threw ", "BOT STUCK"))
        rows = re.findall(r"\[REED\] M357 (\d \d+)", text)
        print(name, rows, flush=True)
        assert rows == expect
        return text

    interact = ["face 54 22", "wait 250", "hold z 230", "wait 2600", check]
    first = run("kudo_reed", "M357", 54, 20, "G845,G848,G849,G853,G854,G855,G856",
                ["wait 2400", check] + interact, ["reedsave " + snap.as_posix()], ["0 0", "1 1"])
    assert "[REED] snapshot" in first
    data = (TOOL / snap).read_bytes()
    assert len(data) > 1024
    saves = TOOL / "savedata"
    saves.mkdir(exist_ok=True)
    n = next(i for i in range(90, 97) if not (saves / f"save{i:03d}.bin").exists())
    path = saves / f"save{n:03d}.bin"
    with path.open("xb") as f:
        f.write(data)
    try:
        second = run("kudo_return", "M903", 17, 11, "G000",
                     ["untilmap M357 26000", "wait 2600", check] + interact, [f"loadsave {n}"], ["1 1", "1 1"])
        assert "LOADSAVE done on M357" in second
    finally:
        for tmp in (path, TOOL / snap):
            if tmp.is_file() and tmp.read_bytes() == data:
                tmp.unlink()


class Kudo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = db("map")

    def test_arms(self):
        from weapon_catalog import inventory
        weapons, skills = db("weapon"), db("skill")
        root = PROJECT / "resource/native_weapons"
        self.assertEqual(json.loads((root / "weapons.json").read_bytes())["items"], inventory(weapons))
        tips = json.loads((root.parent / "native_chara/ability/weapon-tips.json").read_bytes())
        for w in ("W162", "W163"):
            self.assertEqual(tips[w]["bone"], "weapon")
            self.assertTrue((root / (w + ".mdl")).stat().st_size > 1000)
            self.assertIn(w + ".mdl", (root / (w + ".pm")).read_text())
            self.assertEqual(skills[weapons[w]["skillid"]]["elembits"], 1 << 13)
            self.assertTrue(0 < weapons[w]["price"] < 60)

    def test_supply(self):
        shops, foes = db("store"), db("enemy")
        for mid, sid in (("M351", "R148"), ("M951", "R144")):
            self.assertTrue(any(e.get("storeid") == sid and not e.get("reqs0")
                                for e in self.maps[mid]["event"].values()))
            for wid in ("W162", "W163"):
                goods = [s for s in shops[sid]["items"] if s["dataid"] == wid]
                self.assertEqual(len(goods), 1)
                self.assertFalse(goods[0]["reqs"] or goods[0]["price"])
        for key in ("E456", "E457", "E831", "E832"):
            leech = foes[key]
            self.assertEqual(leech["name"], "Blood Leech")
            self.assertEqual(leech["item0"], dict(issteal=False, itemid="W163" if key == "E457" else "W162",
                                                   rate=15.0 if key == "E457" else 12.0))
            self.assertTrue(leech["item1"]["issteal"])
            self.assertEqual(leech["item1"]["itemid"], "I271")

    def test_marsh(self):
        import gen_maps
        events = self.maps["M357"]["event"]
        self.assertEqual(events["#117#"], gen_maps.make("M357")[1].ev["#117#"])
        self.assertEqual(events["#117#"]["itemid"], "W162")
        self.assertEqual(events["#116#"]["memo"], "barricade")
        self.assertTrue(events["#115#"]["rt_glint"])
        self.assertIn("I197", str(events["#4#"]))
        self.assertEqual(events["#7#"]["itemid"], "I101")

    def test_brew(self):
        from cooking_data import brew
        items = db("item")
        for key in ("I197", "I199", "I400"):
            self.assertEqual(brew(key, items[key]), items[key]["rt_mix"])


if __name__ == "__main__":
    if sys.argv[1:] in (["--battle"], ["--chest"]):
        import onlyone
        with onlyone.lock("engine", 180):
            (battle if sys.argv[1] == "--battle" else chest)()
    else:
        unittest.main()
