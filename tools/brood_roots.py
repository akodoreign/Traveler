"""Waking silk on the road and an optional Tremor at the Naga shrine."""
from pearl_road import beat,original,route,with_guide

def stage(maps):
    room=maps.get("M449")
    if not room:return
    prior=original(room)
    if prior!=room:return
    line=route(room,"#6#")
    assert line[0]["lvar"]=="G1181" and line[4]["gid"]==164
    line[:]=[line[0],*beat("silk",2398),line[1],*with_guide(line[2],"pets",969),
             *beat("pounce",1433),line[3],*beat("end"),line[4]]
    choices=room["event"]["#7#"]["page"][0]["cmdblock"][1]
    assert not choices["cmdblocks"][1]
    take=choices["cmdblocks"][0]
    assert len(take)==6 and take[2]["itemid"]=="A165" and take[5]["lvar"]=="G1182"
    gift=take[4]["cmdblocks"][0]
    assert len(gift)==4 and gift[1]["itemid"]=="I444" and gift[3]["name"]=="Sayo"
    gift[:]=[*beat("offering",1288),gift[0],*beat("receive",994),gift[1],gift[2],
             *beat("thank",1030),gift[3]]
    take[:]=[*beat("tremor",2483),take[0],*beat("coils",1676),take[1],*beat("take",1181),
             take[2],take[3],take[4],take[5],*beat("end")]
    assert original(room)==prior
