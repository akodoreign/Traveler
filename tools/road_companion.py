"""Walk with the covered litter before Seigen joins the escort on the west road."""
from copy import deepcopy
from kudo_staging import code, event, flag, msg, page, setv, wait

STAGE="G1637"
DESC={"type":2,"defval":0,"name":"Road under the pass (1 walking escort, 2 beside Seigen)"}
WALK="Follow the road beside Lady Sanae's palanquin."
ASK="Walk with the rider towards the pass."
ROAD=[flag("G301"),flag("G302",False),flag("G303",False),flag("G335",False),flag("G321",False),
      flag("G346",False),flag("G1207",False),flag("G1321")]
REACHED=[flag("G333"),*ROAD]
MARKS={86:[49,4,19,2],87:[64,4,19,2]}


def beat(tag,ms=0):
    return [code(f'::Rokugan.escortBeat("{tag}");')]+([wait(ms)]if ms else [])


def match_recorded(c):
    # Older raw generation lacks the board exchange and the Sanae call.
    # The exported scene already has all of these words and performance tags.
    if len(c) in (30,31) and c[11].get("text","").startswith("A Kakita prodigy named"):
        c[11:12]=[
            dict(c[11],text="You were at the Academy when Kakita Morishu left it, Rensei-san."),
            dict(c[9],text="Everyone was, my lady. Morishu's name came off the board in one night. Nobody has said it since.",
                 act="rei",emo="worried",rtfx="b1d17281f289"),
            dict(c[11],text="You just did.",rtfx="b1d17281f289")]
        c.insert(31,dict(c[30],text="Lady Doji Sanae rides with her yojimbo from here on. In battle she stands in the third row: Support, A Quiet Word, as often as you like.",
                         rtfx="df326e4dd3a6"))
        for i in (3,5,7,16,24):c[i]["emo"]="neutral"
        c[9].update(act="scratch",emo="worried")
        c[22]["emo"]="surprised"
        c[26].update(emo="worried",zoom=True)
        if len(c)==33:c.append(dict(setv("G1227",16),desc="RT objective"))
        if c[33].get("lvar")=="G1227":c[33]["rvar"]=16
    if (len(c)!=34 or c[0]!=setv("G333") or c[12].get('rtfx')!='b1d17281f289'
            or not c[18].get("text","").startswith("A man rides up alongside")
            or c[22].get("text")!="You are... Dragon, sir?" or not c[26].get("zoom")
            or c[28]!=setv("G302") or c[29]!=setv("G232",5)
            or c[31].get('rtfx')!='df326e4dd3a6' or c[33].get("rvar")!=16):
        raise ValueError("Check the meeting, assignment and departure on the west road")


def stage(maps,gvars):
    if STAGE in gvars and gvars[STAGE]!=DESC:raise ValueError("Check the escort flag")
    gvars[STAGE]=dict(DESC)
    if "M201" not in maps:return
    ev=maps["M201"]["event"]
    if ev["#5#"]["mdlid"]!="EP356" or ev["#5#"]["moveaction"]!="rt_follow":
        raise ValueError("Expected the original litter and bearers")
    intro=ev["#3#"]["page"][1]
    body=intro["cmdblock"][0]["cmdblocks"][0]
    if any(f"#{j}#" in ev for j in MARKS):
        for j,pos in MARKS.items():
            o=ev.get(f"#{j}#",{})
            if (o.get("name")!=f"*custom-{j}" or o.get("pos")!=pos or
                    o.get("mdlid")!="CE000" or STAGE not in str(o.get("page"))):
                raise ValueError("Check the road crossing reserved for Seigen")
        if beat("stiff")[0] not in body:raise ValueError("Opening walk missing")
        return
    if intro["reqs"]!=[flag("G333",False),flag("G301")]:
        raise ValueError("Check the Academy departure")
    c=deepcopy(body)
    match_recorded(c)
    intro["reqs"]=[flag("G333",False),*ROAD]
    ev["#3#"]["spawndist"]=5
    body[:]=[c[0],*beat("stiff",1590),c[1],*beat("screen",543),*c[2:6],
             *beat("keeper",519),*c[6:14],*beat("errand",521),*c[14:18],
             *beat("end"),setv(STAGE,1),msg(WALK)]
    rider=[*beat("approach",2470),c[18],*beat("reader",690),*c[19:22],
           *beat("end"),setv(STAGE,2),msg(ASK)]
    join=[*beat("dragon",855),c[22],c[23],*beat("interrupt",530),c[24],c[25],
          *beat("whisper",890),c[26],c[27],*beat("leave",1150),*beat("end"),
          *c[28:30],setv(STAGE,0),*c[30:]]
    # Both bands span the full road so a player cannot miss the assignment
    # by walking along a verge. Going back toward the Academy stays possible.
    # A legacy G333 before G302 resumes at the rider, without replaying Sanae.
    for j,cmd,cond in [(86,rider,flag(STAGE,1,"<=")),(87,join,flag(STAGE,2))]:
        o=event(j,MARKS[j],[page(cmd,[cond,*REACHED],5)])
        o["spawndist"]=5
        o["mdl"]["r"]=[0,1.0,0,1.65,6.,19.25]
        ev[f"#{j}#"]=o
