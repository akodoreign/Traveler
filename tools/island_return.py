"""Hand the eleven islet finds back to the people who asked for them."""
from copy import deepcopy
from kudo_staging import code, flag

# The silent line accompanies the recipient’s inspection. Keep the recorded
# acknowledgement, its speaker and every inventory/reward command intact.
RETURNS = (
    ("Kenta", "EP340", "at the", "Fisher's Cove",
     "Kenta looks along the edge of the net. Every float is still tied fast."),
    ("Aki", "EP486", "at", "Pilgrim's Landing",
     "Aki takes a slow breath over the bundle. Even the cloth smells of cedar."),
    ("Nori", "EP340", "on the", "Wreckers' Shore",
     "Nori bends over the chart. Beneath the stain, the coastline is still clear."),
    ("Yori", "EP340", "on", "Mulberry Quay",
     "Yori bows over the seal. The little gilt lion has kept both ears."),
    ("Genzo", "EP340", "by the", "South Beach",
     "Genzo lifts the bell gingerly. The ferry landing stays quiet."),
    ("Mori", "EP340", "on", "Kiku Shoal",
     "Mori studies the tide marks. A line of blue ink dips and rises across the page."),
    ("Sayu", "EP379", "on", "Gulls' Shelf",
     "Sayu checks both caps of the tube. The watch's seal is unbroken."),
    ("Riku", "EP486", "on", "White Gull Islet",
     "Riku cradles the feather. Its white tip rests against the indigo cloth."),
    ("Chiyo", "EP379", "on", "Paper Lantern Islet",
     "Chiyo counts the rows of wicks. There are enough to light the whole quay."),
    ("Tetsu", "EP340", "on", "White Heron Key",
     "Tetsu takes the hook carefully, keeping the barb well away from bare fingers."),
    ("Haru", "EP379", "on", "Reed-Song Islet",
     "Haru counts the holes in the reed. The boatman's tune comes to mind."),
)
CALLS = tuple(code(f'::Rokugan.islandReturn("{key}");') for key in ("offer", "take", "end"))


CLEAR = code("::rpgstage.searchpush = 0;")


def change(room, i, active):
    name, model, prep, place, reply = RETURNS[i]
    e = room["event"]["#79#" if i < 5 else "#76#"]
    assert e["mdlid"] == model
    _, start, waiting, give, finished = e["page"]
    n = 1577 + 3*i
    assert give["trigger"] == 2 and give["reqs"] == [flag(f"G{n+1}"), flag(f"G{n+2}", False)]
    assert waiting["reqs"] == [flag(f"G{n}"), flag(f"G{n+1}", False)]
    assert finished["reqs"] == [flag(f"G{n+2}")]
    # The acceptance changes this actor to the reminder page while
    # the first Check is still live. Leave that page for a fresh press.
    offer = start["cmdblock"]
    assert start["reqs"] == [flag(f"G{n}", False)] and start["trigger"] == 2
    assert offer[3]["cmd"] == "cmd_choices"
    assert offer[3]["cmdblocks"][0][0] == dict(cmd="cmd_compute", lvar=f"G{n}", op="=", rvar=True)
    if offer[4:] not in ([], [CLEAR]):
        raise ValueError(f"Review the offer to {name}")
    offer[4:] = [deepcopy(CLEAR)] if active else []
    intro = offer[1]
    def address(at):
        return f"{name}, who lives {at} {place}, has a small local errand."
    # fetch_events runs before the more idiomatic island prepositions.
    assert intro["name"] == "" and intro["text"] in (address("in the"), address(prep))
    intro["text"] = address(prep)
    c = give["cmdblock"]
    thanks, = (m for m in c if m.get("name") == name and m["text"].startswith("You found "))
    assert thanks["text"].endswith("The whole ward is grateful.")
    take = code(f'::Rokugan.returnQuestItem("I{560+i}");')
    assert c[-6] == dict(cmd="cmd_compute", lvar=f"G{n+2}", op="=", rvar=True)
    assert c[-5]["cmd"] == "cmd_moneyop"
    old = [thanks, take]
    offer, receive, end = CALLS
    new = [offer, thanks, receive, dict(thanks, name="", text=reply), end, take]
    if c[:-7] not in (old, new):
        raise ValueError(f"Review the handover to {name}")
    c[:-7] = deepcopy(new if active else old)


def stage(maps):
    for i in range(len(RETURNS)):
        mid = f"M{750+i}"
        if mid in maps:
            change(maps[mid], i, True)


def original(room, mid):
    out = deepcopy(room)
    if mid in {f"M{750+i}" for i in range(len(RETURNS))}:
        change(out, int(mid[1:])-750, False)
    return out
