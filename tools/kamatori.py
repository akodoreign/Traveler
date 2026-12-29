"""The three Kamatori commissions. Preserve the original encounters and payments."""
from copy import deepcopy

from kudo_staging import code,flag,page,wait,setv,event,either,msg,choice
from lion_road import figure,neighbor,touch

MARKET={141:("EP698",26),142:("EP390",33),143:("EP1119",23)}
FLAGS={1781:"Wolves driven off",1782:"Ambush beaten",1783:"Jar recovered",
       1784:"Minute the dose is due",1785:"Bandit has taken his dose",
       1786:"Cold fires beaten",1787:"Sat at Granny Ume's table"}
NEW={"M251":tuple(range(92,108)),"M252":(161,)}
EDITED={"M251":(81,82,83)+NEW["M251"],"M252":tuple(MARKET)+NEW["M252"]}

def act(key):
    return code(f'::Rokugan.kamatoriBeat("{key}");')

def keeper(n,a):
    return (a.get("memo")=="people" and a.get("mdlid")==MARKET[n][0] and
            a.get("reqs0")==[flag("G604")] and len(a.get("page",[]))>=5 and
            flag(f"G{2547+3*(n-141)}",False) in (a["page"][1]["reqs"] or []))

def complete(mid,e):
    staged=any("kamatoriBeat" in str(e.get(f"#{n}#")) for n in EDITED[mid][:3])
    if not staged and not any(f"#{n}#" in e for n in NEW[mid]): return False
    models={92:"EP440",93:"EP440",95:"EP400",96:"EP440",161:"EP438"}
    for n in EDITED[mid]:
        a=e.get(f"#{n}#",{})
        if n in MARKET:
            ok=keeper(n,a) and "kamatoriBeat" in str(a) and a.get("pos")==[2*MARKET[n][1],4,8,2]
        elif n in (81,82,83):
            ok=neighbor(mid,n,a) and "kamatoriBeat" in str(a)
        else:
            model=models.get(n,"EP438" if n>=100 else "CE000")
            ok=a.get("mdlid")==model and a.get("name")=="*custom-%d"%n
            if model=="CE000": ok=ok and "kamatoriBeat" in str(a)
        if not ok: raise ValueError(f"Check staged Kamatori events in {mid} #{n}#")
    return True

def retain(mid,fresh,previous):
    if mid not in NEW or previous is None: return
    old=previous["event"]
    complete(mid,old)
    # lion_road.retain has already checked the identities and restored 81-83.
    for n in (EDITED[mid] if mid=="M252" else NEW[mid]):
        k=f"#{n}#"
        if k in fresh: raise ValueError(f"Occupied {mid} {k}")
        if n in MARKET and (k not in old or not keeper(n,old[k])):
            raise ValueError(f"Check Kamatori resident {mid} {k}")
        if k in old: fresh[k]=deepcopy(old[k])

def window(start,end,when,label,actions):
    # Only the explicit wait changes time. Do not fork or re-record the speech.
    return [code(f"local h=::Rokugan.clock.hour(); W=h>={start} && h<{end};"),
            either([flag("W",False)],[choice(label,[
                code(f"::Rokugan.waitForSceneHour({when}); W=true;")],"Come back later.")]),
            either([flag("W")],actions),wait(320)]

def market(e):
    for i,(n,(_,x)) in enumerate(MARKET.items()):
        a=e[f"#{n}#"]
        if not keeper(n,a): raise ValueError(f"Check Kamatori requester {n}")
        a["pos"]=[x*2,4,8,2]
        pg=a["page"]
        ask,pay,repeat=[pg[p]["cmdblock"] for p in (1,3,4)]
        take=ask[-1]["cmdblocks"][0]
        if take[1]!=setv("G1244",0) or pay[1]!=setv(f"G{2549+3*i}"):
            raise ValueError("Check Kamatori tracking and hand-in")
        # The fight can lift the party past the level gate before the
        # post-battle action. Keep this job active across that transition.
        take[1]=code('if(!::Rokugan.peopleTracked()) ::rpgvar["G1244"]=%d;'%(309+i))
        pay.insert(2,code('if(::rpgvar["G1244"]==%d) ::rpgvar["G1244"]=0;'%(309+i)))
        ask[1:1]=[act(("leaf","eleven","lamps")[i]),wait((2810,3540,1760)[i])]
        if i==2:
            ask[1:]=window(11.5,13.,12.,"Wait until noon.",ask[1:])
            repeat.extend(window(17.,22.,18.,"Wait for the evening visitor.",[act("visit"),wait(3670)]))
        ask.append(wait(320))
        pay[0:0]=[act(("taste","jar","dark")[i]),wait((3820,2010,1840)[i])]
        if i==1:
            meal=choice("Sit down with Granny Ume.",[act("meal"),wait(3120),setv("G1787")],"Another time.")
            pay.append(meal)
            repeat.extend([either([flag("G1787",False)],[deepcopy(meal)]),wait(350)])
        pay.append(wait(350))
    figure(e,161,"EP438",22.,4.,[flag("G2555")])

