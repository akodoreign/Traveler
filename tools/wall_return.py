"""Stage the return through the Wall gate and the two messages at the garrison.

The shipped garrison and a fresh gen_maps build have different event numbers.
Keep Kage's arrival and both Ryoichi chapter openers in their original slots.
"""
from copy import deepcopy

from kudo_staging import actor, choice, code, either, event, flag, msg, obj, page, setv, wait
from kanemori_proposal import walk, pose
from temple_hospital import add

FLAGS = {
    "G1927": "Wall gate: welcomed the returning party",
    "G1928": "Wall gate: Kage kept the map case",
    "G1929": "Wall gate: heard the Champion's orders",
    "G1930": "Wall gate: the sentry dropped his spear",
    "G1931": "Wall gate: Kage is offering the map case",
    "G1932": "Wall gate: the returning party is coming through",
}
OBJECTIVES = (
    "Speak to Kage on the west side of the steps inside the Wall gate.",
    "Meet the Hiruma messenger inside the gate, southwest of the steps.",
    "Leave for Kyuden Hida with the Hiruma messenger at the west road.",
)
MARKER = """    if(pid == "P100" && ::rpgvar["G254"] && !::rpgvar["G270"] && ("M101" in road.dist)){
        local v = ::rpgvar;
        if(!v["G255"]) return v["G1928"] ? ["M101",17.5,16.5] : ["M101",18.5,19.5];
        if(v["G1929"]) return ["M101",6.5,13.0];
        return ["M101",23.0,18.0];
    }"""
RETURNS = [flag("G254"), flag("G255", False)]
COURT = [flag("G255"), flag("G270", False)]
CASE = dict(msg("Inside the gate, Kage holds the map case out to Natsuko. Then he draws it back."), rtfx="8507a015b7a6")


def welcome(road, source, veteran):
    """The original auto page set G255 twice. Only completion now sets it."""
    arrival = source["cmdblock"][0]
    body, = arrival["cmdblocks"]
    if body[0]!=setv("G255") or body[2]["reqs"]!=[flag("G248")]:
        raise ValueError("Review Wall gate arrival")
    # Before the fitted dialogue pass the separate map-case caption is absent.
    if body[3].get("text")=="Keep it.":
        body.insert(3,deepcopy(CASE))
    for line in body:
        if line.get("name")=="Hiruma Natsuko":
            line.setdefault("emo","neutral")
        legacy="a name left in the dark doesn't stay lost."
        if line.get("text","").endswith(legacy):
            line["text"]=line["text"][:-len(legacy)]+"her father had been right all along."
    if body[4].get("text")!="Keep it." or not body[8].get("text","").startswith("A messenger meets"):
        raise ValueError("Review Kage's held dialogue")
    dusk, rescue, handoff, court = body[1], body[2], body[3:8], body[8:]
    rescued, = rescue["cmdblocks"]
    rescue["cmdblocks"] = [[walk(197,20.5,19.5,1.78), wait(1770), rescued[0],
                            setv("G1930"), wait(940), pose(198,"t_call"), rescued[1],wait(490)]]
    source["reqs"].append(flag("G1927",False))
    arrival["reqs"]=deepcopy(source["reqs"])
    arrival["cmdblocks"]=[[
        wait(320), setv("G1932"), walk(194,18.5,19.5,1.14),
        pose(veteran,"t_call"), pose(199,"t_greet"), dusk, wait(1120), rescue,
        pose(veteran,"stand"), pose(199,"stand"),pose(198,"stand"),
        setv("G1927"),setv("G1932",False),obj(291)]]
    # The event keeps the map during the offer. Withdraw only after "Keep it."
    kage=event(194,[37,3,39,1],[
        page([],RETURNS,0),
        page([code("::Rokugan.wallOffer(true);"),setv("G1931"),wait(690),*handoff[:2],
              wait(610),setv("G1931",False),code("::Rokugan.wallOffer(false);"),wait(830),
              *handoff[2:],setv("G1928"),obj(292)],
             RETURNS+[flag("G1927"),flag("G1928",False)])],"EP386")
    add(road,kage)
    # Keep both the original party removals and the final chapter write.
    if sum(c==setv("G255") for c in court)!=1:
        raise ValueError("Review the end of Beyond the Wall")
    if not any(c.get("lvar")=="G1227" for c in court):
        i=next(i for i,c in enumerate(court) if c.get("text")=="(Kage keeps the Map of the Road Home.)")
        court[i:i]=[msg("Objective: Hiruma Ryoichi, in the garrison yard, has news. (Chapter 4, recommended level 34)"),
                    dict(obj(215),desc="RT objective")]
    if not any(c.get("desc")=="RT ladder hint" for c in court):
        court.append(dict(msg("Word on the road: new creatures have moved into Hida road and Kyuden Hida since "
                              "you passed - tougher than before (Lv 28-34). Good hunting, if you need seasoning "
                              "before what comes next."),desc="RT ladder hint"))
    add(road,event(195,[35,3,33,1],[page([
        pose(195,"rei"),wait(610),*court[:2],
        either([flag("G1341")],[walk(195,23.,18.,1.45)],[walk(195,20.5,16.5,1.45)]),
        wait(1510),*court[2:]],
        RETURNS+[flag("G1928")])],"EP387"))
    for n,pos,model,gates in [
        (196,[42,3,43,2],"EP302",[]), (197,[41,3,39,1],"EP334",[flag("G248")]),
        (198,[44,3,39,3],"EP346",[]), (199,[33,3,40,1],"EP347",[])]:
        add(road,actor(n,pos,model,RETURNS+gates))


