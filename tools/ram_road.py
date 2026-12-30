"""The second, third and fourth approaches at Osano-Wo."""
from copy import deepcopy

from kudo_staging import code, flag, wait

CALL="::Rokugan.ramRoad("
PAGES=(2,3,4)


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
    breach,fire,ram=[arm(events,k)for k in PAGES]
    assert breach[2]["gid"]==155 and fire[3]["gid"]==156
    place(breach,[(0,"crack",1674),(1,"guard",1218),(2,"end",0)])
    place(fire,[(0,"brands",1488),(1,"rhubarb",1383),(2,"end",0)])
    fork=ram[1]
    assert fork["reqs"]==[flag("G050")]
    rider,captain=fork["cmdblocks"]
    assert rider[5]["gid"]==158 and captain[1]["gid"]==157
    assert rider[9]["lvar"]=="G1174" and ram[2]["lvar"]=="G1166"
    place(rider,[(0,"ride",1926),(1,"wear",1043),(2,"name",923),(3,"razor",1031),(4,"give",922),
                 (5,"end",0),(6,"empty",1594),(7,"armor",1378),(8,"rest",1502),(9,"end",0)])
    place(captain,[(0,"collar",1404),(1,"end",0)])
    assert ram[4]["reqs"]==[flag("W")]
    signal=ram[4]["cmdblocks"][0]
    assert signal[3]["lvar"]=="G1175"
    place(signal,[(0,"flare",2261),(1,"horn",1772),(2,"end",0)])
    place(ram,[(0,"ram",2207)])
