"""All four menus retain the real join, leave and guest notice."""
from copy import deepcopy
from kudo_staging import code

WELCOME=((0,"seat"),(1,"crane"),(2,"player"),(3,"end"))
ROUTE={1:((1,"road"),(4,"end"),(5,"wade"),(6,"end")),
       2:((1,"reeds"),(2,"asked"),(4,"end")),
       3:((1,"fan"),(2,"come"),(3,"pledge"),(4,"end"))}


def cue(k):
    return code('::Rokugan.trucePost("'+k+'");')


def body(room):
    return room["event"]["#6#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]


def routes(cmd):
    if cmd["cmd"]=="cmd_choices":
        yield from cmd["cmdblocks"]
    else:
        assert cmd["cmd"]=="cmd_if"
        for branch in cmd["cmdblocks"]:
            only,=branch
            yield from routes(only)


def edit(b,path,remove):
    if remove:
        for i,(j,k)in reversed(list(enumerate(path))):
            assert b.pop(i+j)==cue(k)
    else:
        for j,k in reversed(path):b.insert(j,cue(k))


def change(room,remove):
    b=body(room)
    opening=((1,"fires"),(2,"end"),(3,"who"),(4,"end"))
    if remove:edit(b,opening,True)
    assert b[0]["lvar"]=="G584" and b[5]["lvar"]=="G558"
    invite=b[2]["cmdblocks"][0]
    edit(invite,WELCOME,remove)
    choices=[]
    for arm in routes(b[4]):
        assert arm[0]["lvar"]=="G556"
        role=arm[0]["rvar"]
        choices.append(role)
        edit(arm,ROUTE[role],remove)
    assert choices==[1,2,3,1,3,2,3,3]
    if not remove:edit(b,opening,False)


def original(room):
    result=deepcopy(room)
    change(result,True)
    return result


def stage(maps):
    if "M275" not in maps:return
    if body(maps["M275"])[1]!=cue("fires"):change(maps["M275"],False)
