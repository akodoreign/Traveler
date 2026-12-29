"""Exercise shipped Merchant District choices and compare them with the map generator."""
from pathlib import Path
import json
import gen_maps


def check():
    project = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
    events = json.loads((project / "data/map.json").read_bytes())["M364"]["event"]
    generated = gen_maps.merchant_district()[1].ev
    masks = json.loads((project / "resource/sadane/sadane.json").read_bytes())["masks"]

    def canonical(x):
        if isinstance(x, list):
            return [canonical(v) for v in x]
        if isinstance(x, dict):
            return {k: canonical(v) for k, v in x.items() if k not in ("emo", "_g")}
        return x

    def effects(block):
        return [c for c in block if c["cmd"] in ("cmd_itemop", "cmd_moneyop", "cmd_compute")]

    for num, key in enumerate(("iron", "cedar", "ink", "silk", "jade"), 3):
        event = "#%d#" % num
        pages = events[event]["page"]
        cmds = pages[0]["cmdblock"]
        assert canonical(cmds) == canonical(generated[event]["page"][0]["cmdblock"])
        gate = cmds[-1]
        assert gate["reqs"] == [{"lvar": "G883", "op": ">=", "rvar": 1}]
        challenge, start = gate["cmdblocks"]
        assert "Bayushi Garden tournament" in challenge[0]["text"]
        menu = challenge[-1]["cmdblocks"]
        assert menu[-1] == []
        play, result = menu[0]
        assert "sadaneMerchant" in play["code"] and '"%s"' % key in play["code"]
        assert result["reqs"] == [gen_maps.flag("W", 1)]
        win, miss = result["cmdblocks"]
        assert not effects(miss)
        flag = pages[1]["reqs"][0]["lvar"]
        prize = effects(win)
        assert [c["itemid"] for c in prize if c["cmd"] == "cmd_itemop"] == [masks[key]["item"]]
        assert gen_maps.setf(flag) in prize and not effects(pages[1]["cmdblock"])
        assert not any(c["cmd"] == "cmd_moneyop" for c in prize)
        if key == "jade":
            assert not any(c.get("lvar") == "G883" for c in prize)
            assert menu[1] == start[0]["cmdblocks"][0]
            sale = menu[1][0]
            assert sale["reqs"] == [{"lvar": "MONEY", "op": ">=", "rvar": 2500}]
            paid, short = sale["cmdblocks"]
            assert effects(paid) == [{"cmd": "cmd_moneyop", "op": 1, "amount": 2500}] + prize
            assert not effects(short)
        else:
            take, decline = start[-1]["cmdblocks"]
            assert not decline and not effects(start)
            assert effects(take) == prize and "free" in start[-1]["text0"]
            assert prize.count(gen_maps.setf("G883", 1, "+=")) == 1
            assert (gen_maps.setf("G902") in prize) == (key == "ink")
    assert len(masks) == 21
    for mask in masks.values():
        moves = mask["barbs"]
        assert [b["lv"] for b in moves] == [1, 1, 4, 11, 16]
        assert moves[0]["acc"] == 100 and moves[2]["fx"] in ("stun", "quick", "drain")
        assert all(0 < b["acc"] <= 100 for b in moves)
    for element in {m["type"] for m in masks.values()}:
        assert (project / "resource/efx/mini_ui" / ("mask_" + element.lower() + ".png")).is_file()
    print("Passed all four free choices, five duels, Jade sales and mask emblems.")


def combat():
    import os
    import playbot

    repo = Path(__file__).resolve().parents[1]
    os.chdir(repo)
    name = "mask_combat"
    probe = repo / "tools/test_mask_combat.sk"
    steps = ["wait 2200", "evalf " + str(probe), "vars G499", "wait 500"]
    playbot.launch(name, "M364", 54, 30, steps, vars_="G861", lv="20", lead="P105",
                   secs=45, fast=True, hidden=True, quiet=True)
    log = (repo / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    assert "[MASKTEST] PASS" in log and "BOT finished" in log, log[-1400:]
    print("Passed all mask menus, XP gains, stun, drain and turn order.")


if __name__ == "__main__":
    import sys
    check()
    if "--engine" in sys.argv:
        combat()
