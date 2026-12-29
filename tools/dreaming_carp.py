"""S08, What Is in the Box. Keep the timing, actions and dialogue of the inn scene."""
from copy import deepcopy
from kudo_staging import actor, choice, code, either, event, flag, msg, obj, page, setv, wait

OBJECTIVES = (
    "Meet Hana at the Dreaming Carp's tea table at dawn.",
    "Sleep on the west futon at the Dreaming Carp after 10 pm.",
    "Close the Iron Box on Mitsue's pillow.",
    "Meet Norie's courier at the Dreaming Carp entrance at dawn.",
    "Read Norie's letter at the tea table beside the Iron Box.",
    "Say goodbye to Hana at the Dreaming Carp door.",
)
FLAGS = {
    "G1940": "Dreaming Carp: back from the marsh",
    "G1941": "Dreaming Carp: spoke to Hana at dawn",
    "G1942": "Dreaming Carp: the lid on the pillow",
    "G1943": "Dreaming Carp: shut the box",
    "G1944": "Dreaming Carp: the courier at the door",
    "G1945": "Dreaming Carp: received Norie's letter",
    "G1946": "Dreaming Carp: read the letter",
    "G1947": "Dreaming Carp: Hana has left",
}
MARKER = """    if( pid == "P105" && ::rpgvar["G859"] && !::rpgvar["G861"] && !::rpgvar["G877"] && ("M354" in road.dist)){
        if( !::rpgvar["G1941"]) return ["M354", 8.5, 9.0];
        if( !::rpgvar["G1943"]) return ["M354", 11.5, 10.5];
        if( !::rpgvar["G1945"] || ::rpgvar["G1946"]) return ["M354", 4.5, 6.5];
        return ["M354", 8.5, 9.0];
    }"""


def until(start, end):
    return [flag("G859"), flag("G861", False), flag("G877", False), flag(start), flag(end, False)]


def objective(n):
    return [obj(n), msg("Objective: " + OBJECTIVES[n - 260])]


def appointment(body, night=False):
    test = "h >= 22.0 || h < 4.0" if night else "h >= 5.0 && h < 7.0"
    hour, label = (22, "Wait until 10 pm.") if night else (6, "Wait until dawn.")
    return [code("local h = ::Rokugan.clock.hour(); W = " + test + ";"),
            either([flag("W")], body, [
                choice(label, [code("::Rokugan.waitForSceneHour(%d.0);" % hour)] + deepcopy(body),
                       "Come back later.")])]


def walk(n, x, z, seconds):
    return [code(f"::Rokugan.sceneWalk({n}, {x}, {z}, {seconds});"), wait(round(seconds * 1000) + 150)]


def move(n, clip, ms):
    return [code(f'::Rokugan.sceneAction({n}, "{clip}");'), wait(ms)]


