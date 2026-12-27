"""Michio's Last Hunt. The side-story journal owns navigation, never G1227."""
from copy import deepcopy
import json
from kudo_staging import actor, choice, code, event, flag, go, msg, page, setv, wait
from temple_hospital import add


TITLE = "Kaiu Wall - the lower nest"
FLAGS = {
    "G1985": "Last Hunt: Michio has spread out the evidence",
    "G1986": "Last Hunt: examined the scribe's admission",
    "G1987": "Last Hunt: agreed to follow the tunnel map",
    "G1988": "Last Hunt: descended with Goro and Michio",
    "G1989": "Last Hunt: Goro attending the briefing",
    "G1968": "Last Hunt: defeated the nest",
    "G1969": "Last Hunt: lit the silk",
}
READY = [flag(k) for k in ("G286", "G233", "G234", "G235", "G236")] + [flag("G1213", False)]
OBJECTIVES = (
    "Read the Yogo scribe's admission beside Fujio's letters at the garrison table.",
    "Check the goblin's map at the other end of the table with Mai.",
    "Take the goblin's route through the north gate of the Kaiu Wall garrison.",
    "Follow the lanterns east from the tunnel mouth. Clear the nest under the Wall.",
    "Burn the silk and bones in the nest. Stay with Michio until the embers die.",
)
# Keep the witness's words exactly as heard at M539 #14. This is a written
# record. Michio's existing spoken identification names the culprit behind it.
ADMISSION = ("The Yogo scribe admits he copied Fujio's hand on the forged letters. "
             "His statement reads, “A woman paid me! Lovely, she was. Blue eyes. I never saw her face again.”")
SKETCH = ("Mai's prisoner drew the roller-stone in thick black ink. A thin line of jade dust marks the safe way "
          "past the third stone and down under the Wall.")


def contact(n, pos, reqs, commands, width=.45):
    node = event(n, pos, [page(commands, reqs, 1)])
    node["mdl"]["r"] = [0, 1., 0, width, 1., .6]
    return node


def gate_briefing(person):
    # selectPage tests a page's own conditions instead of falling back to
    # reqs0 whenever they exist. The four replies all need the same witnesses
    # and chapter state as the rest of the table, including on a return visit.
    if person.get("reqs0") != READY or len(person["page"]) != 4:
        raise ValueError("Review the Last Hunt briefing")
    for p in person["page"]:
        p["reqs"] = deepcopy(READY) + [q for q in p["reqs"] if q not in READY]


def yard(road, person, original, team):
    start = deepcopy(original)
    decision = start[-1]
    decision["cmdblocks"][0] = [setv("G1617"), setv("G1987"),
                                 msg("The marked tunnel leads down from the north gate.")]
    active = READY + [flag("G1987", False)]
    # Seats lie west of the main road. Keep the archers, barracks doorway
    # and the other hirings clear. The sixth seat belongs to Goro.
    # Walk Goro from his actual post behind the targets. The numbered
    # slots differ on a regenerated map. A recruited Goro has no such post.
    def post(model):
        key, = [k for k,e in road.items() if e.get("mdlid")==model and
                flag("G286" if model=="EP1169" else "G292") in (e.get("reqs0") or [])]
        return int(key.strip("#"))
    def goro(x,z):
        return code('local n=::rpgvar["G292"] ? (::rpgvar["G1343"] ? 190 : %d) : %d; '
                    '::Rokugan.sceneWalk(n, %.1f, %.1f, 1.85);' % (post("EP381"),post("EP1169"),x,z))
    person.update(pos=[36,3,24,2], reqs0=deepcopy(READY))
    person["page"] = [
        page([msg("The marked tunnel leads down from the north gate.")], [flag("G1987")]),
        page([msg("Fujio has laid the scribe’s statement next to the forged letters.")],
             [flag("G1985"),flag("G1986",False)]),
        page([msg("Mai has the goblin’s map at the far end of the table.")],
             [flag("G1986"),flag("G1987",False)]),
        page([setv("G1989"), wait(250), goro(17.0,14.25), wait(1900), *start[:2],
              code('::Rokugan.sceneAction(0,"rei");'), wait(480),
              goro(25.5,15.5), wait(1900),
              setv("G1985"), setv("G1989", False)], [flag("G1985", False)]),
    ]
    gate_briefing(person)
    for (_, node), pos in zip(team, ([31,3,26,2], [29,3,24,1], [35,3,26,2], [33,3,26,2])):
        node.update(pos=pos, reqs0=deepcopy(READY))
    add(road, actor(190, [41,3,29,3], "EP381", [flag("G1989"), flag("G292"), flag("G1343")]))
    add(road, contact(191,[34,3,24,2], active+[flag("G1985")], [
        choice("Unfold the scribe's statement.", [
            code("::rpgstage.rtHunt.paper=1.0;"), wait(500), start[2], msg(ADMISSION),
            *start[3:6], code("::rpgstage.rtHunt.paper=0.0;"), setv("G1986")])]))
    add(road, contact(192,[31,3,24,2], active+[flag("G1986")], [
        choice("Trace the route on the goblin's map.", [
            code("::rpgstage.rtHunt.paper=2.0;"), wait(500), start[6], msg(SKETCH),
            code("::rpgstage.rtHunt.paper=0.0;"),decision])]))


