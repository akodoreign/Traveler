"""Cakon wharf. Run after iaijutsu_advice inserts the optional first draw."""
from copy import deepcopy
from kudo_staging import code, flag

CALL="::Rokugan.cakonDock("


def cue(key):
    return code(f'{CALL}"{key}");')


def project(room,undo=False):
    page=room["event"]["#2#"]["page"][1]
    first,=page["cmdblock"]
    assert first["reqs"]==page["reqs"]==[flag("G1040",False),flag("G1062")]
    rows,=first["cmdblocks"]
    changes=[]

    def layout(current):
        bare=[c for c in current if not c.get("code","").startswith(CALL)]
        keys={}
        def at(c,key):
            i=bare.index(c)
            if i in keys:
                raise ValueError(f"Conflicting cues at {c!r}")
            keys[i]=key
        changes.append((current,bare,keys))
        return bare,at

    body,at=layout(rows)
    school,=[c for c in body if c["cmd"]=="cmd_choices" and "Wind Technique" in c["text1"]]
    brawl,=[c for c in body if c.get("gid")==132]
    assert body[0].get("lvar")=="G1040" and body[0].get("rvar") is True
    i=body.index(school)
    # The mood pass may have surrounded Sayo's retort with two gestures.
    leap,call,reply,ask=[c for c in body[:i] if c["cmd"]=="cmd_showmsg"][-4:]
    assert "jumps from the barge" in leap["text"] and call["name"]=="Bargeman"
    assert reply["name"]=="Sayo" and "Who taught you" in ask["text"]
    at(leap,"leap")
    at(call,"call")
    intro=body[body.index(reply)-1]
    at(intro if intro["cmd"]=="cmd_anime" else reply,"reply")
    at(ask,"end")

    # Keep this inside Duelist. Never own a shot while the combat shell or
    # the teaching prompt is active. RESULT is read by the original command.
    wind,num=layout(school["cmdblocks"][1])
    draw,=[c for c in wind if c.get("gid")==177]
    j=wind.index(draw)
    assert wind[0].get("rvar")==2 and wind[j-5]["name"]=="Quayside bushi"
    assert wind[j+1]["reqs"]==[{"lvar":"RESULT","op":"==","rvar":1}]
    num(wind[j-5],"challenge")
    num(wind[j-1],"end")
    for arm,key in zip(wind[j+1]["cmdblocks"],("handle","tie"),strict=True):
        lines,mark=layout(arm)
        line,=lines
        assert line["name"]=="Sayo"
        mark(line,key)

    assert "shove a fish-seller" in body[i+1]["text"]
    at(body[i+1],"shove")
    at(brawl,"end")
    j=body.index(brawl)
    assert "climbs out" in body[j+1]["text"] and body[j+2]["name"]=="Fish-seller"
    assert "Chew this" in body[j+3]["text"] and body[j+4]["itemid"]=="I418"
    at(body[j+1],"climb")
    at(body[j+3],"herb")
    at(body[j+4],"end")

    for original,bare,keys in changes:
        staged=bare.copy()
        for i,k in sorted(keys.items(),reverse=True):
            staged.insert(i,cue(k))
        if original!=bare and original!=staged:
            raise ValueError("Check partial M415 #2 wharf direction")
        original[:]=bare if undo else staged


def original(room,mid):
    out=deepcopy(room)
    if mid=="M415":
        project(out,True)
    return out


def stage(maps):
    if "M415" in maps:
        project(maps["M415"])