def road(e):
    for i,(n,won,key,gid,helptext) in enumerate((
        (81,"G1781","sleep",8,"(Kneel by the tea bush between the two rows.)"),
        (82,"G1782","sick",13,"(Recover the medicine jar beside the rock to the east.)"),
        (83,"G1786","cold",2,"(Gather the small lights at the edge of the grass.)"))):
        a=e[f"#{n}#"]
        c=a["page"][0]["cmdblock"]
        if not neighbor("M251",n,a) or len(c)!=3 or c[1].get("gid")!=gid:
            raise ValueError("Check the Kamatori battles")
        after=c[2]["cmdblocks"][0]
        if after[-1]!=setv(f"G{2548+i*3}"): raise ValueError("Check Kamatori victory flags")
        active=a["reqs0"]
        before=[*active,flag(won,False)]
        post=[*active,flag(won)]
        touch(a,2.6)
        a["page"].append(page([],[flag(won)],0))
        a.pop("rt_glint",None)
        c[:]=[act(key),wait((1480,1840,2840)[i]),c[0],
              act(("rise","flank","rush")[i]),wait(1490),*c[1:]]
        if not i:
            for j in range(2): figure(e,92+j,"EP440",58.+2*j,13.,before)
            e["#94#"]=event(94,[118,4,27,2],[page([act("pray"),wait(2980),*after],post)])
        elif i==1:
            figure(e,95,"EP400",41.,13.,active)
            figure(e,96,"EP440",43.,13.,before)
            e["#97#"]=event(97,[86,4,27,2],[page([act("lift"),wait(2130),setv("G1783"),
                msg("(Leave a pinch beside the sick man, just west of the rock.)")],[*post,flag("G1783",False)])])
            e["#98#"]=event(98,[82,4,25,2],[page([act("pinch"),wait(2530),
                code('::rpgvar["G1784"]=int(::Rokugan.clock.total()*60.+.99999)+60;'),*after,wait(480)],
                [*post,flag("G1783")])])
            due=[flag("G2551"),flag("G1784",0,">"),flag("G1785",False)]
            # The bandit still gets his dose if Haruki comes back much later.
            # Watching is optional and never holds up Granny Ume's reward.
            a95=e["#95#"]
            a95["reqs0"]=[flag("G2550"),flag("G1785",False)]
            a95["page"][0]["reqs"]=active
            a95["page"].append(page([code('W=::Rokugan.doseDue(false);'),
                either([flag("W",False)],[choice("Wait for the dose to take effect.",
                    [code("W=::Rokugan.doseDue(true);")],"Leave him to rest.")]),
                either([flag("W")],[act("recover"),wait(3330),setv("G1785")]),wait(300)],due))
        else:
            for j in range(2): figure(e,100+j,"EP438",24.+2*j,13.,before)
            for j in range(6): figure(e,102+j,"EP438",23.5+.5*j,13.5,active)
            e["#99#"]=event(99,[50,4,27,2],[page([act("home"),wait(4110),*after],post)])
        after[:]=[setv(won),msg(helptext),wait(360)]

def apply(maps,gvars):
    for n,text in FLAGS.items():
        row=dict(type=1,defval=False,name="Kamatori: "+text)
        if n==1784: row.update(type=2,defval=0)
        if gvars.setdefault(f"G{n}",row)!=row: raise ValueError(f"Occupied G{n}")
    for mid,build in (("M251",road),("M252",market)):
        e=maps[mid]["event"]
        if not complete(mid,e):
            build(e)
            complete(mid,e)
