"""The Twelfth Name. Resolve a family signature without identifying the ship."""
from copy import deepcopy

from kudo_staging import choice, code, either, event, flag, msg, page, setv, wait
from postgame_payroll_lines import CHOICES, CLERK, LINES, MOODS, SISTER

TAG = "twelfth_name"
STEP, HEARD, FOLDED, ASKED, PAID = ("G1686", "G1687", "G1688", "G1689", "G1690")
TRACE, MATCH, FAMILYS_HAND, CLERKS_HAND = 1, 2, 3, 4
DESK = (26.42, 7.48)
BOAT = (49.24, 17.06)
FAMILY = (56.76, 14.79)
CLERK_EP, SISTER_EP = "EP548", "EP1115"
FEE = 1500


def lines(key):
    turns = []
    assert len(LINES[key]) == len(MOODS[key])
    for (who,text), mood in zip(LINES[key], MOODS[key]):
        row = msg(text, who)
        if mood:
            row["emo"] = mood
        turns.append(row)
    return turns


def beat(key, ms):
    return [code(f'::Rokugan.payrollBeat("{key}");'), wait(ms)]


def decision(key, *options):
    labels = CHOICES[key]
    assert len(labels) == len(options)
    row = choice(labels[0], options[0], labels[1], options[1])
    if len(options) == 3:
        row["text2"] = labels[2]
        row["cmdblocks"].append(options[2])
    return row


def progress(n):
    return [setv(STEP, n), code("::Rokugan.payrollHint();")]


def opening():
    a,b,c,d = lines("offer")
    return [
        either([flag(HEARD)], [*beat("ledger", 880), *lines("offer_repeat")], [
            *lines("ask"), *beat("fetch", 1400), a, b, *beat("ledger", 1350), c, d, setv(HEARD)]),
        decision("offer", [
            *beat("tracing", 1710), *lines("accept"), *beat("take", 1640),
            either([flag("G1244", 0)], [setv("G1244", 18)]), *progress(TRACE)],
            lines("decline")),
    ]


def close_book():
    a,b = lines("home_sister")
    c,d = lines("home_scribe")
    first,last = lines("home")
    return [
        *beat("return", 1550),
        either([flag(STEP, FAMILYS_HAND)], [a,b,*beat("paste", 2280)],
               [c,d,*beat("write", 2390)]),
        first, *beat("read", 1270), last,
        either([flag(PAID, False)], [
            setv(PAID), dict(cmd="cmd_moneyop", op=0, amount=FEE),
            either([flag("G1244", 18)], [setv("G1244", 0)]),
            code('::Rokugan.hudNotice("The Twelfth Name complete. 1,500 zeni.",6300);')
        ])
    ]


def clerk():
    return [either([flag(PAID)], [*beat("read", 1320), *lines("done")], [
        either([flag(STEP, 0)], opening(), [
            either([flag(STEP, TRACE)], lines("search"), [
                either([flag(STEP, MATCH)], [either([flag(ASKED)], lines("name_waiting"), lines("name_hint"))], close_book())
            ])
        ])
    ])]


def inspection():
    return [
        *beat("turn", 1390),
        either([flag(STEP, TRACE)], [
            either([flag(FOLDED)], lines("inspect_repeat"), lines("inspect")),
            decision("inspect",
                     [*beat("lift", 1480), *lines("lift"), *progress(MATCH)],
                     [*beat("lower", 870), *lines("pause_boat"), setv(FOLDED)])],
            [*beat("lift", 1180), *lines("match")])
    ]


def identify():
    a,b,c,d = lines("name")
    note,send = lines("sister")
    return [
        either([flag(ASKED)], [*beat("compare", 1080), *lines("name_repeat")], [
            a, *beat("show", 1460), b, *beat("compare", 1200), c, d]),
        decision("name",
                 [note, *beat("sign", 2040), send, *beat("give", 1470), *progress(FAMILYS_HAND)],
                 [*lines("scribe"), *beat("unmarked", 1470), *progress(CLERKS_HAND)],
                 [*lines("pause_name"), setv(ASKED)])
    ]


def sister():
    return [either([flag(PAID)], lines("thanks"), [
        either([flag(STEP, MATCH, "<")], lines("before"), [
            either([flag(STEP, MATCH)], identify(), [
                either([flag(STEP, FAMILYS_HAND)], lines("sister_repeat"), lines("scribe_repeat"))
            ])
        ])
    ])]


def apply(maps, gvars):
    for var,label in ((STEP,"Crew list"), (HEARD,"Heard the harbour clerk"),
                      (FOLDED,"Put the boat back"), (ASKED,"Heard the missing name"),
                      (PAID,"The Twelfth Name complete")):
        row = dict(name=label, type=2 if var == STEP else 1, defval=0 if var == STEP else False)
        if gvars.setdefault(var, row) != row:
            raise ValueError("Inspect " + var)
    rows = maps["M220"]["event"]
    for n,loc,model,text,actions in (
            (112,DESK,CLERK_EP,CLERK,clerk),
            (113,BOAT,"CE000","Inspect the paper boat",inspection),
            (114,FAMILY,SISTER_EP,SISTER,sister)):
        slot = f"#{n}#"
        if slot in rows and rows[slot].get("memo") != TAG:
            raise ValueError("Check Crane port slot " + slot)
        reqs = [flag("G1207"),flag("G1221")]
        if n == 113:
            reqs.append(flag(STEP, TRACE, ">="))
        pg = page([either(deepcopy(reqs),actions())], deepcopy(reqs))
        if n == 113:
            pg["trigger"] = 1  # Check the offering step up close, like the adjoining prayer.
        pg["searchtext"] = text
        ev = event(n,[loc[0]*2,4,loc[1]*2,2],[pg],model)
        if n == 113:
            ev["mdl"]["r"] = [0, .83, 0, .43, .86, .38]
        ev.update(reqs0=reqs,spawndist=5,memo=TAG)
        rows[slot] = ev
