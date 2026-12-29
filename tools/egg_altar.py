"""S07–S09. Keep the original altar choices, guest swap, battles and spoken commands.

G049 still means the roof fell. The party can double back to M132 on either
side of the fight. The coast cannot get ahead of the scene at the cave mouth.
"""
from kudo_staging import code, either, event, flag, obj, page, setv, wait

OBJECTIVES = (
    "Talk to the man painting eggs at the altar.",
    "Check the passage past the altar, to the northeast.",
    "Face the shaman at the foot of the passage.",
    "Help Ryozo to his feet beside the egg piles.",
    "Lead the young nezumi to the south tunnel.",
)
FLAGS = ("Heard Ryozo out", "Shaman stepped into the light", "Shaman defeated", "Ready to flee")
OPEN = flag("G049", False)


def beat(key, ms):
    return [code(f'::Rokugan.eggBeat("{key}");'), wait(ms)]


def prop(events, num, pos, model, reqs):
    key = f"#{num}#"
    if key in events:
        raise ValueError(f"Egg Caves: event slot {num} occupied")
    events[key] = dict(event(num, pos, [page([], None, 0)], model), reqs0=reqs)
    return events[key]


def escort(events, num, pos, reqs):
    node = prop(events, num, pos, "EP348", reqs)
    node.update(gap=2.45, lead=None, moveaction="rt_follow", spawndist=5)
    node["page"][0]["moveaction"] = "rt_follow"


def react(cmds):
    """All three attempts have the same physical cues, with or without G017."""
    for c in cmds:
        for inner in c.get("cmdblocks", []):
            react(inner)
    for i in reversed(range(len(cmds))):
        c = cmds[i]
        if c.get("lvar") == "G046" and c["cmd"] == "cmd_compute":
            cmds[i-1:i-1] = beat("tremble", 735)
        if c.get("lvar") == "G047" and c["cmd"] == "cmd_compute":
            cmds[i-2:i-2] = beat("children", 785)


def read_stitching():
    # The audience heard his name from the narrator. Unless Natsuko has
    # already recognised the armour, let her read it on his painting arm.
    return either([flag("G017"), flag("G1756")], [], [
        *beat("cuff", 620), code('::Rokugan.eggClue("cuff");'), wait(2800),
        code("::Rokugan.closeEggClue();"), *beat("greet", 550)])


def stage_name(cmds):
    moment = read_stitching()
    if moment in cmds:
        return
    i, = [n for n, c in enumerate(cmds) if c.get("name") == "Squeak" and c.get("text") == "Brought scout."]
    if cmds[i + 1].get("name") != "Seppun Ryozo":
        raise ValueError("Check where Ryozo looks up from the egg")
    cmds.insert(i + 1, moment)


