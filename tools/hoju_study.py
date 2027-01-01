"""Phoenix I. Hoju's last night, silent garden and morning muster."""
from copy import deepcopy
from kudo_staging import code, flag, page, choice, msg, wait, setv, obj, event, either

OBJECTIVES=(
    "Go to bed at the futon when you are ready. You can still visit the inner garden.",
    "Help Hoju at the desk. Try Path to Inner Peace.",
    "Go through the east door of the study and Commune at the inner garden shrine.",
    "Keep vigil at the inner garden shrine until morning.",
    "Speak to Kamasari by the horses, east of the study steps.",
    "Meet Shiba Ashimita on the road below the horses.",
)
NAMES=("Laid out the futon","Heard Hoju's cry","Tried Path to Inner Peace",
       "Heard the silence","Dawn after the vigil (absolute hour)","Kamasari's order")
PHX=flag("G585")
NIGHT=[PHX,flag("G586"),flag("G590",False)]
MUSTER=[PHX,flag("G590"),flag("G591",False)]
EDITED={"M253":(7,8),"M281":(2,), "M252":(13,14,15,16,17,18,22,23,160)}


def beat(key):
    return code(f'::Rokugan.hojuBeat("{key}");')


def study(maps):
    room=maps["M253"]["event"]
    garden=maps["M281"]["event"]
    bed=room["#7#"]["page"]
    shrine=garden["#2#"]["page"]
    if "G1886" in str(bed):
        if "G1889" not in str(shrine): raise ValueError("Restore M281 garden with M253")
        return
    if "G1889" in str(shrine) or len(bed)!=2 or len(shrine)!=5:
        raise ValueError("Check Phoenix Ch1 study and garden pages")
    layout,offer=bed[1]["cmdblock"]
    whole=offer["cmdblocks"][0]
    if (len(whole)!=21 or whole[4]!=setv("G590") or whole[13]!=setv("G588")
            or whole[-1]["dest"]["mapid"]!="M252" or "The garden." not in whole[8]["text"]):
        raise ValueError("Review S02 and its morning handoff")
    # Keep the original two options. The futon stays unfurled if Haruki
    # postpones sleep. The first fade formerly masked the whole death scene.
    wake=[beat("sleep"),wait(2450),code("::Rokugan.hojuNight();"),
          beat("break"),wait(910),setv("G1887"),wait(740),beat("rush"),wait(980),
          whole[5],whole[6],obj(361)]
    offer["cmdblocks"][0]=wake
    bed[1:]=[
        page([beat("roll"),wait(1640),setv("G1886"),obj(360),layout,offer],
             [*NIGHT,flag("G1886",False)],2),
        page([deepcopy(offer)],[*NIGHT,flag("G1886"),flag("G1887",False)],2),
        page([msg("Haruki's futon lies empty.")],[*NIGHT,flag("G1887")],2)]
    # The desk keeps its Lion and later chest pages. The manual step is
    # reachable again after either exit or a load before the spell.
    desk=room["#8#"]["page"]
    desk.extend([page([beat("heal"),wait(2120),whole[7],wait(650),setv("G1888"),obj(362)],
                      [*NIGHT,flag("G1887"),flag("G1888",False)],2),
                 page([msg("Hoju still holds the brush.")],[*NIGHT,flag("G1888")],2)])
    # The inner garden kami complained about the cook at this exact shrine.
    # Never repeat their salt greeting between the scream and the vigil.
    # Show dawn at the garden before the stock transfer fade.
    whole[15]["rtKeepClock"]=True  # The default Morning cue otherwise advances to 08:18, even tomorrow.
    morning=[beat("vigil"),wait(1370),code("::Rokugan.hojuMorning();"),
                 wait(670),whole[15],*whole[16:20],
                 whole[4],obj(364),whole[-1]]
    stay=choice("Keep vigil until morning.",morning)
    prayer=[beat("stumble"),wait(1060),whole[8],beat("pray"),wait(1010),whole[9],
            wait(1690),whole[10],whole[11],beat("count"),wait(2630),whole[12],
            whole[13],whole[14],setv("G1889"),obj(363),stay]
    shrine.extend([
        page([msg("The study. Sensei needs me.")],[*NIGHT,flag("G1887"),flag("G1888",False)]),
        page(prayer,[*NIGHT,flag("G1888"),flag("G1889",False)]),
        page([deepcopy(stay)],[*NIGHT,flag("G1889")])])


