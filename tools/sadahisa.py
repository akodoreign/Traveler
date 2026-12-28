"""The scholars' house. Original speech comes from the generated Phoenix pages."""
from copy import deepcopy

from kudo_staging import actor, choice, code, either, event, flag, go, msg, page, setv, wait
from snow_window import MORNING

MID="M629"
TITLE="Honored Treaty City - The scholars' house"
TAG="sadahisa"
STEP="G1868"
DAWN="G1869"
OBJECTIVES=(
    "A cry from the scholars' house. Enter the cedar door west of the guest houses and check the writing desk.",
    "Lead Sadahisa's ghost to the south door of the scholars' house. Check the threshold.",
    "Search the loose plank along the trail of ink, east of the south door.",
    "Take the scroll from beneath the raised board and read it with Speak to the Soul.",
)
QUIET=[flag("G621",False),flag("G1730",False)]
FIRST=[flag("G617"),flag("G618",False),flag("G1730",False)]
BLESS=[flag("G618"),flag("G619",False)]
BOARD=[flag("G619"),flag("G620",False)]
GREET=[flag(DAWN,0,">"),flag("G620"),*QUIET]


def beat(key,ms):
    return [code(f'::Rokugan.scholarBeat("{key}");'),wait(ms)]


def mark(n,num):
    return [setv(STEP,n),dict(setv("G1227",num),desc="RT objective")]


def point(n,x,z,caption,reqs,action,half=.63):
    p=page([either(deepcopy(reqs),action)],deepcopy(reqs),1)
    p["searchtext"]=caption
    e=event(n,[x,2,z,2],[p])
    e.update(reqs0=deepcopy(reqs),memo=TAG,spawndist=5)
    e["mdl"]["r"]=[0,1.,0,half,1.,.65]
    return e


def study(base,body,wisp,bless,floor):
    house={k:deepcopy(v) for k,v in base.items() if k!="event"}
    house.update(name=TITLE,size=[36,64,32],bg=dict(tex="/resource/mapbg/M285.webp",type="tex"))
    house["camwork"].update(viewport=9.3,hpb=[0,35,0],yoffs=.66)
    e=house["event"]={k:deepcopy(v) for k,v in base["event"].items() if v.get("moveaction")=="rt_follow"}
    if any(f"#{n}#" in e for n in range(1,13)):
        raise ValueError("Check study follower slots")
    # The ordinary exit survives every interruption and old partial save.
    back=go("M285",37.5,12.87)
    guide=[*BLESS,flag(STEP,2)]
    leave=page([back],None,1)
    leave["searchtext"]="Return to the street"
    threshold=page([either(guide,[*beat("guide",1440),bless[2],*beat("pass",1620),
                        bless[3],*mark(0,421)],[back])],guide,1)
    threshold["searchtext"]="Lead Sadahisa to the threshold"
    e["#1#"]=event(1,[18,2,7.5,0],[leave,threshold])
    e["#1#"]["mdl"]["r"]=[0,1.,.22,1.17,1.,.69]
    e["#2#"]=actor(2,[16,2,21.95,2],"EP477",None)
    # The narrator describes the night the scroll vanished. Reaching the desk
    # after daybreak must not advance the clock to another night.
    e["#3#"]=point(3,16,19.87,"Examine the writing desk",FIRST+[flag(STEP,1)],[
        *beat("desk",1430),dict(body[4],rtKeepClock=True),*beat("hands",1640),
        *beat("keiki",1280),body[5],*beat("rise",1390),body[6],setv(STEP,0),*body[7:9]
    ],.99)
    e["#4#"]=actor(4,[20.36,2,20.25,2],"EP580",[flag("G618",False)])
    e["#4#"]["reqs0"]=[flag("G618",False)]
    ready=[*BLESS,flag(STEP,2,"!=")]
    # These optional companions show the route to the spirit. They are never
    # needed to approach the spirit, and do not take Haruki's action for him.
    for n,x,z,pid,key,label in [
            (5,16,19.87,"P102","discern","Writing desk"),
            (6,24,22.25,"P105","listen","Shelves")]:
        e[f"#{n}#"]=point(n,x,z,label,ready,[
            code(f'W = ::Rokugan.studyGuest("{pid}");'),
            either([flag("W")],[*beat(key,2010),*beat("trace",1770)],[
                *beat("trace",1570)])
        ],.94)
    wisp.update(pos=[11.75,2,19.92,2],reqs0=deepcopy(BLESS))
    e["#9#"]=wisp
    e["#10#"]=point(10,11.75,19.92,"Bless Sadahisa's spirit",ready,[
        *beat("bless",1310),bless[0],*beat("voice",1850),bless[1],
        *beat("beckon",1180),*mark(2,420)
    ],.81)
    pg=floor["page"][1]
    b=pg["cmdblock"]
    pg["cmdblock"]=[either(BOARD+[flag(STEP,3,"!=")],[
        *beat("board",1340),*beat("pry",1880),b[0],*mark(3,422)
    ])]
    pg["searchtext"]="Lift the loose board"
    read=page([either(BOARD+[flag(STEP,3)],[
        *beat("take",1880),b[1],*beat("read",1490),b[2],*beat("ink",1320),b[3],
        *beat("close",1490),setv(STEP,0),*b[4:]
    ])],BOARD+[flag(STEP,3)],1)
    read["searchtext"]="Read the hidden scroll"
    floor["page"].append(read)
    floor.update(pos=[25,2,13.24,2])
    floor["mdl"]["r"]=[0,1.,0,.98,1.,.62]
    e["#11#"]=floor
    for i in (1,2,4,9,11):
        e[f"#{i}#"].update(memo=TAG,spawndist=5)
    return house


