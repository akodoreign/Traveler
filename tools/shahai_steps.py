"""The two descents and Karasu's alternative at the great stair, after shahai_promise."""
from copy import deepcopy
from kudo_staging import code

DEPART = "Shahai goes back down the stair with a Mirumoto runner. Very quietly, she is still humming."
HANDOFF = "Karasu presses an iron tuning fork into Tamotsu's hand."
DOWN = code('::Rokugan.shahaiSteps("down");')
CLEAR = code('::Rokugan.shahaiSteps("end");')
SHOW, TAKE, END = (code(f'::Rokugan.ironFork("{k}");') for k in ("show","take","end"))


def arms(room):
    entry = room["event"]["#9#"]["page"][1]["cmdblock"][0]
    assert entry["reqs"] == [{"lvar":"G1027","op":"==","rvar":False},
                            {"lvar":"G1026","op":"==","rvar":True}]
    scene = entry["cmdblocks"][0]
    branch = scene[6]
    assert branch["reqs"] == [{"lvar":"G1000","op":"==","rvar":True}]
    (trusted,), (fallback,) = branch["cmdblocks"]
    assert trusted["text0"] == fallback["text0"] == "Send her back with Daiyu."
    assert trusted["text1"] == "Keep her close. Promise a rice cake."
    back, stay = trusted["cmdblocks"]
    alone, = fallback["cmdblocks"]
    assert back == alone and stay[0]["lvar"]=="G1028" and stay[0]["rvar"] is True
    return back, alone, stay


def original(room, mid="M411"):
    before = deepcopy(room)
    if mid=="M411":
        a,b,stay = arms(before)
        for block in (a,b):
            block[:] = [c for c in block if c not in (DOWN,CLEAR)]
        stay[:] = [c for c in stay if c not in (SHOW,TAKE,END)]
        assert len(a)==4 and a[3]["text"]==DEPART
        assert stay[4]["text"]==HANDOFF and stay[5]["itemid"]=="I416" and stay[5]["num"]==1
    return before


def stage(maps):
    if "M411" not in maps:
        return
    room = maps["M411"]
    before = original(room)
    after = deepcopy(before)
    back, alone, stay = arms(after)
    # The raw generator may share SHAHAI_BACK between the two menus.
    for block in ((back,) if back is alone else (back,alone)):
        block[3:4] = [deepcopy(DOWN),block[3],deepcopy(CLEAR)]
    stay[4:5] = [deepcopy(SHOW),deepcopy(TAKE),stay[4],deepcopy(END)]
    assert room in (before,after), "Unexpected cues on the great stair"
    room["event"]["#9#"] = after["event"]["#9#"]
