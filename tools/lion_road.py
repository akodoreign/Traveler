"""Optional encounters on the shared shrine road. Leave Journal selection alone."""
from copy import deepcopy

from kudo_staging import code,flag,page,wait,setv,event,either,msg,choice

SOURCES={"M241":(97,140,141,142),"M250":(6,86,87,90,91,100),"M251":(80,)}
NEW={"M241":(144,145,146),"M250":tuple(range(101,114)),"M251":tuple(range(84,92))}
EDITED={mid:ids+NEW[mid] for mid,ids in SOURCES.items()}
FLAGS={1810:"Descent to the reeds",1811:"Outlaws defeated at the fire",
       1812:"Wolves defeated under the tree",1813:"Last lights awaiting dismissal",
       1814:"Memorial incense in Hiruto’s town",1865:"First band of the drill cleared"}

def act(key):
    return code(f'::Rokugan.lionBeat("{key}");')

# Added directly to the installed world after gen_maps.make. Their stable
# numbers also identify them in saved stage snapshots, so do not reallocate.
NEIGHBORS={"M241":(136,137,138,139,143),"M251":(81,82,83)}
BARRIERS={136:("EP1148",8,19),137:("EP555",15,25),
          138:("EP574",17,13),139:("EP555",13,28)}

def neighbor(mid,n,e):
    if mid=="M241" and n==143:
        return e.get("role")=="portal" and e.get("dest")=={"evid":1,"mapid":"M663"}
    if mid=="M241" and n in BARRIERS:
        model,x,z=BARRIERS[n]
        return (e.get("memo")=="barricade" and e.get("mdlid")==model and
                e.get("pos",[])[0:3:2]==[x,z] and flag("G486",False) in (e.get("reqs0") or []))
    if mid=="M251" and n in (81,82,83):
        taken=2547+3*(n-81)
        return (e.get("memo")=="people" and e.get("mdlid")=="CE000" and
                e.get("reqs0")==[flag(f"G{taken}"),flag(f"G{taken+1}",False)])
    return False

def retain(mid,fresh,previous):
    if previous is None: return
    old=previous["event"]
    neighbors=NEIGHBORS.get(mid,())
    for n in neighbors:
        k=f"#{n}#"
        if k in fresh: raise ValueError(f"Occupied {mid} {k}")
        if k not in old or not neighbor(mid,n,old[k]):
            raise ValueError(f"Check road neighbor {mid} {k}")
    for n in EDITED.get(mid,())+neighbors:
        k=f"#{n}#"
        if k not in old: continue
        if (n in NEW[mid] or (mid=="M250" and n==100)) and k in fresh: raise ValueError(f"Occupied {mid} {k}")
        fresh[k]=deepcopy(old[k])

def ledge(e):
    top=e["#6#"]["page"]
    if "G1810" in str(top):
        if "#100#" not in e: raise ValueError("Missing reeds")
        return
    if "#100#" in e: raise ValueError("Occupied M250 #100")
    action=top[0]["cmdblock"][1]
    take,leave=action["cmdblocks"]
    if not (len(take)==4 and take[1].get("itemid")=="I100" and take[1].get("num")==2
            and take[-1]==setv("G477") and not leave and top[1]["reqs"]==[flag("G477")]):
        raise ValueError("Check river ledge choices")
    down=[act("down"),wait(1220)]
    read=msg("(Check the bundle in the reeds, just east along the ledge.)")
    # Keep the top useful if the player leaves the bank or returns from a save.
    get=[act("reach"),wait(1940),act("climb"),wait(1270),
         code('W = ::rpgstat.members.find(@(m) m).dataid=="P103";'),
         either([flag("W")],[take[0]]),
         code('W = ::Rokugan.roomForRice();'),*take[1:],
         either([flag("W")],[msg("(The extra rice went into storage.)")])]
    take[:]=[*down,setv("G1810"),read]
    getstate=[flag("G1810"),flag("G477",False)]
    top.append(page([choice("Climb down again.",[*down,read],"Leave it.")],getstate,1))
    e["#100#"]=event(100,[120,3,10,2],[page(get,getstate)])

def figure(e,n,model,x,z,req):
    a=event(n,[int(x*2),4,int(z*2),2],[page([],None,0)],model)
    a.update(reqs0=req,spawndist=5)
    e[f"#{n}#"]=a

