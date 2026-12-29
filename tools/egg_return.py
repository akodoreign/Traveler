"""S09. The cave mouth, the tea house and Satomi's evening departure."""
from egg_altar import beat, escort, prop
from kudo_staging import choice, code, either, flag, msg, obj, page, setv, wait

OBJECTIVES = (
    "Talk to Squeak outside the Egg Caves.",
    "Talk to Satomi in the tea house at Hoshi-no-Ichi.",
    "Look at the Seppun blade Satomi offers.",
    "See Satomi off at the tea house in the evening.",
    "Meet Satomi outside the tea house.",
    "Walk with Satomi to the west end of Hoshi-no-Ichi.",
)
FLAGS = ("Squeak at the cave mouth", "Reached Satomi", "Satomi's answer",
         "Satomi left the tea house", "Accompanying Satomi west")
MOUTH = [flag("G049"), flag("G051", False)]
DUE = [flag("G049"), flag("G051"), flag("G053", False)]
RETURN = DUE+[flag("G048")]
LOST = DUE+[flag("G048",False)]


def when_evening(steps):
    return [code("local h=::Rokugan.clock.hour(); W=h>=18. && h<23.;"),
            either([flag("W",False)],[
                choice("Wait until evening.",[code("::Rokugan.waitForSceneHour(18.); W=true;")],
                       "Come back later.")]),
            either([flag("W")],steps)]


def mouth(e):
    entry=e["#12#"]
    if "G1846" in str(entry):
        if not all(f"#{i}#" in e for i in range(91,98)):
            raise ValueError("Incomplete coast exit")
        return
    a=entry["page"][1]["cmdblock"][0]["cmdblocks"][0]
    if len(a)!=13 or a[0]!=setv("G051") or a[9].get("itemid")!="A104":
        raise ValueError("Check the coast-road dawn")
    # The old road autorun can also be loaded from the far end of M102.
    # Stay at the cave. A distant arrival gets a marker instead of a teleport.
    entry["pos"]=[96,4,25,2]
    entry["mdl"]["r"]=[0,1.,0,2.0,2.5,2.2]
    entry["page"][1]=page([wait(1580),either([flag("G048")],[code("::Rokugan.clock.turnTo(6.,true);")]),
              *beat("mouth",1720),a[1],*beat("huddle",800),a[2],setv("G1846"),obj(337)],
              MOUTH+[flag("G1846",False)],5)
    post=prop(e,91,[94,4,23,2],"CE000",MOUTH+[flag("G1846")])
    post["page"]=[page([*beat("listen",810),*a[3:9],*beat("give",1250),*a[9:],a[0]],post["reqs0"])]
    prop(e,92,[94,4,23,2],"EP351",MOUTH+[flag("G1342",False)])
    for i,x,z in ((93,92,25),(94,94,26),(95,96,26)):
        prop(e,i,[x,4,z,2],"EP354",MOUTH)
    prop(e,96,[98,4,23,2],"EP348",MOUTH+[flag("G048")])
    escort(e,97,[98,4,23,2],RETURN)


def tea(e):
    entry=e["#3#"]
    sat=e["#2#"]
    if "G1847" in str(entry):
        if "G1848" not in str(sat) or "#81#" not in e:
            raise ValueError("Incomplete tea house")
        return None
    a=entry["page"][1]["cmdblock"][0]["cmdblocks"][0]
    home,empty=a[1]["cmdblocks"]
    if len(a)!=4 or a[0]!=setv("G053") or len(home)!=9 or len(empty)!=5 or len(sat["page"])!=3:
        raise ValueError("Review Satomi's tea house")
    entry["page"][1]=page([wait(650),
       either([flag("G048")],[*beat("rush",730),wait(500),*beat("hold",920),*home[:4],*beat("seat",1060)],
              [*beat("pack",1290),empty[0]]),setv("G1847"),obj(338)],DUE+[flag("G1847",False)],6)
    prop(e,81,[17,2,15,2],"EP348",[flag("G049"),flag("G051"),flag("G048")])
    # Earlier clues stay at her old seat until the rescue. Do not repeat them
    # over the reunion, after the reward, or when she has already gone.
    sat["page"].append(page([], [flag("G049")],0))
    sat["reqs0"]=[flag("G1849",False)]
    ask=[*beat("promise",620),*home[4:7],setv("G1848"),obj(339)]
    lost=[*beat("fold",940),*empty[1:4],setv("G1848"),obj(340)]
    sat["page"].append(page([either([flag("G048")],ask,lost)],DUE+[flag("G1847"),flag("G1848",False)]))
    take,decline=home[8]["cmdblocks"]
    take[:0]=beat("take",1010)
    decline[1:1]=beat("return",990)
    sat["page"].append(page([*beat("offer",760),*home[7:],a[0],*a[2:]],RETURN+[flag("G1848")]))
    sat["page"].append(page(when_evening([*beat("door",1880),setv("G1849"),obj(341)]),
                              LOST+[flag("G1848"),flag("G1849",False)]))
    return [empty[4],a[0],*a[2:]]


