"""Let the player return to Morishu after the duel and walk over to Sanae on the road."""
from copy import deepcopy
from kudo_staging import choice, code, either, event, flag, msg, page, setv, wait

STATE="G1634"
DESC=dict(type=2,defval=0,name="Morishu at dawn (1 cell, 2 yard, 3 on the road)")
PLACES={"M208":(5,84,3,4,[18,2,12.5,2]),"M209":(15,89,12,13,[66,4,22,0])}
WAY=[130,4,19,2]
CLEAR=code("::rpgstage.searchpush = 0;")
FIND="Bring Rensei back to speak to Morishu."
VISIT="Go to Morishu's cell."
YARD="Find Morishu at the north end of the yard."
WALK="Join Lady Sanae at her palanquin on the road east."
BEFORE=[flag("G329"),flag("G320",False),flag("G321",False),flag("G346",False),flag("G1207",False)]
AFTER=[flag("G321",False),flag(STATE,3),flag("G320"),flag("G346",False),flag("G1207",False)]
DEPART=[flag("G319",1),flag("G319",2,">=")]
RETURN=[flag("G316"),*BEFORE,flag("G319",1,">="),flag("G319",4,"<="),flag("G1321")]


def beat(name,ms=0):
    return [code(f'::Rokugan.morishuBeat("{name}");')]+([wait(ms)] if ms else [])


def match_counsel(c):
    # The first generator draft predates Rensei's two recorded interjections.
    if len(c)==11 and c[5].get("text","").startswith("He can't hold a cup"):
        c[5]["emo"]="worried"
        c[7].update(zoom=True,act="think",emo="determined")
        c.insert(2,dict(c[5],text="He would have to hold it steady, my lady.",rtfx="1928b491e953"))
        c.insert(5,dict(c[2],text="Imuro would come. All of them would come. Not all of them would go home.",
                        rtfx="66902e44823a",act="crossarms"))
    if (len(c)!=13 or c[2].get("rtfx")!="1928b491e953" or c[5].get("rtfx")!="66902e44823a"
            or c[11]!=setv("G329") or c[12].get("cmd")!="cmd_choices"):
        raise ValueError("Review Sanae's four alternatives at Goroso's castle")


def match_recording(c,cell):
    if cell and len(c) in (31,32) and c[2].get("text","").startswith("Kakita Yasurugi says"):
        c[3].update(emo="determined",act="point",zoom=True)
        c[2:2]=[dict(msg("Kakita-sama. You carried Lord Morihoshi's letter. His son didn't open his belly, so you've come to do it for him. Before the Lion executioner can.","Kakita Rensei"),rtfx="0890fdca1529",emo="angry",zoom=True),
                dict(msg("Lady Sanae sent me with a blade for him. His own choice, in his own hand. Not yours.","Kakita Rensei"),rtfx="0890fdca1529",emo="determined",act="point")]
    if not cell:
        challenge,law=c[1]["cmdblocks"]
        if len(law)==7 and law[4].get("text","").startswith("Kakita Yasurugi says"):
            challenge[7].update(act="rei",emo="determined")
            challenge[9].update(emo="determined",zoom=True)
            law[3]["cmdblocks"][0][1]["emo"]="determined"
            law[5].update(act="point",emo="determined",zoom=True)
            explain=dict(msg("His lord's letter. If Morishu won't open his own belly, Yasurugi will do it for him, here, before the Lion can.","Kakita Rensei"),emo="angry",zoom=True)
            law.insert(4,dict(either([flag("G319",3)],[explain]),rtfx="60d8d0c5f602"))
    end=c[9 if cell else 4:]
    if (len(end)not in (24,25) or c[0]!=setv("G345") or end[1]!=setv("G320")
            or end[16]!=setv("G232",0) or end[18]!=setv("G321")
            or end[-2]!=setv("G1242") or end[-1].get("dest",{}).get("mapid")!="M201"):
        raise ValueError("Check Morishu's fate and the return to the road")
    death=end[2]["cmdblocks"][1][0]["cmdblocks"][1][0]
    if death.get("text","").startswith("Kakita Morishu dies."):
        death["text"]="Kakita Morishu dies before the sun is up. In the village, Sariko's cry carries a long way. Lady Sanae returns the sword to its box for the Kakita vaults."
    if end[8].get("text","").startswith("My lady. The letter. The death poem."):
        end[8].update(text="My lady. The letter. Telling his own son to die. Would my father ever...",emo="worried",zoom=True)
        end[11].update(act="crossarms",emo="angry")
        end[15]["text"]="Sent to make a fallen prodigy disappear, Rensei found a man who could cut twice and then shake for an hour - and had to decide what kind of Crane to be."
        end[17]["text"]="Kitsuki Seigen and Matsu Kiku take their leave for now. (Either will answer the Guest call again when you find them on the road.)"
    if len(end)==24:
        end.insert(19,dict(msg("Word on the road: new creatures have moved into Road west and Mountains' Cloak Forest since you passed - tougher than before (Lv 8-18). Good hunting, if you need seasoning before what comes next."),desc="RT ladder hint"))
    if end[21].get("lvar")!="G1227":raise ValueError("Missing Garden Under Shadow objective")
    end[21]["rvar"]=213
    return end


