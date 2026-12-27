"""Move the optional Floating Flowers match to the boat landing.

G1080, G1081, G1082 remain the original remedies, pilfer and marriage
milestones. Never change the main objective, Journal selection or honour cost.
"""
from copy import deepcopy
from math import cos, sin, tau

from kudo_staging import actor, choice, code, either, event, flag, page, setv, wait

FLAGS = {
    "G1980": "Floating Flowers: brewed Ume-baa's cough tea",
    "G1981": "Floating Flowers: Kanemori has had his cup of courage",
    "G1982": "Floating Flowers: Kanemori reached the jetty",
    "G1983": "Floating Flowers: Oyuki has heard the proposal",
    "G1984": "Floating Flowers: Oyuki has answered him",
}
MARKER = """    if( cur == "M424" && !storyOnly && !tid && !::rpgvar["G1082"] &&
        (!::rpgvar["G1960"] || ::rpgvar["G1071"])){
        if( ::rpgvar["G1982"])
            return ::rpgvar["G1983"] && !::rpgvar["G1984"] ? ["M424", 67.5, 7.0] : ["M424", 65.0, 7.0];
        if( ::rpgvar["G1981"]) return ["M424", 59.5, 8.5];
        if( ::rpgvar["G1980"] && !::rpgvar["G1080"]) return ["M424", 70.0, 12.5];
    }"""


def sun(commands):
    # Recheck the hour on either side of a save or a long detour. W is a
    # local to this conversation. Declining never spends the wine.
    return [code("local h = ::Rokugan.clock.hour(); W = h >= 7.0 && h < 18.0;"),
            either([flag("W", False)], [choice("Wait until 7 am for daylight.", [
                code("::Rokugan.waitForSceneHour(7.0); W = true;")], "Come back later.")]),
            either([flag("W")], commands)]


def pose(n, name):
    return code(f'::Rokugan.sceneAction({n}, "{name}");')


def walk(n, x, z, seconds):
    return code(f"::Rokugan.sceneWalk({n}, {x}, {z}, {seconds});")


def drink(n):
    return [code(f"::Rokugan.flowersDrink({n});"), wait(3150), code("::Rokugan.flowersDrink(0);")]


