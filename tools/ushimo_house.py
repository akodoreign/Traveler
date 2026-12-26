"""Dragon S03. The medicine, bedside vigil and Ushimo's offer."""
from copy import deepcopy

from egg_altar import prop
from kudo_staging import choice, code, either, flag, go, msg, obj, page, setv, wait
from ushimo_motion import write_props

OBJECTIVES = (
    "Speak to Seppun Ushimo beside Tsuhime's bed.",
    "Examine the medicine jar on the low table beside the bed.",
    "Bring the jar to Ushimo and show him how to measure the medicine.",
    "Stay with Tsuhime at her bedside until she falls asleep.",
    "Speak quietly to Ushimo before leaving the house.",
)
FLAGS = ("Saw Tsuhime", "Offered to help", "Inspected the jar", "Showed Ushimo the dose", "Tsuhime asleep")
OPEN = [flag("G775",False)]
WAITING = [flag("G775"),flag("G773"),flag("G1354",False),flag("G784",False)]


def beat(key, ms):
    return [code(f'::Rokugan.ushimoBeat("{key}");'), wait(ms)]


def retain(fresh, previous):
    if not previous:
        return
    # Keep the installed party-presence guards, objective and dialogue tags
    # through a parent-map regeneration.
    old=previous["event"]
    ids=[3,4,5]
    if "G1860" in str(old["#5#"]):
        ids += [80,81]
    for n in ids:
        key=f"#{n}#"
        if n>=80 and key in fresh:
            raise ValueError(f"M327 slot collision {n}")
        fresh[key]=deepcopy(old[key])


def apply(maps, gvars):
    for n,label in enumerate(FLAGS,1860):
        row=dict(type=1,defval=False,name="Ushimo's house: "+label)
        if gvars.setdefault(f"G{n}",row)!=row:
            raise ValueError(f"Check sickbed variable {n}")
    e=maps["M327"]["event"]
    start=e["#5#"]
    if "G1860" in str(start):
        for n,k in [(3,"G1864"),(4,"G1354"),(80,"G1862"),(81,"P134")]:
            if k not in str(e.get(f"#{n}#")):
                raise ValueError(f"Missing M327 #{n}")
        return
    old=start["page"][1]["cmdblock"][0]["cmdblocks"][0]
    if len(old)!=10 or old[0]!=setv("G775") or old[7]!=old[0] or old[9].get("rvar")!=99:
        raise ValueError("Check the S03 handoff and painter objective")
    pick=old[6]
    help_,refusal=pick["cmdblocks"]
    if (help_[0]!=setv("G773") or help_[3].get("lvar")!="G748" or help_[8].get("playerid")!="P134"
            or help_[10]!=setv("G793") or len(help_)!=12 or len(refusal)!=1):
        raise ValueError("Check History, party and refusal branches")
    # The autorun introduces the room. The actual road-opening switch
    # belongs only at the ends of the two branches.
    intro=OPEN+[flag("G1860",False)]
    start["page"][1]=page([*beat("enter",1440),old[1],setv("G1860"),obj(348)],intro,6)
    case=OPEN+[flag("G1860"),flag("G1861",False)]
    jar=OPEN+[flag("G1861"),flag("G1862",False)]
    show=OPEN+[flag("G1862"),flag("G1863",False)]
    stay=OPEN+[flag("G1863"),flag("G1864",False)]
    finish=OPEN+[flag("G1864")]
    pick["cmdblocks"]=[
        [*beat("turn",710),help_[0],setv("G1861"),obj(349)],
        [*beat("bow",1660),refusal[0],*beat("leave",1770),*old[7:],go("M323",27,10)]]
    # Keep the level sync, presence flag and original join message with
    # the real recruitment. A full party can come back after making room.
    check=code('W=!!::rpgstat.members.find(@(p) p && p.dataid=="P134");')
    join=[check,either([flag("W")],[help_[10]],[
        code('W=::Rokugan.partyCount()<::Rokugan.partyCap();'),
        either([flag("W")],[*beat("rise",1280),*help_[8:]],
               [msg("(The party is full. Return to Ushimo when you have room.)")])])]
    # Never use the paid visit a second time to recover a companion.
    # The old game could set G793 even if the party was full. Actual
    # membership (G1354) controls the local model and the new offer.
    man=e["#4#"]
    man["pos"]=[19,2,15,2]
    visible=[flag("G1354",False),flag("G784",False)]
    man["reqs0"]=visible
    man["page"]=[page([],visible,0)]
    # The talk point remains available with Ushimo in the travelling
    # party. In that case the visible speaker is the party member.
    speaker=prop(e,81,[19,2,15,2],"CE000",None)
    speaker["page"]=[
        page([*beat("listen",1090),*old[2:6],pick],case),
        page([*beat("measure",1370),*beat("show",1640),*beat("sip",1840),help_[1],
              setv("G1863"),obj(351)],show),
        page([*beat("quiet",1180),*help_[2:8],*join,*old[7:]],finish),
        page([choice("Ask Ushimo to join you.",deepcopy(join))],WAITING)]
    table=prop(e,80,[12,2,18,2],"CE000",jar)
    table["page"]=[page([*beat("take",1210),*beat("sniff",1420),*beat("count",2380),
                         setv("G1862"),obj(350)],jar)]
    patient=e["#3#"]
    patient["page"].append(page([choice("Stay by her side until she sleeps.",[
        *beat("vigil",1830),
        code('local c=::Rokugan.clock; c.setTotal(c.total()+1./3.); c.check();'),
        *beat("sleep",1840),setv("G1864"),obj(352)],"Come back later.")],stay))
