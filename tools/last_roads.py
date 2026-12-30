"""The last paths before Nashiko's confrontation. Keep each callback inside its own gate."""
from copy import deepcopy
from kudo_staging import code,wait
from smoke_court import route

PREFIX='::Rokugan.lastRoads('
CUES=((1153,"bronze",2281,"A Naga in pearl and bronze lowers its spear across the path."),
      (1112,"climbers",2348,"Hanae and her four bright young samurai, ropes over their shoulders."),
      (865,"warrant",2247,"Yoritomo Rui, the magistracy of Kudo, with a warrant and a lantern."),
      (462,"listen",2412,"Shiba Ashimita, head tipped to listen to his grandfather, pointing her away from the only path left."),
      (1076,"summit",2467,"Snake-ringed monks of the Order she whispered to for years, closing the mountain path. Their elder bows to Sayo, and not to her."),
      (1154,"embers",2298,"And Akari's fire, in the trees."))
FIRST=86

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
    assert rows[85]["reqs"][0]["lvar"]=="G1049"
    assert rows[92]["text"].startswith("Cornered, her face")
    for i,(flag,tag,ms,phrase)in enumerate(CUES,FIRST):
        assert rows[i]["reqs"]==[dict(lvar=f"G{flag:03}",op="==",rvar=True)]
        assert len(rows[i]["cmdblocks"])==1
        page=rows[i]["cmdblocks"][0]
        assert len(page)==1 and page[0]['cmd']=='cmd_showmsg'and page[0]['text']==phrase
        page[:]=[cue(tag),wait(ms),page[0],cue('end')]
