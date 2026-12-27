"""Shizue's evening fan dance, hearing and the clues in the upper guest room.

Derive all performances and both menus from the installed, voiced p5. The
time checks run again on returning, including at the steps within a day.
"""
from copy import deepcopy
from kudo_staging import choice,code,either,event,flag,msg,obj,page,setv,wait

PHASE="G1789"
PARTNER="G1790"
EARLIEST="G1791"
SETS=["G1792","G1793","G1794"]
OBJECTIVES=(
    "Join your partner by the west edge of the dance carpet on 1F this evening.",
    "Watch Nishi and Hidemasa from the east edge of the 1F carpet this evening.",
    "Return to the hostess in the great hall on 1F the next morning.",
    "Meet Toturi and his guards at the south end of the great hall on 1F.",
    "At night, open the case by the low desk in the northeast guest room on 2F.",
    "Lay out the seven clues by the desk in the northeast guest room on 2F.",
    "Look at the clues together in the northeast guest room on 2F.",
)
ACTIVE=[flag("G501"),flag("G503",False)]
DANCERS=[*ACTIVE,flag(PHASE,1,">="),flag(PHASE,2,"<=")]
ROOM=[*ACTIVE,flag(PHASE,5,">=")]
ALL=[flag(k) for k in SETS]
HALL={104:("EP570",44,42),105:("EP315",44,45),106:("EP314",44,48),
      107:("EP566",54,43),108:("EP573",56,43),109:("EP568",55,48),
      110:("EP578",55,18),111:("EP315",57,18),112:("EP313",52,21)}
DESK={102:("CE000",73,45)}
SLOTS={"M511":HALL,"M512":DESK}
AUDIENCE=[*ACTIVE,flag(PHASE,4)]


def at_time(window,action):
    title=("Wait for the evening dance at 6 pm.","Wait for the morning court at 8 am.",
           "Wait here until nightfall at 7 pm.")[window]
    return [code(f"W = ::Rokugan.sealHour({window},false);"),
            either([flag("W",False)],[choice(title,[code(f"W = ::Rokugan.sealHour({window},true);")],
                                                  "Come back later.")]),
            either([flag("W")],action)]


def play(beat,ms=0):
    start=[code(f'::Rokugan.sealBeat("{beat}");')]
    return start+[wait(ms)] if ms else start


def insert(e,slots,n,pages):
    k=f"#{n}#"
    if k in e: raise ValueError(f"Occupied Winter Court event {k}")
    role,x,z=slots[n]
    e[k]=event(n,[x,10,z,2],pages,role)


def guard(e,k,model,more):
    a=e[k]
    if a["role"]!="villager" or a["mdlid"]!=model or a.get("page"):
        raise ValueError("Check the stationary Winter Court witness "+k)
    for req in more:
        if req not in a["reqs0"]: a["reqs0"].append(req)


def check(mid,e):
    for n,(model,x,z) in SLOTS[mid].items():
        a=e.get(f"#{n}#",{})
        if a.get("mdlid")!=model or a.get("pos")!=[x,10,z,2] or PHASE not in str(a.get("page")):
            raise ValueError(f"Missing or replaced {mid} #{n}")


def custody(mid,events):
    if mid=="M511":
        for k in ("#12#","#13#"):
            guard(events,k,"EP313",[flag(PHASE,3,"!="),flag(PHASE,4,"!=")])
    if mid=="M513":
        guard(events,"#11#","EP315",[flag(PHASE,4,"<")])


def retain(mid,fresh,previous):
    # court_gallery.retain already brings over the hostess, including p5.
    if mid=="M513" and previous and PHASE in str(previous["event"].get("#11#")):
        custody(mid,fresh)
    if mid not in SLOTS or not previous: return
    e=previous["event"]
    if PHASE not in str(e.get("#11#" if mid=="M511" else "#102#")): return
    check(mid,e)
    custody(mid,fresh)
    for n in SLOTS[mid]:
        k=f"#{n}#"
        if k in fresh: raise ValueError(f"Occupied {mid} {k} on rebuild")
        fresh[k]=deepcopy(e[k])


def case_pages(c):
    # Each arrangement can be repeated or left until another evening.
    menu={"cmd":"cmd_choices","backenable":False,"pos":{"left":275,"right":275,"y":380},
          "text0":"The scarf and the flower.","text1":"Duty and the banner.",
          "text2":"The sword, the letters and the seal.","text3":"Leave the case.",
          "cmdblocks":[]}
    for i,key in enumerate(SETS):
        menu["cmdblocks"].append([*play("lay"+str(i),1180),setv(key),
                                  either(ALL,[obj(382)])])
    menu["cmdblocks"].append([])
    intro=[*play("open",870),c[10],setv(PHASE,6),obj(381)]
    reading=[*play("study",570),*c[11:13],*play("close",420),*c[13:16],setv(PHASE,0),*c[16:]]
    return [
        page(at_time(2,intro+[menu]),[*ACTIVE,flag(PHASE,5)]),
        page(at_time(2,[deepcopy(menu)]),[*ACTIVE,flag(PHASE,6)]),
        page(at_time(2,reading),[*ACTIVE,flag(PHASE,6),*ALL])
    ]


