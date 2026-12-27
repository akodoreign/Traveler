"""Two optional memories on either side of the bridge in White Gravel."""
from copy import deepcopy

from kudo_staging import choice, code, event, flag, go, msg, page, wait

TAG = "dream_estate"
SITES = {1: "CE000", 2: "EP582", 3: "CE000", 4: "EP162", 5: "CE000"}
BACK = [flag("G690"), flag("G689"), flag("G695",False), flag("G694",False), flag("G696",False), flag("G702")]
LAMP = "The tall lantern by the garden gate leads back to the last shrine. You can return with your dream keys."


def beat(k, ms):
    return [code(f'::Rokugan.estateBeat("{k}");'),wait(ms)]


def check(events):
    if any(events.get(f"#{n}#",{}).get("memo")!=TAG for n in (*SITES,80)):
        raise ValueError("Incomplete forest estate")
    if events["#4#"]["mdlid"]!="EP582":
        raise ValueError("Missing dark Mieko")


def validate(events):
    if "#80#" in events or any(events.get(f"#{n}#",{}).get("mdlid")!=mdl for n,mdl in SITES.items()):
        raise ValueError("Check the forest estate slots")


def retain(mid, fresh, previous):
    if mid!="M301" or not previous: return
    old=previous["event"]
    if old["#1#"].get("memo")!=TAG: return
    check(old)
    validate(fresh)
    for n in (*SITES,80):
        k=f"#{n}#"
        fresh[k]=deepcopy(old[k])


def meeting(e, dark):
    key="note" if dark else "warning"
    pages=e["page"]
    expected=[[flag("G587")]] if dark else [[flag("G629")],[flag("G670")]]
    done="G693" if dark else "G692"
    if len(pages)!=2+len(expected) or pages[-1]["reqs"]!=[flag(done)]:
        raise ValueError("Check the dream keys")
    for i,pg in enumerate(pages):
        lines=pg["cmdblock"]
        if i and i<len(pages)-1:
            if pg["reqs"]!=expected[i-1]+[flag(done,False)] or lines[1]["cmd"]!="cmd_choices":
                raise ValueError("Check the scroll and the note")
            yes,no=lines[1]["cmdblocks"]
            if no or (yes[-3].get("lvar"),yes[-2].get("lvar"),yes[-2].get("op"))!=(done,"G691","+="):
                raise ValueError("Check the first memory award")
            # Hold up the object only on acceptance. Return the original to
            # Haruki's sleeve before the one-time credit. Decline stays empty.
            yes[:]=[*beat(key,1370),yes[0],*beat("read",1410),*yes[1:-3],
                    *beat("keep",1190),*yes[-3:]]
        lines[:0]=beat("ashes" if dark else "bloom",1210)


def apply(maps):
    e=maps["M301"]["event"]
    if e["#1#"].get("memo")==TAG:
        check(e)
        return
    validate(e)
    if e["#4#"]["pos"]!=[74,4,18,2] or e["#5#"]["pos"]!=[74,4,19,2]:
        raise ValueError("Check the three screens in the ash")
    intro=e["#1#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
    if len(intro)!=7 or intro[0]["lvar"]!="G702" or intro[2]["name"]!="Child-Mieko":
        raise ValueError("Check the two childhood echoes")
    intro[:]=[intro[0],*beat("play",985),intro[1],*beat("tug",680),intro[2],
              *beat("capture",850),intro[3],*beat("rift",1380),intro[4],
              *beat("garden",1330),intro[5],*beat("ash",1620),*beat("bridge",880),intro[6],
              *beat("gate",720),msg(LAMP)]
    e["#2#"].update(spawndist=5)
    e["#4#"].update(mdlid="EP582",pos=[74,4.42,21,3],spawndist=5)
    e["#5#"]["pos"]=[74,4,21,2]
    meeting(e["#3#"],False)
    meeting(e["#5#"],True)
    lamp=event(80,[44,4,23.1,2],[page([choice("Return to the shrine. Keep my keys.",
                     [go("M300",6.,6.5)],"Stay in the dream.")],BACK,2)])
    lamp["reqs0"]=deepcopy(BACK)
    lamp["mdl"]["r"]=[0,1.,0,.52,1.,.52]
    lamp["page"][0]["searchtext"]="Last shrine"
    e["#80#"]=lamp
    for n in (*SITES,80): e[f"#{n}#"]["memo"]=TAG
    check(e)
