"""A pause, then a porcelain mask. Leave the epilogue and saves intact."""
from copy import deepcopy
from kudo_staging import code,wait
from smoke_court import route

PREFIX='::Rokugan.glazeFalls("'
FIRST=92
CUES=(
    ("shifting",4654,"","Cornered, her face flickers through every disguise from eight stories."),
    ("admit",1176,"Doji Nashiko","I was going to be Empress..."),
    ("reply",1234,"Kitsuki Gendo","You were going to be a footnote."),
    ("pause",924,"","A pause."),
    ("filed",1417,"Kitsuki Gendo","I've filed a thousand of those."),
    ("impact",2131,"","Her body becomes an inky void. A white porcelain mask, jewelled, falls out of it and cracks."),
    ("soulsup",3886,"","It breaks into a thousand motes of light: the souls she drank, rising free."),
    ("sunrise",1747,"","The glade is just a glade."))

def cue(tag):
    return code(f'{PREFIX}{tag}");')

def stage(maps):
    room=maps.get("M453")
    if not room:return
    rows=route(room)
    if rows[FIRST]==cue("shifting"):return
    assert rows[91]["reqs"][0]["lvar"]=="G1154"
    assert rows[100]["text"].startswith("Far away, deep under the Shadowlands")
    assert rows[106]["lvar"]=="G1197"and rows[107]["cmd"]=="cmd_choices"
    beats=[]
    for i,(tag,ms,speaker,text)in enumerate(CUES,FIRST):
        row=rows[i]
        assert row["cmd"]=="cmd_showmsg"and row["name"]==speaker and row["text"]==text
        if tag=="impact":beats.extend([cue("voided"),wait(1355)])
        beats.extend([cue(tag),wait(ms),row])
    rows[FIRST:FIRST+len(CUES)]=beats+[cue("end")]

def original(room):
    before=deepcopy(room)
    rows=route(before)
    if rows[FIRST]!=cue("shifting"):return before
    cursor=FIRST
    beats=[]
    for tag,ms,speaker,text in CUES:
        if tag=="impact":
            assert rows[cursor:cursor+2]==[cue("voided"),wait(1355)]
            cursor+=2
        assert rows[cursor:cursor+2]==[cue(tag),wait(ms)]
        beats.append(rows[cursor+2])
        cursor+=3
    assert rows[cursor]==cue("end")
    rows[FIRST:cursor+1]=beats
    return before
