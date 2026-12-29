"""Separate the cellar cask's own plank lid and add the fresh seal and a dark lining."""
import re
import struct
from math import cos, sin, tau
from pathlib import Path


def stage(maps):
    from kudo_staging import code, msg, wait
    seq = maps["M153"]["event"]["#10#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
    if any("cellarBeat" in c.get("code","") for c in seq):
        return
    # The original scene goes straight from the wax to a pause. Restore
    # the shipped direction before tying its camera to the rising lid.
    if (seq[0].get("lvar") == "G275" and "wax" in seq[1].get("text", "")
            and seq[2].get("text") == "..." and "gently" in seq[3].get("text", "")):
        seq.insert(2, msg("Natsuko breaks the seal and lifts the lid."))
    if not (seq[0].get("lvar")=="G275" and "wax" in seq[1]["text"] and
            "lifts" in seq[2]["text"] and "gently" in seq[4]["text"]):
        raise ValueError("Review the Hida cellar discovery")

    def beat(key,ms):
        return [code(f'::Rokugan.cellarBeat("{key}");'),wait(ms)]

    seq[:5] = [seq[0],*beat("near",1160),seq[1],*beat("break",680),
               seq[2],*beat("lift",1270),seq[3],*beat("lower",1690),
               seq[4],*beat("back",1130),code('::Rokugan.cellarBeat("end");')]


def retain(fresh, previous):
    """The installed cellar includes the companions' exchange after the lid closes."""
    from copy import deepcopy
    old = previous["event"].get("#10#", {})
    if "cellarBeat" not in str(old):
        return
    staged = deepcopy(fresh["#10#"])
    stage({"M153": {"event": {"#10#": staged}}})

    def controls(event):
        row = deepcopy(event)
        seq = row["page"][0]["cmdblock"][0]["cmdblocks"][0]
        seq[:] = [c for c in seq if c.get("cmd") != "cmd_showmsg"]
        return row

    # Same trigger, position, gates, cues, timing and reward commands.
    if (old.get("name") != "*custom-10" or "G275" not in str(old)
            or controls(staged) != controls(old)):
        raise ValueError("Review the installed cellar scene before regenerating M153")
    fresh["#10#"] = deepcopy(old)


def build():
    import cave_mouths as mesh
    import numpy as np

    name = "cakon_staved_barrel"
    pm = mesh.read(name+".pm").decode()
    mats = re.findall(r"  \{[^{}]+\}", pm)
    assert len(mats)==7 and "cooper_lid" in mats[5] and "hut_plank" in mats[6]
    b = mesh.read(name+".mdl")
    pos, channels = 14, {}
    for _ in range(b[9]):
        role, kind, _, width, _, _, _, count = struct.unpack_from(">6BII",b,pos)
        values = np.frombuffer(b,mesh.TYPES[kind][0],count*width,pos+14)
        channels[role] = values.reshape(count,width).astype(float)
        pos += 14 + values.nbytes
    P, N, C, UV = channels[0],channels[1]/32767.,channels[2]/255.,channels[4]
    pos += 5
    groups = []
    for mat in mats:
        _, _, _, kind, size, count = struct.unpack_from(">4BII",b,pos)
        groups.append(np.frombuffer(b,mesh.TYPES[kind][0],count,pos+12))
        pos += size+16

    made = {}
    def emit(key, points, normals, uv, colors, faces, materials):
        bounds = mesh.write_mdl(key,points,normals,uv,colors,faces)
        made[key+".mdl"] = mesh.MADE[key+".mdl"]
        made[key+".pm"] = ('return {\nmodeldata = "'+key+'.mdl"\nbnd = '+str(bounds)+
                           '\nmaterial = [\n'+'\n'.join(materials)+'\n]\n}\n').encode()

    # Give each moving part its own local origin and retain the original materials.
    for key,selection,y in (("hida_pickles",slice(0,5),0.),("hida_lid",slice(5,7),.82)):
        faces = groups[selection]
        used = np.unique(np.concatenate(faces))
        emit(key,P[used]-[0,y,0],N[used],UV[used],C[used],
             [np.searchsorted(used,f) for f in faces],mats[selection])

    def ornament(key):
        pts,normals,colors,indices = [],[],[],[]
        def tri(a,b,c,color):
            n = np.cross(np.subtract(b,a),np.subtract(c,a))
            if np.linalg.norm(n)<1.e-9:
                return
            n /= np.linalg.norm(n)
            indices.extend(range(len(pts),len(pts)+3))
            pts.extend([a,b,c])
            normals.extend([n]*3)
            colors.extend([(*color,1.)]*3)
        def quad(a,b,c,d,color):
            tri(a,b,c,color)
            tri(c,d,a,color)
        def turn(profile,colors,cx=0.,cz=0.,ruffle=0.):
            def ring(i,r,y):
                t=tau*i/40
                r *= 1.+ruffle*(cos(t*5)+.6*sin(t*9))
                return cx+r*cos(t),y,cz+r*sin(t)
            for (r,y),(s,z),color in zip(profile,profile[1:],colors):
                for i in range(40):
                    quad(ring(i,r,y),ring(i,s,z),ring(i+1,s,z),ring(i+1,r,y),color)
        if key=="hida_brine":
            turn([(.262,.805),(.224,.805),(.216,.783),(.21,.656),(0.,.656)],
                 [(.47,.28,.13),(.19,.087,.03),(.041,.021,.015),(.009,.007,.01)])
        else:
            paper,edge = (.91,.73,.43),(.55,.31,.14)
            for a,b,color in [(-.058,-.051,edge),(-.051,.051,paper),(.051,.058,edge)]:
                quad((a,.012,.028),(a,.012,.275),(b,.012,.275),(b,.012,.028),color)
                quad((a,.012,.275),(a,-.181,.317),(b,-.181,.317),(b,.012,.275),color)
            red,dark,light=(.74,.035,.019),(.31,.013,.012),(.94,.087,.044)
            turn([(.101,.013),(.098,.036),(.085,.048),(.069,.052),(.061,.039),(0.,.039)],
                 [dark,red,light,dark,red],0.,.158,.046)
            for i in range(5):
                t=i*tau/5
                turn([(.019,.039),(.016,.046),(0.,.049)],[dark,(.95,.45,.13)],
                     .035*cos(t),.158+.035*sin(t))
        bounds = mesh.write_mdl(key,np.array(pts),np.array(normals),np.zeros((len(pts),2)),np.array(colors),[indices])
        mesh.write_pm(key,key,bounds,[(key,"cm_white.png",0xffffff,.59,0,False)])
        for ext in (".mdl",".pm"):
            made[key+ext] = mesh.MADE[key+ext]

    ornament("hida_brine")
    ornament("hida_seal")
    return made


def reach_motion(project):
    """Bend knees with fixed foot contacts, then bear the lid in both hands."""
    import numpy as np
    from drop_soup_motion import aim, local_matrix, matrix, quaternion, smooth, unit
    from foe_fidgets import motion_bytes
    from motfile import load

    parts = load(project/"resource/native_chara/town.mot")["parts"]
    byname = {p["name"]:p for p in parts}
    base, rest = {}, {}
    for p in parts:
        key = base[p["name"]] = p["keys"][345-p["start"]]
        rest[p["id"]] = local_matrix(key) @ rest.get(p["parent"],np.eye(4))

    tracks = [[] for p in parts]
    for frame in range(57):
        reach = smooth(frame,0,20)
        lift = smooth(frame,20,56)
        bend = reach - lift
        world, targets = {}, {}
        for j, p in enumerate(parts):
            name = p["name"]
            key = dict(base[name])
            parent = world.get(p["parent"],np.eye(4))
            if name=="pelvis":
                key["p"]=(-7.*bend,58.5-24.*bend-2.*lift,0.)
            local = local_matrix(key)
            if name in ("spine","neck"):
                turn = -.79*bend-.24*lift if name=="spine" else .23*bend-.12*lift
                local[:3,:3] = (local@parent)[:3,:3] @ matrix(np.array([0.,0.,1.]),turn) @ np.linalg.inv(parent[:3,:3])
            if name.startswith(("upper","thigh")):
                side = name[-1]
                sign = -1 if side=="N" else 1
                leg = name.startswith("thigh")
                second, end = [byname[n+side] for n in (("shin","foot") if leg else ("fore","hand"))]
                start = (local@parent)[3,:3]
                dest = rest[end["id"]][3,:3].copy()
                if leg:
                    pole = np.array([1.,0.,sign*(.17+.37*bend)])
                    targets[end["name"]]=rest[end["id"]]
                else:
                    pole = np.array([-.66,-.44,sign*.62])
                    dest = dest*(1.-reach) + np.array([31.5,34.,sign*15.])*bend + np.array([15.,65.,sign*15.])*lift
                    dest[1] += 6.*np.sin(np.pi*lift)
                    targets[end["name"]]=rest[end["id"]].copy()
                a = np.linalg.norm(second["bind"][3,:3]-p["bind"][3,:3])
                b = np.linalg.norm(end["bind"][3,:3]-second["bind"][3,:3])
                axis = unit(dest-start)
                dist = min(a+b-.01,np.linalg.norm(dest-start))
                along = (a*a-b*b+dist*dist)/(2*dist)
                pole = unit(pole-axis*(pole@axis))
                joint = start+along*axis+pole*np.sqrt(a*a-along*along)
                targets[name]=aim(p,second,start,joint)
                targets[second["name"]]=aim(second,end,joint,start+axis*dist)
            if name in targets:
                local = targets[name] @ np.linalg.inv(parent)
            if name in targets or name in ("spine","neck"):
                q = quaternion(local[:3,:3])
                last = tracks[j][-1] if frame else key
                key["q"] = q if q @ last["q"]>=0 else -q
            world[p["id"]]=local_matrix(key) @ parent
            tracks[j].append(key)
    return motion_bytes(parts,tracks)


def write_props(project):
    root = project/"resource/native_environment"
    files=build()
    files["hida_reach.mot"]=reach_motion(project)
    for file,data in files.items():
        path=root/file
        if not path.exists() or path.read_bytes()!=data:
            path.write_bytes(data)


if __name__=="__main__":
    write_props(Path(__file__).resolve().parents[1]/"_tools/rpgcobo-tool/project")
