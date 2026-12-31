"""Masanori tests his son's footwork on the white sand at Kyuden Kakita."""
from copy import deepcopy
from kudo_staging import code, flag, setv, wait

CALL="::Rokugan.duelSand("


def beat(name,ms=0):
    block=[code(f'{CALL}"{name}");')]
    if ms:
        block.append(wait(ms))
    return block


def story(events):
    page=events["#8#"]["page"][1]
    block,=page["cmdblock"]
    assert page["reqs"]==block["reqs"]==[flag("G430",False),flag("G1647")]
    return block["cmdblocks"][0]


def original(events):
    result=deepcopy(events)
    def restore(rows):
        kept=[]
        i=0
        while i<len(rows):
            row=rows[i]
            i+=1
            if row.get("code","").startswith(CALL):
                if i<len(rows) and rows[i]["cmd"]=="cmd_wait":
                    i+=1
                continue
            for child in row.get("cmdblocks",[]):
                restore(child)
            kept.append(row)
        rows[:]=kept
    restore(story(result))
    return result


def stage(maps):
    if "M235" not in maps:
        return
    ev=maps["M235"]["event"]
    rows=story(ev)
    if rows[1].get("code","").startswith(CALL):
        clean=original(ev)
        stage({"M235":{"event":clean}})
        if ev!=clean:
            raise ValueError("Dueling ground already has a different action")
        return
    assert ev["#7#"]["mdlid"]=="EP306" and ev["#3#"]["mdlid"]=="EP305"
    assert rows[0]==setv("G430") and rows[1]["text"].startswith("White sand.")
    assert "left foot" in rows[2]["text"]
    alert,=(i for i,c in enumerate(rows) if c.get("text","").startswith(("A formal duel.", "Watch his guard. One cut for first blood.")))
    battle,=(c for c in rows if c["cmd"]=="cmd_battle1")
    assert (battle["gid"],battle["losefunc"])==(47,1)
    result=rows[-3]
    assert result["reqs"]==[flag("G431")] and rows[-4]==setv("G430")
    assert rows[-1]["dest"]["mapid"] in ("M509","M228")
    won,lost=result["cmdblocks"]
    look,=(i for i,c in enumerate(won) if "looks at the red line" in c.get("text",""))
    assert lost[2]["reqs"]==[flag("G429",False)] and "throat" in lost[0]["text"]
    taken=lost[2]["cmdblocks"][0]
    assert taken[1]==setv("G429") and (taken[2]["itemid"],taken[2]["op"])==("I147",1)
    # Keep the registered first-blood and sleeve replies with their exact cues.
    won[:]=[*beat("red",1325),*won[:look],*beat("sleeve",1626),*won[look:],*beat("sheathe",1505)]
    taken[:]=[*beat("open",893),*beat("give",1701),*taken[:3],*beat("sanae",1120),*taken[3:]]
    lost[:]=[*beat("throat",1421),lost[0],*beat("lower",1221),*lost[1:]]
    rows[:]=[rows[0],*beat("sand",1091),*beat("advance",2035),rows[1],
             *beat("left",1153),*rows[2:alert],*beat("guards",1345),rows[alert],
             *beat("end"),*rows[alert+1:-2],
             *beat("court",1600),rows[-2],*beat("end"),rows[-1]]
