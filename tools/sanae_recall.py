"""Sanae's invitation in Garden Under Shadow, after the port dispatch."""
from copy import deepcopy

from kudo_staging import code
from crane_camp import access
from port_dispatch import BRING


def cue(key):
    return code(f'::Rokugan.sanaeRecall("{key}");')


def page(room):
    event=room["event"]["#6#"]
    pages=event["page"]
    if len(pages)==2:
        # Raw maps arrive before the late dialogue pass. Preserve its command
        # identities so a later pass recognizes its own guest return.
        from apply_dialog_fixes import FIXES, msg
        fix,=(f for f in FIXES if f[:2]==("page","M217/#6#"))
        p=deepcopy(pages[-1])
        p["reqs"]=deepcopy(event["reqs0"]+fix[2])
        p["cmdblock"]=[deepcopy(x) if isinstance(x,dict) else msg(*x) for x in fix[3]]
        pages.append(p)
    if (len(pages)!=3 or event["mdlid"]!="EP305" or pages[2]["trigger"]!=2
        or pages[2]["reqs"]!=event["reqs0"]+[{"lvar":"G1649","op":"==","rvar":True}]):
        raise ValueError("Review the conditions for fetching Lady Sanae")
    return pages[2]["cmdblock"]


def plain(commands):
    guard=access(BRING)
    if commands[:len(guard)]==guard:
        commands=commands[len(guard):]
    if commands and commands[0]==cue("answer"):
        if len(commands)!=7 or commands[3]!=cue("gather") or commands[5]!=cue("end"):
            raise ValueError("Incomplete scene in the Crane guest room")
        commands=[commands[i] for i in (1,2,4,6)]
    if (len(commands)!=4 or commands[0].get("name")!="Doji Sanae"
        or commands[0].get("text")!="So. You need me after all, Rensei-san."
        or {k:v for k,v in commands[1].items() if k!="rtfx"}!=
           {"cmd":"cmd_compute","lvar":"G1649","op":"=","rvar":False}
        or not commands[2].get("text","").startswith("Lady Sanae gathers her fan and her scrolls.")
        or commands[3]!=code("::rpgstage.searchpush = 0;")):
        raise ValueError("Check the Crane guest return and Check release")
    return commands


def stage(maps):
    if "M217" not in maps:return
    c=page(maps["M217"])
    call,back,pack,clear=plain(c)
    c[:]=[*access(BRING),cue("answer"),call,back,cue("gather"),pack,cue("end"),clear]


def original(room,mid):
    room=deepcopy(room)
    if mid=="M217":
        c=page(room)
        c[:]=plain(c)
    return room
