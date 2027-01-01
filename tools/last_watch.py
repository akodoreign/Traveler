"""Physical actions on the Last Watch. The existing flags own every branch."""
from copy import deepcopy
from kudo_staging import code

PREFIX = "::Rokugan.lastWatch("
PAGES = {"M504": {11: (1, 3)}, "M140": {87: (0, 1, 2), 88: (0,)}}


def cue(key):
    return code(f'{PREFIX}"{key}");')


def original_event(row, mid, n):
    original = deepcopy(row)

    def strip(block):
        block[:] = [cmd for cmd in block if not cmd.get("code", "").startswith(PREFIX)]
        for cmd in block:
            for branch in cmd.get("cmdblocks", ()):
                strip(branch)

    for i in PAGES.get(mid, {}).get(n, ()):
        strip(original["page"][i]["cmdblock"])
    return original


def original(room, mid):
    room = deepcopy(room)
    for n in PAGES.get(mid, {}):
        key = f"#{n}#"
        room["event"][key] = original_event(room["event"][key], mid, n)
    return room


def cut(block, *beats):
    for i, key in reversed(beats):
        block.insert(i, cue(key))


def direct(page, n, i):
    b = page["cmdblock"]
    if n == 11 and i == 1:
        assert "Two men" in b[0]["text"] and b[3]["text0"] == "Take the watch."
        yes, no = b[3]["cmdblocks"]
        assert yes[1]["lvar"] == "G1870" and len(no) == 1
        cut(yes, (0, "accept"), (1, "end"))
        cut(no, (1, "end"))
        cut(b, (0, "audience"), (1, "trail"), (2, "request"))
    elif n == 11:
        assert "Both accounted" in b[0]["text"] and "jade" in b[4]["text"]
        assert b[6]["itemid"] == "W164" and b[8]["lvar"] == "G1874"
        cut(b, (0, "report"), (1, "teacher"), (2, "late"), (3, "laugh"),
            (4, "offer"), (4, "jade"), (5, "take"), (5, "oath"), (6, "end"))
    elif n == 87 and i == 0:
        assert "arm" in b[1]["text"] and b[2]["text0"] == "Bind his wound."
        bind, wait = b[2]["cmdblocks"]
        assert not wait and bind[2]["lvar"] == "G1871"
        cut(bind, (0, "arm"), (0, "wrap"), (1, "tight"), (2, "end"))
    elif n == 87:
        assert b[0]["name"] == "Watch veteran" and len(b) == 1
        cut(b, (0, "bound"), (1, "end"))
    else:
        assert "arrows" in b[0]["text"] and "grazing" in b[2]["text"]
        assert b[4]["lvar"] == "G1872"
        cut(b, (0, "cover"), (1, "look"), (2, "graze"), (2, "shafts"),
            (3, "son"), (4, "end"))


def stage(maps):
    for mid, events in PAGES.items():
        if mid not in maps:
            continue
        room = maps[mid]["event"]
        for n, pages in events.items():
            key = f"#{n}#"
            row = room[key]
            before = original_event(row, mid, n)
            after = deepcopy(before)
            for i in pages:
                direct(after["page"][i], n, i)
            assert row in (before, after), (mid, n)
            room[key] = after
