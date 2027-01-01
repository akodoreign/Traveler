"""Quick Sumai results, after the existing roll and outside the separate full match."""
from copy import deepcopy

from kudo_staging import code,flag

# Target only p0. Gonta's quarry visit already has its own pair of actors.
TARGETS={
    "M101":{40:("EP387",45)},
    "M103":{8:("EP334",55),28:("EP391",55)},
    "M141":{20:("EP389",50),21:("EP392",30)},
    "M151":{14:("EP389",50),15:("EP392",30)},
    "M172":{11:("EP393",40)},
    "M500":{26:("EP395",45)},
    "M535":{10:("EP303",60),87:("CE000",60)},
}


def cue(key):
    return code(f'::Rokugan.quickThrow("{key}");')


def menu_rows(rows):
    for c in rows:
        for i,arm in enumerate(c.get("cmdblocks",())):
            if c.get(f"text{i}","").startswith("Quick throw"):
                yield c,i
            else:
                yield from menu_rows(arm)


def project(room,mid,active):
    for n,(model,chance) in TARGETS.get(mid,{}).items():
        ev=room["event"][f"#{n}#"]
        (menu,i),=menu_rows(ev["page"][0]["cmdblock"])
        if ev["mdlid"]!=model or f"({chance}%)" not in menu["text"+str(i)]:
            raise ValueError(f"Review Quick throw at {mid} #{n}")
        # Some generators use the very same Python win/loss lists for a
        # full match. Work on a detached quick arm only, retaining all text.
        arm=deepcopy(menu["cmdblocks"][i])
        route=arm
        if mid=="M103" and n==8:
            guard,=arm
            if guard["reqs"]!=[{"lvar":"G061","op":"<=","rvar":0}]:
                raise ValueError("Missing Wall veteran reputation gate")
            route=guard["cmdblocks"][1]
        if (route[-2].get("code")!=f"W = ::Rokugan.roll( {chance});"
            or route[-1].get("reqs")!=[flag("W")]):
            raise ValueError(f"Review the roll at {mid} #{n}")
        actions=("throw","rebound" if mid=="M535" else "tumble")
        for rows,action in zip(route[-1]["cmdblocks"],actions,strict=True):
            start,stand,end=map(cue,(action,"recover","end"))
            plain=[c for c in rows if c not in (start,stand,end)]
            if (plain[0].get("cmd")!="cmd_showmsg" or plain[0].get("name") or
                plain[1].get("cmd")!="cmd_showmsg" or not plain[1].get("name")):
                raise ValueError("Review the throw and spoken reply")
            staged=[start,plain[0],stand,end,*plain[1:]]
            if rows not in (staged,plain):
                raise ValueError("Partial Quick throw")
            rows[:]=staged if active else plain
        menu["cmdblocks"][i]=arm


def stage(maps):
    for mid in TARGETS:
        if mid in maps:project(maps[mid],mid,True)


def original(room,mid):
    raw=deepcopy(room)
    project(raw,mid,False)
    return raw