def meets(n):
    return [BEFORE[1],flag(STATE,n),flag("G345"),DEPART[n-1],BEFORE[0],*BEFORE[2:]]


def counsel(e):
    p=e["page"]
    c=p[1]["cmdblock"]
    # Standing by the guest mat used to select the four-way decision
    # instead. Keep Sanae well west of the tea tray and the mat itself.
    previous=([38,2,14,2],[0,1,0,1,1,1])
    moved=([36,2,14,2],[0,1,0,.55,1,1])
    if e.get("mdlid")!="CE000" or (e.get("pos"),e.get("mdl",{}).get("r"))!=(moved if len(p)>3 else previous):
        raise ValueError("Check Sanae and the guest mat")
    e["pos"],e["mdl"]["r"]=moved
    if len(p)>3:
        if p[3]["reqs"]!=RETURN or beat("plans")[0] not in c:raise ValueError("Check the guest room return")
        return
    match_counsel(c)
    room=deepcopy(p[2]["cmdblock"])
    cell,yard=(deepcopy(turn[-1])for turn in c[12]["cmdblocks"][:2])
    to_cell=choice("Go back to the cells.",[cell],"Stay here.",room)
    to_yard=choice("Go back to the castle yard.",[yard],"Stay here.",deepcopy(room))
    p.append(page([CLEAR,either([DEPART[0]],[to_cell],[to_yard])],deepcopy(RETURN),1))
    p.append(page([CLEAR,msg("Bring Rensei back to speak to Lady Sanae.")],
                  [flag("G316"),flag("G329",False),flag("G1321",False)],1))
    # Old runners set G345 before the fight. Its value cannot prove a win.
    p.append(page(deepcopy(p[2]["cmdblock"]),[flag("G329"),flag("G345"),flag("G320",False),flag(STATE,0)],1))
    c[:]=[CLEAR,*beat("plans",870),*c[:1],*beat("blade",530),*c[1:4],*beat("gate",520),*c[4:8],
          *beat("dawn",635),*c[8:11],*beat("end"),*c[11:]]


