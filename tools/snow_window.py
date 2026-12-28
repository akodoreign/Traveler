"""The first snow garden visit. E05 and its side gate are a later, independent trip."""
from copy import deepcopy
from kudo_staging import actor, code, either, event, flag, msg, page, setv, wait

TAG = "snow_window"
STEP = "G1768"
BOOKED = "G1769"
START = [flag("G622",False),flag("G621"),flag("G1730",False)]
MORNING = msg("Good morning! Safe travels - and do come back.")
OBJECTIVES = (
    "In the snow garden, speak to Mieko beside the red camellia at the pond.",
    "Go back to the guest house in the north of the snow garden. Tell Keiki what you saw.",
    "Keep Mieko's secret. Return to the guest-house window in the north of the snow garden.",
)


def mark(n):
    return [setv(STEP,n),dict(setv("G1227",415+n),desc="RT objective")]


def step(n,op="=="):
    return [*deepcopy(START),flag(STEP,n,op)]


def beat(name,time):
    return [code(f'::Rokugan.snowBeat("{name}");'),wait(time)]


def deferred():
    return [code("W = ::Rokugan.snowBooking();"),either([flag("W")],[setv(BOOKED)],[deepcopy(MORNING)])]


def restore_hotel(stay):
    # gen_data can start from a previously generated service. Its English
    # table still addresses the original greeting at position 15.
    if stay[-4:-2]==deferred():
        stay[-4:-2]=[deepcopy(MORNING)]


def hotel(stay):
    # X014 restores active and reserve parties in the normal way. Only the
    # story stay at Treaty City defers the host's farewell until after dawn.
    if stay[-4:-2]==deferred():
        return
    if stay[-3]!=MORNING or stay[-1].get("code")!="::Rokugan.innRestQuest();":
        raise ValueError("Check the shared inn greeting")
    stay[-3:-2]=deferred()


def approach(maid):
    p = maid["page"][2]
    if p["reqs"]!=[START[1],START[0],START[2]]:
        raise ValueError("Check the guest houses at midnight")
    body=p["cmdblock"]
    if body[-1].get("dest",{}).get("mapid")!="M286":
        raise ValueError("Check the door to the garden")
    if body[0].get("reqs")==[flag(STEP,0)]:
        return
    if body[0].get("text")!="Haruki can't sleep. Midnight.":
        raise ValueError("Check Haruki's first night")
    body[0]=either([flag(STEP,0)],[body[0]])


def installed(e):
    if e["#3#"].get("memo")!=TAG:
        return False
    if (e["#2#"]["mdlid"]!="EP582" or e["#2#"]["reqs0"]!=step(2,"<") or
        e["#3#"]["page"][1]["reqs"]!=step(1) or e["#3#"]["page"][1]["trigger"]!=1 or
        e["#81#"]["page"][1]["reqs"]!=step(0) or e["#79#"]["page"][0]["reqs"]!=step(2,">=") or
        e["#80#"]["mdlid"]!="EP580" or e["#80#"]["reqs0"]!=step(2)):
        raise ValueError("Check the window, Mieko and Keiki")
    return True


def apply(maps,gvars):
    for key,row in [(STEP,dict(type=2,name="Snow garden: at the window (1), tell Keiki (2), keep quiet (3)",defval=0)),
                    (BOOKED,dict(type=1,name="Snow garden: inn farewell due after the visit",defval=False))]:
        if gvars.setdefault(key,row)!=row:
            raise ValueError("Occupied "+key)
    approach(maps["M285"]["event"]["#12#"])
    e=maps["M286"]["event"]
    if installed(e):
        return
    part,old=e["#2#"],e["#3#"]
    pg=old["page"][1]
    once=pg["cmdblock"][0]
    if (any(f"#{n}#" in e for n in (79,80,81)) or pg["reqs"]!=START or once["reqs"]!=START[:2]
            or part["mdlid"]!="EP582" or part["pos"]!=[46,4,14,2] or old["pos"]!=[46,4,17,2]):
        raise ValueError("Check the snow garden approach")
    c=once["cmdblocks"][0]
    if (len(c)!=17 or [x.get("name") for x in c[:7]]!=["","","Mieko (???)","Isawa Haruki",
            "Mieko (???)","","Isawa Mieko"] or c[7:9]!=[setv("G622"),setv("G639")] or
            c[9].get("text0")!="Tell Keiki." or c[9].get("text1")!="Say nothing." or
            c[-1].get("dest",{}).get("mapid")!="M285"):
        raise ValueError("Check the midnight replies")
    tell,keep=c[9]["cmdblocks"]
    if (tell[0]!=setv("G623") or tell[1].get("name")!="Asako Keiki" or len(keep)!=1):
        raise ValueError("Check both reports")
    obj=dict(setv("G1227",76),desc="RT objective")
    if c[11]!=obj:raise ValueError("Check the ascent")
    # Keep Mieko's three recordings and the exact decision on #3 p1.
    # Keep the automatic event behind the wall, off Keiki’s approach and sightline.
    introduction=event(81,[41,4,31,2],[deepcopy(old["page"][0]),page([
        either(step(0),[wait(645),*beat("window",1570),c[0],*beat("pond",2010),*beat("out",1780),*mark(1)])
    ],step(0),6)])
    introduction.update(memo=TAG,spawndist=5)
    e["#81#"]=introduction
    part.update(reqs0=step(2,"<"),spawndist=5)
    pg.update(trigger=1,reqs=step(1),searchtext="Mieko")
    old.update(memo=TAG,spawndist=5)
    old["mdl"]["r"]=[0,1.,0,.59,1.,.53]
    choice=deepcopy(c[9])
    choice["cmdblocks"]=[mark(2),mark(3)]
    once["cmdblocks"][0]=[*beat("turn",1510),c[1],*beat("glass",1210),c[2],
        *beat("shock",1050),c[3],*beat("toy",1050),c[4],
        *beat("blink",1840),c[5],*beat("cold",940),c[6],*beat("home",3620),choice]
    # Do not flag G622 before a walk back or the torii opens prematurely.
    # Both branches converge on this one write, including a save mid-walk.
    finish=[*beat("porch",1030),either([flag(STEP,2)],[*beat("tell",1120),*tell],
            [*beat("quiet",1320),*keep]),*beat("dawn",1210),c[10],c[11],
            either([flag(BOOKED)],[*beat("host",1150),deepcopy(MORNING)]),
            c[7],c[8],setv(STEP,0),setv(BOOKED,False),*c[12:]]
    door=event(79,[40,4,26.0,2],[page([either(step(2,">="),finish)],step(2,">="),2)])
    door["page"][0]["searchtext"]="Guest house"
    door["mdl"]["r"]=[0,1.,0,1.,1.,.93]
    door.update(reqs0=step(2,">="),memo=TAG,spawndist=5)
    e["#79#"]=door
    e["#80#"]=actor(80,[40,4,27.3,2],"EP580",step(2))
    e["#80#"].update(memo=TAG,reqs0=step(2),spawndist=5)
    assert installed(e)