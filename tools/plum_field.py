"""The Mirumoto through Atsuko at the Shinomen crossroads."""
from copy import deepcopy
from kudo_staging import code,wait
from smoke_court import route

PREFIX="::Rokugan.farmRoad("
FIRST=71
# G505 is the promise made, with 2 a different promise.
CUES=((1004,"blades",1777,"The Mirumoto army"),(818,"counted",1315,"Togashi Yosai at the front."),
      (715,"orchard",2106,"Kitsuki Momo"),(499,"names",1653,"Toturi's Lion"),
      (505,"promise",1981,"Atsuko's Crane scouts"))

def play(tag):
    return code(f'{PREFIX}"{tag}");')

def stage(maps):
    room=maps.get("M453")
    if not room or original(room)!=room:return
    rows=route(room)
    assert rows[70]["code"]=='::Rokugan.craneReturn("end");'
    assert rows[76]["reqs"][0]["lvar"]=="G532"
    for i,(g,tag,ms,start)in enumerate(CUES,FIRST):
        entry=rows[i]
        assert entry["reqs"]==[dict(lvar=f"G{g:03}",op="==",rvar=1 if g==505 else True)]
        assert type(entry["reqs"][0]["rvar"])is(int if g==505 else bool)
        assert len(entry["cmdblocks"])==1
        page=entry["cmdblocks"][0]
        assert len(page)==1+(g==818)and all(v["cmd"]=="cmd_showmsg"for v in page)
        assert page[0]["text"].startswith(start)
        if g==818:
            assert page[1]["text"]=="Twenty-four!"and page[1]["name"]=="Togashi Yosai"
            page[1:1]=[play("shout"),wait(1048)]
        page[:0]=[play(tag),wait(ms)]
        page.append(play("end"))

def original(room):
    before=deepcopy(room)
    for i,(g,tag,ms,_)in enumerate(CUES,FIRST):
        page=route(before)[i]["cmdblocks"][0]
        if page[0].get("code","").startswith(PREFIX):
            assert page[:2]==[play(tag),wait(ms)]and page[-1]==play("end")
            del page[-1]
            del page[:2]
            if g==818:
                assert page[1:3]==[play("shout"),wait(1048)]
                del page[1:3]
    return before
