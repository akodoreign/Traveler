"""Stage Under the Skin's audience and poisoning on the two original maps.

G710 still marks the audience. G711 now means the morning exchange has
finished. Keep each source block independent for single-room regeneration.
"""
from kudo_staging import actor, choice, code, either, event, flag, obj, page, setv, wait
from kanemori_proposal import pose, walk

OBJECTIVES = (
    "Leave the hall. Walk east through town to the guest house.",
    "Join Oharu for tea in the guest house after dark.",
    "Send Kosai for a healer. He is by the guest house door.",
    "Examine Oharu's fallen cup beside the low table.",
    "Return to Oharu's bedside for her seal.",
    "Keep watch at Oharu's bedside until morning.",
    "Face Tadayasu at the guest house door.",
)
FLAGS = {
    "G1912": "Silk: reached Oharu's guest house",
    "G1913": "Silk: Oharu has dropped the cup",
    "G1914": "Silk: sent Kosai to fetch help",
    "G1915": "Silk: identified the mushroom",
    "G1916": "Silk: accepted Oharu's seal",
    "G1917": "Silk: Tadayasu is at the guest house door",
    "G1918": "Silk: Kosai returned empty-handed",
}
STAIRS = [flag("G709"), flag("G710", False)]
VISIT = [flag("G710"), flag("G711", False)]


def add(ev, node):
    key = "#" + node["name"].split("-")[-1] + "#"
    if key in ev:
        raise ValueError("Review occupied Isle of Silk slot " + key)
    ev[key] = node


def timed(test, hour, prompt, cmds):
    # Keep only one copy of the original dialogue. Declining leaves the
    # interaction open, so the player can walk away or spend the hours outside.
    return [code("W = " + test + ";"),
            either([flag("W", False)], [
                choice(prompt, [code(f"::Rokugan.waitForSceneHour({hour}); W = true;")],
                       "Come back later.")]),
            either([flag("W")], cmds)]


def hall(ev):
    arrival = ev["#6#"]["page"][1]["cmdblock"][0]["cmdblocks"]
    src = arrival[0]
    if src[-1].get("rvar") == 297:
        return
    if len(src) != 13 or src[-1].get("dest", {}).get("mapid") != "M306" or src[7] != setv("G710"):
        raise ValueError("Review Yoritomo's audience")
    for i in ("#3#", "#4#", "#5#"):
        ev[i]["pos"][3] = 2
    ev["#5#"]["pos"][2] = 17
    add(ev, actor(183, [13, 2, 16, 1], "EP592", STAIRS))
    for n, x in ((184, 26), (185, 29)):
        add(ev, actor(n, [x, 2, 15, 2], "EP418", []))
    # Oharu stays for the audience. Both visitors clear the dais before
    # handing the player the walk out through Kyuden Gusai.
    arrival[0] = [*src[1:5], pose(4, "t_call"), src[5], pose(183, "t_greet"),
                  wait(950), src[6], walk(183, 3.25, 5.95, 1.9), wait(540),
                  walk(5, 4.12, 6.42, 2.25), wait(2320), src[7], obj(297)]


