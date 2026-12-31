"""Two optional companions. Do not change either quest's clocks or expenditures."""
from copy import deepcopy
from kudo_staging import code

ROOMS = ("M421", "M615")
PREFIX = "::Rokugan.wellAndPetal("


def cue(key):
    return code(PREFIX + '"' + key + '");')


def block(room):
    return room["event"]["#500#"]["page"][0]["cmdblock"]


def original(room, mid):
    room = deepcopy(room)
    if mid in ROOMS:
        def strip(b):
            b[:] = [c for c in b if not c.get("code", "").startswith(PREFIX)]
            for c in b:
                for child in c.get("cmdblocks", []):
                    strip(child)
        strip(block(room))
    return room


def cut(b, pairs):
    for i, key in reversed(pairs):
        b.insert(i, cue(key))


def stage(maps):
    if "M421" in maps:
        b = block(maps["M421"])
        if b[0] != cue("water"):
            assert "old stones" in b[0]["text"] and b[1]["name"] == "Hiro"
            fight, result = b[2]["cmdblocks"][0]
            assert fight["gid"] == 175 and fight["losefunc"] == 1
            win, lost = result["cmdblocks"]
            assert win[3]["lvar"] == "G1803" and "Not yet" in lost[0]["text"]
            cut(win, [(0, "tiger"), (1, "drink"), (1, "scars"), (1, "quiet"),
                      (2, "answer"), (3, "end")])
            cut(b, [(0, "water"), (1, "warn"), (2, "end")])
    if "M615" in maps:
        b = block(maps["M615"])
        if b[0] != cue("cold"):
            assert b[0]["name"] == "Togashi Yosai" and "six hours" in b[3]["text"]
            assert b[5]["lvar"] == "G1804"
            cut(b, [(0, "cold"), (1, "ask"), (2, "wait"), (3, "petal"),
                    (4, "half"), (5, "end")])
