"""Stage The Bent Sword on the existing Kaiu Wall and preserve both chapter windows."""
from copy import deepcopy

from kudo_staging import actor, choice, code, either, event, flag, go, msg, page, setv, wait
from kanemori_proposal import pose, walk
from temple_hospital import add

FLAGS = {
    "G1908": "Bent Sword: Kenzo has taken the intact blade upstairs",
    "G1909": "Bent Sword: the troll has fallen over the parapet",
    "G1910": "Bent Sword: Yosai at the stair",
    "G1911": "Bent Sword: fallen back to the foot of the stair",
}
OBJECTIVES = (
    "Follow Goro up the east stair at the Kaiu Wall. Catch up with Kenzo on the tower.",
    "Stand with Goro against the troll on the tower, up the east stair at the Kaiu Wall.",
    "Speak to Goro beside the broken blade, up the east stair at the Kaiu Wall.",
)
EARLY = [flag("G255"), flag("G270", False)]
LATE = [flag("G286")]
OPEN = [flag("G292", False)]
UP = [flag("G1616")]


def beat(name):
    return code(f'::Rokugan.swordBeat("{name}");')


def windows(*pages):
    """Pair a page with each original chapter check. The intervening court stays closed."""
    return [dict(pg, reqs=window + OPEN + (pg["reqs"] or []))
            for window in (EARLY, LATE) for pg in pages]


def at_tower(n, x, z, facing, model, *pages):
    node = event(n, [x, 17, z, facing], windows(*pages), model)
    node["reqs0"] = UP
    for pg in node["page"]:
        pg["reqs"] = UP + pg["reqs"]
    return node


def source(block):
    # G1616 is inserted either by the Journal migration or here, after the run.
    choice_cmd = deepcopy(block[-1])
    yes, no = choice_cmd["cmdblocks"]
    if yes[0] == setv("G1616"):
        yes.pop(0)
    if (len(yes) != 11 or yes[8].get("gid") != 25 or yes[9].get("playerid") != "P123"
            or choice_cmd.get("text0") != "Go up with Goro."):
        raise ValueError("Review Goro's tower branch")
    return choice_cmd, yes, no


def yard(road, posts, loss):
    for no, person in posts:
        old = deepcopy(person["page"][0]["cmdblock"])
        prompt, _, decline = source(old)
        # Leave the original actor on his post for Michio's later briefing.
        accept = [beat("rise"), pose(no, "stand"), wait(370),
                  walk(202, 38., 15.68, 2.12), wait(290), walk(no, 38., 15.65, 2.38),
                  wait(2450), setv("G1908"), setv("G1616"), msg(OBJECTIVES[0])]
        prompt["cmdblocks"] = [accept, [pose(202, "stand"), *decline]]
        person.update(pos=[51,3,31,2], page=[
            page([*old[:4], beat("horn"), pose(202, "t_call"), wait(1450),
                  beat("dust"), old[4], old[5], prompt], [flag("G1616",False)]),
            page([], [flag("G1616"),flag("G1989")], 0),
        ])
        # The engine can create the actor even when reqs0 disallows the
        # interaction. Gate its page too, so the two posts never overlap.
        for pg in person["page"]:
            pg["reqs"] = person["reqs0"] + pg["reqs"]
    add(road, event(202,[53,3,32,2],windows(page([], [flag("G1616",False)], 0)), "EP347"))
    add(road, event(203,[85,3,31,3],windows(page([
        either([flag("G1908")], [msg(OBJECTIVES[0])], [msg(OBJECTIVES[1])])],
        [flag("G1616"),flag("G1909",False),flag("G1989",False)])), "EP381"))
    # "It's still up there" belongs at the foot of the stair. Re-entry
    # clears this one-shot page before the player can head back up.
    add(road, event(204,[83,3,29,0],[page([
        wait(260),pose(203,"rei"),wait(490),loss,setv("G1911",False)],
        [flag("G1911")],6)]))


def tower(wall, yes):
    # Keep the exact joined-party checks and Goro's level floor. The temporary
    # slot belongs to this one battle only. Free travel never borrows a guest.
    check, party, join, ready, joins, strike, broken, now, battle, leave, result = deepcopy(yes)
    exit_cmd, clear, line, note = party["cmdblocks"][0]
    party["cmdblocks"][0] = [exit_cmd, clear, setv("G1910"), wait(240),
        pose(213,"rei"), wait(460), line, walk(213,15.,5.4,1.), wait(1060),
        setv("G1910",False), note]
    won, lost = result["cmdblocks"]
    if won[6] != setv("G292") or len(lost) != 1:
        raise ValueError("Check the Troll-Breaker upgrade")
    result["cmdblocks"] = [
        [beat("finish"), walk(210,20.8,8.7,.58), wait(620), pose(210,"atk_slash"),
         wait(305), beat("fall"), wait(1680), won[0], walk(210,19.,7.,.84),
         wait(900), pose(210,"stand"), setv("G1909")],
        [pose(0,"sit"), beat("help"), wait(620), pose(0,"stand"),
         wait(340),setv("G1911"),go("M101",41.5,14.5)],
    ]
    fight = [check, party, join, ready, joins, pose(210,"fight"), now,
             battle, leave, result]
    # An old loss has G1616 but predates G1908. Its blade is already broken.
    add(wall, at_tower(210,38,14,1,"EP381",
        page([], [flag("G1908")], 0),
        page([choice("Stand with Goro.",fight,"Fall back.")],
             [flag("G1908",False),flag("G1909",False)]),
        page([pose(211,"damage"),won[1],pose(210,"laugh"),won[2],wait(630),
              beat("pride"),won[3],pose(0,"nod"),won[4],pose(210,"rei"),wait(620),
              *won[5:]], [flag("G1909")]),
    ))
    add(wall, at_tower(211,44,14,0,"EP347",
        page([beat("charge"),walk(211,21.8,8.5,.48),wait(525),pose(211,"atk_overhead"),
              wait(355),beat("break"),wait(620),strike,broken,walk(211,22.,7.,.7),
              wait(745),pose(211,"stand"),setv("G1908",False)],
             [flag("G1908")]),
        page([], [flag("G1908",False)],0),
    ))
    add(wall, at_tower(212,43,19,2,"EP121",page([], [flag("G1909",False)],0)))
    add(wall, actor(213,[35,17,13,1],"EP309",[flag("G1910")]))