def guest(ev):
    intro = ev["#4#"]["page"][1]
    if flag("G1912", False) in intro["reqs"]:
        return
    src = intro["cmdblock"][0]["cmdblocks"][0]
    begin = code('::rpgvar["G1398"] = 1086;')
    end = code('::rpgvar["G1398"] = 0;')
    if len(src) == 21 and src[16] == begin and src[18] == end:
        src = [*src[:16], src[17], *src[19:]]
    if len(src) != 19 or src[10] != setv("G711") or src[18].get("rvar") != 86:
        raise ValueError("Review the guest house night")
    intro["reqs"] = VISIT + [flag("G1912", False)]
    intro["cmdblock"] = [setv("G1912"), obj(298)]
    ev["#3#"]["pos"] = [19, 3, 17, 2]
    ev["#3#"]["reqs0"] = [flag("G710")]
    ev["#6#"]["reqs0"] = [flag("G711")]
    add(ev, event(183, [14, 2, 13, 3], [
        page([], VISIT + [flag("G1914", False)], 0),
        page([pose(0, "t_call"), wait(790), pose(183, "t_greet"), wait(810),
              walk(183, 3.95, 6.65, 1.25), wait(1330), setv("G1914"), obj(300)],
             VISIT + [flag("G1913"), flag("G1914", False)])], "EP592"))
    check = VISIT + [flag("G1914"), flag("G1915", False)]
    add(ev, actor(184, [8, 2, 13, 3], "EP592", check + [flag("G1918")]))
    add(ev, event(185, [16, 2, 15, 2], [
        page([setv("G1918"), pose(0, "t_squat"), wait(450),
              walk(184, 6.1, 7.45, 1.22), wait(1270),
              pose(184, "t_greet"), code('::Rokugan.teaBeat("sniff");'), wait(990),
              src[3], src[4], code('::Rokugan.teaBeat("lower");'), wait(650),
              pose(0, "stand"), setv("G1915"), obj(301)], check)]))
    dawn = VISIT + [flag("G1917")]
    # Assign the next objective before the optional save. Keep the original
    # directions and their checkpoint marker in place for v210 saves.
    add(ev, event(186, [15, 2, 12, 0], [
        page([*src[12:16], src[10], obj(86), begin, src[16], end, src[17], src[18]], dawn)], "EP591"))

    tea = timed("::Rokugan.clock.isNight()", 22.0, "Wait until night.", [
        code('::Rokugan.teaBeat("sip");'), pose(3, "t_drink"), wait(2730),
        code('::Rokugan.teaBeat("cough");'), wait(1090),
        code('::Rokugan.teaBeat("drop");'), wait(780),
        dict(src[1], rtKeepClock=True), src[2], setv("G1913"), obj(299)])
    seal = [src[5], pose(0, "t_squat"), wait(490), src[6], src[7],
            code('::Rokugan.teaBeat("seal");'), wait(1250),
            either([flag("NUM_I178", 0)], [src[8]]), setv("G1916"),
            src[9], pose(0, "stand"), obj(302)]
    morning = timed("::Rokugan.clock.hour() >= 6.0 && ::Rokugan.clock.hour() < 12.0",
                    8.3, "Keep watch until morning.", [
                        setv("G1917"), obj(303), wait(340),
                        pose(186, "t_greet"), dict(src[11], rtKeepClock=True)])
    add(ev, event(187, [19, 2, 16, 2], [
        page(tea, VISIT + [flag("G1912"), flag("G1913", False)]),
        page(seal, VISIT + [flag("G1915"), flag("G1916", False)]),
        page(morning, VISIT + [flag("G1916"), flag("G1917", False)])]))


def apply(maps, gvars):
    for k, label in FLAGS.items():
        row = dict(defval=False, name=label, type=1)
        if gvars.setdefault(k, row) != row:
            raise ValueError("Review Isle of Silk flag " + k)
    hall(maps["M305"]["event"])
    guest(maps["M306"]["event"])


def write_kama(project):
    """A field copy of the original Mantis sickle for the two hall guards."""
    from human_fit import Mesh, NORMAL, COLOR, UV
    import cave_mouths as out
    source = project / "resource/native_weapons/W146.mdl"
    target = project / "resource/native_environment"
    mesh = Mesh(source.read_bytes())
    triangles, = mesh.faces
    name = "gusai_kama"
    bounds = out.write_mdl(name, mesh.points * .026,
                           mesh.stream[NORMAL].astype(float) / 32767.,
                           mesh.stream[UV], mesh.stream[COLOR].astype(float) / 255.,
                           [triangles.ravel()])
    materials = source.with_suffix(".pm").read_text().split("material = ", 1)[1]
    text = ('return {\nmodeldata = "' + name + '.mdl"\nbnd = ' + str(bounds) +
            '\nmaterial = ' + materials)
    for ext, data in ((".pm", text.encode()), (".mdl", out.MADE[name + ".mdl"])):
        path = target / (name + ext)
        if not path.exists() or path.read_bytes() != data:
            path.write_bytes(data)
