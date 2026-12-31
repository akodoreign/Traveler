"""On the same oiled map, the journey stops at the bones and ends at the gate."""
from copy import deepcopy
from kudo_staging import code

ROOMS = ("M461", "M462", "M463")
PREFIX = "::Rokugan.hirumaHome("


def cue(key):
    return code(PREFIX + '"' + key + '");')


def original(room, mid):
    """Remove only local presentation commands, including those in the two results."""
    result = deepcopy(room)
    if mid not in ROOMS:
        return result

    def clean(block):
        block[:] = [c for c in block if not c.get("code", "").startswith(PREFIX)]
        for c in block:
            for child in c.get("cmdblocks", []):
                clean(child)

    for key, page in (((3, 1), (4, 0)) if mid == "M463" else ((2, int(mid == "M461")),)):
        clean(result["event"][f"#{key}#"]["page"][page]["cmdblock"])
    return result


def insert(block, cuts):
    for at, key in reversed(cuts):
        block.insert(at, cue(key))


def stage(maps):
    if "M461" in maps:
        b = maps["M461"]["event"]["#2#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        if b[1] != cue("gate"):
            assert b[0]["lvar"] == "G1216" and "fallen stone" in b[3]["text"] and b[7]["name"] == "Sayo"
            insert(b, [(1, "gate"), (3, "open"), (4, "years"), (5, "bones"),
                       (6, "right"), (7, "finish"), (8, "end")])
    if "M462" in maps:
        b = maps["M462"]["event"]["#2#"]["page"][0]["cmdblock"]
        if b[0] != cue("scattered"):
            assert "one by one" in b[1]["text"] and b[4]["lvar"] == "G1219"
            insert(b, [(0, "scattered"), (1, "names"), (2, "bow"), (3, "warm"), (5, "end")])
    if "M463" not in maps:
        return
    events = maps["M463"]["event"]
    first = events["#3#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
    retry = events["#4#"]["page"][0]["cmdblock"]
    if first[1] == cue("dais"):
        assert retry[0] == cue("again")
        return
    assert first[0]["lvar"] == "G1217" and first[-2:] == retry
    assert retry[0]["gid"] == 172 and retry[0]["losefunc"] == 1
    # Both lists can point at the same result before serialisation.
    first[-2:] = deepcopy(first[-2:])
    retry[:] = deepcopy(retry)
    for path in first, retry:
        win, lost = path[-1]["cmdblocks"]
        assert win[4]["itemid"] == "W157" and "charcoal" in win[6]["text"]
        assert win[9]["lvar"] == "G1218" and len(lost) == 1
        insert(win, [(0, "ash"), (1, "guard"), (2, "turn"), (3, "file"),
                     (4, "kept"), (6, "draw"), (7, "father"), (8, "home"), (10, "end")])
        insert(lost, [(0, "laugh"), (1, "end")])
    # Gendo's comment is inserted after Okura's line by the dialogue pass.
    insert(first, [(1, "dais"), (2, "sweet"), (3, "still"), (4, "champion"),
                   (len(first) - 3, "stand"), (len(first) - 2, "end")])
    retry.insert(0, cue("again"))
    retry.insert(1, cue("end"))