def town(e,finale):
    if "G1850" in str(e.get("#112#")):
        if "#110#" not in e or "#111#" not in e:
            raise ValueError("Incomplete Satomi escort")
        if finale and finale!=e["#112#"]["page"][0]["cmdblock"][-1]["cmdblocks"][0][-4:]:
            raise ValueError("Update Satomi's evening farewell")
        return
    if not finale:
        # M103 was rebuilt on its own. #3 is already staged in M123.
        finale=[msg("She leaves the coast that evening. No gift."),setv("G053"),
                msg("Objective: back to the Wall."),dict(setv("G1227",10),desc="RT objective")]
    escort(e,110,[9,4,30,2],RETURN)
    begin=LOST+[flag("G1849"),flag("G1850",False)]
    underway=LOST+[flag("G1850")]
    node=prop(e,111,[104,4,30,2],"EP331",LOST+[flag("G1849")])
    node["page"]=[page(when_evening([*beat("leave",850),setv("G1850"),obj(342)]),begin),
                  dict(page([],underway,0),moveaction="rt_follow")]
    node.update(gap=2.45,lead=None,spawndist=5)
    end=prop(e,112,[10,4,30,2],"CE000",underway)
    end["mdl"]["r"]=[0,1.,0,1.8,2.,2.2]
    end["page"]=[page(when_evening([*beat("west",2090),*finale]),underway,5)]


def apply(maps,gvars):
    for n,name in enumerate(FLAGS,1846):
        row=dict(defval=False,name="Egg Caves: "+name,type=1)
        if gvars.setdefault(f"G{n}",row)!=row:
            raise ValueError(f"Check Satomi flag {n}")
    mouth(maps["M102"]["event"])
    town(maps["M103"]["event"],tea(maps["M123"]["event"]))


def write_props(project):
    from hoshi_roofs import Mesh, save
    from quarry_clues import Shape
    root=project/"resource/native_environment"
    blade=Mesh()
    brass=(255,183,71)
    blade.box("wood",-.295,.132,-.021,.021,-.033,.033,col=(112,27,19))
    blade.box("wood",.14,.306,-.017,.017,-.023,.023,col=(31,36,61))
    blade.tube("white",(.111,0.,0.),(.132,0.,0.),.072,k=16,col=brass)
    for x in (-.292,.062,.14,.175,.204,.238,.268,.305):
        blade.box("white",x-.008,x+.008,-.023,.023,-.035,.035,col=brass)
    save(root,"satomi_tanto",blade)
    bag=Shape()
    bag.round((0.,.18,0.),(.32,.216,.251),(.35,.20,.51))
    for x in (-1,1):
        bag.round((.066*x,.413,0.),(.095,.052,.044),(.82,.58,.18))
        bag.round((.09*x,.181,0.),(.022,.23,.25),(.75,.45,.15))
    bag.save(root,"satomi_pack")
    charm=Shape()
    from math import tau,cos,sin
    for i in range(8):
        a=tau*i/8
        charm.round((cos(a)*.076,sin(a)*.074,0.),(.024,.026,.021),(.079,.58,.34))
    charm.round((0.,-.10,0.),(.046,.064,.022),(.94,.63,.126))
    charm.save(root,"squeak_charm")
