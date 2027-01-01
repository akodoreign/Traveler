"""The eight reception courts, shrines, training courts and council desks."""
from copy import deepcopy

from kudo_staging import code, flag

# Reception, incense, supplies, and records in item order. Occupants
# differ even where two courts share their floor plan.
SITES = (
    ("M500", 99, "Harunori checks the edges of the survey seal. The corners are still square."),
    ("M503", 102, "Chihiro bows over the bundle. A trace of jade incense clings to the paper."),
    ("M537", 84, "Sumiko inspects the whetstones. Every blade on the Wall needs a keen edge."),
    ("M502", 96, "Teruko counts the tied sheets. A long watch, and every post accounted for."),
    ("M505", 81, "Tadaie takes the poetry seal with both hands, as carefully as a bowl of tea."),
    ("M508", 104, "Hisako leans close. The white sandalwood is fragrant even through the wrapping."),
    ("M548", 80, "Rumiko counts the brush rolls. The pupils can set out their inkstones."),
    ("M507", 96, "Kosuke studies the poetry folio. Which guest will have the first verse?"),
    ("M510", 81, "Hanbei checks the muster seal. Orders can go out under the Akodo name again."),
    ("M513", 106, "Yoriko bows low over the incense for the ancestors."),
    ("M559", 80, "Shinzo checks the practice cords for frayed ends."),
    ("M512", 95, "Mitsuko studies the drill roster. A whole training court in orderly rows."),
    ("M515", 81, "Kagetora examines the library seal. Even the finest strokes have survived."),
    ("M518", 99, "Fumiko takes a slow breath. Five-ring incense scents the air between you."),
    ("M570", 80, "Isoroku checks the medicine cases one by one. Every lid sits tight."),
    ("M517", 91, "Chiharu checks the order of the observations before looking up."),
    ("M520", 87, "Takenori inclines his head to the theater seal as if to a guest of honor."),
    ("M523", 103, "Sayoko leans over the bundle. For a moment the hall smells of plum blossom."),
    ("M581", 84, "Morihiro checks the mask ties. One loose knot could spoil a performance."),
    ("M522", 95, "Kaede studies the rehearsal ledger. Even a stage whisper has its cue."),
    ("M525", 81, "Shigeharu examines the archive seal from corner to corner."),
    ("M528", 101, "Kanako bows over the mountain incense. Its scent recalls the path to the shrine."),
    ("M592", 80, "Yasunobu counts the rolls. Enough to wrap the grips of both swords."),
    ("M527", 91, "Michiyo counts the patrol notes. The last report from the pass is here."),
    ("M530", 81, "Kiyomasa checks the caravan seal. The merchants can have their passes now."),
    ("M533", 99, "Natsue breathes in the steppe incense. The air of the plains, here in the keep."),
    ("M603", 81, "Masahide studies the saddle straps for cracks along the bends."),
    ("M532", 91, "Hatsune weighs the route folio in both hands. A season on the road fits inside."),
    ("M623", 81, "Yoshitada bows to the pilgrim seal. The long climb ends here."),
    ("M626", 99, "Umeko leans over the cedar incense. It smells of the mountain after rain."),
    ("M614", 80, "Moritaka checks the bandages. The climb is hard on a pilgrim's feet."),
    ("M625", 91, "Kayo studies the pilgrim register. A name for every traveler who made the climb."),
)
INDEX = {mid: n for n, (mid, _, _) in enumerate(SITES)}
MODELS = ("EP490", "EP486", "EP646", "EP494")
SINGULAR = {512, 516, 524, 532, 536}
CALLS = tuple(code(f'::Rokugan.castleReturn("{step}");') for step in ("offer", "take", "end"))
CLEAR = code("::rpgstage.searchpush = 0;")


def base(n):
    keep, errand = divmod(n, 4)
    return (1400 if errand < 2 else 1460) + 6*keep + 3*(errand % 2)


def change(room, n, active):
    mid, number, action = SITES[n]
    e = room["event"][f"#{number}#"]
    role = n % 4
    assert e["mdlid"] == MODELS[role]
    if mid == "M603":
        # The riding master's course and the supply desk used to share
        # the same Check. Move only Masahide, 3 m west on level ground.
        rider = room["event"]["#8#"]
        assert rider["mdlid"] == "EP1100" and rider["pos"] == [56, 4, 22, 2]
        assert e["pos"] in ([56, 4, 22, 2], [50, 4, 22, 2])
        e["pos"] = [50 if active else 56, 4, 22, 2]
    _, start, pending, returned, done = e["page"]
    g = base(n)
    assert start["trigger"] == returned["trigger"] == 2
    assert start["reqs"] == [flag(f"G{1450+n//4}"), flag(f"G{g}", False)]
    assert pending["reqs"] == [flag(f"G{g}"), flag(f"G{g+1}", False)]
    assert returned["reqs"] == [flag(f"G{g+1}"), flag(f"G{g+2}", False)]
    assert done["reqs"] == [flag(f"G{g+2}")]
    first = start["cmdblock"]
    spoken, menu = first[1:3]
    assert menu["cmd"] == "cmd_choices" and menu["cmdblocks"][0][0]["lvar"] == f"G{g}"
    if first[3:] not in ([], [CLEAR]):
        raise ValueError(f"Unexpected invitation at {mid}")
    first[3:] = [deepcopy(CLEAR)] if active else []
    if 505+n in SINGULAR:
        # The raw template uses a plural. Match the installed recording
        # on these five requests, including the guest poetry folio.
        line = spoken["text"].replace("left them in", "left it in").replace("fetch them and", "fetch it and")
        assert "left it in the fourth-floor" in line and "fetch it and return" in line
        spoken["text"] = line

    c = returned["cmdblock"]
    thanks, = (m for m in c if m.get("name") == spoken["name"])
    assert c[-6] == dict(cmd="cmd_compute", lvar=f"G{g+2}", op="=", rvar=True)
    assert c[-5] == dict(cmd="cmd_moneyop", op=0, amount=150+50*role)
    assert c[-3] == dict(cmd="cmd_itemop", op=0, LV=1, itemid="I001", num=2)
    handback = code(f'::Rokugan.returnQuestItem("I{505+n}");')
    offer, take, end = CALLS
    old = [thanks, handback]
    new = [offer, thanks, take, dict(thanks, name="", text=action), end, handback]
    if c[:-7] not in (old, new):
        raise ValueError(f"Unexpected return at {mid}")
    # Leave the shipped handback and reward objects intact, including key order.
    c[:-8] = deepcopy(new[:-1] if active else old[:-1])


def stage(maps):
    for mid, n in INDEX.items():
        if mid in maps:
            change(maps[mid], n, True)


def original(room, mid):
    out = deepcopy(room)
    if mid in INDEX:
        change(out, INDEX[mid], False)
    return out
