"""The five roads at Hoshi, the plains walk and the older eight-way meeting."""
from copy import deepcopy

from kudo_staging import code, flag, wait

CALL="::Rokugan.eightRoads("
OWN=["G1678","G1669","G1660","G570","G1730","G963","G936"]


def beat(name,ms=0):
    commands=[code(f'{CALL}"{name}");')]
    if ms:
        commands.append(wait(ms))
    return commands


def block(events,mid):
    key="#500#"if mid=="M120"else"#3#"
    page=events[key]["page"][1]
    begin,=page["cmdblock"]
    assert page["reqs"]==begin["reqs"]==([flag("G1801",False),flag("G1800")]if mid=="M120"
                                        else[flag("G1162",False)])
    return begin["cmdblocks"][0]


def original(events,mid):
    """Retain all other authors' pages, roster operations and lines."""
    before=deepcopy(events)
    def remove(items):
        original=[]
        i=0
        while i<len(items):
            c=items[i]
            i+=1
            if c.get("code","").startswith(CALL):
                if i<len(items) and items[i]["cmd"]=="cmd_wait":i+=1
                continue
            for part in c.get("cmdblocks",[]):remove(part)
            original.append(c)
        items[:]=original
    remove(block(before,mid))
    return before


def gather(rows):
    assert rows[0]["lvar"]=="G1801" and rows[1]["code"]=="::Rokugan.fJoinAll();"
    assert len(rows)==9 and "fSummary" in rows[8]["text"]
    assert "Natsuko" in rows[4]["name"]
    return [*rows[:2],*beat("gather",1620),rows[2],*beat("welcome",680),rows[3],
            *beat("natsuko",760),rows[4],*beat("roads",1312),rows[5],
            *beat("ink",914),rows[6],*beat("return",963),rows[7],*beat("end"),rows[8]]


def plain(rows):
    assert rows[0]["lvar"]=="G1162" and rows[1]["reqs"]==[flag("G1801")]
    walking,old=rows[1]["cmdblocks"]
    assert "together" in walking[0]["text"] and "east across" in walking[1]["text"]
    walking[:]=[*beat("march",1778),walking[0],*beat("end"),*walking[1:]]
    recruit=next(i for i,c in enumerate(old)if c.get("code")=="::Rokugan.fJoinAll();")
    first=recruit-15
    assert first in (4,5) and len(old)>=recruit+9
    assert "eight figures" in old[3]["text"]
    enter=("smoke","crane","map","stone","book","last","cart","ember")
    frames=(657,573,1009,910,761,840,765,691)
    solo=[]
    for i,scene in enumerate(enter):
        assert old[first+i]["cmd"]=="cmd_showmsg"
        solo.extend([*beat(scene,frames[i]),old[first+i]])
    questions=old[first+8:recruit]
    for gate,item,action in zip(OWN,questions,("eyes","jade","cup","points","archive","page","cakes"),strict=True):
        assert item["reqs"]==[flag(gate)]
        item["cmdblocks"][0][:0]=beat(action,879)
    joke=old[recruit+5]
    assert joke["reqs"]==[flag("G608")]
    joke["cmdblocks"][0][:0]=beat("ninth",858)
    assert old[recruit+6].get("lvar")=="G1162"
    old[:]=[*beat("sky",635),old[0],old[1],*beat("meet",2133),old[2],
            *beat("circle",1030),*old[3:first],*solo,*questions,old[recruit],
            *beat("together",875),old[recruit+1],old[recruit+2],*beat("seven",690),
            old[recruit+3],*beat("extra",755),old[recruit+4],joke,*beat("end"),*old[recruit+6:]]
    return rows


def stage(maps):
    for mid,fn in (("M120",gather),("M444",plain)):
        if mid not in maps:
            continue
        events=maps[mid]["event"]
        rows=block(events,mid)
        def staged(C):
            return any(c.get("code","").startswith(CALL) or any(staged(b)for b in c.get("cmdblocks",[]))
                       for c in C)
        if not staged(rows):
            key="#500#" if mid=="M120" else "#3#"
            events[key]=deepcopy(events[key])
            body=block(events,mid)
            body[:]=fn(body)
