"""Preserve the stall dialogue and let the player sit down, then go to Kiyo."""
from kudo_staging import code, either, flag, obj, page, setv, wait

OBJECTIVES = (
    "Take the empty seat beside the Crab bushi at the noodle stall.",
    "Ask Kiyo at the stall why no one has eggs.",
)
FLAGS = {
    "G1821": "Hoshi: heard Taneo arguing with Kiyo",
    "G1822": "Hoshi: Taneo paid and left the table",
}
OPEN = [flag("G012"), flag("G013",False)]


def beat(key, ms):
    return [code(f'::Rokugan.soupBeat("{key}");'), wait(ms)]


def stage_hairpin(kiyo):
    page = kiyo["page"][1]
    original = page["cmdblock"]
    if any("pearlBeat" in c.get("code", "") for c in original):
        return
    if len(original) != 8 or original[0].get("itemid") != "I112" or original[5].get("itemid") != "I115":
        raise ValueError("Review Kiyo's pearl hairpin exchange")

    def move(key, ms):
        return [code(f'::Rokugan.pearlBeat("{key}");'), wait(ms)]

    page["cmdblock"] = [*move("approach", 970), original[0], *move("place", 740),
                        original[1], original[2], *move("take", 730), original[3],
                        original[4], *move("serve", 1190), original[5], original[6], original[7],
                        *move("home", 830), code('::Rokugan.pearlBeat("end");')]


def apply(maps, gvars):
    for key,label in FLAGS.items():
        record=dict(defval=False,name=label,type=1)
        if gvars.setdefault(key,record)!=record:
            raise ValueError("Review the Hoshi noodle stall flag " + key)
    events=maps["M103"]["event"]
    stall, taneo, kiyo=(events[f"#{n}#"] for n in (23,10,4))
    stage_hairpin(kiyo)
    if "G1821" in str(stall["page"][0]):
        return
    src=stall["page"][0]["cmdblock"][0]["cmdblocks"][0]
    if (len(src)!=27 or src[0]!=setv("G013") or src[-1].get("rvar")!=4 or
            taneo["mdlid"]!="EP336" or kiyo["mdlid"]!="EP328" or
            src[13].get("name")!="Crab bushi" or src[17].get("name")!="Kiyo"):
        raise ValueError("Review the noodle stall scene before splitting it")

    # Keep the established actors and ambient conversation pages, including
    # the one-time rumour awards and Kiyo's later hairpin exchange.
    taneo["pos"]=[107,4,33,2]
    kiyo["pos"]=[113,4,34,2]
    stall["pos"]=[109,4,32,2]
    stall["mdl"]["r"]=[0,1.,0,2.15,3.,2.05]
    taneo["page"].append(page([],OPEN,0))
    kiyo["page"].append(page([],OPEN,0))
    stall["page"]=[
        page([*src[1:7],setv("G1821"),obj(315)],OPEN+[flag("G1821",False)],5),
        page([*beat("approach",780),*beat("sit",600),*src[7:12],
              wait(1180),*beat("drink",3870),src[12],*beat("laugh",650),
              *src[13:16],*beat("pay",1290),*beat("rise",480),
              code("::Rokugan.sceneWalk(10,52.52,16.55,.63);"),wait(710),
              code("::Rokugan.sceneWalk(10,52.4,14.35,1.03);"),wait(1140),
              *beat("left",420),src[16],*beat("return",850),
              setv("G1822"),obj(316)],OPEN+[flag("G1821"),flag("G1822",False)])]
    # Finishing the questioning must not erase the quarry lead if the
    # player already spoke to three other townsfolk while passing through.
    kiyo["page"].append(page([*src[17:25],src[0],*src[25:],
                              either([flag("G019",3,">=")],[obj(2)])],
                             OPEN+[flag("G1822")]))