def dispatch(road, openers):
    """Ryoichi may be a party member. Both notices must still work."""
    transfers=[]
    for node in openers:
        node["pos"]=[46,3,36,2]
        notice,=[pg for pg in node["page"] if flag("G255") in (pg.get("reqs") or [])]
        notice["reqs"].append(flag("G1929",False))
        command,=notice["cmdblock"]
        yes, no=command["cmdblocks"]
        if no or yes[-2]!=setv("G270") or yes[-1]["dest"]["mapid"]!="M504":
            raise ValueError("Review the Chapter 4 transition")
        transfers.append(yes[-2:])
        # The generated (pre-dialogue) version still has the superseded lines.
        for c in yes:
            if c.get("text")=="Married? To whom?":
                c.update(text="Today? They didn't wait for the mud to dry.",emo="surprised")
            if c.get("text")=="Asako Kuhime. Lady Mutsuye's dearest friend.":
                c.update(text="Today, Hiruma-sama. Lady Kuhime's palanquin is already on the road.")
        news=next(i for i,c in enumerate(yes) if c.get("name")=="Hiruma messenger")
        yes[:]=[*yes[:news],code("::rpgstage.rtWallDispatch=true;"),
                walk(200,21.5,17.5,.74),wait(800),pose(200,"rei"),wait(590),
                *yes[news:-2],walk(200,19.,14.,.95),wait(1010),
                walk(200,6.5,13.,2.45),wait(2500),setv("G1929"),obj(293)]
    if len(transfers)!=2 or transfers[0]!=transfers[1]:
        raise ValueError("Review the two Ryoichi notices")
    add(road,actor(200,[41,3,33,1],"EP387",COURT+[flag("G1929",False)]))
    add(road,event(201,[13,3,26,1],[page([
        choice("Leave for Kyuden Hida.",[pose(201,"rei"),wait(620),obj(181),*transfers[0]])],
        COURT+[flag("G1929")])],"EP387"))


def apply(maps,gvars):
    for k,title in FLAGS.items():
        data=dict(defval=False,name=title,type=1)
        if gvars.setdefault(k,data)!=data:
            raise ValueError("Review Wall gate flag "+k)
    road=maps["M101"]["event"]
    if "G1927" in str(road.get("#194#")):
        if "G1929" not in str(road.get("#201#")):
            raise ValueError("Rebuild M101 to recover the west road")
        for n in (195,200,201):
            node=road[f"#{n}#"]
            if node["mdlid"] not in ("EP393","EP387"):
                raise ValueError(f"Review the Hiruma messenger at M101 #{n}")
            node["mdlid"]="EP387"
        return
    opening,=[pg for e in road.values() for pg in e.get("page",[])
              if pg.get("trigger")==6 and flag("G254") in (pg.get("reqs") or [])]
    gate,=[pg for e in road.values() for pg in e.get("page",[])
           if pg.get("trigger")==5 and "M170" in str(pg)]
    gate["reqs"].append(flag("G254",False))
    veteran,=[int(k.strip("#")) for k,e in road.items() if e.get("mdlid")=="EP334"
              and e.get("reqs0")==[flag("G240")]]
    hosts=[e for e in road.values() if "Hiruma messenger" in str(e) and "M504" in str(e)]
    welcome(road,opening,veteran)
    dispatch(road,hosts)


def write_gate(project):
    """Fit the seven existing collision cells and 3.49 m lift in M101's kit."""
    import numpy as np
    import cave_mouths as mesh
    points, normals, colors, faces=[], [], [], []
    def block(x,y,z,w,h,d,tint):
        center=np.array([x,y,z])
        half=np.array([w,h,d])*.5
        for axis in range(3):
            for sign in (-1,1):
                n=np.eye(3)[axis]*sign
                start=len(points)
                for a,b in ((-1,-1),(1,-1),(1,1),(-1,1)):
                    corner=n.copy()
                    corner[(axis+1)%3]=a*sign
                    corner[(axis+2)%3]=b
                    points.append(center+half*corner)
                    normals.append(n)
                    colors.append((*tint,1.))
                faces.extend((start,start+1,start+2,start,start+2,start+3))
    iron, red, gold=(.092,.104,.14),(.50,.17,.085),(.82,.58,.27)
    for i in range(-4,5):
        x=i*.393
        block(x,1.72,0,.142,3.44,.128,(.30+.016*i,.116,.064))
        block(x,.195,0,.16,.39,.15,iron)
        block(x-.052,1.79,-.067,.013,2.86,.01,(.53,.235,.097))
    for y in (.42,1.50,2.63,3.28):
        block(0,y,0,3.46,.168,.194,red)
        block(0,y,-.101,3.43,.097,.024,iron)
        for i in range(-4,5):
            block(.393*i,y,-.119,.054,.054,.032,gold)
    for x in (-1.714,1.714):
        block(x,1.735,0,.088,3.47,.24,iron)
    block(0,1.5,-.135,.55,.51,.058,gold)
    block(0,1.5,-.168,.49,.45,.036,(.09,.14,.225))
    for x in (-.14,0,.14):
        block(x,1.5,-.195,.054,.33,.036,gold)
    for y in (1.435,1.565):
        block(0,y,-.20,.38,.05,.037,gold)
    name="m101_kaiu_lifting_gate"
    bounds=mesh.write_mdl(name,np.array(points),np.array(normals),np.zeros((len(points),2)),
                          np.array(colors),[faces])
    mesh.write_pm(name,name,bounds,[("grille","cm_white.png",0xffffff,.65,0,False)])
    for ext in (".pm",".mdl"):
        dst=project/"resource/native_environment"/(name+ext)
        if not dst.exists() or dst.read_bytes()!=mesh.MADE[dst.name]:
            dst.write_bytes(mesh.MADE[dst.name])


