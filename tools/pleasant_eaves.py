"""Crane S03. The street, Ebisu's bundle and the choice of palanquin guard."""
from copy import deepcopy
from kudo_staging import choice, code, either, flag, msg, obj, page, setv, wait
from egg_altar import prop
from eaves_motion import write_props

OBJECTIVES = (
    "Find the source of the shouting on the main street in Pleasant Eaves.",
    "Step in between Ebisu and the youths.",
    "Examine Ebisu's bundle with him at dusk.",
    "Look toward the headman's doorway, west of the palanquin.",
    "Speak to Matsu Kiku across the street from the headman's house.",
)
FLAGS = ("Reached Ebisu", "Youths dispersed", "Examined the wakizashi", "Noticed Matsu Kiku")
ACTIVE = [flag("G302"), flag("G303", False)]


def beat(name, ms):
    return [code(f'::Rokugan.eavesBeat("{name}");'), wait(ms)]


def retain(fresh, previous):
    # Map-only revisions to the spoken lines, acting tags and guest assignment
    # postdate the original generator. Do not silently revert these on rebuild.
    if previous is None:
        return
    old = previous["event"]
    ids = [3]
    if "G1853" in str(old["#4#"]):
        ids += [4,5,6,7,20,159,160,161,162,163]
    for i in ids:
        k = f"#{i}#"
        if i >= 159 and k in fresh:
            raise ValueError(f"Check M202 {k} before replacing it")
        fresh[k] = deepcopy(old[k])


def apply(maps, gvars):
    for n, what in enumerate(FLAGS, 1853):
        row = dict(type=1, defval=False, name="Pleasant Eaves: " + what)
        if gvars.setdefault(f"G{n}", row) != row:
            raise ValueError(f"Check Pleasant Eaves flag {n}")
    e = maps["M202"]["event"]
    # Both fresh and retained streets use the same physical palanquin until the road east.
    e["#7#"]["reqs0"] = [flag("G302"), flag("G321", False)]
    if "G1853" in str(e["#4#"]):
        if not all(tag in str(e.get(f"#{n}#")) for n,tag in (
                (3, "G335"), (4, "I140"), (20, "G1856"), (161, "G1856"), (162, "G305"), (163,"G1853"))):
            raise ValueError("Incomplete Pleasant Eaves staging")
        return
    start = e["#3#"]
    a = start["page"][0]["cmdblock"][0]["cmdblocks"][0]
    if (len(a) != 25 or a[0] != setv("G335") or a[5]["cmd"] != "cmd_choices"
            or a[13].get("itemid") != "I140" or a[22] != setv("G303") or a[24].get("rvar") != 17):
        raise ValueError("Check the street intervention and forest objective")
    # The road approach is a title and direction only. Coming in around
    # the inn, or arriving on an old G335 save, also works at Ebisu himself.
    front = ACTIVE+[flag("G335", False)]
    start["mdl"]["r"] = [0,1.,0,3.,3.,6.8]
    start["page"] = [page([a[1],a[0],obj(343)],front,5)]
    scene = e["#4#"]
    scene["reqs0"] = ACTIVE
    first = [either([flag("G335",False)],[a[1],a[0]]),
             *beat("street",730), *beat("kick",1440), a[2],a[3],a[4],*beat("approach",777),setv("G1853"),obj(344)]
    # Keep the original deductions in precisely one branch each. Someone
    # without the money can walk away or choose a different intervention.
    charm,steel,coins = a[5]["cmdblocks"]
    finish = [setv("G1854"),obj(345)]
    a[5]["cmdblocks"] = [
        [*beat("crest",710),charm[0],*beat("retreat",930),*charm[1:3],*beat("bow",1520),
         charm[3],*finish],
        [*beat("hilt",1110),*beat("scatter",1050),*steel,*finish],
        [code("W=::rpgstat.money>=50;"),
         either([flag("W")],[coins[0],*beat("pay",710),coins[1],*beat("count",2160),
                              coins[2],*beat("leave",1670),coins[3],*finish],
                [msg("(You need 50 zeni to pay them.)")])]
    ]
    inspect = [*beat("cloth",810),*beat("unwrap",1610),*beat("catch",1210),
               *beat("draw",1030),a[6],*beat("glint",1100),*a[7:12],
               *beat("sanae",820),*a[12:15],setv("G1855"),obj(346)]
    dusk = [code('W=::Rokugan.clock.part()=="dusk";'),
            either([flag("W",False)],[
                choice("Wait with Ebisu until dusk.",[code("::Rokugan.waitForSceneHour(17.5); W=true;")],
                       "Come back later.")]),
            either([flag("W")],inspect)]
    need = ACTIVE+[flag("G1853",False),flag("G304",0)]
    street = prop(e,163,[66,4,19,0],"CE000",need)
    street["mdl"]["r"] = [0,1.,0,4.,3.,3.6]
    street["page"] = [page(first,need,5)]
    scene["page"] = [
        page([],ACTIVE+[flag("G1853",False)],0),
        page([*beat("intervene",730),a[5]],ACTIVE+[flag("G1853"),flag("G1854",False)]),
        page(dusk,ACTIVE+[flag("G1854"),flag("G1855",False)]),
        page([],ACTIVE+[flag("G1855")],0)]
    for n in (5,6):
        e[f"#{n}#"]["reqs0"] = ACTIVE+[flag("G1854",False)]
    prop(e,159,[63,4,23,2],"EP305",ACTIVE)
    prop(e,160,[69,4,22,2],"EP398",ACTIVE)
    # The touch volume for the locked box overlaps the headman’s step.
    # Give him priority for this one exchange. The box remains locked
    # until G303 and the ledger, zeni and optional dialogue are unchanged.
    e["#20#"]["page"].append(page([],ACTIVE+[flag("G1855"),flag("G1856",False)],0))
    head = prop(e,161,[57,4,25,2],"EP461",ACTIVE+[flag("G1855")])
    head["page"] = [
        page([*beat("door",1380),a[15],*beat("staff",1650),a[16],setv("G1856"),obj(347)],
             ACTIVE+[flag("G1855"),flag("G1856",False)]),
        page([],ACTIVE+[flag("G1856")],0)]
    kiku = prop(e,162,[59,4,17,0],"EP399",ACTIVE+[flag("G1855")])
    pick = a[21]
    for i, branch in enumerate(pick["cmdblocks"]):
        if i and not any(c.get("lvar")=="G232" for c in branch):
            branch.insert(1,setv("G232",5))
        branch[-1:-1] = beat("seigen" if i else "kiku",1900)
    kiku["page"] = [page([],ACTIVE+[flag("G1855"),flag("G1856",False)],0),
                    page([*beat("ask",860),*a[17:21],pick,*a[22:]],ACTIVE+[flag("G1856")])]
