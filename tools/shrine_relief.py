"""Pilgrim hall, the last breach and the herald at Osano-Wo."""
from copy import deepcopy

from kudo_staging import code, flag, wait

CALL="::Rokugan.shrineRelief("
PAGES=(5,6,7)


def arm(events,wave):
    page=events["#17#"]["page"][wave]
    assert page["reqs"]==[flag("G"+str(1161+wave))]
    menu=page["cmdblock"][1]
    assert menu["cmd"]=="cmd_choices"
    assert menu["text0"]==f"Man the stockade. (Wave {wave})"
    return menu["cmdblocks"][0]


def beat(tag,ms=0):
    out=[code(f'{CALL}"{tag}");')]
    if ms:out.append(wait(ms))
    return out


def original(events):
    raw=deepcopy(events)
    def remove(rows):
        i=0
        while i<len(rows):
            if rows[i].get("code","").startswith(CALL):
                rows.pop(i)
                if i<len(rows) and rows[i]["cmd"]=="cmd_wait":rows.pop(i)
            else:
                for part in rows[i].get("cmdblocks",[]):remove(part)
                i+=1
    for wave in PAGES:remove(arm(raw,wave))
    return raw


def place(rows,marks):
    for i,name,duration in reversed(marks):
        if name!="end":assert rows[i]["cmd"]=="cmd_showmsg"
        rows[i:i]=beat(name,duration)


def stage(maps):
    if "M445"not in maps:return
    events=maps["M445"]["event"]
    if beat("end")[0]in arm(events,PAGES[0]):return
    # The map generator borrows lists from the defense templates.
    events["#17#"]=deepcopy(events["#17#"])
    hall,wall,spider=[arm(events,k)for k in PAGES]
    assert [b[0]["gid"]for b in hall[5]["cmdblocks"]]==[160,159]
    assert [b[0]["gid"]for b in wall[3]["cmdblocks"]]==[162,161]
    assert hall[7]["reqs"]==[flag("G1211")]
    wound,well=hall[7]["cmdblocks"]
    assert well[2]["itemid"]=="I131" and well[2]["num"]==3
    place(wound,[(0,"wound",1964),(1,"inside",1120),(2,"end",0)])
    place(well,[(0,"dust",1893),(1,"gift",1771),(2,"end",0)])
    place(hall,[(0,"hooves",1544),(1,"down",1371),(2,"end",0)])
    assert wall[2]["reqs"]==[flag("G570")]
    place(wall[2]["cmdblocks"][0],[(0,"allies",1512),(1,"board",1261)])
    place(wall,[(0,"fallen",1495),(1,"shields",1609),(3,"end",0)])
    assert spider[5]["gid"]==163 and spider[6]["lvar"]=="G1169"
    assert spider[15]["lvar"]=="G1173" and spider[16]["lvar"]=="G1170"
    place(spider,[(0,"spider",2294),(1,"prayer",1891),(2,"light",1223),(3,"end",0),
                  (7,"flee",1905),(8,"herald",2554),(9,"silk",928),(10,"days",844),
                  (11,"warning",1214),(12,"step",1760),(13,"smile",1398),(14,"vanish",1897),(15,"end",0)])
