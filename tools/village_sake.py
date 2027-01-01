"""Pleasant Eaves. Only the two paid outcomes have a round to serve."""
from copy import deepcopy
from kudo_staging import code

LINES=("Rensei pays for the sake and drinks none of it. By the second jar the village has forgiven him.",
       "You pay for the sake in Rensei's name. By the second jar the village has forgiven him.")
KEYS=("rensei","guest")


def cue(k):
    return code(f'::Rokugan.villageSake("{k}");')


def paid(room):
    inn=room["event"]["#16#"]["page"][1]
    menu=inn["cmdblock"][1]
    purchase,=menu["cmdblocks"][0]
    result=purchase["cmdblocks"][0]
    assert inn["reqs"]==[{"lvar":"G330","op":"<=","rvar":0}]
    assert purchase["reqs"]==[{"lvar":"MONEY","op":">=","rvar":50}]
    clear,debit,standing,lookup,branch=result
    assert clear["code"]=="::rpgstage.searchpush = 0;"
    assert debit=={"cmd":"cmd_moneyop","op":1,"amount":50}
    assert standing=={"cmd":"cmd_compute","lvar":"G330","op":"=","rvar":3}
    assert 'members.find' in lookup["code"] and '"P101"' in lookup["code"]
    assert branch["reqs"]==[{"lvar":"W","op":"==","rvar":True}]
    return branch["cmdblocks"]


def checks(room):
    for key,text,commands in zip(KEYS,LINES,paid(room),strict=True):
        line,=[c for c in commands if c.get("cmd")=="cmd_showmsg"]
        before=[line]
        after=[cue(key),line,cue("end")]
        if line["text"]!=text or commands not in (before,after):
            raise ValueError("Review Pleasant Eaves apology or partial staging")
        yield commands,before,after


def original(room,mid):
    out=deepcopy(room)
    if mid=="M202":
        for commands,before,_ in checks(out):commands[:]=before
    return out


def stage(maps):
    if "M202" in maps:
        for commands,_,after in list(checks(maps["M202"])):commands[:]=after
