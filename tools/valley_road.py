"""Five ways out of the grove. Keep each callback inside its own gate."""
from copy import deepcopy
from kudo_staging import code,wait
from smoke_court import route

PREFIX='::Rokugan.valleyRoad('
CUES=((907,"souls",2316,"A drift of light shaped like a city wall bars one path: Osuko's freed souls."),
      (1030,"banners",2130,"Naohida's guerrillas, under two family banners."),
      (998,"eyes",2069,"Karasu's glowing eyes, in the dark between the trees."),
      (970,"sacks",2149,"The refugees of the Ojatara, carrying rice-sack shields."),
      (1049,"cakon",2067,"The eta of Cakon, and Hiro with his no-dachi."))
FIRST=81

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
    assert rows[80]["reqs"][0]["lvar"]=="G859"
    assert rows[86]["reqs"][0]["lvar"]=="G1153"
    for i,(flag,tag,ms,phrase)in enumerate(CUES,FIRST):
        assert rows[i]["reqs"]==[dict(lvar=f"G{flag:03}",op="==",rvar=True)]
        assert len(rows[i]["cmdblocks"])==1
        page=rows[i]["cmdblocks"][0]
        assert len(page)==1 and page[0]['cmd']=='cmd_showmsg'and page[0]['text']==phrase
        page[:]=[cue(tag),wait(ms),page[0],cue('end')]
