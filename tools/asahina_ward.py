"""The priest studies Chihaya's charm. Take the ward and return to the ship."""
from copy import deepcopy
from crane_camp import CLEAR
from kudo_staging import code, flag, setv, wait, msg, either

CALL="::Rokugan.wardBeat("
GUIDE="Go west to the steps. The ship's master has the chart."
LATE=(395,396,401,402,403,417,434,1207)
PENDING=[flag("G394",False),flag("G391"),flag("G393")]+[flag(f"G{n}",False)for n in LATE]


def beat(k,delay=0):
    begin=code(f'{CALL}"{k}");')
    return [begin,wait(delay)] if delay else [begin]


def scene(events):
    return events["#2#"]["page"][1]["cmdblock"]


def original(events):
    result=deepcopy(events)
    rows=scene(result)
    if rows[0]!=CLEAR:
        return result
    guide=rows.pop()
    assert guide["cmd"]=="cmd_if" and guide["cmdblocks"][0]==[msg(GUIDE)]
    chart=result["#1#"]["page"].pop()
    assert chart["reqs"]==PENDING
    raw=[]
    for block in [rows,chart["cmdblock"]]:
        i=0
        while i<len(block):
            c=block[i]
            if c==CLEAR:
                i+=1
            elif c.get("code","").startswith(CALL):
                i+=1
                if i<len(block) and block[i]["cmd"]=="cmd_wait":
                    i+=1
            else:
                raw.append(c)
                i+=1
    rows[:]=raw
    return result


def stage(maps):
    if "M223" not in maps:
        return
    ev=maps["M223"]["event"]
    master=ev["#1#"]
    assert master["mdlid"]=="EP488" and ev["#2#"]["mdlid"]=="EP491"
    assert ev["#2#"]["page"][1]["reqs"]==[flag("G391"),flag("G393",False)]
    rows=scene(ev)
    if rows[0]==CLEAR:
        fresh=original(ev)
        stage({"M223":{"event":fresh}})
        if fresh!=ev:
            raise ValueError("Partial temple examination")
        return
    assert len(rows) in (11,12,13) and len(master["page"])==1
    item,=(i for i,c in enumerate(rows)if c.get("itemid")=="A119")
    assert item in (5,6)
    assert "Chihaya" in rows[0]["text"] and "false" in rows[1]["text"]
    assert "Yajinden" in rows[2]["text"] and "Sanae" in rows[item-1]["text"]
    assert rows[item]["cmd"]=="cmd_itemop" and rows[item]["num"]==1
    assert rows[item+3:item+5]==[setv("G393"),setv("G394")]
    assert "south isles" in rows[item+5]["text"]
    ready=deepcopy(master["page"][0])
    ready["reqs"]=deepcopy(PENDING)
    ready["cmdblock"]=[CLEAR,*beat("coast",853),*beat("course",1498),*rows[item+4:],*beat("end")]
    master["page"].append(ready)
    rows[:]=[CLEAR,*beat("ash",992),*beat("turn",1370),rows[0],
             *beat("mark",1168),rows[1], *beat("craft",701),*rows[2:item-2],
             *beat("family",764),rows[item-2], *beat("lady",662),rows[item-1],
             *beat("fold",1178), *beat("award",1472), *rows[item:item+4],
             *beat("end"),either(deepcopy(PENDING),[msg(GUIDE)])]
