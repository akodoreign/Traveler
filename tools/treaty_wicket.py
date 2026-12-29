"""An independent way into the snow garden for the Council investigation."""
from copy import deepcopy
from kudo_staging import event, flag, go, msg, page

OPEN = [flag("G1730"),flag("G1732",False)]
TAG = "treaty_wicket"


def gate():
    shut = page([msg("The snow garden is closed.")],None,1)
    shut.update(searchtext="Snow garden")
    through = page([go("M286",11.,9.5)],deepcopy(OPEN),1)
    through.update(searchtext="Enter the snow garden")
    obj = event(203,[84,4,29.5,2],[shut,through])
    obj.update(memo=TAG,spawndist=5)
    obj["mdl"]["r"]=[0,1.,0,.48,1.,.53]
    return obj


def guest_house(rows):
    # An active page can wake an actor hidden by reqs0. Older investigation
    # saves can still have G621 without G622, or an unfinished nightfall.
    maid=rows["#12#"]
    if (maid.get("mdlid")!="EP619" or len(maid["page"])!=4 or
            flag("G1730",False) not in (maid.get("reqs0") or [])):
        raise ValueError("Review the midnight guest-house attendant")
    for pg,(started,done) in zip(maid["page"][1:],[("G617","G618"),("G621","G622"),("G624","G627")]):
        required=[flag(started),flag(done,False)]
        guarded=required+[flag("G1730",False)]
        if pg.get("reqs") not in (required,guarded):
            raise ValueError("Unexpected guest-house condition for "+started)
        pg["reqs"]=guarded


def city(rows):
    guest_house(rows)
    old=rows.get("#203#")
    if old and old!=gate():
        raise ValueError("Review Treaty City side entrance before rebuilding")
    rows["#203#"]=gate()


def garden(rows):
    # The distant midnight scene still uses G622 and resumes G639-only
    # interruptions. During the later investigation, do not replay the
    # midnight memory for old saves that missed this once-overwritten page.
    import snow_window
    if snow_window.installed(rows):
        return
    part=rows["#2#"]
    old=rows["#3#"]
    final=old["page"][-1]
    before=[flag("G622",False)]
    after=before+[flag("G621")]
    if (part["mdlid"]!="EP582" or final["trigger"]!=6 or
            final["cmdblock"][0].get("reqs")!=after):
        raise ValueError("Review the midnight visit before changing garden access")
    for obj,k,required in ((part,"reqs0",before),(final,"reqs",after)):
        guarded=required+[flag("G1730",False)]
        if obj.get(k) not in (required,guarded):
            raise ValueError("Unexpected snow garden guard")
        obj[k]=guarded


def apply(maps):
    city(maps["M285"]["event"])
    garden(maps["M286"]["event"])
