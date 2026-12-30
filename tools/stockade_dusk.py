"""First wave, after the gate choice. No action on trading or walking away."""
from copy import deepcopy

from kudo_staging import code, flag, wait

CALL="::Rokugan.stockadeDusk("


def starts(events):
    page=events["#17#"]["page"][1]
    assert page["reqs"]==[flag("G1172")]
    def search(rows):
        for x in rows:
            if x["cmd"]=="cmd_choices" and x.get("text0")=="Man the stockade. (Wave 1)":
                yield x["cmdblocks"][0]
            else:
                for b in x.get("cmdblocks",[]):yield from search(b)
    found=list(search(page["cmdblock"]))
    assert len(found)==1
    return found[0]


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
    remove(starts(raw))
    return raw


VISITS=(("G570",(("truce",1561),)),
        ("G1660",(("walk",1606),("corner",1630),("paper",1256),("luck",967),("kettle",1786),
                  ("steam",842),("hot",916),("blow",2679),("drink",1392),("agree",1095),("strange",811))),
        ("G949",(("count",2047),("nod",1933))),
        ("G570",(("crate",1463),("stone",1405),("lid",924),("flat",851),("joke",942),("white",798))))


def stage(maps):
    if "M445" not in maps:return
    events=maps["M445"]["event"]
    if beat("end")[0] in starts(events):return
    # The raw generator shares nested story templates between builds.
    events["#17#"]=deepcopy(events["#17#"])
    rows=starts(events)
    assert rows[0]["lvar"]=="G1173"
    assert rows[7]["cmd"]=="cmd_battle1" and rows[7]["gid"]==154
    assert rows[8]["lvar"]=="G1163"
    for item,(req,actions)in zip(rows[1:5],VISITS,strict=True):
        assert item["reqs"]==[flag(req)]
        scene=item["cmdblocks"][0]
        out=[]
        for line,(name,ms)in zip(scene,actions,strict=True):
            assert line["cmd"]=="cmd_showmsg"
            out+=beat(name,ms)
            out.append(line)
        scene[:]=out
    rows[5:7]=[*beat("drums",1466),rows[5],*beat("tradition",1091),rows[6],*beat("end")]
