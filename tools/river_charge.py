"""Smoke on the Magonojo. Keep both ally checks and W2 resume on the original pages."""
from copy import deepcopy

from kudo_staging import code


CHARGE = "::Rokugan.riverCharge("
SHRINE = "::Rokugan.brokenShrine("
RIDERS = ((1,"bank"), (2,"torch"), (3,"burn"), (4,"scout"), (5,"grin"),
          (6,"warn"), (7,"horses"), (8,"rush"), (9,"end"))
AFTERMATH = ((18,"warehouses"), (19,"shizue"), (20,"gusai"), (21,"lift"),
             (22,"luck"), (23,"notice"), (24,"end"))


def block(room):
    return room["event"]["#5#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def original(room, mid):
    before = deepcopy(room)
    if mid == "M240":
        b = block(before)
        b[:] = [c for c in b if not c.get("code","").startswith((CHARGE,SHRINE))]
    return before


def stage(maps):
    if "M240" not in maps:
        return
    now = maps["M240"]
    before = original(now,"M240")
    after = deepcopy(before)
    b = block(after)
    assert b[0]["lvar"] == "G442" and "torch" in b[2]["text"]
    assert "charges" in b[8]["text"] and b[15]["gid"] == 48
    for j,who in enumerate(("P127","P128")):
        assert "partyCap" in b[9+2*j]["code"] and who in b[9+2*j]["code"]
        assert b[10+2*j]["cmdblocks"][0][0]["playerid"] == who
        assert b[16+j]["playerid"] == who
    assert "warehouses burn" in b[18]["text"] and "jade chain" in b[21]["text"]
    assert "bows" in b[23]["text"] and b[24]["lvar"] == "G443"
    assert b[26]["code"] == '::rpgvar["G1398"] = 2;' and b[27]["cmd"] == "cmd_choices"
    assert b[28]["code"] == '::rpgvar["G1398"] = 0;' and b[-1]["dest"]["mapid"] == "M242"
    for action, beats in ((SHRINE,AFTERMATH),(CHARGE,RIDERS)):
        for index, key in reversed(beats):
            b.insert(index,code(f'{action}"{key}");'))
    assert now in (before,after)
    now["event"]["#5#"] = after["event"]["#5#"]
