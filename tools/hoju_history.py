"""Phoenix I. Copying the history, finding the letter, and coming home."""
from copy import deepcopy

from hoju_study import PHX, beat
from kudo_staging import code, flag, page, choice, msg, wait, setv, obj, event, either


OBJECTIVES=(
    "Sit at Hoju's desk tonight. You can wait there until dark.",
    "Answer the knock. The messenger is by the west door of the study.",
    "Say goodbye to Ashimita by the garden door before you leave Kamatori.",
)
NAMES=("Home after the binding","Knock at the study","Received Hoju's History")
EDITED={"M253":(5,7,8,9,100,101,102),"M281":(4,)}
LANDING=[9.5,None,7.25,0.]
HOME=[PHX,flag("G602"),flag("G603",False)]


def at_night(action,pond=False):
    # One copy of each performance, even if the player elects to wait.
    hour=18 if pond else 19
    dawn=1 if pond else 5
    caption="Wait by the pond until evening." if pond else "Wait at the desk until nightfall."
    return [code(f"local h=::Rokugan.clock.hour(); W=h>={hour}. || h<{dawn}.;"),
            either([flag("W",False)],[choice(caption,[
                code(f"::Rokugan.waitForSceneHour({hour}.); W=true;"),wait(630)],
                "Come back later.",[code("W=false;")])]),
            either([flag("W")],action)]


