"""S04 in the quarry. The road, the three clues and the ridge stay accessible."""
from copy import deepcopy

from kudo_staging import choice, code, either, event, flag, obj, page, setv, wait

OBJECTIVES = (
    "Go down the trail and meet Gonta beside the campfire.",
    "Climb back to the ridge and tell the sergeant what you learned.",
    "Climb back to the sergeant. The guards march at noon.",
    "Check the cook pots west of the fire, or challenge Gonta.",
    "Ask Gonta’s boy east of the fire about the theft, or challenge Gonta.",
    "Look for tracks by the eastern tents, or challenge Gonta.",
    "Return to Gonta by the fire when you’re ready to wrestle.",
)
FLAGS = {
    "G1823": "Quarry: meet Gonta at the fire",
    "G1824": "Quarry: report the thefts to the sergeant",
    "G1825": "Quarry: returning to the ridge before the raid",
    "G1826": "Quarry: saw the bark in the cook pots",
    "G1827": "Quarry: asked the boy about the wooden fish",
    "G1828": "Quarry: found the tracks by the tents",
    "G1829": "Quarry: looking around before Sumai",
}
OPEN = [flag("G015",False),flag("G016",False)]
PENDING = [flag("G1824",False),flag("G1825",False)]


def beat(which,ms):
    return [code(f'::Rokugan.quarryBeat("{which}");'),wait(ms)]


def study():
    chain=[obj(323)]
    for i in reversed(range(3)):
        chain=[either([flag("G%d"%(1826+i),False)],[obj(320+i)],chain)]
    return chain


def match(lost=False,slow=False):
    # The native solo battle remains authoritative. This shows the finishing
    # throw on the field after party and gear restoration, including retries.
    return [*beat("pair",1080),*beat("tumble" if lost else "yield" if slow else "throw",
                                    2810 if slow else 1670)]


def release():
    return [*beat("recover",1030),*beat("back",1190)]


def split_menu(menu, win, leave):
    fight,look,go=menu["cmdblocks"]
    success,loss=fight[3]["cmdblocks"]
    concession,retry=loss[1]["cmdblocks"]
    if success!=win or concession[5:]!=win or go!=leave:
        raise ValueError("Review the quarry verdicts before sharing a ridge contact")
    # Keep the honour penalty on the second loss and the normal win separate.
    for commands,slow in ((success,False),(concession,True)):
        before=commands[:5] if slow else []
        commands[:]=[*match(slow=slow),*before[:1],win[0],*beat("laugh",720),*before[1:],
                     win[1],*release(),*win[2:7],setv("G1829",False),setv("G1824"),obj(318)]
    retry[:]=[*match(lost=True),*retry,*release(),setv("G1829",False),obj(323)]
    look.extend([setv("G1829"),*study()])
    go[:]=[setv("G1829",False),setv("G1825"),obj(319)]


def reports(events,win,leave):
    captain=events["#8#"]
    captain["reqs0"]=deepcopy(OPEN+PENDING)
    speech=[win[7],win[9],wait(630),*win[10:12],*beat("withdraw",1910),
            *beat("call",470),win[12],*win[13:],setv("G1824",False)]
    raid=[*beat("advance",2650),leave[2],*leave[:2],*leave[3:],setv("G1825",False)]
    # Both the hour and the decision are checked afresh when the player
    # returns. A noon visit never jumps a day. Waiting is always opt-in.
    decide=[code("local h=::Rokugan.clock.hour(); W=h>=12. && h<13.;"),
            either([flag("W",False)],[choice("Wait here until noon.",
                [code("::Rokugan.waitForSceneHour(12.); W=true;")],"Come back later.")]),
            either([flag("W")],raid)]
    for n,key,body in ((96,"G1824",speech),(97,"G1825",decide)):
        node=event(n,deepcopy(captain["pos"]),[page(body)],captain["mdlid"])
        node["reqs0"]=OPEN+[flag(key)]
        events[f"#{n}#"]=node


def apply(maps,gvars):
    for key,label in FLAGS.items():
        row=dict(defval=False,name=label,type=1)
        if gvars.setdefault(key,row)!=row:
            raise ValueError("Review reserved quarry flag "+key)
    events=maps["M104"]["event"]
    if "G1823" in str(events["#14#"]):
        if not all(f"#{i}#" in events for i in (93,95,96,97)):
            raise ValueError("Incomplete quarry rebuild")
        return
    if any(f"#{i}#" in events for i in (95,96,97)):
        raise ValueError("Occupied quarry event")
    first=events["#14#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
    if (len(first)!=13 or first[0]!=setv("G014") or first[6].get("cmd")!="cmd_showmsg" or
            first[-1].get("text2")!="Leave." or events["#4#"]["mdlid"]!="EP342"):
        raise ValueError("Review quarry opening")
    menu=first[-1]
    win=deepcopy(menu["cmdblocks"][0][-1]["cmdblocks"][0])
    leave=deepcopy(menu["cmdblocks"][2])
    if not (len(win)==17 and win[13]==setv("G015") and win[-1].get("rvar")==5
            and len(leave)==5 and leave[0]==setv("G016") and leave[-1].get("rvar")==6):
        raise ValueError("Review quarry objectives")
    # The generated parent map may lack the shipped invisible companion
    # copy. A party member should not appear twice at the same campfire.
    if "#93#" not in events:
        twin=deepcopy(events["#4#"])
        twin.update(name="*custom-93",mdlid="CE000")
        for reqs in (twin["reqs0"],twin["page"][0]["reqs"]):
            for test in reqs:
                if test["lvar"]=="G1345":
                    test["rvar"]=True
        events["#93#"]=twin
    for n in (4,93):
        node=events[f"#{n}#"]
        pg=node["page"][0]
        if pg["cmdblock"][0]!=menu:
            raise ValueError("Review Gonta's alternate encounter")
        # An inactive page still keeps the visible actor for the first
        # approach, the finishing throw and his call from the camp.
        pg["reqs"]=deepcopy(pg["reqs"]+PENDING+[flag("G1823",False)])
        node["page"].insert(0,page([],None,0))
        split_menu(pg["cmdblock"][0],win,leave)
    split_menu(menu,win,leave)
    encounter=event(95,[66,4,26,2],[page([*beat("rise",810),*first[6:10],
        *beat("yari",490),*first[10:12],setv("G1823",False),menu],None,5)])
    encounter["reqs0"]=OPEN+[flag("G1823")]
    encounter["mdl"]["r"]=[0,1.,0,2.4,3.,2.5]
    events["#95#"]=encounter
    first[:]=[first[0],*beat("gather",1100),*first[1:5],setv("G1823"),obj(317)]
    reports(events,win,leave)
    for n,key in ((11,"G1826"),(7,"G1827"),(12,"G1828")):
        pg=events[f"#{n}#"]["page"][0]
        pg["cmdblock"].extend([setv(key),either(OPEN+PENDING+[flag("G1829")],study())])
    carving=events["#7#"]["page"][1]["cmdblock"]
    if carving[0].get("itemid")!="I111" or carving[4].get("itemid")!="I116":
        raise ValueError("Review the wooden fish handoff")
    carving[:]=[carving[0],*beat("offer",640),carving[1],*beat("fish",880),*carving[2:]]
    # Both the full recruitment match and quick throw use the same actors.
    hire=events["#15#"]["page"][0]["cmdblock"][1]["cmdblocks"]
    for path in (hire[2],hire[3]):
        won,lost=path[-1]["cmdblocks"]
        for body,is_loss in ((won,False),(lost,True)):
            body[:]=[*match(is_loss),body[0],*release(),*body[1:]]
