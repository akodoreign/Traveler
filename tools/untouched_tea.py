"""Gendo's first evening at the coast inn, after the noon summons."""
from copy import deepcopy
from kudo_staging import code, either, flag, msg, setv, wait

TAG = "untouched_tea"
STEP = "G1755"
OBJECTIVES = (
    "Collect the tea tray just east of the keeper at the coast temple town inn.",
    "Take the tea to the west table at the coast temple town inn and show the summons.",
)
ENTRY = [flag("G701"), flag("G1920"), flag("G1921"), flag("G1731", False)]


def beat(name, ms=0):
    return [code(f'::Rokugan.teaBeat("{name}");')] + ([wait(ms)] if ms else [])


def objective(n):
    return [setv(STEP, n), msg("Objective: " + OBJECTIVES[n-1]),
            dict(setv("G1227", 413+n), desc="RT objective")]


def guard(e, step, body, hint):
    gates = ENTRY + [flag(STEP, step)]
    pg = e["page"][0]
    pg.update(reqs=deepcopy(gates), searchtext=hint,
              cmdblock=[either(deepcopy(gates), body)])
    e["reqs0"] = gates


def retain(mid, fresh, prior):
    if mid!="M940" or not prior:
        return
    old = prior["event"]
    if old.get("#6#", {}).get("memo")!=TAG:
        return
    for n, model in [(2, "EP339"), (3, "EP212")]:
        if fresh[f"#{n}#"]["mdlid"]!=model:
            raise ValueError("Check the inn layout before rebuilding")
    for n, model in [(4, "EP202"), (5, "CE000"), (6, "CE000"), (7, "CE000")]:
        key = f"#{n}#"
        if key in fresh or old.get(key, {}).get("mdlid")!=model:
            raise ValueError("Check the coast inn meeting at "+key)
        fresh[key] = deepcopy(old[key])


def installed(inn):
    return (inn.get("#6#", {}).get("memo")==TAG and
            inn.get("#7#", {}).get("memo")==TAG and
            STEP in str(inn.get("#5#")) and "trialGuestJoin" in str(inn["#7#"]))


def apply(inn, gvars):
    row = dict(type=2, name="White Gravel: tea ordered (1), carrying the tray (2)", defval=0)
    if gvars.setdefault(STEP, row)!=row:
        raise ValueError("Occupied "+STEP)
    if installed(inn):
        return
    if "#6#" in inn or "#7#" in inn:
        raise ValueError("Occupied M940 tea service")
    site = inn["#5#"]
    body = site["page"][0]["cmdblock"]
    if (site["reqs0"]!=ENTRY or site["pos"]!=[12,2,11,2] or
            inn["#4#"]["mdlid"]!="EP202" or inn["#2#"]["mdlid"]!="EP339" or
            len(body)!=3 or body[2]["reqs"]!=[flag("G1923")]):
        raise ValueError("Check the appointment")
    visit = body[2]["cmdblocks"][0]
    if (len(visit)!=23 or "gaijin spectacles" not in visit[4]["text"] or
            "tea untouched" not in visit[9]["text"] or "trialGuestJoin" not in visit[15]["code"] or
            visit[7]!=setv("G1926") or visit[17:19]!=[setv("G1731"),setv("G1730")] or
            visit[-1]!=setv("G1923",False)):
        raise ValueError("Check the investigation opening")
    # G1923 was previously valid only until this one command block ended.
    # Retain it across the two walks. The clock applies only to the invitation.
    service = deepcopy(site)
    meeting = deepcopy(site)
    service.update(name="*custom-6", memo=TAG, pos=[19,2,15,2], rt_glint=False)
    service["mdl"]["r"] = [0,1.,0,.48,1.,.52]
    meeting.update(name="*custom-7", memo=TAG, rt_glint=False)
    service["page"][0]["memo"] = meeting["page"][0]["memo"] = TAG
    body[2]["cmdblocks"][0] = [
        visit[0], *beat("arrive"), *visit[1:4], *beat("order",925), visit[4],
        visit[5], visit[6], visit[8], *beat("seat",1640), *objective(1)]
    guard(site, 0, body, "Wait for the investigator")
    guard(service, 1, [*beat("pour",2400), *beat("lift",1220), *objective(2)], "Take the tea tray")
    guard(meeting, 2, [
        *beat("serve",2300), visit[7], *beat("untouched",1060), *visit[9:11],
        *beat("summons",1710), visit[11], *beat("study",1360), visit[12],
        *beat("ask",630), visit[13], *beat("answer",930), visit[14],
        *beat("finish",1190), *visit[15:], setv(STEP,0)], "Set down the tea")
    inn["#6#"], inn["#7#"] = service, meeting



def defer_notice(town):
    # Some early snapshots already have the Phoenix completion flag before
    # Gendo's investigation. Never erase that flag or consume the notice.
    pages = town["#96#"]["page"]
    if pages[-1].get("memo")=="pending_inquest":
        return
    if (len(pages)!=2 or pages[0]["trigger"]!=0 or pages[0]["cmdblock"] or
            pages[1]["reqs"]!=[flag("G1230",False),flag("G698")] or
            pages[1]["trigger"]!=6):
        raise ValueError("Check the legacy Phoenix end-of-road reminder")
    idle = deepcopy(pages[0])
    idle.update(memo="pending_inquest",reqs=[flag("G701"),flag("G1709",False)])
    pages.append(idle)