def study(e):
    # The garden exit faces the futon. While Ashimita is waiting the
    # same press must not examine the bedding before speaking to him.
    bed=e["#7#"]["page"]
    quiet=page([], [*HOME,flag("G1894")], 0)
    if quiet not in bed:
        if len(bed)!=4 or "A futon, rolled against the wall." not in str(bed[0]):
            raise ValueError("Review the futon at the study exit")
        bed.append(quiet)
    if "G1892" in str(e["#9#"]):
        if any(f"#{n}#" not in e for n in (100,101,102)):
            raise ValueError("Missing study actors")
        return
    if any(f"#{n}#" in e for n in (100,101,102)):
        raise ValueError("Study #100–102 already occupied")
    first=e["#5#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
    desk=e["#8#"]["page"]
    chest=desk[1]["cmdblock"]
    arrive=e["#9#"]["page"][1]
    old=arrive["cmdblock"][0]["cmdblocks"][0]
    if not (len(first)==17 and "Lamplight" in first[4]["text"] and len(chest)==14
            and chest[10]["text1"]=="Leave it." and chest[7]==setv("G1661")
            and len(old)==19 and old[0]==setv("G603") and old[4]["name"]=="Messenger"
            and old[6]["itemid"]=="I166" and old[10]["playerid"]=="P131"
            and old[15]==setv("G604") and old[17]["rvar"]==46 and len(desk)==5):
        raise ValueError("Check Phoenix dictation, chest and return pages")
    # Reuse the unabridged performances. Hold each action through its line.
    first[:]=[*first[:4],beat("copy"),wait(2420),*first[4:7],beat("tap"),wait(1420),
              *first[7:10],beat("other"),wait(1310),*first[10:]]
    take,leave=chest[10]["cmdblocks"]
    take[:]=[beat("pocket"),wait(1090),*take]
    leave[:]=[beat("leave"),wait(730),*leave]
    chest[:]=[beat("chest"),wait(1780),chest[0],beat("notes"),wait(790),*chest[1:9],
              beat("fold"),wait(710),*chest[9:11],beat("shut"),wait(720),*chest[11:]]

    # Rechecking before departure must respect a paper left in the box.
    original=desk[2]["cmdblock"]
    desk[2]["cmdblock"]=[either([flag("G587")],original,
        [beat("peek"),wait(825),msg("The folded paper still lies beneath the tea things."),
         beat("shut"),wait(720)])]

    # Give control back before Haruki sits or the knock is heard.
    home=[*HOME,flag("G1892",False)]
    arrive["reqs"]=home
    arrive["cmdblock"]=[either(home,[setv("G1892"),obj(366),old[1]])]
    note=old[2]
    actual,empty=note["cmdblocks"]
    actual[:]=[beat("unfold"),wait(1190),*actual[:5],beat("five"),wait(1620),actual[5]]
    empty[:]=[beat("five"),wait(1620),empty[0]]
    sitting=[beat("sit"),wait(930),note,beat("knock"),setv("G1893"),wait(1140),old[3],obj(367)]
    desk.extend([
        page(at_night(sitting),[*HOME,flag("G1892"),flag("G1893",False)]),
        page([msg("The messenger is waiting at the door.")],[*HOME,flag("G1893"),flag("G1894",False)]),
        page([msg("Ashimita is waiting by the garden door.")],[*HOME,flag("G1894")]),
        page([msg("Hoju's desk stands empty.")],[PHX,flag("G603")]),
    ])
    mail=[*HOME,flag("G1893"),flag("G1894",False)]
    report=[beat("receive"),wait(900),old[4],
            either([flag("G587")],[beat("sleeve"),wait(815),old[5]]),
            beat("history"),wait(1310),old[6],old[7],setv("G1894"),obj(368)]
    courier=event(100,[9,2,13,1],[page(report,mail)],"EP548")
    courier["reqs0"]=mail
    e["#100#"]=courier

    # A full party at the muster never recruited P131. In that case use
    # the original field actor. The active guest otherwise walks out himself.
    bye=[*HOME,flag("G1894")]
    shiba=event(101,[22,2,15,2],[page([],None,0)],"EP318")
    shiba["reqs0"]=[*bye,flag("G1351",False)]
    e["#101#"]=shiba
    recap=either([flag("G587")],[old[9]],[msg(
        "Haruki bound the Bloodspeaker in jade. Isawa Mieko will serve at his teacher's memorial court.")])
    exit_scene=[beat("farewell"),wait(930),old[11],beat("depart"),wait(1640),
                old[0],old[10],old[8],recap,*old[12:]]
    e["#102#"]=event(102,[22,2,15,2],[page(exit_scene,bye)])


def garden(e):
    ash=e["#4#"]
    rows=ash["page"][0]["cmdblock"]
    if "G587" in str(rows): return
    if len(rows)!=13 or "folded paper" not in rows[5]["text"] or rows[-1]!=setv("G1675"):
        raise ValueError("Check Ashimita's garden exchange")
    # A place beside the water, clear of the shrine and later Mieko.
    ash["pos"]=[39,4,11,2]
    rows[:]=at_night([beat("pond"),wait(1050),*rows[:4],beat("four"),wait(1100),rows[4],
                      either([flag("G587")],[beat("sleeve"),wait(815),*rows[5:9]]),
                      beat("listen"),wait(740),*rows[9:11],beat("two"),wait(660),*rows[11:]],True)


def retain(mid,fresh,previous):
    if not previous or mid not in EDITED: return
    for n in EDITED[mid]:
        key=f"#{n}#"
        if key not in previous["event"]: continue
        if n>=100 and key in fresh: raise ValueError("Check study actors after regeneration")
        fresh[key]=deepcopy(previous["event"][key])


def apply(maps,gvars):
    for n,text in enumerate(NAMES,1892):
        row=dict(type=1,defval=False,name="Hoju: "+text)
        if gvars.setdefault(f"G{n}",row)!=row: raise ValueError(f"Occupied: G{n}")
    if "M248" in maps:
        # The old arrival north of the portal took a player walking
        # toward the desk straight out to the garden on the first step.
        final=maps["M248"]["event"]["#5#"]["page"][1]["cmdblock"][0]["cmdblocks"][0][-1]
        dest=final.get("dest",{})
        if dest.get("mapid")!="M253" or dest.get("pos") not in ([13.5,None,9.5,0.],LANDING):
            raise ValueError("Review the transfer back from Hiruto's hall")
        dest["pos"]=LANDING[:]
    study(maps["M253"]["event"])
    garden(maps["M281"]["event"])
