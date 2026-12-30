"""M452. Shizue removes the Lion plaque. Only the party's actual guide says farewell."""
from pearl_road import beat,original,route,flag

def stage(maps):
    room=maps.get("M452")
    if not room:return
    prior=original(room)
    if room!=prior:return
    line=route(room,"#2#")
    assert len(line)==11 and line[0]["lvar"]=="G1187"
    assert line[3]["name"]=="Akodo Shizue"
    assert line[6]["itemid"]=="I443" and line[6]["num"]==1
    assert line[8]["reqs"]==[flag("G1178")]
    assert line[10]["lvar"]=="G1227" and line[10]["rvar"]==179
    part,=line[8]["cmdblocks"]
    assert len(part)==4 and part[2]["reqs"]==[flag("G051")]
    part[:]=[*beat("guide",1226),part[0],*beat("wait",1120),part[1],
             *beat("cave",973),part[2],*beat("run",3712),part[3]]
    line[:]=[line[0],*beat("pool",1988),line[1],*beat("lion",1517),line[2],
             *beat("know",1386),line[3],*beat("draw",3130),line[4],
             *beat("carry",1250),line[5],line[6],line[7],line[8],
             *beat("end"),line[9],line[10]]
    assert original(room)==prior
