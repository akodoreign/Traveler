"""S05 interruption. The original free stay and the regular inn macro remain separate."""
from copy import deepcopy

from kudo_staging import code, event, flag, go, obj, page, setv, wait

OBJECTIVES = (
    "Check the scratching by your pack.",
    "Follow the thief through the west window.",
    "Keep after the nezumi across the rooftops.",
    "Follow the nezumi through the laundry yard.",
)
TITLE = "Hoshi-no-Ichi - The rooftops"
FLAGS = (
    "Awake in the inn", "Map snatched", "Out the window", "Across the roofs",
    "Down the drainpipe", "Through the laundry", "Reached the town boundary",
    "Left the armor behind during the chase",
)


def beat(name, ms):
    return [code(f'::Rokugan.windowBeat("{name}");'), wait(ms)]


def setup(source, commands):
    intro, open_eyes, warning, theft, map_line, pursuit, waiting, away, objective, goal, off, exit_road = commands
    parts = {}
    def point(i, x, z, body, touch=False):
        gates = [flag(f"G{1830+i}", False)]
        if i > 1:
            gates.append(flag(f"G{1829+i}"))
        body += [setv(f"G{1830+i}")]
        node = event(i, [x, 8 if i<=5 else 2, z, 2], [page(body, None, 5 if touch else 2)])
        node["reqs0"] = gates
        node["mdl"]["r"] = [0,1.,0.,1.24,2.5,2.5 if touch else 1.]
        parts[f"#{i}#"] = node
    point(1, 104,16,[wait(1180), *beat("rustle",1260), intro, *beat("awake",990), open_eyes, obj(328)],True)
    point(2, 96,17,[warning,*beat("snatch",850),*beat("bolt",1760),theft,map_line,obj(329)])
    point(3, 92,16,[*beat("jump",1610),*beat("roof",1920),obj(330)])
    point(4, 67,16,[*beat("cross",1350),*beat("pipe",2280)])
    point(5, 44,16,[*beat("slide",2310),obj(331)])
    point(6, 32,16,[*beat("line",1660),pursuit])
    point(7, 18,16,[*beat("turn",590),waiting,*beat("slow",1570),away,objective,goal],True)
    end = event(8, [12,2,16,2], [page([setv("G1838",False),exit_road],None,5)])
    end["reqs0"] = [flag("G1837")]
    end["mdl"]["r"] = [0,1.,0.,1.3,2.5,2.5]
    parts["#8#"] = end
    for n, x, y, z, after, before in (
        (11, 96,8,17,None,"G1832"), (12,76,8,16,"G1832","G1833"),
        (13,58,8,16,"G1833","G1834"), (14,34,2,16,"G1834","G1836"),
        (15,16,2,16,"G1836","G1837"),
    ):
        node = event(n,[x,y,z,1],[page([],None,0)],"EP351")
        node["reqs0"] = [flag(before,False)] + ([flag(after)] if after else [])
        parts[f"#{n}#"] = node
    room = {k: deepcopy(v) for k,v in source.items() if k not in ("event","weather")}
    room.update(event=parts,name=TITLE,size=[120,64,40])
    room["camwork"].update(viewport=10.75)
    return room


def apply(maps, gvars):
    for n, name in enumerate(FLAGS, 1831):
        row = dict(defval=False,name="Hoshi: " + name,type=1)
        if gvars.setdefault(f"G{n}",row) != row:
            raise ValueError("Review the S05 night flags")
    night = maps["M120"]["event"]["#2#"]["page"][2]["cmdblock"][1]["cmdblocks"][0]
    old = maps.get("M106")
    if old and old["name"] != TITLE:
        raise ValueError("Occupied Hoshi rooftop map")
    if night[-1].get("dest",{}).get("mapid") == "M106":
        if not old or "G1837" not in str(old["event"].get("#8#")):
            raise ValueError("Incomplete S05 install")
        return
    if (len(night)!=20 or night[0]!=setv("G022") or night[17].get("rvar")!=9
            or night[-1].get("dest",{}).get("mapid")!="M105"):
        raise ValueError("Review the interrupted stay at Hoshi-no-Ichi")
    maps["M106"] = setup(maps["M105"],night[8:])
    night[:] = [*night[:8], setv("G1838"), night[18], go("M106",52.,8.)]