def chamber(commands):
    # Source adds G1617 before the first guest in postprocessing.
    if commands[0] == setv("G1617"):
        commands = commands[1:]
    # Each arrival checks capacity after the previous guest's turn.
    joins, intro, alarm = commands[:-7], commands[-7], commands[-6:-4]
    fight, release, result = commands[-4], commands[-3:-1], commands[-1]
    if (fight.get("gid") != 170 or len(joins) != 4 or
            [c["playerid"] for c in release] != ["P123", "P124"] or
            [c["cmdblocks"][0][0]["playerid"] for c in joins if c["cmd"] == "cmd_if"] != ["P124", "P123"]):
        raise ValueError("Review the Last Hunt party and encounter")
    win, loss = result["cmdblocks"]
    if win[2].get("text") != '"One thing unmade."' or win[-2].get("num") != 3:
        raise ValueError("Review Mai's testimony and the hunt reward")
    back = [*release, setv("G1988",False), go("M101",19.5,20.5)]
    result["cmdblocks"] = [[setv("G1968")], [*loss, *deepcopy(back)]]
    cave = {}
    add(cave, contact(1,[25,3,19,2], [], [
        choice("Climb back to the garrison.", deepcopy(back))],1.15))
    for n, pos, mdl in [(2,[30,3,21,2],"EP382"), (3,[31,3,17,0],"EP385"),
                         (4,[39,3,21,2],"EP384"), (5,[49,3,22,2],"EP383")]:
        add(cave, actor(n,pos,mdl,[]))
    add(cave, event(6,[38,3,20,2],[page([intro,setv("G1988")], [flag("G1968",False),flag("G1988",False)],6)]))
    for n, pos, mdl in [(7,[61,3,21,3],"EP208"),(8,[59,3,18,3],"EP110"),(9,[58,3,22,3],"EP116")]:
        add(cave, actor(n,pos,mdl,[flag("G1968", False)]))
    add(cave, contact(10,[56,3,20,3],[flag("G1968",False)], [
        choice("Fight the creatures in the nest.", [*alarm, fight, result])],1.6))
    add(cave, contact(11,[58,3,20,3],[flag("G1968"), flag("G1213",False)], [
        choice("Set fire to the silk.", [
            code('::Rokugan.sceneAction(0, "t_squat");'), wait(520),
            setv("G1969"), wait(1150), win[0], wait(2350),
            code('::Rokugan.sceneAction(0, "stand");'), *win[1:],
            *back])],1.7))
    gate = contact(193,[39,3,44,2],READY+[flag("G1987"), flag("G1988",False)], [
        choice("Descend the old trap tunnels.", [*joins, go("M498",16.,9.5)])],1.55)
    barrier=event(12,[63,3,20,2],[page([
        msg("Fallen stone seals the passage beyond the nest."),
        dict(cmd="cmd_move",dirbase=0,movespd=3,movetype="walk",playani=True,
             pos=[-2.,0],wait=True,who=1)],trigger=5)])
    barrier["mdl"]["r"]=[0,1.,0,.55,1.,3.5]
    add(cave,barrier)
    return gate, cave


