"""The first five roads into the grove. Keep each callback inside its own gate."""
from copy import deepcopy
from kudo_staging import code,wait
from smoke_court import route

PREFIX='::Rokugan.firstPaths('
CUES=((286,"scouts",1774,"Hiruma Kage"),(51,"shoulder",2127,"Squeak, on a sergeant"),
      (15,"stones",2437,"Gonta and the Hidden Ones"),(248,"veteran",1750,"The old guard"),
      (1214,"riders",2080,"Moto Benjiro"))
FIRST=61

def cue(tag):
    return code(f'{PREFIX}"{tag}");')

def original(room):
    before=deepcopy(room)
    rows=route(before)
    for i,(flag,tag,ms,phrase)in enumerate(CUES,FIRST):
        page=rows[i]["cmdblocks"][0]
        if page[0].get('code','').startswith(PREFIX):
            assert len(page)==4 and page[:2]==[cue(tag),wait(ms)] and page[-1]==cue('end')
            page[:]=[page[2]]
    return before

def stage(maps):
    room=maps.get("M453")
    if not room or original(room)!=room:return
    rows=route(room)
    from nashiko_flight import message
    assert message(rows[60])["text"]=="Every path is blocked."
    assert rows[66]["reqs"][0]["lvar"]=="G429"
    for i,(flag,tag,ms,phrase)in enumerate(CUES,FIRST):
        assert rows[i]["reqs"]==[dict(lvar=f"G{flag:03}",op="==",rvar=True)]
        assert len(rows[i]["cmdblocks"])==1
        page=rows[i]["cmdblocks"][0]
        assert len(page)==1 and page[0]['cmd']=='cmd_showmsg'and page[0]['text'].startswith(phrase)
        page[:]=[cue(tag),wait(ms),page[0],cue('end')]