def apply(maps,gvars):
    for k,name in FLAGS.items():
        data = dict(defval=False,name=name,type=1)
        if gvars.setdefault(k,data) != data:
            raise ValueError("Review Bent Sword flag " + k)
    road, wall = (maps[m]["event"] for m in ("M101","M100"))
    posts = [(int(k.strip("#")),node) for k,node in road.items()
             if node.get("mdlid")=="EP1169" and node.get("reqs0") in (EARLY+OPEN,LATE+OPEN)]
    if len(posts)!=2:
        raise ValueError("Review Goro's two barracks posts")
    lower = "G1908" in str(road.get("#203#"))
    upper = "G1909" in str(wall.get("#210#"))
    if not lower:
        block = posts[0][1]["page"][0]["cmdblock"]
        if block != posts[1][1]["page"][0]["cmdblock"]:
            raise ValueError("Review the two chapter variants of The Bent Sword")
        _, yes, _ = source(block)
        loss, = yes[-1]["cmdblocks"][1]
        loss.setdefault("emo","determined")
        yard(road, posts, loss)
    if not upper:
        if lower:
            # A tower-only rebuild has no surviving original event. The
            # generator keeps the same words and strips the acting directions.
            import gen_maps
            _, yes, _ = source(gen_maps.GORO_SS2)
        won,lost = yes[-1]["cmdblocks"]
        for c,emotion in zip([yes[7],*won[1:6],lost[0]],(
                "determined","surprised","happy","surprised","neutral","determined","determined")):
            c.setdefault("emo",emotion)
        tower(wall, yes)
    for where,numbers in ((road,(202,203,204)),(wall,(210,211,212,213))):
        for n in numbers:
            node=where.get(f"#{n}#") or {}
            if node.get("name")!="*custom-"+str(n) or node.get("moveaction")=="rt_follow":
                raise ValueError(f"Review the Bent Sword actor in slot {n}")


def write_blades(project):
    """Detach the drawn blade from Goro's own mesh. Leave the equipment asset alone."""
    import numpy as np
    import cave_mouths as out
    from human_fit import Mesh, NORMAL, COLOR, UV

    source = project / "resource/native_chara/side_goro_weapon.mdl"
    target = project / "resource/native_environment"
    mesh = Mesh(source.read_bytes())
    drawn = mesh.weights()[:,mesh.bones.index("weapon")] > .5
    triangles, = mesh.faces
    triangles = triangles[drawn[triangles].all(axis=1)]
    p = mesh.points
    n = mesh.stream[NORMAL].astype(float) / 32767.
    uv = mesh.stream[UV].astype(float)
    colour = mesh.stream[COLOR].astype(float) / 255.
    # Work in blade space (+Y). Break on an existing ring between the
    # habaki and the tip. Give the broken steel a diagonal fracture.
    for name in ("whole","bent","hilt","shard"):
        tri = triangles
        if name in ("hilt","shard"):
            high = p[tri,1].mean(axis=1) > 13.65
            tri = tri[high if name=="shard" else ~high]
        keep, indices = np.unique(tri, return_inverse=True)
        pos, normals = p[keep].copy(), n[keep].copy()
        if name=="bent":
            # Bend the last handspan at the same point as the old blow.
            angle = -.59
            end = pos[:,1] > 19.
            rot = np.array([[np.cos(angle),np.sin(angle)],[-np.sin(angle),np.cos(angle)]])
            pos[end,:2] = (pos[end,:2]-[.53,19.]) @ rot + [.53,19.]
            normals[end,:2] = normals[end,:2] @ rot
        elif name in ("hilt","shard"):
            pos[:,1] += pos[:,0] * np.maximum(0.,1.-abs(pos[:,1]-13.65)/2.)
            if name=="shard":
                pos[:,1] -= 24.
        model="hiruma_"+name
        pos *= .026
        bnd = out.write_mdl(model, pos, normals, uv[keep], colour[keep], [indices.ravel()])
        pm = source.with_suffix(".pm").read_text().split("material = ",1)[1]
        # Preserve the metal and the original colour atlas on all four views.
        pm = 'return {\nmodeldata = "' + model + '.mdl"\nbnd = ' + str(bnd) + '\nmaterial = ' + pm
        for ext, body in ((".pm",pm.encode()),(".mdl",out.MADE[model+".mdl"])):
            path=target/(model+ext)
            if not path.exists() or path.read_bytes()!=body:
                path.write_bytes(body)