def install(maps):
    e=maps["M511"]["event"]
    room=maps["M512"]["event"]
    host=e["#11#"]["page"]
    p=host[5]
    if p["reqs"]!=ACTIVE: raise ValueError("Review the invitation guards")
    greeting,invitation=p["cmdblock"]
    c=invitation["cmdblocks"][0]
    if (len(c)!=18 or c[2].get("itemid")!="A131" or "Ikoma Hidemasa" not in c[4].get("text","") or
        c[13]!=setv("G504") or c[15]!={**obj(50),"desc":"RT objective"} or c[16]!=setv("G503") or c[17]["text0"]!="Rest and save."):
        raise ValueError("Review the dance and hearing before splitting")
    # These two narration cues used to jump to 08:18 and 22:00, even if
    # the player had already walked here later in that window.
    c[5]["rtKeepClock"]=c[10]["rtKeepClock"]=True
    partners=c[1]
    for i,words in enumerate(partners["cmdblocks"],1):
        if len(words)!=2 or words[0]["name"]!=partners[f"text{i-1}"][:-1]:
            raise ValueError("Check Shizue's partners")
        dance=[*play("join"+str(i),970),words[0]]
        if i!=3: dance.append(words[1])
        dance+=play("turn",4470)
        if i==3: dance.append(words[1])
        dance+=[*play("bow",1450),setv(PHASE,2),deepcopy(c[2]),obj(377),deepcopy(c[3])]
        insert(e,HALL,103+i,[page([],DANCERS,0),
              page(at_time(0,dance),[*ACTIVE,flag(PHASE,1),flag(PARTNER,i)])])
        partners["cmdblocks"][i-1]=[setv(PARTNER,i),setv(PHASE,1),obj(376)]
    invitation["cmdblocks"][0]=at_time(0,c[:2])
    p["reqs"]=[*ACTIVE,flag(PHASE,0)]
    p["cmdblock"].append(wait(305))
    for n in (1,2,4):
        host.insert(-1,page([msg(OBJECTIVES[n-1])],[*ACTIVE,flag(PHASE,n)]))
    day=at_time(1,[setv(PHASE,4),obj(379),msg(OBJECTIVES[3])])
    host.insert(-1,page(day+[wait(305)],[*ACTIVE,flag(PHASE,3)]))
    host.insert(-1,page([msg(OBJECTIVES[4])],ROOM))

    crossing=[*play("couple",1100),*play("pass",3660),c[4],*play("leave",1780),
              code('::rpgvar["G1791"]=(::Rokugan.clock.day()+1)*24+8;'),setv(PHASE,3),obj(378)]
    insert(e,HALL,107,[page([],DANCERS,0),page(at_time(0,crossing),[*ACTIVE,flag(PHASE,2)])])
    for n in (108,109): insert(e,HALL,n,[page([],DANCERS,0)])
    for n in (110,111): insert(e,HALL,n,[page([],AUDIENCE,0)])
    hearing=[*play("stride",1760),c[5],*play("hearing",470),*c[6:10],*play("escort",2150),
             setv(PHASE,5),obj(380)]
    insert(e,HALL,112,[page(at_time(1,hearing),AUDIENCE)])
    insert(room,DESK,102,case_pages(c))


def apply(maps,gvars):
    for n,label in enumerate(("sequence","partner","earliest morning","scarf and flower","trophies","sword and letters"),1789):
        row=dict(defval=0 if n<1792 else False,type=2 if n<1792 else 1,name="Dance and seal: "+label)
        if gvars.setdefault(f"G{n}",row)!=row: raise ValueError(f"Occupied G{n}")
    hall=maps["M511"]["event"]
    if PHASE not in str(hall["#11#"]["page"][5]): install(maps)
    for mid in SLOTS: check(mid,maps[mid]["event"])
    for mid in ("M511","M513"): custody(mid,maps[mid]["event"])


def markers():
    for step,n in ((0,11),(1,104),(1,105),(1,106),(2,107),(3,11),(4,112),(5,102),(6,102)):
        mid="M512" if n==102 else "M511"
        _,x,z=(None,52,34) if n==11 else SLOTS[mid][n]
        checks=[["G503","==",False],["G501","==",True],[PHASE,"==",step]]
        if step==1: checks.append([PARTNER,"==",n-103])
        yield [mid,x*.5,z*.5,checks]