def shrine_access(e):
    # RPGEvent.selectPage reads only this page's conditions. A later page
    # cannot inherit reqs0, even at the identical Check on the Lion road.
    after, before = e["#23#"]["page"]
    early = [flag("G590",False),flag("G1888",False)]
    scoped = [flag("G585"),flag("G484",False),*early]
    if (after.get("reqs") or e["#23#"]["reqs0"]) != scoped[:2] or before["reqs"] not in (early,scoped):
        raise ValueError("Check the two Kamatori shrine pages")
    before["reqs"] = scoped


def muster(maps):
    e=maps["M252"]["event"]
    gate=e["#18#"]
    if "G1891" in str(gate):
        if "G1891" not in str(e.get("#160#")): raise ValueError("Missing Ashimita handoff")
        shrine_access(e)
        return
    if "#160#" in e: raise ValueError("M252 #160 occupied")
    lines=gate["page"][1]["cmdblock"][0]["cmdblocks"][0]
    if (lines[0]!=setv("G591") or "Phoenix riders muster" not in lines[1]["text"]
            or "falls in beside" not in lines[8]["text"] or "raises his hands" not in lines[15]["text"]
            or "P131" not in str(lines[21:]) or lines[-1].get("rvar")!=44
            or lines[-3]!=setv("G591")):
        raise ValueError("Review S03 and the P131 join")
    # Stand on the paved court, clear of the existing shrine roof and the
    # study steps. Dismiss the contingent only on the actual join branch.
    for i,x,z in [(13,109,29),(14,112,29),(15,106,29),(16,105,32),(17,116,32)]:
        actor=e[f"#{i}#"]
        actor["pos"]=[x,4,z,2]
        actor["reqs0"].append(flag("G590"))
    gate["pos"]=[109,4,29,2]
    gate["mdl"]["r"]=[0,1.,0,.87,1.,.67]
    gate["page"]=[page([beat("muster"),wait(600),*lines[1:8],
        beat("road"),wait(1440),setv("G1891"),obj(365)],
        [*MUSTER,flag("G1891",False)])]
    meet=[beat("meet"),wait(1030),*lines[8:15],beat("quiet"),wait(1160),lines[15],
          wait(600),*lines[16:20],beat("laugh"),wait(840),*lines[20:]]
    e["#160#"]=event(160,[106,4,25,2],[page(meet,[*MUSTER,flag("G1891")])])
    # The public shrine once told Haruki that his living teacher had died.
    # Its Lion and post-binding variants are separate events (#12 and #24).
    e["#23#"]["pos"]=list(e["#24#"]["pos"])
    e["#23#"]["page"].append(page([msg("Kamatori's shrine.")],
        [flag("G590",False),flag("G1888",False)]))
    shrine_access(e)
    nun=e["#22#"]["page"][0]["cmdblock"][1]["cmdblocks"][0]
    if "walks with him" not in nun[2]["text"]: raise ValueError("Check the blessing")
    nun[2:2]=[beat("bless"),wait(2040)]


def retain(mid,fresh,previous):
    if not previous or mid not in EDITED: return
    for n in EDITED[mid]:
        k=f"#{n}#"
        if k not in previous["event"]: continue
        if n==160 and k in fresh: raise ValueError("Check M252 #160 after generation")
        fresh[k]=deepcopy(previous["event"][k])


def apply(maps,gvars):
    for n,label in enumerate(NAMES,1886):
        numeric=n==1890
        row=dict(type=2 if numeric else 1,defval=0 if numeric else False,name="Hoju: "+label)
        if gvars.setdefault(f"G{n}",row)!=row: raise ValueError(f"Occupied: G{n}")
    study(maps)
    muster(maps)
    # Ashimita has a separate party check. An explicit page condition
    # replaces the event's fallback, so include the morning call there too.
    shiba = maps["M252"]["event"]["#15#"]
    page, = shiba["page"]
    if page.get("reqs") is not None and flag("G590") not in page["reqs"]:
        page["reqs"].append(flag("G590"))
