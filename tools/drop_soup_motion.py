"""Add a reach, sip, laugh and payment to the authored Taneo chair pose.

The seated idle remains authoritative for the leg chain, bind matrices and
handedness. All coordinates use the shared character rig's local units.
"""
from math import atan2, cos, pi, sin

import numpy as np
from motfile import load


def unit(vector):
    return vector / np.linalg.norm(vector)


def matrix(axis, angle):
    x, y, z = unit(axis)
    c, s = cos(angle), sin(angle)
    skew = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return (np.eye(3) + s * skew + (1-c) * skew @ skew).T


def local_matrix(key):
    w, x, y, z = unit(np.array(key["q"]))
    m = np.eye(4)
    m[:3, :3] = np.diag(key["s"]) @ np.array([
        [1-2*(y*y+z*z), 2*(x*y+w*z), 2*(x*z-w*y)],
        [2*(x*y-w*z), 1-2*(x*x+z*z), 2*(y*z+w*x)],
        [2*(x*z+w*y), 2*(y*z-w*x), 1-2*(x*x+y*y)]])
    m[3, :3] = key["p"]
    return m


def quaternion(row):
    # The eigenvector form also handles a joint at a half turn.
    (a,b,c),(d,e,f),(g,h,i) = row.T
    k = np.array([[a+e+i,h-f,c-g,d-b],[h-f,a-e-i,b+d,c+g],
                  [c-g,b+d,e-a-i,f+h],[d-b,c+g,f+h,i-a-e]])
    return np.linalg.eigh(k)[1][:,-1]


def aim(bone, child, start, end):
    rest = child["bind"][3,:3] - bone["bind"][3,:3]
    target = end - start
    axis = np.cross(rest, target)
    out = bone["bind"].copy()
    out[:3,:3] = out[:3,:3] @ matrix(axis, atan2(np.linalg.norm(axis), rest @ target))
    out[3,:3] = start
    return out


def smooth(t, a, b):
    u = max(0., min(1., (t-a)/(b-a)))
    return u*u*(3.-2.*u)


def tracks(parts):
    named = {bone["name"]:bone for bone in parts}
    tracks = [[] for _ in parts]
    for frame in range(185):
        take = smooth(frame,0,24)-smooth(frame,100,116)
        sip = smooth(frame,24,53)-smooth(frame,71,100)
        laugh = smooth(frame,116,123)-smooth(frame,141,149)
        pay = smooth(frame,149,166)-smooth(frame,171,184)
        pitch = -.15*take+.19*sip+(.084+.062*sin(frame*.62))*laugh-.13*pay
        world, targets = {}, {}
        for index,bone in enumerate(parts):
            base = bone["keys"][0]
            key = dict(base)
            name = bone["name"]
            local = local_matrix(base)
            parent = world.get(bone["parent"], np.eye(4))
            if name in ("spine","neck"):
                turn = pitch if name=="spine" else .24*sip+(.07*sin(frame*.62))*laugh-.19*take
                rotation = matrix(np.array([0.,0.,1.]),turn)
                local[:3,:3] = (local @ parent)[:3,:3] @ rotation @ np.linalg.inv(parent[:3,:3])
            if name.startswith("upper"):
                shoulder = (local @ parent)[3,:3]
                side = name[-1]
                fore, hand = (named[n+side] for n in ("fore","hand"))
                home = np.array([16.3,44.2,shoulder[2]*.72])
                rim = np.array([22.1,47.3,np.sign(shoulder[2])*6.8])
                mouth = np.array([10.2,70.9,np.sign(shoulder[2])*6.6])
                dest = home + take*(rim-home) + sip*(mouth-rim)
                if side=="N":
                    dest += pay*(np.array([23.8,46.1,-10.])-home)
                upper = np.linalg.norm(fore["bind"][3,:3]-bone["bind"][3,:3])
                lower = np.linalg.norm(hand["bind"][3,:3]-fore["bind"][3,:3])
                axis = unit(dest-shoulder)
                length = min(upper+lower-.01,np.linalg.norm(dest-shoulder))
                along = (upper**2+length**2-lower**2)/(2*length)
                pole = np.array([-.45,-.4,np.sign(shoulder[2])])
                pole = unit(pole-axis*(pole@axis))
                elbow = shoulder + along*axis + pole*np.sqrt(upper**2-along**2)
                targets[name] = aim(bone,fore,shoulder,elbow)
                targets[fore["name"]] = aim(fore,hand,elbow,shoulder+axis*length)
            if name in targets:
                local = targets[name] @ np.linalg.inv(parent)
            if name in targets or name in ("spine","neck"):
                q = quaternion(local[:3,:3])
                ref = tracks[index][-1] if frame else base
                key["q"] = -q if q @ ref["q"] < 0. else q
            # Reuse the existing translations, scale and hand transforms.
            world[bone["id"]] = local_matrix(key) @ parent
            tracks[index].append(key)
    # The walking player has a raised collision origin. An event actor’s
    # origin is at the floor, so give the diner a separate seated root.
    for bone,track in zip(parts,tracks):
        seat=dict(track[0])
        if bone["name"]=="pelvis":
            seat["p"]=(0.,8.,0.)
        track.append(seat)
    return tracks