def touch(a,scope):
    a["mdl"]={"r":[0,1.,0,scope,3.,scope]}
    a["page"][-1]["trigger"]=5

def drill(e):
    for i,(n,x,start,done) in enumerate(((86,17,"G1262","G1263"),(87,18,"G1265","G1266"))):
        req=[flag(start),flag(done,False)]
        a=e[f"#{n}#"]
        p=a["page"][1]
        if i: p["reqs"].append(flag("G1865",False))
        c=p["cmdblock"][0]["cmdblocks"][0]
        if len(c)!=3 or c[1].get("gid")!=1: raise ValueError("Check shrine road deserters")
        if i:
            after=c[2]["cmdblocks"][0]
            if after[0].get("gid")!=1 or "G1266" not in str(after[1]):
                raise ValueError("Check the second drill party")
            more=[*req,flag("G1865")]
            nextband=event(107,[43,4,20,2],[page([act("second"),wait(1560),*after],more)])
            touch(nextband,2.1)
            e["#107#"]=nextband
            after[:]=[setv("G1865"),msg("(The second band is still blocking the road just east of here.)")]
            for j in range(2):
                figure(e,105+j,"EP412",22.5,9.5+j,req)
            req=[*req,flag("G1865",False)]
        for j in range(2):
            figure(e,101+i*2+j,"EP412",x,9.5+j,req)
        touch(a,2.1)
        c[:]=[act("bands" if i else "block"),wait(1630),*c]

def scene(e,n,fg,start,done,target,ids,pos,focus,description):
    a=e[f"#{n}#"]
    c=a["page"][0]["cmdblock"]
    if len(c)!=3 or c[1].get("gid")!=(8 if n==90 else 9) or not c[2]["cmdblocks"][0][-1]==setv(done):
        raise ValueError("Check the fire or tree battle")
    after=c[2]["cmdblocks"][0]
    loot=[act(focus),wait(4880 if n==90 else 2850),*after]
    e[f"#{target}#"]=event(target,pos,[page(loot,[flag(start),flag(fg),flag(done,False)])])
    after[:]=[setv(fg),msg(description)]
    a["reqs0"].append(flag(fg,False))
    for j,(mdl,x,z) in enumerate(ids):
        figure(e,target-2+j,mdl,x,z,a["reqs0"])
    first="read" if n==90 else "wolves"
    c[:]=[act(first),wait(1980),c[0],act("ambush" if n==90 else "chase"),wait(1100),*c[1:]]
    touch(a,2.5)

def night(cmds):
    # The lights first form at dusk. Once the fight has been won the
    # survivors wait for Shizue, even across a change of day.
    return [code("local h=::Rokugan.clock.hour(); W = h>=17.5 && h<22.;"),
            either([flag("W")],cmds,[choice("Wait until dusk.",
                [code("::Rokugan.waitForSceneHour(18.);"),*deepcopy(cmds)],"Come back later.")])]

def lights(e):
    a=e["#80#"]
    c=a["page"][0]["cmdblock"]
    if len(c)!=3 or c[1].get("gid")!=11: raise ValueError("Check the soldiers' lights")
    after=c[2]["cmdblocks"][0]
    active=a["reqs0"]
    dismiss=[*active,flag("G1813")]
    e["#84#"]=event(84,[68,4,26,2],[page([act("dismiss"),wait(3120),*after],dismiss)])
    after[:]=[setv("G1813"),msg("(Stand before the three remaining lights and give the order.)")]
    for j in range(6): figure(e,85+j,"EP438",31.5+j,13.5,active)
    a["reqs0"]=[*active,flag("G1813",False)]
    figure(e,91,"EP438",34,14.5,a["reqs0"])
    a["mdl"]={"r":[0,1.,0,1.,1.,1.]}
    a["page"][0]["trigger"]=2
    # Keep one copy of each speech and battle even though both time paths converge.
    c[:]=[code("local h=::Rokugan.clock.hour(); W = h>=17.5 && h<22.;"),
          either([flag("W",False)],[choice("Wait until dusk.",
              [code("::Rokugan.waitForSceneHour(18.); W=true;")],"Come back later.")]),
          either([flag("W")],[act("file"),wait(3190),*c])]

