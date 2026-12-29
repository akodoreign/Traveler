"""Miyako's six doors. A speaker can leave and return before confronting her."""
from copy import deepcopy
from crane_camp import access, CLEAR, RET
from kudo_staging import code, either, event, flag, msg, page, setv, wait

STATE="G1639"
DESC={"defval":0,"type":2,"name":"The six doors: visions still open in the port castle"}
FAMILY=[14.8,2,18.7,2]
WALL=[23.2,2,18.7,2]
SILL=[19,2,18.7,2]
ENTRY=[14,2,20,2]
BACK={"cmd":"cmd_mapmove","dest":{"mapid":"M218","pos":[9.5,None,6.,0.]},"remap":True,"wipe":1}
BOTH="Look through the lit doors on either side of Miyako."
CRANE="Look through the door on the left, towards the Kakita estate."
CRAB="Look through the door on the right with Natsuko."
FACE="Face Miyako at the window."


def beat(name,ms=0):
    return [code(f'::Rokugan.visionBeat("{name}");')]+([wait(ms)] if ms else [])


def state(i,op="=="):
    return flag(STATE,i,op)


def stage(maps,gvars):
    if STATE in gvars and gvars[STATE]!=DESC:raise ValueError("Another event uses G1639")
    gvars[STATE]=dict(DESC)
    if "M217" not in maps or "M218" not in maps:return
    rooms=maps["M217"]["event"]
    chamber=maps["M218"]["event"]
    old=chamber["#4#"]["page"][1]
    if "#84#" in rooms or any(f"#{i}#" in chamber for i in (81,82,83)):
        for target,n,pos in ((rooms,84,ENTRY),(chamber,81,FAMILY),(chamber,82,WALL),(chamber,83,SILL)):
            item=target.get(f"#{n}#",{})
            if (item.get("pos")!=pos or item.get("name")!=f"*custom-{n}"
                    or item.get("mdlid")!="CE000" or STATE not in str(item.get("page"))):
                raise ValueError("Check the four vision sites")
        if beat("open")[0] not in old["cmdblock"]:raise ValueError("Review Miyako's entrance")
        return
    seq=old["cmdblock"][0]["cmdblocks"][0]
    if (len(seq)!=17 or seq[0]!=setv("G383") or "Six floating" not in seq[1]["text"]
            or "little cousins" not in seq[2]["text"] or seq[3]!=seq[7] or "P100" not in seq[3]["code"]
            or seq[4]["cmdblocks"][0][0]["reqs"]!=[flag("G051")]
            or seq[11]!=setv("G361") or seq[16]["dest"]["mapid"]!="M210"):
        raise ValueError("Check the ridge victory and the two family visions")
    # Keep the recorded forms through the raw map pass as well as the export.
    for branch in seq[4]["cmdblocks"][0][0]["cmdblocks"]:
        line=branch[0]
        line["text"]=line["text"].replace("In Hiruma Natsuko's:", "In the door meant for Hiruma Natsuko:")
    for path in seq[8]["cmdblocks"]:
        for line in path:
            if line.get("text")=="No.":line["emo"]="determined"
    seq[10].update(emo="surprised",act="surprise",zoom=True)
    # #7 sets G381 at the successful encounter and G358 after the fight.
    # Old saves made inside this speech can already have G383 and no G361.
    gate=[flag("G358"),flag("G361",False),flag("G362",False),flag("G385",False),
          flag("G434",False),flag("G1207",False)]
    def avail(test):
        return [deepcopy(gate)+list(reqs)+list(test) for reqs in
                ([flag("G357"),flag("G381"),flag("G383",False)],[flag("G383")])]
    def spot(room,n,pos,cmds,when=()):
        tests=avail(when) if room is rooms else [deepcopy(gate)+list(when)]
        e=event(n,pos[:],[page(deepcopy(cmds),t,1) for t in tests])
        e.update(spawndist=5,reqs0=deepcopy(gate))
        room[f"#{n}#"]=e
    intro=[*beat("open",2140),seq[1],seq[3],
           either([flag("W")],[setv(STATE,2),msg(BOTH)],[setv(STATE,1),msg(CRANE)]),
           *beat("idle"),CLEAR]
    # The opening runs once on arrival and old interrupted saves can resume.
    first=avail([state(0),flag("G1321")])
    old["reqs"]=first[0]
    old["cmdblock"]=intro
    old2=deepcopy(old)
    old2["reqs"]=first[1]
    old2["cmdblock"][2]=msg("The six doors of light still hang open in Miyako's chamber.")
    chamber["#4#"]["page"].append(old2)
    # State 2 permits either visit first. A companion who was actually there
    # stays in the encounter, independent of changes to the walking order.
    visit=[*access("Bring Rensei to the chamber."),
           code("W = ::Rokugan.sixPending();"),either([flag("W",False)],[CLEAR,RET])]
    left=[*beat("cousins",1430),seq[2],*beat("idle"),
          either([state(2)],[setv(STATE,3),msg(CRAB)],[
              either([state(1)],[setv(STATE,5)],[setv(STATE,6)]),msg(FACE)]),CLEAR]
    right=[*beat("wall",1430),*seq[4]["cmdblocks"][0],*beat("idle"),
           either([state(2)],[setv(STATE,4),msg(CRANE)],[setv(STATE,6),msg(FACE)]),CLEAR]
    spot(chamber,81,FAMILY,[*visit,*left],[state(0,">"),state(5,"<"),state(3,"!=")])
    spot(chamber,82,WALL,[*visit,*right],[state(2,">="),state(3,"<=")])
    paired,alone=deepcopy(seq[8]["cmdblocks"])
    paired[1:1]=beat("both",830)
    alone[1:1]=beat("blade",1190)
    finish=[*visit,*beat("offer",1530),*seq[5:7],either([state(6)],paired,alone),
            *beat("laugh",1310),seq[9],*beat("bird",3150),seq[10],*beat("end"),CLEAR,
            seq[0],seq[11],setv(STATE,0),*seq[12:]]
    spot(chamber,83,SILL,finish,[state(5,">=")])
    spot(rooms,84,ENTRY,[*visit,CLEAR,BACK])
    # A real victory with Rensei off duty can miss the first reveal.
    # Let the party return from Sanae's room even in state zero.
    for p in rooms["#84#"]["page"]:p["reqs"].append(state(0,">="))
    actor=chamber["#3#"]
    if actor["mdlid"]!="EP474" or len(actor["page"])!=1:raise ValueError("Review Miyako at the sill")
    actor["spawndist"]=5
    actor["page"]=[dict(deepcopy(actor["page"][0]),reqs=t) for t in avail([])]
