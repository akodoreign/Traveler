"""Hand the ward and island finds back to the people who asked for them."""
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
WARDS = (
    ("Tomo", "EP340", "in the", "Harbor Ward",
     "Tomo sights along the rim of the measure. A dent would cost a pinch of salt at every sale."),
    ("Sanami", "EP379", "on", "Lantern Lane",
     "Sanami studies the paper moon on the lantern. Even unlit, it shines against the blue."),
    ("Matsu", "EP340", "on", "Bamboo Row",
     "Matsu keeps both hands well clear of the sickle's edge."),
    ("Nami", "EP379", "on", "Daidoji Quay",
     "Nami studies the harbor-master's seal. The wax still bears a crisp impression."),
    ("Kiyoe", "EP340", "on", "Sailmaker's Row",
     "Kiyoe follows the long curve of the pattern by eye. The sail will fit after all."),
    ("Tadashi", "EP379", "on", "Banner Square",
     "Tadashi checks the binding. Every guard on Banner Square has a name in that roll."),
    ("Shun", "EP486", "in the", "Pilgrim's Quarter",
     "Shun lifts the bell with care. Even a little chime might bring that dog running."),
    ("Reiko", "EP340", "in the", "Treaty Market",
     "Reiko checks the corners of the treaty. So many market rules on so little paper."),
    ("Mie", "EP486", "in the", "Tide Shrine Ward",
     "Mie counts the candles. Sailors will see the shrine lights from the harbor again."),
    ("Sada", "EP340", "by the", "River Gate",
     "Sada looks over the toll ledger. Even the shrine-keeper has to pay to cross."),
    ("Yori", "EP340", "in the", "Caravan Market",
     "Yori holds the packet level, watching for so much as a fleck of foxglove to slip out."),
    ("Aya", "EP379", "on", "Maskmakers' Lane",
     "Aya bends over the mask. The children can choose what face it will wear."),
    ("Haneko", "EP340", "in the", "Autumn Market",
     "Haneko counts the persimmons twice. The softest one has made it back whole."),
    ("Toru", "EP486", "on", "Bellmaker's Walk",
     "Toru examines the clapper for tooth marks. The shrine dog has spared it."),
    ("Mina", "EP379", "on", "Perfumer's Row",
     "Mina leans close. A trace of rosewater lingers around the stopper."),
    ("Kenta", "EP340", "by the", "Mountain Spring",
     "Kenta weighs the notebook in both hands. A whole mountain, measured out in brushstrokes."),
    ("Taro", "EP340", "by the", "Horsefair",
     "Taro follows the braid from end to end, looking for a loose strand."),
    ("Rinka", "EP340", "in the", "River Market",
     "Rinka holds the jar steady. A single drop would dye this cloth a deeper blue."),
    ("Suzu", "EP379", "on", "Willow Row",
     "Suzu looks for grit in the folds. The healer's bandage is still clean."),
    ("Tami", "EP340", "at", "Lotus Landing",
     "Tami checks the lid on the lye jar before drawing it close."),
    ("Mosaku", "EP379", "on", "Snowmelt Row",
     "Mosaku inspects the seams. The elders can count on every grain of their winter rice."),
    ("Akane", "EP486", "at", "Pilgrim's Landing",
     "Akane bows over the offering box. The scent of cedar rises from the wood."),
    ("Hiroe", "EP340", "on", "Hearth Lane",
     "Hiroe holds the potter's lunch level. The wrapping has held."),
)

# Inventory IDs and three-flag groups run in this order across both ranges.
JOBS = WARDS + RETURNS


def site(i):
    if i < 23:
        return f"M{630+i}", 79 if i==12 else 78
    return f"M{727+i}", 79 if i<28 else 76


INDEX = {site(i)[0]: i for i in range(len(JOBS))}
CALLS = tuple(code(f'::Rokugan.islandReturn("{key}");') for key in ("offer", "take", "end"))


CLEAR = code("::rpgstage.searchpush = 0;")


def change(room, i, active):
    name, model, prep, place, reply = JOBS[i]
    e = room["event"][f"#{site(i)[1]}#"]
    assert e["mdlid"] == model
    _, start, waiting, give, finished = e["page"]
    n = 1508 + 3*i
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
    # fetch_events runs before the location-specific prepositions.
    assert intro["name"] == "" and intro["text"] in (address("in the"), address(prep))
    intro["text"] = address(prep)
    c = give["cmdblock"]
    thanks, = (m for m in c if m.get("name") == name and m["text"].startswith("You found "))
    assert thanks["text"].endswith("The whole ward is grateful.")
    take = code(f'::Rokugan.returnQuestItem("I{537+i}");')
    assert c[-6] == dict(cmd="cmd_compute", lvar=f"G{n+2}", op="=", rvar=True)
    assert c[-5]["cmd"] == "cmd_moneyop"
    old = [thanks, take]
    offer, receive, end = CALLS
    new = [offer, thanks, receive, dict(thanks, name="", text=reply), end, take]
    if c[:-7] not in (old, new):
        raise ValueError(f"Review the handover to {name}")
    c[:-7] = deepcopy(new if active else old)


def stage(maps):
    for mid, i in INDEX.items():
        if mid in maps:
            change(maps[mid], i, True)


def original(room, mid):
    out = deepcopy(room)
    if mid in INDEX:
        change(out, INDEX[mid], False)
    return out