def altar(e):
    old = e["#10#"]
    if "G1841" in str(old):
        if not all(test in str(e.get(f"#{n}#")) for n, test in (
                (4, "G1840"), (9, "G1842"), (86, "M102"), (87, "G1843"))):
            raise ValueError("Incomplete altar")
        stage_name(e["#4#"]["page"][0]["cmdblock"])
        return
    a = old["page"][0]["cmdblock"][0]["cmdblocks"][0]
    if (len(a) != 28 or a[0] != setv("G045") or a[24] != setv("G049")
            or a[27]["dest"]["mapid"] != "M102" or e["#4#"]["mdlid"] != "EP348"):
        raise ValueError("Review the altar branches before staging")
    # The map dressing pass moves the original actors and the tall trigger.
    # Keep the player's requested strip across the far passage intact.
    ry, sh = e["#4#"], e["#9#"]
    x, y, z, _ = ry["pos"]
    for i in (2,3):
        # Replace both old billboards with the votive piles at their feet.
        pile=e[f"#{i}#"]
        if pile["mdlid"]!="EP352":
            raise ValueError("Review the egg pile placements")
        e[f"#{i}#"]=dict(event(i,pile["pos"],[page([],None,0)]),reqs0=[OPEN])
    sn, sy, sz, _ = sh["pos"]
    if (x,y,z) != (58,3,30) or (sn,sy,sz) != (66,3,34):
        raise ValueError("The altar needs its fitted cave floor before staging")
    for i in (5,6,7):
        kid = e[f"#{i}#"]
        e[f"#{i}#"] = dict(event(i, kid["pos"], [page([],None,0)], kid["mdlid"]), reqs0=[OPEN])
    # Leave the centre clear so a child never intercepts an attempt to talk.
    e["#7#"]["pos"][0] = 55
    e["#8#"]["pos"] = [61,3,24,2]
    react(a[15:18])
    won = a[18]["cmdblocks"][0]
    won[2:2] = beat("kneel", 675)
    greet = [a[0], *beat("paint", 1200), a[1], a[2], *beat("scout", 920), *a[3:14],
             *beat("ask", 500), *a[14:19], setv("G1840"), obj(333)]
    stage_name(greet)
    aid = [*beat("help", 1400), setv("G1843"), obj(336)]
    e["#4#"] = dict(event(4, ry["pos"], [page(greet,[OPEN,flag("G1840",False)]), page([], [OPEN,flag("G1840"),flag("G1843",False)], 0),
                                page(aid, [OPEN,flag("G1842"),flag("G048"),flag("G1843",False)])], ry["mdlid"]),
                     reqs0=[OPEN,flag("G1843",False)])
    # A first arrival at the old trigger still points back to the eggs.
    # Disable the touch page during the approach to an already active boss.
    old["reqs0"] = [OPEN, flag("G1841",False)]
    old["page"] = [page([],None,0),
                   page([a[0], *beat("look", 1050), obj(332)], [OPEN,flag("G045",False),flag("G1841",False)], 5),
                   page([*beat("gutter", 830), setv("G1841"), wait(220),
                         *beat("shaman", 1440), *a[19:22], obj(334)], [OPEN,flag("G1840"),flag("G1841",False)],5)]
    # The temporary guest can already be a permanent party member on a
    # return trip. Never remove that member or displace another guest for it.
    ally, foe = a[22]["cmdblocks"]
    if ally[-1].get("playerid") != "P122" or ally[-2].get("gid") != 10 or foe[-1].get("gid") != 11:
        raise ValueError("Review guest and battle ownership")
    # YOSAI_STEPS_OUT's old five-person test predated the cap of four.
    # Do not send anyone away. If a slot is open, own the temporary join.
    # Otherwise Squeak distracts the shaman and guards the rear in battle.
    check = code("W = ::Rokugan.partyCount() < ::Rokugan.partyCap();")
    guest = [ally[-3], setv("G1844")]
    rear = [setv("G1845"), *beat("scatter",1160)]
    ally[:] = [*beat("stand", 780), ally[0],
               either([flag("G1342",False)], [check,either([flag("W")],guest,rear)]),
               ally[-2], either([flag("G1844")],[ally[-1],setv("G1844",False)]),
               setv("G1845",False)]
    foe[:0] = beat("protect", 810)
    crawl = a[25]["cmdblocks"][1]
    dusk = dict(cmd="cmd_screenfxon",color=0x020D1CA8,num=1,sfxid="color0",time=970)
    black = dict(cmd="cmd_screenfxon",color=255,num=1,sfxid="color0",time=510)
    light = dict(cmd="cmd_screenfxoff",sfxbits=7,time=520)
    crawl[:] = [*beat("crawl", 2560), crawl[0], dusk, *beat("drip", 1550), *crawl[1:6],
                black, *beat("black", 590), *crawl[6:], light, wait(550), setv("G1843"), obj(336)]
    a[25]["cmdblocks"][0] = [obj(335)]
    fight = [a[22], *beat("fallen", 1010), a[23], setv("G1842"), a[25]]
    # EP105 is a legacy billboard. EP120 is the very same E106 in combat.
    e["#9#"] = dict(event(9, sh["pos"], [page([],None,0),page(fight,[OPEN,flag("G1841"),flag("G1842",False)])], "EP120"),
                     reqs0=[OPEN,flag("G1840"),flag("G1842",False)])
    escort(e, 87, [57,3,27,2], [OPEN,flag("G048"),flag("G1843")])
    # A wide crossing catches everyone heading south. It is far enough in
    # from M132 that coming back north never immediately bounces the player.
    trigger = prop(e,86,[58,3,21,2],"CE000",[OPEN,flag("G1843")])
    trigger["mdl"]["r"] = [0,1.,0,2.8,3.,1.1]
    trigger["page"] = [page([*beat("flee", 1560), *beat("fall", 1460), a[26], a[24], a[27]], trigger["reqs0"], 5)]


def apply(maps, gvars):
    for n, name in enumerate((*FLAGS, "Squeak volunteered for the fight", "Squeak guards the rear"), 1840):
        row = dict(defval=False,name="Egg Caves: " + name,type=1)
        if gvars.setdefault(f"G{n}", row) != row:
            raise ValueError(f"Check cave flag {n}")
    altar(maps["M133"]["event"])


def write_props(project):
    from egg_motion import write_motion
    write_motion(project)
    from quarry_clues import Shape
    from math import sin,cos,tau
    root = project / "resource/native_environment"
    egg = Shape()
    egg.round((0.,0.,0.),(.099,.131,.099),(.99,.85,.53))
    for i in range(10):
        a=i*tau/10
        egg.round((.094*cos(a),.023*sin(3*a),.094*sin(a)),(.012,.026,.016),(.62,.069,.014))
    egg.save(root,"ryozo_votive")
    cache = Shape()
    for row,count in enumerate((12,9,6,3)):
        for i in range(count):
            a=i*tau/count+row*.4
            r=(4.-row)*.128
            cache.round((r*cos(a),row*.142+.093,r*sin(a)),(.146,.139,.124),
                        ((.81,.63,.4),(.965,.865,.65),(.84,.71,.47))[i%3])
    cache.save(root,"ryozo_cache")
    brush = Shape()
    brush.round((0.,.115,0.),(.014,.22,.014),(.55,.27,.075))
    brush.round((0.,-.080,0.),(.024,.052,.024),(.095,.044,.022))
    brush.round((0.,-.128,0.),(.014,.027,.014),(.87,.11,.029))
    brush.save(root,"ryozo_ink")
    wax = Shape()
    wax.round((0.,.031,0.),(.143,.039,.143),(.145,.061,.034))
    wax.round((0.,.19,0.),(.068,.226,.068),(.98,.83,.56))
    wax.round((0.,.391,0.),(.012,.062,.012),(.06,.02,.01))
    wax.save(root,"ryozo_wax")
    glow = Shape()
    glow.round((0.,.01,0.),(.042,.089,.042),(1.,.54,.064))
    glow.round((0.,-.016,0.),(.045,.043,.046),(1.,.96,.585))
    glow.save(root,"ryozo_wick")
    from egg_stone import write_stone
    write_stone(root)