def stage(maps,variables):
    if STATE in variables and variables[STATE]!=DESC:raise ValueError("Check G1634 before staging Morishu")
    variables[STATE]=dict(DESC)
    if "M207" in maps:counsel(maps["M207"]["event"]["#8#"])
    if not all(mid in maps for mid in (*PLACES,"M201")):
        if any(mid in maps for mid in PLACES):raise ValueError("Stage both duel sites with the east road")
        return
    road=maps["M201"]["event"]
    if "#88#" in road or any(f"#{v[1]}#" in maps[mid]["event"]for mid,v in PLACES.items()):
        for mid,(_,n,_,_,pos) in PLACES.items():
            prior=maps[mid]["event"].get(f"#{n}#",{})
            if prior.get("pos")!=pos or prior.get("page",[{}])[0].get("reqs")!=meets(1 if mid=="M208" else 2):
                raise ValueError(f"Check {mid} #{n} before restoring the dawn encounter")
        if road.get("#88#",{}).get("pos")!=WAY or road["#88#"].get("page",[{}])[0].get("reqs")!=AFTER:
            raise ValueError("Check the roadside stop at M201 #88")
        return
    finish=None
    for mid,(fight,n,prisoner,duelist,pos) in PLACES.items():
        r=maps[mid]["event"]
        cell=mid=="M208"
        slot=1 if cell else 2
        opponent=r[f"#{duelist}#"]
        captive=r[f"#{prisoner}#"]
        if (opponent["mdlid"]!="EP307" or captive["mdlid"]!="EP472"):
            raise ValueError("Check Yasurugi and Morishu on "+mid)
        for e,reqs in ((opponent,[flag("G320",False),flag("G345",False)]),(captive,[flag("G320",False)])):
            e["reqs0"]=deepcopy(reqs)
            e["page"][0]["reqs"]=deepcopy(reqs)
        p=r[f"#{fight}#"]["page"][1]
        cond,=p["cmdblock"]
        c=cond["cmdblocks"][0]
        end=match_recording(c,cell)
        if finish is not None and end!=finish:raise ValueError("Resolve divergent roadside endings")
        finish=end
        combat=7 if cell else 2
        if c[combat].get("gid")!=(32 if cell else 31):raise ValueError("Check the duel on "+mid)
        checks=[flag("G345",False),DEPART[slot-1],flag("G1321"),*BEFORE]
        cond["reqs"]=deepcopy(checks)
        p["reqs"]=deepcopy(checks)
        victory=[*beat("better",620),c[combat+1],*beat("bow",1650),end[0],*beat("end"),c[0],
                 setv(STATE,slot),msg(VISIT if cell else YARD)]
        intro=c[1:combat]
        for route in ([intro]if cell else intro[0]["cmdblocks"]):
            route[-1:-1]=beat("draw",790)
        # Death still enters the original defeat macro. If an older battle returns
        # without a victory, leave the automatic trigger and keep the decision.
        retreat=dict(cmd="cmd_mapmove",dest=dict(mapid="M207",evid=2),remap=True,wipe=2)
        c[:]=[*beat("bars" if cell else "rope",930),*intro,*beat("end"),c[combat],
              either([flag("RESULT",1)],victory,[retreat])]
        fate=deepcopy(end[2])
        lives,elsewhere=fate["cmdblocks"]
        escapes,falls=elsewhere[0]["cmdblocks"]
        lives[:]=[*beat("decree",945),*lives[:4],*beat("unbind",1450),*lives[4:7],*beat("sword",1650),lives[7]]
        escapes[:]=[*beat("flight",1730),*escapes]
        falls[:]=[*beat("box",1430),*falls[:2],*beat("quiet",465),*falls[2:]]
        proceed=[CLEAR,fate,*beat("end"),end[1],setv(STATE,3),msg(WALK),*end[3:7],end[-1]]
        req=meets(slot)
        e=event(n,pos,[page([either([flag("G1321")],proceed,[msg(FIND),CLEAR])],req,1)])
        r[f"#{n}#"]=e
    farewell=[CLEAR,*beat("road",1580),finish[7],*beat("letter",705),*finish[8:13],
              *beat("seigen",970),finish[13],*beat("end"),*finish[14:-1],setv(STATE,0)]
    e=event(88,WAY,[page([either([flag("G1321")],farewell,[msg("Bring Rensei back to join Lady Sanae."),CLEAR])],deepcopy(AFTER),1)])
    road["#88#"]=e