def apply(maps, gvars):
    for key, label in FLAGS.items():
        entry = dict(defval=False, name=label, type=1)
        if gvars.setdefault(key, entry) != entry:
            raise ValueError("Flag already assigned: " + key)
    ev = maps["M354"]["event"]
    if "G1940" in str(ev["#5#"]):
        if any(f"#{i}#" not in ev for i in range(191, 198)):
            raise ValueError("Dreaming Carp stage is incomplete")
        return
    if any(f"#{i}#" in ev for i in range(191, 198)):
        raise ValueError("Check reserved Dreaming Carp events")
    raw = ev["#5#"]["page"][-1]["cmdblock"][0]["cmdblocks"][0]
    if (raw[0].get("lvar") != "G877" or "G865" not in str(raw[4]) or
            "G860" not in str(raw[10:16]) or "G861" not in str(raw[18:]) or
            "P136" not in str(raw[18]) or not raw[16].get("text", "").startswith("The Fox will remember")):
        raise ValueError("Review S08 before restaging the Dreaming Carp")

    # Break at sentence boundaries. The unsplit lines would fire DN_SCENES a
    # second time, turning a 01:00 arrival into 22:00 the following evening.
    dawn, table = raw[1]["text"].split(". ", 1)
    dream, after = raw[5]["text"].split(". ", 1)
    wake, shut = after.rsplit(". ", 1)
    start = [flag("G859"), flag("G861", False), flag("G877", False)]
    ev["#5#"] = event(5, [15, 2, 15, 2], [page([], trigger=0),
        page([setv("G1940"), obj(260)], start + [flag("G1940", False)], trigger=6)])
    hana = ev["#4#"]["mdlid"]
    if hana != "EP630":
        raise ValueError("Check Hana's actor in M354")
    ev["#4#"] = actor(4, [19, 2, 19, 3], hana, start + [flag("G1941", False)])
    # Rui is already a visible party member under G865 until raw[18].
    # A second EP631 at the table would duplicate her when she follows Mitsue.
    morning = [msg(dawn + "."), msg(table), *move(4, "rei", 520), *raw[2:5],
               *walk(4, 10.5, 10.5, 0.8), setv("G1941"), *objective(261)]
    read = [*raw[7:16], *walk(197, 9.8, 7.1, 1.25), *walk(197, 9.3, 6.5, 0.4),
            *walk(197, 4.5, 6.5, 1.9), setv("G1946"), *objective(265)]
    ev["#191#"] = event(191, [17, 2, 18, 0], [
        page(appointment(morning), until("G1940", "G1941")),
        page([choice("Unfold Norie's letter.", read)], until("G1945", "G1946"))])
    # Use the fitted room's real bedding. The player can walk away or save
    # with the box open. Neither sleep nor the clock is replayed on return.
    sleep = [*move(0, "t_doze", 500),
             dict(cmd="cmd_screenfxon", sfxid="color0", color=0x120A24D0, num=1, time=650),
             wait(780), msg(dream + "."), setv("G1942"),
             dict(cmd="cmd_screenfxoff", sfxbits=7, time=750), wait(850),
             *move(0, "stand", 50), msg(wake + "."), *objective(262)]
    close = [*move(0, "t_squat", 680), setv("G1943"), wait(820), *move(0, "stand", 80),
             msg(shut), *objective(263)]
    ev["#192#"] = event(192, [23, 2, 21, 0], [
        page(appointment(sleep, night=True), until("G1941", "G1942")),
        page([choice("Close the lid.", close)], until("G1942", "G1943"))])

    receive = [setv("G1944"), wait(370), *walk(194, 4.15, 6.4, 0.55), raw[6],
               *move(194, "t_greet", 720), msg("For your hands alone.", "Bayushi courier"),
               setv("G1945"), *walk(194, 3.5, 6.0, 0.5), setv("G1944", False), *objective(264)]
    ev["#193#"] = event(193, [9, 2, 13, 0], [
        page(appointment(receive), until("G1943", "G1945"))])
    ev["#194#"] = actor(194, [7, 2, 12, 1], "EP675", start + [flag("G1944")])
    # Rest beside the second mattress during the night, then return to the
    # tea table at dawn. Use a new actor at the exit for a reload mid-scene.
    ev["#195#"] = actor(195, [21, 2, 21, 1], hana, until("G1941", "G1944") + [flag("G1945", False)])
    ev["#197#"] = actor(197, [19, 2, 19, 3], hana, until("G1945", "G1946"))
    farewell = [*move(196, "rei", 580), raw[16], *walk(196, 3.5, 6.0, 0.9),
                setv("G1947"), wait(380), raw[17], raw[18], raw[0], *raw[19:]]
    ev["#196#"] = event(196, [9, 2, 13, 1], [
        page(farewell, until("G1946", "G1947"))], hana)


def write_box(project):
    # Reuse the hinged storehouse mesh with an independent iron finish.
    # Leave the source wood materials (shared by other maps) alone.
    env = project / "resource/native_environment"
    for part in ("chest", "lid"):
        base = (env / ("hoshi_storehouse_" + part + ".pm")).read_text(encoding="utf8")
        if "basecol = 0xffffffff" not in base:
            raise ValueError("Check the Dreaming Carp box material")
        out = env / ("kudo_iron_" + part + ".pm")
        body = base.replace("basecol = 0xffffffff", "basecol = 0x474c60ff").encode()
        if not out.exists() or out.read_bytes() != body:
            out.write_bytes(body)
