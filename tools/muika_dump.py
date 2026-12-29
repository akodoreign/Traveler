"""Make the Isle of Silk mortician, examination and Yosai separate contacts."""
from kanemori_proposal import pose
from kudo_staging import code, either, event, flag, msg, obj, page, setv, wait
from poisoned_tea import add

OBJECTIVES = (
    "Find Muika by the straw mat at the dump above the sea.",
    "Lift the tarp at the west end of Muika's mat.",
    "Listen to the earth at the foot of the refuse heap.",
    "Climb the heap and speak to Togashi Yosai.",
)
FLAGS = {
    "G1805": "Silk: reached the dump after the poisoning",
    "G1806": "Silk: Muika pointed out the body",
    "G1807": "Silk: inspected Nobue's arm",
    "G1808": "Silk: heard the earth kami",
    "G1809": "Silk: Yosai put his persimmon aside",
}
HERE = [flag("G711"), flag("G712", False)]


def apply(maps, gvars):
    for key, label in FLAGS.items():
        row = dict(defval=False, name=label, type=1)
        if gvars.setdefault(key, row) != row:
            raise ValueError("Review mortician flag " + key)
    ev = maps["M307"]["event"]
    entry = ev["#4#"]["page"][1]
    if flag("G1805", False) in entry["reqs"]:
        return
    src = entry["cmdblock"][0]["cmdblocks"][0]
    if len(src) != 33 or src[22].get("playerid") != "P132" or src[32].get("rvar") != 88:
        raise ValueError("Review Yosai's arrival at the dump")
    entry["reqs"] = HERE + [flag("G1805", False)]
    entry["cmdblock"] = [setv("G1805"), obj(307)]
    # Keep Muika's two existing Discern pages, including old G730 saves.
    ev["#3#"]["pos"] = [46, 4, 25, 2]
    ev["#5#"]["pos"] = [46, 4, 24, 2]
    ev["#5#"]["page"].append(page([
        pose(3, "t_greet"), wait(690), *src[1:5], setv("G1806"), obj(308)],
        HERE + [flag("G1805"), flag("G1806", False)]))
    add(ev, event(183, [40, 4, 25, 2], [page([
        pose(0, "t_squat"), wait(460), code('::Rokugan.dumpBeat("lift");'), wait(940),
        src[5], src[6], setv("G1807"), pose(0, "stand"), obj(309)],
        HERE + [flag("G1806"), flag("G1807", False)])]))
    add(ev, event(184, [50, 4, 21, 2], [page([
        code('::Rokugan.dumpBeat("earth");'), wait(720), src[7],
        code('::Rokugan.dumpBeat("cry");'), wait(570), src[8], src[9],
        setv("G1808"), obj(310)],
        HERE + [flag("G1807"), flag("G1808", False)])]))
    # Test actual membership on this saved party. Do not insert a second
    # P132 or spend an occupied slot. G608 also controls his inn appearance.
    member = '::rpgstat.members.indexOf(::rpgstat.playermap["P132"]) >= 0'
    recruit = [
        code('::Rokugan.dumpBeat("bite");'), wait(1880), src[10], *src[11:15],
        setv("G1809"), wait(460), *src[15:22], src[24],
        code("W = " + member + ";"),
        either([flag("W")], [src[25]], [
            code("W = ::Rokugan.partyCount() < ::Rokugan.partyCap();"),
            either([flag("W")], [src[22], src[23]]),
            code("W = " + member + ";"),
            either([flag("W")], [setv("G608"), src[27]], [
                setv("G608", False),
                msg("(Party full. Find Yosai at the Isle of Silk guest house when a place opens.)")])]),
        src[26], *src[28:]]
    add(ev, event(185, [53, 8, 17, 2], [page(recruit, HERE + [flag("G1808")])]))


def write_props(project):
    """A covered mat, the cloth rolled back over it and Yosai's fruit."""
    from math import cos, pi, sin, tau
    import numpy as np
    import cave_mouths as mesh

    def bundle(name, shapes):
        points, normals, colors, faces = [], [], [], []
        for pos, axes, color, tilt in shapes:
            offset = len(points)
            rot = np.array([[cos(tilt), -sin(tilt), 0], [sin(tilt), cos(tilt), 0], [0, 0, 1]])
            for i in range(13):
                a = i * pi / 12
                for j in range(20):
                    b = j * tau / 20
                    d = np.array([sin(a) * cos(b), cos(a), sin(a) * sin(b)])
                    normal = rot @ (d / axes)
                    normals.append(normal / np.linalg.norm(normal))
                    points.append(pos + rot @ (d * axes))
                    colors.append((*color, 1.))
                    if i:
                        l, r = offset + 20 * (i - 1) + j, offset + 20 * (i - 1) + (j + 1) % 20
                        faces.extend((l, r, l+20, l+20, r, r+20))
        finish(name, points, normals, colors, faces)

    def finish(name, points, normals, colors, faces):
        bounds = mesh.write_mdl(name, np.array(points), np.array(normals),
                                np.zeros((len(points), 2)), np.array(colors), [faces])
        mesh.write_pm(name, name, bounds, [(name, "cm_white.png", 0xffffff, .78, 0, False)])
        for ext in (".pm", ".mdl"):
            path = project / "resource/native_environment" / (name + ext)
            if not path.exists() or path.read_bytes() != mesh.MADE[path.name]:
                path.write_bytes(mesh.MADE[path.name])

    # A single clean forearm in front of the folded robe is the clue.
    linen, sash, arm = (.86,.83,.69), (.41,.46,.45), (.64,.42,.28)
    bundle("gusai_shroud", [
        ((-.58,.117,0.),(.162,.159,.142),linen,0.),
        ((-.252,.124,0.),(.291,.179,.234),linen,.09),
        ((.32,.098,0.),(.461,.142,.192),linen,-.04),
        ((.036,.122,0.),(.069,.146,.192),sash,0.),
        ((-.258,.144,-.196),(.173,.079,.106),sash,-.06),
        ((-.012,.143,-.245),(.171,.051,.058),arm,-.09),
        ((.15,.124,-.246),(.067,.041,.061),arm,0.),
        ((.63,.085,0.),(.051,.122,.144),sash,-.04)])
    fruit = [((0.,0.,0.),(.103,.086,.096),(.98,.265,.026),0.),
             ((0.,.089,0.),(.011,.029,.009),(.184,.095,.028),-.16)]
    for side in (-1,1):
        fruit.append(((side*.028,.078,0.),(.043,.011,.027),(.2,.35,.066),side*-.21))
    bundle("gusai_persimmon", fruit)

    # Low folds run to the edge of the mat. A woven stripe makes the moving
    # front edge legible even with the camera fully zoomed out.
    points, normals, colors, faces = [], [], [], []
    for i in range(33):
        x = (i-16) * .055
        for j in range(21):
            z = (j-10) * .049
            t = max(0., 1.-(x/.89)**6) * max(0., 1.-(z/.5)**4)
            y = .048 + t**.42 * (.326-.063*x) + .022 * sin(i*1.88+j*.23)
            n = np.array([x**7*7., .93, z**3*14.])
            normals.append(n / np.linalg.norm(n))
            points.append((x,y,z))
            c = (.76,.57,.28) if j in (1,3,18) else (.146,.29,.32)
            colors.append((*c,1.))
            if i and j:
                k = len(points)-1
                faces.extend((k-22,k-21,k-1,k-1,k-21,k))
    finish("gusai_tarp", points, normals, colors, faces)
