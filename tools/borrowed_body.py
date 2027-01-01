"""Face O-Tamai in Hiruto's hall on either road. The battle owns the binding."""
from copy import deepcopy

from kudo_staging import code

VISIT = "::Rokugan.borrowedBody("
CHASE = "::Rokugan.outrunShadow("


def strip(seq):
    # Rebuild each choice separately. The generator shares ROUTE_A between
    # Hojiki's compelled decision and the player's voluntary choice.
    out = []
    for c in seq:
        if c.get("code", "").startswith((VISIT, CHASE)):
            continue
        item = c.copy()
        if "cmdblocks" in c:
            item["cmdblocks"] = [strip(arm) for arm in c["cmdblocks"]]
        out.append(item)
    return out


def original(room, mid):
    result = deepcopy(room)
    if mid == "M248":
        for i in (4, 5):
            page = result["event"][f"#{i}#"]["page"][1]
            page["cmdblock"] = strip(page["cmdblock"])
    return result


def insert(seq, start, *keys, actor=VISIT):
    for i, key in reversed(list(enumerate(keys, start))):
        if key:
            seq.insert(i, code(f'{actor}"{key}");'))


def offer(seq, forced=False):
    n = int(forced)
    assert seq[n]["text"].startswith("Use me.")
    assert seq[n+1]["reqs"][0]["lvar"] == "G469"
    assert seq[n+2]["lvar"] == "G481"
    insert(seq[n+1]["cmdblocks"][0], 0, "release")
    insert(seq, n, "lend", None, "end")
    if forced:
        insert(seq, 0, "chooses")


def chase(seq):
    assert seq[6]["lvar"] == "G483"
    for i, pair in enumerate((("tiles", "screens"), ("stair", "vault")), 1):
        assert seq[i]["cmd"] == "cmd_choices"
        for key, arm in zip(pair, seq[i]["cmdblocks"], strict=True):
            insert(arm, 0, key, actor=CHASE)
    insert(seq, 0, "wall", None, None, "door", "uncle", "still", "end", actor=CHASE)


def lion(seq):
    assert seq[0]["lvar"] == "G487" and seq[7]["reqs"][0]["lvar"] == "G1238"
    forced, menu = seq[7]["cmdblocks"]
    host, truce, road = menu[0]["cmdblocks"]
    offer(forced, True)
    offer(host)
    assert truce[5]["lvar"] == "G482"
    insert(truce, 0, "truce", "offer", "no", "clean", "lash", "end")
    chase(road)
    assert "P104" in seq[12]["code"] and seq[13]["reqs"][0]["lvar"] == "W"
    assert seq[14]["text"].startswith("Each time O-Tamai")
    insert(seq[13]["cmdblocks"][0], 0, "child", "cost", "again")
    insert(seq, 14, "end")
    insert(seq, 8, "rise", "lions", "war", "take")
    insert(seq, 1, "hall", "question", "whisper", "borrow", "curse", "three", "end")


def phoenix(seq):
    assert seq[0]["lvar"] == "G602" and seq[14]["gid"] == 79
    for i, keys in ((3, ("answer", "consult")), (9, ("rebuke", "priest"))):
        assert "P103" in seq[i-1]["code"] and seq[i]["reqs"][0]["lvar"] == "W"
        for key, arm in zip(keys, seq[i]["cmdblocks"], strict=True):
            insert(arm, 0, key)
    assert [r["lvar"] for r in seq[4]["reqs"]] == ["G1237", "G482"]
    truce, other = seq[4]["cmdblocks"]
    assert [r["lvar"] for r in other[0]["reqs"]] == ["G1237", "G483"]
    road, host = other[0]["cmdblocks"]
    assert host[1]["cmdblocks"][1][0]["lvar"] == "G481"
    insert(truce, 0, "recalled", "end")
    insert(road, 0, "pursuit", "end", actor=CHASE)
    insert(host, 0, "lend", "end")
    insert(seq, 10, "child", "cost", "again", "end")
    insert(seq, 5, "rise", "lions", "war")
    insert(seq, 4, "end")
    insert(seq, 1, "north")


def stage(maps):
    if "M248" not in maps:
        return
    for i, apply in ((4, lion), (5, phoenix)):
        page = maps["M248"]["event"][f"#{i}#"]["page"][1]
        seq = strip(page["cmdblock"])
        before = deepcopy(seq)
        apply(seq[0]["cmdblocks"][0])
        assert page["cmdblock"] in (before, seq)
        page["cmdblock"] = seq
