"""An injured arm, a stolen statue and a stain on a courtier's sleeve.

Keep the Ozaki duel, dinner fade and clue thresholds in the original script.
"""
from copy import deepcopy

from kudo_staging import code


SITES={"M245":(5,7),"M246":(3,)}
CUFF="::Rokugan.sleeveClue("
ROOM="::Rokugan.ozakiRoom("


def blocks(room,mid):
    if mid=="M245":
        a=room["event"]["#5#"]["page"][0]["cmdblock"]
        yield a,CUFF,0,("scratch","bind","practice","end"),"G451"
        choice=room["event"]["#7#"]["page"][0]["cmdblock"][1]
        assert choice["cmd"]=="cmd_choices" and choice["text1"]=="Come back at dinner."
        duel,dinner=choice["cmdblocks"][:2]
        assert duel[-1]["reqs"]==[{"lvar":"RESULT","op":"==","rvar":1}]
        assert dinner[-1]["cmd"]=="cmd_screenfxoff"
        yield duel[-1]["cmdblocks"][0],ROOM,2,("order","accuse","end"),"G450"
        yield dinner,ROOM,4,("screen","chest","think","end"),"G450"
    elif mid=="M246":
        b=room["event"]["#3#"]["page"][1]["cmdblock"]
        yield b,CUFF,0,("observe","sleeve","ink","end"),"G452"


def project(seq,hook,at,keys,flag):
    bare=[c for c in seq if not c.get("code","").startswith(hook)]
    stop=at+len(keys)-1
    assert all(c["cmd"]=="cmd_showmsg" for c in bare[at:stop])
    assert bare[stop]["reqs"]==[{"lvar":flag,"op":"==","rvar":False}]
    out=bare[:at]
    for key,c in zip(keys,bare[at:stop+1]):
        if key=="ink":
            out.append(code(f'{hook}"spatter");'))
        out.extend([code(f'{hook}"{key}");'),c])
    out.extend(bare[stop+1:])
    assert seq in (bare,out)
    return bare,out


def original(room,mid):
    raw=deepcopy(room)
    for seq,*args in blocks(raw,mid):
        seq[:]=project(seq,*args)[0]
    return raw


def stage(maps):
    for mid in SITES:
        if mid not in maps:continue
        for seq,*args in blocks(maps[mid],mid):
            seq[:]=project(seq,*args)[1]