def apply(maps, gvars):
    for key, name in FLAGS.items():
        data = dict(defval=False, name=name, type=1)
        if gvars.setdefault(key, data) != data:
            raise ValueError("Proposal flag already used: " + key)
    ev = maps["M424"]["event"]
    seller, fisher = ev["#12#"], ev["#15#"]
    def wait_for_poster():
        # Explicit page requirements replace the event fallback. Gate the
        # street actor after copying his final reply to the jetty.
        for pg in seller["page"]:
            pg["reqs"] = pg.get("reqs") or []
            if flag("G1067") not in pg["reqs"]:
                pg["reqs"].append(flag("G1067"))

    if "G1981" in str(seller):
        wait_for_poster()
        if "G1984" not in str(ev.get("#192#")) or "G1082" not in str(ev.get("#191#")):
            raise ValueError("Missing the proposal or its reward")
        return
    if (seller["mdlid"] != "EP1131" or fisher["mdlid"] != "EP1132"
            or any(f"#{n}#" in ev for n in range(190, 201))):
        raise ValueError("Review the occupants of the Floating Flowers jetty")
    hello, steal, letter, husband = seller["page"]
    sick, well, wife = fisher["page"]
    brew = sick["cmdblock"][1]["cmdblocks"][0][0]["cmdblocks"][0]
    offer = letter["cmdblock"][2]["cmdblocks"][0][0]
    paid = offer["cmdblocks"][0]
    if (len(brew) != 6 or brew[-1].get("lvar") != "G1080" or paid[0].get("itemid") != "I421"
            or paid[-1].get("lvar") != "G1082" or len(paid) != 13):
        raise ValueError("Check both remedies and the matchmaker's award")
    serve = [*drink(15), *brew[2:]]
    brew[2:] = [pose(0, "t_stir"), wait(1520), pose(0, "stand"), setv("G1980")]
    fisher["page"] = [sick, page([choice("Serve the hot cough tea.", serve)], [flag("G1980")]), well, wife]
    # Leave the original actors and repeat pages in place for older completed
    # games. In a new run both actors move to the river when he sets out.
    # Let the player finish reading the letter before another press can pour the wine.
    steal["cmdblock"][1]["cmdblocks"][0][1]["cmdblocks"][0].append(wait(380))
    offer["cmdblocks"][0] = sun([
        paid[0], *drink(12), pose(12, "t_greet"), wait(700), walk(12, 59.5, 8.5, 2.9), wait(3000),
        setv("G1981")])
    step = [walk(190, 65.0, 7.0, 2.85), wait(2970), setv("G1982"), paid[1]]
    ev["#190#"] = event(190, [119, 4, 17, 3], [page([
        choice("Follow Kanemori to Oyuki's jetty.", sun(step), "Wait here.")])], seller["mdlid"])

    # The original dock posts flank the boat. Leave an approach from the
    # street down the centre. Replace arriving townsfolk with standing actors
    # at their final marks so a reload doesn't put them back up the street.
    gather, cheer = [], []
    for i, (model, x0, z0, x, z) in enumerate((
            ("EP387", 61.0, 9.0, 63.0, 7.0), ("EP390", 62.5, 10.0, 63.5, 8.5),
            ("EP392", 72.0, 9.5, 69.0, 8.5), ("EP394", 73.0, 8.5, 70.0, 7.0))):
        n = 193 + i
        d = 1 if i < 2 else 3
        ev[f"#{n}#"] = actor(n, [int(2*x0), 4, int(2*z0), d], model,
                              [flag("G1982"), flag("G1983", False)])
        ev[f"#{n+4}#"] = actor(n+4, [int(2*x), 4, int(2*z), d], model,
                                [flag("G1983"), flag("G1082", False)])
        gather.append(walk(n, x, z, 1.5 + .19*i))
        cheer.append(pose(n+4, "t_greet" if i % 2 else "t_call"))
    ask = [pose(192, "stand"), *gather, wait(2130), paid[2], pose(191, "rei"), wait(730), pose(191, "stand"), paid[3],
           setv("G1983")]
    answer = [pose(192, "t_greet"), wait(430), setv("G1984"), wait(1340), paid[4],
              pose(192, "stand"), wait(970), paid[5], *cheer, wait(980), paid[6]]
    reward = [pose(191, "rei"), wait(660), pose(191, "stand"), *paid[7:]]
    ev["#191#"] = event(191, [130, 4, 14, 1], [
        page([], trigger=0),
        page([choice("Give Kanemori room to ask her.", sun(ask))], [flag("G1983", False)]),
        page([choice("Speak to Kanemori about the match.", reward)], [flag("G1984"), flag("G1082", False)]),
        deepcopy(husband)], seller["mdlid"])
    ev["#192#"] = event(192, [135, 4, 14, 3], [
        page([], trigger=0),
        page([choice("Listen for Oyuki's answer.", sun(answer))], [flag("G1983"), flag("G1984", False)]),
        deepcopy(wife)], fisher["mdlid"])
    # Page gates must also work for
    # a player who walks behind Kanemori without ever leaving the village.
    for n, gates in ((12, [flag("G1981", False)]), (15, [flag("G1981", False)]),
                     (190, [flag("G1981"), flag("G1982", False)]),
                     (191, [flag("G1982")]), (192, [flag("G1981")])):
        for pg in ev[f"#{n}#"]["page"]:
            pg["reqs"] = (pg["reqs"] or []) + deepcopy(gates)
    wait_for_poster()


def write_hat(project):
    """A woven kasa. The crown follows the actor's head until she lifts it."""
    import numpy as np
    import cave_mouths as mesh
    env = project / "resource/native_environment"
    points, normals, colors, faces = [], [], [], []
    # (radius, height) from the opening to the lip and back to the top.
    rings = ((.145, .065), (.425, -.05), (.428, -.027), (.211, .067),
             (.205, .098), (.164, .156), (.080, .190), (.001, .198))
    for i, ((r, y), (rr, yy)) in enumerate(zip(rings, rings[1:])):
        for j in range(64):
            start = len(points)
            shade = [(.90, .62, .33), (.82, .52, .27), (.72, .40, .16), (.84, .53, .26)][j % 4]
            if i == 3:
                shade = (.52, .05, .09)
            elif i == 1:
                shade = (.39, .19, .07)
            for radius, h, a in ((r, y, j), (rr, yy, j), (rr, yy, j+1), (r, y, j+1)):
                t = tau*a/64
                points.append((radius*cos(t), h, radius*sin(t)))
                normal = np.array(((yy-y)*cos(t), r-rr, (yy-y)*sin(t)))
                normals.append(normal / np.linalg.norm(normal))
                colors.append((*shade, 1.))
            faces.extend((start, start+1, start+2, start, start+2, start+3))
    key = "flowers_oyuki_kasa"
    b = mesh.write_mdl(key, np.array(points), np.array(normals), np.zeros((len(points), 2)),
                       np.array(colors), [faces])
    mesh.write_pm(key, key, b, [("woven", "cm_white.png", 0xffffff, .91, 0, False)])
    for ext in (".pm", ".mdl"):
        file = env / (key + ext)
        if not file.exists() or file.read_bytes() != mesh.MADE[file.name]:
            file.write_bytes(mesh.MADE[file.name])