def apply(maps, gvars):
    for key, text in FLAGS.items():
        data = dict(defval=False,name=text,type=1)
        if gvars.setdefault(key,data) != data:
            raise ValueError("Review hunt flag " + key)
    if "M498" in maps and maps["M498"]["name"] != TITLE:
        raise ValueError("Review M498")
    road = maps["M101"]["event"]
    if "G1985" in str(road.get("#191#")):
        if not maps.get("M498",{}).get("event",{}).get("#11#"):
            raise ValueError("Rebuild M101 to restore the lower nest")
        person, = [e for e in road.values() if e.get("mdlid")=="EP1170" and e.get("reqs0")==READY]
        gate_briefing(person)
        return
    # Raw M101 numbers the group one slot later than the fitted garrison.
    person, = [e for e in road.values() if e.get("mdlid")=="EP1170" and e.get("reqs0")==READY]
    team = [(n,e) for n,e in road.items() if e.get("reqs0")==READY and
            e.get("mdlid") in ("EP382","EP383","EP384","EP385")]
    team.sort(key=lambda item:item[1]["mdlid"])
    if len(team)!=4:
        raise ValueError("Review the four Kyuden Hida guests")
    original = person["page"][0]["cmdblock"]
    gate, events = chamber(deepcopy(original[7]["cmdblocks"][0]))
    yard(road, person, original, team)
    add(road, gate)
    room = {k:deepcopy(v) for k,v in maps["M170"].items() if k!="event"}
    room.update(event=events, name=TITLE)
    room["camwork"]["viewport"]=9.3
    maps["M498"]=room


def write_fire(env):
    """Tapered flames, ivory at the heart and red at the tips."""
    from math import cos, sin, tau
    import numpy as np
    import cave_mouths as mesh
    key = "hunt_silk_fire"
    points, normals, colors, faces = [], [], [], []
    for dx, dz, scale, sign in ((.0,.0,1.,1),(.13,.05,.54,-1),(-.1,-.09,.58,1),(.03,-.13,.42,-1)):
        for radius, h, drift, g, b in (
            (.11, .00, .00, .37, .02), (.15, .18, .02, .95, .44), (.10, .36, .00, .49, .02),
            (.08, .49, -.05, .25, .00), (.04, .72, .03, .09, .00), (.001, .88, .11, .02, .00)):
            first=len(points)
            for j in range(9):
                a=tau*j/9
                points.append((dx+scale*(radius*cos(a)+sign*drift), h*scale, dz+scale*radius*sin(a)))
                normals.append((cos(a), 0., sin(a)))
                colors.append((1., g, b, 1.))
                if h:
                    i, k = first+j, first+(j+1)%9
                    faces.extend((i-9,i,k, i-9,k,k-9))
    bounds = mesh.write_mdl(key, np.array(points), np.array(normals), np.zeros((len(points),2)),
                            np.array(colors), [faces])
    mesh.write_pm(key, key, bounds, [("flame", "cm_white.png", 0xffffff, .93, 218, False)])
    for ext in (".pm", ".mdl"):
        file = env / (key + ext)
        if not file.exists() or file.read_bytes()!=mesh.MADE[file.name]:
            file.write_bytes(mesh.MADE[file.name])


def write_room(project):
    bw, env = project/"data/mapdata",project/"resource/native_environment"
    write_fire(env)
    row=json.loads((env/"index.json").read_bytes())["M170"]
    row["placements"] += [
        ["fever_mori_webs",20.25,1.61,10.45,1.2,.15],
        ["fever_mori_webs",25.25,1.65,11.20,1.5,.12],
        ["phx_coast_tide_boulders",32.75,1.48,9.72,2.3,1.51],
    ]
    path=env/"rows/M498.json"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes((json.dumps(row,indent=2)+"\n").encode())
    (bw/"M498.bw").write_bytes((bw/"M170.bw").read_bytes())
