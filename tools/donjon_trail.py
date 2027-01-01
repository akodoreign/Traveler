"""M148–149. A cut shackle, the rat-way and the two catacomb clues."""
from copy import deepcopy
from kudo_staging import code,flag,setv

PREFIX="::Rokugan.donjonTrail("
MAPS=("M148","M149")


def cue(k):
    return code(f'{PREFIX}"{k}");')


def strip(seq):
    seq[:]=[c for c in seq if not c.get("code","").startswith(PREFIX)]
    for c in seq:
        for arm in c.get("cmdblocks",[]):strip(arm)


def commands(room,i):
    page,=room["event"][f"#{i}#"]["page"]
    return page["cmdblock"]


def original(room,mid):
    result=deepcopy(room)
    if mid in MAPS:
        for i in (3,4):strip(commands(result,i))
    return result


def project(room,mid,i):
    current=commands(room,i)
    seq=deepcopy(current)
    strip(seq)
    dirty=current!=seq
    def before(rows,k):
        assert any(c["cmd"]=="cmd_showmsg" for c in rows)
        rows.insert(next(j for j,c in enumerate(rows) if c["cmd"]=="cmd_showmsg"),cue(k))
    if mid=="M148" and i==4:
        assert room["event"]["#4#"]["page"][0]["trigger"]==1
        assert seq[0]["text"].startswith("The troll's cell.")
        before(seq,"bars")
        seq.append(cue("end"))
    else:
        assert room["event"][f"#{i}#"]["page"][0]["trigger"]==5
        gate,=seq
        key="G224" if mid=="M148" else "G225" if i==3 else "G226"
        assert gate["reqs"]==[flag(key,False)]
        yes,=gate["cmdblocks"]
        rows=[c for c in yes if c.get("lvar")!="G1227"]
        assert rows[0]==setv(key)
        if mid=="M148":
            _,intro,filed,accused,friend=rows
            assert "grey mud" in intro["text"] and filed["text"].startswith("Filed.")
            assert accused["reqs"]==[flag("G211",2,"<="),flag("G211",1,">=")]
            assert friend["reqs"]==[flag("G051")]
            reply=friend["cmdblocks"][0]
            assert reply[1]["name"]=="Squeak" and reply[-1]==setv("G218")
            before(accused["cmdblocks"][0],"doubt")
            reply.insert(1,cue("vent"))
            before(reply,"squeak")
            yes.insert(yes.index(filed),cue("file"))
            before(yes,"trail")
        elif i==3:
            _,intro,mai=rows
            assert "third stone" in intro["text"] and mai["reqs"]==[flag("G234")]
            before(mai["cmdblocks"][0],"mai")
            before(yes,"stone")
        else:
            _,intro,line=rows
            assert "jade-dust trip line" in intro["text"] and "stepped over it" in line["text"]
            yes.insert(yes.index(line),cue("point"))
            before(yes,"dust")
        yes.append(cue("end"))
    if dirty and seq!=current:raise ValueError("Partial donjon trail")
    current[:]=seq


def stage(maps):
    for mid in MAPS:
        if mid in maps:
            for i in (3,4):project(maps[mid],mid,i)
