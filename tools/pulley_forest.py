"""Paper lanterns in Mountains' Cloak Forest, including the optional pit."""
from copy import deepcopy
from kudo_staging import code, setv, wait

CALL="::Rokugan.pulleyBeat("


def beat(name,ms=0):
    cue=code(CALL+'"'+name+'");')
    return [cue,wait(ms)] if ms else [cue]


def original(room,number):
    event=deepcopy(room[f"#{number}#"])
    def strip(b):
        seq=[]
        skip=False
        for cmd in b:
            if cmd.get("code","").startswith(CALL):
                skip=True
                continue
            if not skip or cmd["cmd"]!="cmd_wait":
                if "cmdblocks" in cmd:
                    cmd["cmdblocks"]=[strip(block) for block in cmd["cmdblocks"]]
                seq.append(cmd)
            skip=False
        return seq
    pg=event["page"][0]
    pg["cmdblock"]=strip(pg["cmdblock"])
    return event


def stage(maps):
    if "M203" not in maps:return
    room=maps["M203"]["event"]
    main=lambda i:room[f"#{i}#"]["page"][0]["cmdblock"]
    intro=main(4)[0]["cmdblocks"][0]
    if intro[1]==beat("wood")[0]:
        for number,first in ((5,"tackle"),(6,"earth"),(7,"fall"),(10,"maiden")):
            if main(number)[0]!=beat(first)[0]:raise ValueError("partial forest")
        return
    assert intro[0]==setv("G338") and intro[2]["text"].startswith("Paper lanterns")
    assert intro[7]["text"].startswith("Ghosts don't cough.")
    byline=lambda group:group["cmdblocks"]
    intro[1:9]=[
        *beat("wood"),intro[1],*beat("lamps",335),*intro[2:4],*beat("kiku",478),intro[4],
        *beat("listen",527),*intro[5:8],*beat("cough",581),intro[8],*beat("end"),
    ]
    for number,label,cut,total,flag in ((5,"tackle","drop",1540,"G307"),(6,"earth","avoid",1885,"G308")):
        page=main(number)
        first,choice=page
        yes,no=byline(choice)
        assert yes[-1]==setv(flag) and yes[-2]["code"]=="::rpgstage.searchpush = 0;" and not no
        assert yes[0]["cmd"]=="cmd_if" and len(byline(yes[0]))==2
        yes[:0]=beat(cut,total)
        page[:]=[*beat(label,399),first,choice,*beat("end")]
    pit=main(7)
    assert pit[-2]==setv("G328") and pit[-1]["dest"]["mapid"]=="M203"
    assert "p.MAXHP / 10"in pit[1]["code"]
    pit[:]=[*beat("fall",1152),*pit[:-1],*beat("end"),pit[-1]]
    page=main(10)
    first,choice=page
    yes,no=byline(choice)
    assert not no and first["text"].startswith("The last lantern.")
    assert yes[1]==setv("G309") and yes[2]["gid"]==29 and yes[2]["losefunc"]==0
    assert yes[3]==setv("G310") and yes[4]["reqs"][0]["lvar"]=="G336"
    survived,scattered=byline(yes[4])
    assert survived[-1]==setv("G311")
    survived[:0]=beat("glance",1760)
    scattered[:0]=beat("run",1280)
    yes[:3]=[*beat("blade",658),*beat("bush",1350),*beat("twins",948),yes[0],yes[1],*beat("end"),yes[2]]
    # End each departure after its own message. The objective then belongs to
    # the field, with no hidden actor held during the trip east.
    survived+=beat("end")
    scattered+=beat("end")
    page[:]=[*beat("maiden",801),first,choice,*beat("end")]
