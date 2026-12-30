"""Keep the six ordinary glade lines in order before the existing save prompt."""
from copy import deepcopy

from kudo_staging import code
from smoke_court import route

FIRST=119
PREFIX='::Rokugan.morningRoot("'
LINES=(
    ("bellow","","Far away, deep under the Shadowlands, something bellows in grief."),
    ("daylight","","The eight stand in an ordinary forest, in ordinary morning light."),
    ("listen","","A long silence."),
    ("meal","Sayo","...Is anyone hungry?"),
    ("sit","","Hiruma Natsuko sits down on a root."),
    ("starving","Hiruma Natsuko","Starving."))

def cue(name):
    return code(PREFIX+name+'");')

def stage(maps):
    room=maps.get("M453")
    if not room:return
    rows=route(room)
    if rows[FIRST]==cue("bellow"):return
    assert rows[FIRST-2]["text"]=="The glade is just a glade."
    assert rows[FIRST+6]["lvar"]=="G1197" and rows[FIRST+7]["cmd"]=="cmd_choices"
    items=[]
    for i,(name,who,text) in enumerate(LINES,FIRST):
        q=rows[i]
        assert (q["cmd"],q["name"],q["text"])==("cmd_showmsg",who,text)
        items.extend([cue(name),q])
    rows[FIRST:FIRST+6]=[*items,cue("end")]

def original(room):
    raw=deepcopy(room)
    rows=route(raw)
    for i,(name,_,_) in enumerate(LINES):
        assert rows[FIRST+i]==cue(name)
        del rows[FIRST+i]
    assert rows[FIRST+6]==cue("end")
    del rows[FIRST+6]
    return raw
