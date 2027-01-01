"""The approach to the women's shrine and the gate at first light."""
from copy import deepcopy
from kudo_staging import code,flag,setv

CONSUME=code("::rpgstage.searchpush = 0;")

NEWS=((3,"dawn"),(4,"name"),(5,"night"),(6,"kage"),(7,"priests"),(8,"end"))
RESUME=((0,"again"),(1,"end"))
RETURN=((1,"steps"),(2,"alone"),(3,"sentries"),(4,"arrive"),(5,"line"),
        (6,"back"),(7,"volunteer"),(8,"order"),(9,"jade"),(10,"go"),(11,"end"),
        (13,"finger"),(14,"end"))


def cue(k):
    return code(f'::Rokugan.wallDawn("{k}");')


def source(room):
    ev=room["event"]
    for key,active in (("#10#",False),("#505#",True)):
        talk,resume=ev[key]["page"][1:3]
        if (flag("G1340",active) not in talk["reqs"] or flag("G1340",active) not in resume["reqs"]
            or flag("G1663") not in resume["reqs"] or flag("G1664",False) not in resume["reqs"]):
            raise ValueError("Review the invitation or resumed visit at "+key)
        menu,=talk["cmdblock"]
        if menu["cmd"]!="cmd_choices" or menu["cmdblocks"][1] not in ([],[CONSUME]):raise ValueError(key)
        yield NEWS,menu["cmdblocks"][0]
        yield RESUME,resume["cmdblock"]
    branch,=ev["#502#"]["page"][1]["cmdblock"]
    if set(c["lvar"] for c in branch["reqs"])!={"G1664","G1665"}:raise ValueError("Check return gates")
    yield RETURN,branch["cmdblocks"][0]


def weave(room,enabled):
    for schedule,cmds in source(room):
        steps={i:cue(k) for i,k in schedule}
        plain=[c for c in cmds if c not in steps.values()]
        if schedule is NEWS:
            if (plain[1].get("lvar")!="G1227" or plain[2].get("lvar")!="G1228" or
                    not plain[3]["text"].startswith("Grey dawn") or plain[8]!=setv("G1663")):
                raise ValueError("Check the news at dawn")
        if schedule is NEWS or schedule is RESUME:
            if plain[-1]["dest"]["mapid"]!="M147":raise ValueError("Check shrine transfer")
        elif (plain[0]!=setv("G1665") or plain[11].get("itemid")!="I130" or
              plain[11].get("num")!=5 or plain[-2]!=setv("G240") or plain[-1].get("key")!="menu_save"):
            raise ValueError("Check Takakana's handoff")
        live=plain.copy()
        for i in reversed(steps):live.insert(i,steps[i])
        if cmds not in (plain,live):raise ValueError("Partial Wall gate projection")
        cmds[:]=live if enabled else plain
    # Consume only the declined Check so it cannot open the nearby shop.
    for key in ("#10#","#505#"):
        menu,=room["event"][key]["page"][1]["cmdblock"]
        menu["cmdblocks"][1]=[deepcopy(CONSUME)] if enabled else []


def stage(maps):
    if "M101" in maps:weave(maps["M101"],True)


def original(room,mid):
    out=deepcopy(room)
    if mid=="M101":weave(out,False)
    return out