def street(e,door):
    # The story is already in progress on saves made under the street-only
    # version. A prior blessing still permits the floor search.
    locked,_,quiet=door["page"]
    closed=locked["cmdblock"]
    enter=go(MID,9.,4.97)
    enter["dest"]["pos"][3]=3.1415927
    opened=page([code('W = ::Rokugan.studyOpen();'),either([flag("W")],[enter],deepcopy(closed))],QUIET,1)
    opened["searchtext"]="Scholars' house"
    quiet["reqs"]=[flag("G621")]
    door.update(pos=[75,4,29,2],page=[locked,opened,quiet],memo=TAG,spawndist=5)
    door["mdl"]["r"]=[0,1.,0,1.69,1.,.64]
    # Keep the physical latch distinct from the street Check. The old G618
    # save opens the same leaf via alternateOpen in the environment data.
    allowed=QUIET+[flag(STEP,1,">=")]
    latch=actor(204,[75,4,30,2],"CE000",allowed)
    latch.update(reqs0=allowed,memo=TAG,spawndist=5)
    e["#204#"]=latch
    a=page([either(GREET,[code("::Rokugan.studySunrise();"),wait(550),
                   *beat("host",1410),deepcopy(MORNING),setv(DAWN,0)])],GREET,6)
    e["#205#"]=event(205,[75,4,32,2],[page([],None,0),a])
    e["#205#"].update(memo=TAG,spawndist=5)
    maid=e["#12#"]["page"][1]
    maid["memo"]=TAG
    evening=[code("::Rokugan.studyEvening();"),wait(460),*beat("cry",2060),*mark(1,419)]
    maid["cmdblock"]=[either(FIRST+QUIET[:1]+[flag(STEP,0)],[
        code("W = ::Rokugan.studyLate() || ::rpgvar[\"G1869\"]>0;"),
        either([flag("W")],evening,[
            choice("Wait here until 10 pm.",deepcopy(evening),"Come back later.")])
    ],[msg("The scholars' house is west of the inn.")])]
    label=e["#8#"]["page"][1]
    part=label["cmdblock"]
    label["cmdblock"]=[*beat("label",1390),part[0],*beat("match",1610),*part[1:]]


def apply(maps,gvars):
    for key,name in ((STEP,"Scholars' house: cry (1), escort (2), floor open (3)"),
                     (DAWN,"Scholars' house: dawn due after the guest-house interruption")):
        row=dict(type=2,name=name,defval=0)
        if gvars.setdefault(key,row)!=row:
            raise ValueError("Occupied "+key)
    town=maps["M285"]["event"]
    current=maps.get(MID)
    if current and (current.get("name")!=TITLE or any(current["event"].get(f"#{i}#",{}).get("memo")!=TAG
                                                    for i in (1,2,3,4,5,6,9,10,11))):
        raise ValueError("Occupied "+MID)
    door=town["#10#"]
    if door.get("memo")==TAG:
        if not current or any(town.get(f"#{i}#",{}).get("memo")!=TAG for i in (204,205)):
            raise ValueError("Missing study or entrance")
        return
    maid=town["#12#"]["page"][1]
    c=maid["cmdblock"]
    # apply_dialog_fixes retires the generated first sentence. It is absent
    # from installed data. Accept a rebuild on either side of that pass.
    if c[0].get("text")=="Night falls over the treaty city.":c=c[1:]
    wisp=town["#9#"]
    floor=town["#11#"]
    bless=door["page"][1]["cmdblock"]
    label=town["#8#"]["page"][1]["cmdblock"]
    if (any(f"#{i}#" in town for i in (204,205)) or maid["reqs"]!=FIRST or
            wisp.get("mdlid")!="EP438" or len(c)!=10 or c[6]!=setv("G618") or c[8].get("rvar")!=74 or
            c[5].get("name")!="Asako Keiki" or len(bless)!=4 or bless[-1]!=setv("G619") or
            floor["page"][1]["reqs"]!=BOARD or len(floor["page"][1]["cmdblock"])!=7 or
            label[2]!=setv("G621") or label[-1].get("rvar")!=72):
        raise ValueError("Review the Treaty City historian")
    rebuilt=study(maps["M338"],c,wisp,bless,floor)
    if not current:
        maps[MID]=rebuilt
    del town["#9#"],town["#11#"]
    street(town,door)


def marker_rows(gates,beats):
    """Use the actual latch on old and new routes. The desk replaces the old
    automatic discovery but the *stay* is still due at the inn, then the maid.
    """
    before=[["G621","==",False],["G1730","==",False]]
    gates["M285>"+MID]=[before+[extra] for extra in (
        [STEP,">",0],["G618","==",True],["G619","==",True])]
    beats.append(["M285",43.5,14.,[["G618","==",False],["G617","==",True],
         ["G627","==",False],["G1730","==",False],["G617","==",True],["G1730","==",False]]])
    beats.append([MID,12.5,6.62,[["G620","==",False],["G619","==",True]]])
