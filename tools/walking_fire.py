"""Two burning trees turn toward the party before X165."""
from pearl_road import beat,original,route

def stage(maps):
    room=maps.get("M450")
    if not room:return
    prior=original(room)
    if prior!=room:return
    line=route(room,"#5#")
    assert line[0]["lvar"]=="G1183" and line[4]["gid"]==165
    assert line[2]["name"]=="Hiruma Natsuko"
    line[:]=[line[0],*beat("dripping",1582),*beat("turn",1948),line[1],
             *beat("warning",1151),line[2],*beat("embers",1566),line[3],*beat("end"),line[4]]
    assert original(room)==prior