def stall_wing(mesh):
    """Extend the Hoshi stall over the table, keeping its front edge open."""
    points,normals,uvs,colors=[],[],[],[]
    faces=[[],[],[]]

    def beam(pos,size,part=0,tint=(1.,1.,1.),tilt=0.):
        rotation=matrix(np.array([1.,0.,0.]),tilt)
        for i in range(3):
            a,b=(i+1)%3,(i+2)%3
            for side in (-1,1):
                normal=np.eye(3)[i]*side
                n=len(points)
                for u,v in ((0,0),(1,0),(1,1),(0,1)):
                    p=normal.copy()
                    p[a],p[b]=side*(2*u-1),2*v-1
                    points.append(pos+(.5*p*size)@rotation)
                    normals.append(normal@rotation)
                    colors.append((*tint,1.))
                    uvs.append((u,v))
                faces[part].extend((n,n+1,n+2,n,n+2,n+3))

    for i in range(10):
        beam((0.,-.019,-.704+i*.234),(2.05,.089,.23),0,(.92+i%4*.025,)*3)
    for x,z in ((-.92,.54),(-.92,1.36),(.96,1.36)):
        beam((x,1.16,z),(.09,2.32,.09),1)
        beam((x,.13,z),(.157,.25,.157),1)
        beam((x,2.23,z),(.13,.11,.138))
    for y in (.24,.48,.68):
        beam((0.,y,1.36),(1.89,.17,.06))
    beam((0.,.81,1.36),(2.05,.095,.15),1)
    beam((0.,2.26,.54),(2.08,.12,.116),1)
    beam((0.,2.46,1.38),(2.08,.12,.116),1)
    for x in (-.92,-.29,.31,.96):
        beam((x,2.365,.74),(.087,.093,1.835),1,tilt=-.19)
    for i in range(8):
        x=-.95625+i*.275
        beam((x,2.456,.739),(.274,.062,1.911),2,(.32+i%2*.025,.039,.019),-.19)
        beam((x,2.204,-.2),(.267,.162,.028),2,(.28,.028,.016))
        beam((x,2.156,-.216),(.268,.022,.018),2,(.69,.38,.095))
    for i in range(9):
        beam((-1.094+i*.275,2.493,.733),(.029,.026,1.924),1,tilt=-.19)
    beam((0.,2.292,-.209),(2.28,.055,.076),1)
    name="hoshi_stall_wing"
    bounds=mesh.write_mdl(name,np.array(points),np.array(normals),np.array(uvs),np.array(colors),faces)
    mesh.write_pm(name,name,bounds,[(tex,tex+".png",0xffffff,.94,0,False)
                                   for tex in ("hoshi_oiled_cedar","hoshi_post_stain","cm_white")])


def write_props(project):
    from foe_fidgets import motion_bytes
    import cave_mouths as mesh
    import kiyo_pearl
    root = project / "resource/native_environment"
    for name, data in kiyo_pearl.build().items():
        path = root / name
        if not path.exists() or path.read_bytes() != data:
            path.write_bytes(data)
    parts = load(root / "taneo_chair.mot")["parts"]
    # The current rig extends the 50 character joints with 16 skirt joints.
    if len(parts) not in (50,66) or parts[49]["name"]!="littleF3":
        raise ValueError("Review the seated rig")
    body = motion_bytes(parts, tracks(parts))
    target = root / "taneo_soup.mot"
    if not target.exists() or target.read_bytes()!=body:
        target.write_bytes(body)

    # A stack of square-holed coins, plus two left separately on the table.
    points, normals, colors, faces = [], [], [], []
    for j,(x,y,z) in enumerate([(0.,0.,0.),(.004,.014,0.),(0.,.028,.004),
                                (-.107,0.,.051),(-.012,0.,-.114)]):
        for i in range(24):
            angle = 2*pi*i/24
            u,v = cos(angle),sin(angle)
            inner = .017/max(abs(u), abs(v))
            for radius,h,n,c in ((inner,.014,(0,1,0),(1.,.74,.26)),
                                 (.048,.014,(0,1,0),(.96,.55,.066)),
                                 (.05,.011,(u,.2,v),(.88,.46,.046)),
                                 (.05,0.,(u,0.,v),(.51,.245,.021))):
                points.append((x+radius*u,y+h,z+radius*v))
                normals.append(n)
                colors.append((*c,1.))
            for k in range(3):
                a,b = j*96+i*4+k,j*96+((i+1)%24)*4+k
                faces.extend((a,b,a+1,b,b+1,a+1))
    name="hoshi_table_coins"
    bounds=mesh.write_mdl(name,np.array(points),np.array(normals),
                          np.zeros((len(points),2)),np.array(colors),[faces])
    mesh.write_pm(name,name,bounds,[(name,"cm_white.png",0xffffff,.42,0,False)])
    stall_wing(mesh)
    for suffix in ("hoshi_stall_wing.pm","hoshi_stall_wing.mdl",name+".pm",name+".mdl"):
        path=root/suffix
        value=mesh.MADE[path.name]
        if not path.exists() or path.read_bytes()!=value:
            path.write_bytes(value)
