"""Direct the welcome dinner at the inn without changing the party or quest."""
from copy import deepcopy
from kudo_staging import code, flag

PREFIX="::Rokugan.ideInn("
KEYS="toast wall rescue everyone four cat landing note smoke powder ash glass escort end".split()
SPEAKERS=("", "", "", "Ide Tamotsu", "Shinjo Tsune", "Ide Tamotsu", "", "Shinjo Tsune",
          "", "Akodo Rin", "Akodo Rin", "Iuchi Hiroichi", "Akodo Rin")
GATE=[flag("G978",False),{"lvar":"G975","op":">=","rvar":3}]


def project(room,active):
    page=room["event"]["#8#"]["page"][1]
    outer,=page["cmdblock"]
    rows,=outer["cmdblocks"]
    bare=[c for c in rows if not c.get("code","").startswith(PREFIX)]
    if (page["trigger"]!=6 or page["reqs"]!=GATE or outer["reqs"]!=GATE
            or bare[0].get("lvar")!="G978" or bare[0]["rvar"] is not True
            or tuple(c.get("name") for c in bare[1:14])!=SPEAKERS
            or not bare[1]["text"].startswith("Night. The tribunal's welcome dinner.")
            or "east wall" not in bare[2]["text"] or "Persimmon" not in bare[3]["text"]
            or "message tube" not in bare[7]["text"] or "Akodo Rin" not in bare[9]["text"]
            or "partyCount" not in bare[14].get("code","")
            or bare[15]["cmdblocks"][0][0].get("playerid")!="P138"):
        raise ValueError("Review the Welcome Road dinner before staging it.")
    made=[bare[0]]
    for i,c in enumerate(bare[1:]):
        if i<len(KEYS):made.append(code(PREFIX+f'"{KEYS[i]}");'))
        made.append(c)
    if rows not in (bare,made):
        raise ValueError("Incomplete Welcome Road sequence")
    rows[:]=made if active else bare


def stage(maps):
    if "M388" in maps:project(maps["M388"],True)


def original(room,mid):
    raw=deepcopy(room)
    if mid=="M388":project(raw,False)
    return raw
