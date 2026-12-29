"""From the last shrine to Mieko at the cliff, then the original dawn return."""
from copy import deepcopy
from kudo_staging import actor, code, either, event, flag, go, msg, obj, page, setv, wait

TAG = "torii_gift"
ECHO, SEEN = "G1866", "G1867"
OBJECTIVES = (
    "Take the east door of the last shrine. Follow the cliff east to Mieko at the red torii.",
    "Speak to Mieko beside the fallen book at the red torii. Return through the last shrine's east door.",
    "In Mieko's dream, visit either half of the estate or kneel by the boy on the bridge to wake. The gate lantern leads back to the shrine. Check Mieko there to return.",
)
OPEN = [flag("G694"), flag("G696",False)]
APPEAR = [flag("G705",False),flag("G1857",0)]
MARKER = """    if(pid=="P104" && !::rpgvar["G694"] && !::rpgvar["G696"]){
        if(cur=="M301" && ::rpgvar["G690"]) return ["M301",28.,8.5];
        if(cur=="M300" && ::rpgvar["G689"]) return ["M300",7.5,7.];
    }
    if(pid=="P104" && ::rpgvar["G694"] && !::rpgvar["G696"]){
        if(cur=="M300") return ["M300",12.,6.75];
        if("M302" in road.dist) return ["M302",28.,12.5];
    }"""
SITES={"M300": (2,3,5),"M301": (6,7),"M302": (2,3,4,79,80,81)}
LAND=[14.,None,11.,0.]


def beat(key,ms):
    return [code(f'::Rokugan.toriiBeat("{key}");'),wait(ms)]


def joining():
    # The two silhouettes draw together through a wash of early light.
    return [*beat("join",2180),dict(cmd="cmd_screenfxon",color=0xfff0cba0,num=1,sfxid="color0",time=1190),
            wait(1250),dict(cmd="cmd_screenfxoff",sfxbits=7,time=1100),wait(1840)]


def mark(n):
    return [obj(n),msg(OBJECTIVES[n-398])]


def gate(e,reqs):
    e["reqs0"]=deepcopy(reqs)
    for pg in e["page"]: pg["reqs"]=deepcopy(reqs)


def shrine(e):
    door=e["#2#"]
    if door.get("mdlid")!="CE000" or door["pos"]!=[23,2,16,1] or door["page"][0]["cmdblock"]:
        raise ValueError("Check the east wall of the last shrine")
    # Keep the return open after walking back through the coast tunnel.
    # The upper page also repairs old retreat saves with the old objective.
    notice=[*OPEN,flag(SEEN,False)]
    d=event(2,[24,2,13.5,1],[
        page([*beat("door",730),go("M302",14.,11.)],OPEN,1),
        page([setv(SEEN),either([flag("G695")],mark(399),mark(398))],notice,6)])
    d["reqs0"]=deepcopy(OPEN)
    d["mdl"]["r"]=[0,1.,0,.48,1.,.70]
    e["#2#"]=d
    body=e["#3#"]
    if body["mdlid"]!="EP582" or body["pos"]!=[15,2,16,0]: raise ValueError("Check the sleeping Mieko")
    asleep=[flag("G695",False),flag("G694",False),flag("G696",False)]
    gate(body,asleep)
    site=e["#5#"]
    wake=site["page"][1]
    travel=wake["cmdblock"][0]["cmdblocks"][0][-1]
    if wake["reqs"]!=[flag("G690",False),flag("G689")] or travel["dest"]["mapid"]!="M301":
        raise ValueError("Check the sleeping shrine")
    # Check beside Mieko after the player has had a chance to rest at #4.
    # Recover a save made between entering Dreamwalker and crossing over.
    wake["trigger"]=2
    wake["reqs"]+=asleep
    wake["cmdblock"][0]["reqs"]=deepcopy(wake["reqs"])
    site["page"].append(page([deepcopy(travel)],[flag("G690"),flag("G689"),*asleep],2))


def dream(e):
    child=e["#6#"]
    if child["mdlid"]!="EP204" or child["pos"][:3]!=[56,4,16]: raise ValueError("Check the boy on the bridge")
    # The dream's boy is not a second copy of party member P104.
    child["mdlid"]="EP333"
    child["pos"]=[56,4.19,18.2,3]
    gate(child,[flag("G694",False)])
    site=e["#7#"]
    if site["pos"][:3]!=[56,4,17]: raise ValueError("Check Dreamwalker")
    gate(site,[flag("G694",False)])
    # Both the old coast objective and the shrine objective can persist
    # on the bridge. Leave unrelated destinations alone.
    for n in (84,85):
        site["page"].append(page([obj(400)],[flag("G690"),flag("G694",False),flag("G696",False),flag("G1227",n)],6))
    cmds=site["page"][0]["cmdblock"]
    join=cmds[-1]["cmdblocks"][0]
    if join[-1]["dest"]["mapid"]!="M302" or join[4].get("lvar")!="G694":
        raise ValueError("Check the dream's third key")
    join[-1]["dest"]["pos"]=LAND.copy()
    join[-1:-1]=[setv(SEEN),obj(398)]
    join[:0]=beat("child",1260)
    join[5:5]=beat("release",830)