def write_props(project):
    """A lacquered scroll tube, a yari with a weighted shoe, and a blue cloak.

    The tube and spear pivot about their grip and heel respectively. The cloak
    has an open front and a pleated hem intended for the veteran's shoulders.
    """
    from math import cos, sin, pi, tau
    import numpy as np
    import cave_mouths as mesh

    env = project / "resource/native_environment"
    write_gate(project)
    brass, red = (.94,.64,.21), (.70,.08,.04)
    dark, wood = (.125,.044,.026), (.42,.19,.097)
    steel, blue = (.81,.88,.94), (.083,.19,.37)
    assets = {
        "kaiu_map_tube":[
            (.001,-.37,brass),(.085,-.37,brass),(.088,-.35,dark),(.086,-.32,brass),
            (.086,-.30,brass),(.080,-.30,red),(.080,-.25,red),(.080,-.25,dark),
            (.080,-.075,dark),(.089,-.07,brass),(.089,-.05,brass),(.089,-.05,red),
            (.089,.05,red),(.089,.05,brass),(.089,.07,brass),(.080,.075,dark),
            (.080,.24,dark),(.090,.245,brass),(.090,.265,brass),(.090,.27,red),
            (.090,.33,red),(.091,.33,brass),(.091,.37,brass),(.001,.37,brass)],
        "kaiu_fallen_yari":[
            (.001,0,steel),(.031,.028,steel),(.031,.13,dark),(.027,.13,wood),
            (.027,1.08,wood),(.032,1.08,dark),(.032,1.39,dark),(.027,1.39,wood),
            (.027,2.15,wood),(.041,2.15,red),(.041,2.22,red),(.035,2.22,brass),
            (.035,2.30,brass),(.052,2.31,steel),(.052,2.45,steel),(.001,2.76,steel)],
        "kaiu_scout_cloak":[
            (.175,0,brass),(.186,-.025,brass),(.347,-.075,blue),(.395,-.145,blue),
            (.445,-.53,blue),(.475,-.91,blue),(.48,-.925,brass),(.48,-.95,brass),(.48,-.98,blue)],
    }
    for key,rings in assets.items():
        cloak=key.endswith("cloak")
        points, normals, colors, faces=[], [], [], []
        segments=60 if cloak else 20
        for (r,y,tint),(rr,yy,_) in zip(rings,rings[1:]):
            if (r,y)==(rr,yy):
                continue  # A change of surface colour on a shared ring.
            for j in range(segments):
                start=len(points)
                for radius,h,a in ((r,y,j),(rr,yy,j),(rr,yy,j+1),(r,y,j+1)):
                    t=tau*a/segments
                    if cloak:
                        t=.51+(tau-1.02)*a/segments
                        radius*=1.+.06*sin(14.*t)
                        x,z=radius*sin(t),.78*radius*cos(t)+h*.105
                        n=np.array([(y-yy)*sin(t),rr-r,(y-yy)*cos(t)])
                        h+=.1*abs(h)*cos(t)
                    else:
                        x,z=radius*cos(t),radius*sin(t)
                        n=np.array([(yy-y)*cos(t),r-rr,(yy-y)*sin(t)])
                    points.append((x,h,z))
                    normals.append(n/np.linalg.norm(n))
                    colors.append((*tint,1.))
                faces.extend((start,start+1,start+2,start,start+2,start+3))
                if cloak:
                    faces.extend((start,start+2,start+1,start,start+3,start+2))
        bounds=mesh.write_mdl(key,np.array(points),np.array(normals),np.zeros((len(points),2)),
                              np.array(colors),[faces])
        mesh.write_pm(key,key,bounds,[("surface","cm_white.png",0xffffff,.88 if cloak else .51,0,False)])
        for ext in (".pm",".mdl"):
            file=env/(key+ext)
            if not file.exists() or file.read_bytes()!=mesh.MADE[file.name]:
                file.write_bytes(mesh.MADE[file.name])
