"""The Academy courtyard, with independently resumable dusk and night practice."""
from copy import deepcopy
from crane_camp import access, CLEAR, RET
from kudo_staging import code, either, event, flag, msg, page, setv, wait, choice

PHASE="G1638"
DESC={"defval":0,"type":2,"name":"Academy practice after the bout (1 sunset, 2 lanterns)"}
DUSK=[49,3,14.6,2]
NIGHT=[67,3,14.6,2]
START=[58,3,19,2]
WEST="Practise by the west lantern on the sand."
EAST="Finish the kata by the east lantern."
RECOVER="Rensei's bout was interrupted. Return to the centre of the sand."
LIVE=[flag("G300"),flag("G301",False),flag("G332")]
LOST=[*LIVE,flag(PHASE,0),flag("G1398",0),
      *(flag(k,False) for k in ["G302","G333","G321","G346","G1197","G1207"])]


def beat(tag,ms=0):
    return [code(f'::Rokugan.academyBeat("{tag}");')]+([wait(ms)] if ms else [])


def time(hour):
    return code(f"::Rokugan.clock.turnTo({hour}.,true);")


def practice(maps,gvars):
    if PHASE in gvars and gvars[PHASE]!=DESC:raise ValueError("Check the Academy practice flag")
    gvars[PHASE]=dict(DESC)
    if "M200" not in maps:return
    ev=maps["M200"]["event"]
    scene=ev["#6#"]["page"][1]
    c=scene["cmdblock"][0]["cmdblocks"][0]
    last=ev["#17#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
    sites={185:DUSK,186:NIGHT,187:START}
    if any(f"#{i}#" in ev for i in sites):
        for n,pos in sites.items():
            o=ev.get(f"#{n}#",{})
            if (o.get("pos")!=pos or o.get("name")!=f"*custom-{n}"
                    or o.get("mdlid")!="CE000" or PHASE not in str(o.get("page"))):
                raise ValueError("A practice marker is occupied")
        if beat("begin")[0] not in c or beat("return")[0] not in last:
            raise ValueError("Review both Academy sequences")
        return
    if (len(c)!=33 or c[0]!=setv("G332") or c[9].get("gid")!=27 or c[14]["text"]!="Yes, Father."
            or c[14]["text"]!=c[16]["text"] or c[29]!=setv("G301") or c[31].get("rvar")!=15
            or len(last)!=12 or last[5].get("reqs")!=[flag("G431")] or last[11]["dest"]["mapid"]!="M528"):
        raise ValueError("Review graduation, morning departure and the return")
    if scene["reqs"]!=[flag("G332",False),flag("G300")]:
        raise ValueError("Check the first step")
    scene["reqs"].extend([flag("G301",False),flag(PHASE,0)])
    c[5]["emo"]="happy"
    for i in (14,16):c[i].update(emo="neutral",act="rei")
    c[21].update(emo="sad",zoom=True)
    # There was no save prompt inside the prior bout. The interrupted-state
    # prompt returns only to the opening, never directly to the victory.
    for n,id in [(3,"EP396"),(4,"EP397"),(5,"EP306"),(12,"EP397"),(16,"EP306")]:
        o=ev[f"#{n}#"]
        if o.get("mdlid")!=id or not o.get("reqs0"):raise ValueError("Check Academy field cast")
        reqs=deepcopy(o["reqs0"])
        if n in (3,4,5):reqs.append(flag(PHASE,0))
        if "page" in o:
            if len(o["page"])!=1 or o["page"][0]["cmdblock"]:raise ValueError("Unexpected actor command")
            o["page"][0]["reqs"]=deepcopy(reqs)
        o["reqs0"]=reqs
        if n in (3,4,5,16):o["spawndist"]=5
    # Sole write to G301 remains after the two recovery operations.
    finish=[*beat("night",1950),c[20],*beat("quiet",856),c[21],*beat("idle"),
            *c[22:26],time(6),*c[26:30],setv(PHASE,0),*c[30:]]
    dusk=[*beat("dusk",3010),c[19],*beat("idle"),setv(PHASE,2),msg(EAST)]
    c[:]=[c[0],*beat("begin",955),c[1],*beat("rise",1870),c[2],*beat("teacher",455),*c[3:6],
          *beat("idle"),*c[6:11],
          either([flag("RESULT",1)],[],[CLEAR,RET]),
          *beat("fall",1030),c[11],*beat("porch",490),*c[12:18],
          *beat("leave",1230),c[18],*beat("idle"),setv(PHASE,1),msg(WEST),CLEAR]
    def place(i,reqs,action):
        o=event(i,sites[i],[page([*access("Bring Rensei to the white sand."),action,CLEAR],reqs,1)])
        o["spawndist"]=5
        ev[f"#{i}#"]=o
    place(185,[*LIVE,flag(PHASE,1)],choice("Practise at dusk.",[time(18),*dusk]))
    place(186,[*LIVE,flag(PHASE,2)],choice("Practise through the night.",[time(21),*finish]))
    place(187,LOST,choice("Return to the bout.",[CLEAR,setv("G332",False)]))
    # Keep the original gate and morning exit. The directions apply only
    # while the player can walk between marks.
    gate=ev["#2#"]["page"]
    for reqs,text in [(LOST,RECOVER),([*LIVE,flag(PHASE,1)],WEST),([*LIVE,flag(PHASE,2)],EAST)]:
        gate.append(page([msg(text)],reqs,5))
    better,silent=last[5]["cmdblocks"]
    better[:]=[*beat("nod",912),*better]
    silent[:]=[*beat("silent",912),*silent]
    last[:]=[*last[:2],*beat("return",630),last[2],*beat("third",1540),
             last[3],*beat("doorway",380),last[4],last[5],*beat("idle"),*last[6:]]
