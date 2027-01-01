"""The fainted pilgrim, the priest's roof and both uses of his switchback key."""
from copy import deepcopy
from kudo_staging import code,flag

PREFIX="::Rokugan.shrineTown("
CHECK=code('W = !!::rpgstat.members.find( @( v) v && v["dataid"] == "P107");')
CLEAR=code("::rpgstage.searchpush = 0;")


def cue(name):
    return code(f'{PREFIX}"{name}");')


def guest(line):
    return dict(cmd="cmd_showmsg",key="message_talk",name="",text=line,uiclose=2)


def attend(named,*lines):
    return [CHECK,dict(cmd="cmd_if",reqs=[flag("W")],cmdblocks=[named,[guest(s) for s in lines]])]


def doors(room):
    ev=room["event"]
    def branch(n):return ev[f"#{n}#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
    return (branch(5)[2]["cmdblocks"][1][0]["cmdblocks"][0],
            branch(7)[1]["cmdblocks"][0])


def pilgrim(event,undo):
    rows=event["page"][0]["cmdblock"]
    if event["mdlid"]=="EP462":
        event["mdlid"]="EP685"
        assert len(rows)==2 and rows[1]==CLEAR
        test=rows[0]
        repeat,offer=test["cmdblocks"]
        assert repeat[0]==cue("walking") and repeat[-1]==offer[-1]==cue("end")
        assert offer[0]==cue("faint")
        assert repeat[1]==CHECK
        repeat[:]=repeat[2]["cmdblocks"][0]
        rows[:]=[offer[1],test]
        offer[:]=offer[2:-1]
        yes=offer[0]["cmdblocks"][0][0]["cmdblocks"][0]
        assert yes[1]==cue("remedy") and yes[2]==CHECK
        yes[:]=[yes[0],*yes[3]["cmdblocks"][0],yes[4]]
    if undo:return
    assert event["mdlid"]=="EP685" and event["reqs0"]==[flag("G1134")]
    event["mdlid"]="EP462"
    intro,test=rows
    assert "has fainted" in intro["text"] and test["reqs"]==[flag("G1136")]
    repeat,offer=test["cmdblocks"]
    yes=offer[0]["cmdblocks"][0][0]["cmdblocks"][0]
    remove,helped,praise,crowd,favor=yes
    assert "Sayo kneels" in helped["text"] and favor["lvar"]=="G1136"
    yes[:]=[remove,cue("remedy"),*attend([helped,praise,crowd],
        "You kneel, loosen the pilgrim's collar and slip a sliver of ginseng under her tongue.",
        "She sits up and asks for tea. The crowd makes room for her daughter."),favor]
    repeat[:]=[cue("walking"),*attend(repeat[:],
        "The pilgrim takes a few steps. Her daughter walks beside her."),cue("end")]
    offer[:]=[cue("faint"),intro,*offer,cue("end")]
    # #24 is within the adjacent Check search. Leave hiring to a new press.
    rows[:]=[test,CLEAR]


def shelter(event,undo):
    rows=event["page"][0]["cmdblock"]
    if event["mdlid"]=="EP685":
        event["mdlid"]="EP616"
        test,=rows
        repeat,offer=test["cmdblocks"]
        assert repeat[0]==cue("dry") and repeat[-1]==offer[-1]==cue("end")
        assert offer[0]==cue("sweep")
        repeat[:]=repeat[1:-1]
        rows[:]=[*offer[1:3],test]
        offer[:]=offer[3:-1]
        yes=offer[0]["cmdblocks"][0][0]["cmdblocks"][0]
        assert yes[1]==cue("roof") and yes[2]==CHECK and yes[5]==cue("key")
        yes[:]=[yes[0],yes[3]["cmdblocks"][0][0],yes[4],*yes[6:]]
    if undo:return
    assert event["mdlid"]=="EP616"
    event["mdlid"]="EP685"
    intro,lament,test=rows
    assert "mostly sky" in intro["text"] and test["reqs"]==[flag("G1137")]
    repeat,offer=test["cmdblocks"]
    yes=offer[0]["cmdblocks"][0][0]["cmdblocks"][0]
    debit,sayo,gate,priest,give,take,favor=yes
    assert sayo["name"]=="Sayo" and favor["lvar"]=="G1137"
    yes[:]=[debit,cue("roof"),*attend([sayo],
        "You pay for the roof and a new broom."),gate,cue("key"),priest,give,take,favor]
    repeat[:]=[cue("dry"),*repeat,cue("end")]
    offer[:]=[cue("sweep"),intro,lament,*offer,cue("end")]
    rows[:]=[test]


def switchback(rows,undo):
    if rows[0]==cue("gate"):
        assert rows[2]==cue("unlock") and rows[3]==CHECK and rows[5]==cue("end")
        rows[:]=[rows[1],rows[4]["cmdblocks"][0][0],*rows[6:]]
    if undo:return
    gate,open_gate,first,third=rows
    assert "Sayo turns" in open_gate["text"] and [first["lvar"],third["lvar"]]==["G1148","G1150"]
    rows[:]=[cue("gate"),gate,cue("unlock"),*attend([open_gate],
        "You turn the priest's key. The gate swings open above the last switchback."),cue("end"),first,third]


def edit(room,mid,undo):
    if mid=="M438":
        pilgrim(room["event"]["#13#"],undo)
        shelter(room["event"]["#15#"],undo)
    if mid=="M442":
        for rows in doors(room):switchback(rows,undo)


def original(room,mid):
    out=deepcopy(room)
    edit(out,mid,True)
    return out


def stage(maps):
    for mid in ("M438","M442"):
        if mid in maps:edit(maps[mid],mid,False)
