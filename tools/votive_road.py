"""The monks and rescuers at the poppy field. Keep each callback inside its own gate."""
from copy import deepcopy
from kudo_staging import code,wait
from smoke_court import route

PREFIX='::Rokugan.votiveRoad('
CUES=((532,"barefoot",2193,"Old Shogen, barefoot, grinning."),
      (696,"warding",1901,"Isawa Mieko - one person - raising a ward."),
      (625,"bells",1988,"Keiki's monks, with temple bells."),
      (1213,"inquest",2057,"Isawa Michio's Inquisitors - all six of them - blocking a path."),
      (859,"foxes",1821,"Kitsune Hana, and the Fox of Kudo."))
FIRST=76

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
    assert rows[75]["reqs"][0]["lvar"]=="G505"
    assert rows[81]["reqs"][0]["lvar"]=="G907"
    for i,(flag,tag,ms,phrase)in enumerate(CUES,FIRST):
        assert rows[i]["reqs"]==[dict(lvar=f"G{flag:03}",op="==",rvar=True)]
        assert len(rows[i]["cmdblocks"])==1
        page=rows[i]["cmdblocks"][0]
        assert len(page)==1 and page[0]['cmd']=='cmd_showmsg'and page[0]['text']==phrase
        page[:]=[cue(tag),wait(ms),page[0],cue('end')]