def town(e):
    first=e["#97#"]["page"]
    for i,key in ((1,"east"),(5,"list"),(9,"letter")):
        c=first[i]["cmdblock"]
        c[1:1]=[act(key),wait(1130)]
    # Let the hand-in key go before a page can offer another job. The
    # sergeant is both the recipient and the next quest giver.
    for i in (3,7):
        first[i]["cmdblock"].append(wait(270))
    for i,(n,intro,outro) in enumerate(((140,"press","duck"),(141,"helmet","returnSword"),(142,"pack","broom"))):
        ep=e[f"#{n}#"]
        pg=ep["page"]
        c=pg[1]["cmdblock"]
        if len(pg)!=5 or len(c)!=4: raise ValueError("Check Hiruto's requests")
        c[1:1]=[act(intro),wait(2100 if i!=1 else 890)]
        take=c[-1]["cmdblocks"][0]
        if take[1]!=setv("G1244",0): raise ValueError("Check quest tracking")
        take[1]=code(f'if(!::Rokugan.peopleTracked()) ::rpgvar["G1244"]=::rpgvar["G2513"] ? {306+i} : 0;')
        payment=pg[3]["cmdblock"]
        payment[:0]=[act(outro),wait(1860)]
        summary=payment.pop() if n==142 else None
        payment.append(either([flag("G1244",306+i)],[setv("G1244",0)]))
    # A legacy G2546 save has already seen the original line and earned
    # its reward. The optional visit is offered separately, never paid again.
    offer=[choice("Visit the three households.",night([setv("G1814",1),
         msg("(Visit the three incense bowls along the north side of the street. Return to the keeper afterwards.)")]),
         "Another time.")]
    payment.extend(deepcopy(offer))
    pg[4]["cmdblock"].extend([either([flag("G1814",0)],offer),wait(270)])
    pg.append(page([msg("(The incense bowls stand beside three doors on this street.)")],
                   [flag("G2546"),flag("G1814",0,">"),flag("G1814",8,"<")]))
    pg.append(page([summary,wait(270),setv("G1814",9)],[flag("G2546"),flag("G1814",8)]))
    for i,(x,model) in enumerate(((23.5,"EP1115"),(31.0,"EP1119"),(39.5,"EP1116"))):
        wanted=[flag("G2546"),flag("G1814",0,">"),flag("G1814",9,"<")]
        bit=1<<i
        todo=[act(f"light{i}"),wait(1890),code(f'::rpgvar["G1814"]+={bit};'),
              either([flag("G1814",8)],[msg("(All three households have lit their incense. Speak to the shrine keeper.)")])]
        visit=[code(f'W=((int(::rpgvar["G1814"])-1)&{bit})==0 && ::rpgvar["G1814"]<8;'),
               either([flag("W")],night(todo),[msg("(This household has already paid its respects.)")])]
        figure(e,144+i,model,x,11.,wanted)
        e[f"#{144+i}#"]["page"]=[page(visit)]

def apply(maps,gvars):
    for n,text in FLAGS.items():
        row=dict(type=1,defval=False,name="Lion road: "+text)
        if n==1814: row.update(type=2,defval=0)
        if gvars.setdefault(f"G{n}",row)!=row: raise ValueError(f"Occupied G{n}")
    ledge(maps["M250"]["event"])
    for mid in NEW:
        e=maps[mid]["event"]
        if any(f"#{n}#" in e for n in NEW[mid]):
            if not all(f"#{n}#" in e for n in EDITED[mid]) or not any("lionBeat" in str(e[f"#{n}#"]) for n in NEW[mid]):
                raise ValueError(f"Check staged road events in {mid}")
            continue
        if mid=="M241": town(e)
        if mid=="M251": lights(e)
        if mid=="M250":
            drill(e)
            scene(e,90,"G1811","G2538","G2539",110,[("EP412",26,12),("EP412",28,12)],
                  [54,4,24,2],"copy","(Check the records beside the fire, north of the road.)")
            scene(e,91,"G1812","G2541","G2542",113,[("EP440",59,11.5),("EP440",61,11.5)],
                  [120,4,25,2],"sword","(Reach for the wooden sword in the low branch north of the road.)")