def cliff(e):
    for n in SITES["M302"][3:]:
        if f"#{n}#" in e: raise ValueError(f"Occupied cliff slot {n}")
    lady=e["#2#"]
    if lady["mdlid"]!="EP582" or lady["pos"]!=[56,4,16,2]: raise ValueError("Check Mieko's place")
    lady.update(pos=[56,4,25,3],spawndist=5)
    gate(lady,APPEAR)
    gentle=actor(79,[59,4,25,3],"EP582",[flag(ECHO)])
    gentle.update(reqs0=[flag(ECHO)],spawndist=5)
    e["#79#"]=gentle
    # A legacy scene latch without its corresponding victory is not a win.
    for n,guards,latch in [(80,[*OPEN,flag("G695",False),flag("G704")],"G704"),
                           (81,[*OPEN,flag("G695"),flag("G705")],"G705")]:
        fix=event(n,[29,4,22,2],[page([setv(latch,False)],guards,6)])
        fix["reqs0"]=deepcopy(guards)
        e[f"#{n}#"]=fix
    def talk(n,reqs):
        a=e[f"#{n}#"]
        p=a["page"][1]
        if p["trigger"]!=6 or p["cmdblock"][0]["reqs"]!=p["reqs"]:
            raise ValueError(f"Check cliff #{n}")
        a.update(pos=[56,4,25,2],reqs0=deepcopy(reqs))
        a["page"][0]["reqs"]=deepcopy(reqs)
        p["trigger"]=2
        p["reqs"]=deepcopy(reqs)
        outer=p["cmdblock"][0]
        outer["reqs"]=deepcopy(reqs)
        return outer["cmdblocks"][0]
    boss=talk(3,[flag("G704",False),flag("G694"),flag("G695",False),flag("G696",False)])
    if len(boss)!=8 or boss[0]["lvar"]!="G704" or boss[-1]["lvar"]!="G695": raise ValueError("Check the fight")
    boss[:]=[*beat("storm",910),*boss[1:4],*beat("spike",1010),boss[4],boss[5],
            *beat("challenge",680),boss[6],boss[0],boss[7],*beat("fall",1580),*mark(399)]
    speech=talk(4,[flag("G705",False),flag("G695"),flag("G696",False)])
    if (len(speech)!=16 or speech[0]["lvar"]!="G705" or speech[5]["lvar"]!="G696"
        or speech[-1]["dest"]["mapid"]!="M297" or speech[10]["cmd"]!="cmd_choices"):
        raise ValueError("Check the gift and both answers")
    for i,branch in enumerate(speech[3]["cmdblocks"]):
        if len(branch)!=6-2*i: raise ValueError("Check Mieko's reply")
        refusal=[] if i else [*beat("staff",2790),*branch[:2]]
        branch[:]=[*refusal,*beat("kneel",1090),branch[-4],branch[-3],
                   *beat("offer",980),branch[-2],setv(ECHO),*joining(),setv(ECHO,False),branch[-1]]
    speech[:]=[*beat("fallen",980),*speech[1:6],*beat("hands",1340),*speech[6:11],
              *beat("answer",720),*speech[11:-1],speech[0],speech[-1]]


def check(mid,e):
    for n in SITES[mid]:
        if e[f"#{n}#"].get("memo")!=TAG: raise ValueError(f"Missing {mid} cliff event {n}")


def retain(mid,fresh,previous):
    if mid not in SITES or not previous: return
    old=previous["event"]
    if old[f"#{SITES[mid][0]}#"].get("memo")!=TAG: return
    check(mid,old)
    originals={"M300":["CE000","EP582","CE000"],"M301":["EP204","CE000"],"M302":["EP582","CE000","CE000"]}
    for i,n in enumerate(SITES[mid]):
        k=f"#{n}#"
        expected=originals[mid]
        if (i<len(expected) and fresh[k].get("mdlid")!=expected[i]) or (i>=len(expected) and k in fresh):
            raise ValueError("Check regenerated "+mid+" "+k)
        fresh[k]=deepcopy(old[k])


def apply(maps,gvars):
    for k,label in [(ECHO,"Howl: gentle half present"),(SEEN,"Howl: cliff directions")]:
        row=dict(type=1,name=label,defval=False)
        if gvars.setdefault(k,row)!=row: raise ValueError("Occupied "+k)
    for mid,fn in (("M300",shrine),("M301",dream),("M302",cliff)):
        e=maps[mid]["event"]
        if e[f"#{SITES[mid][0]}#"].get("memo")!=TAG:
            fn(e)
            for n in SITES[mid]: e[f"#{n}#"]["memo"]=TAG
        check(mid,e)
