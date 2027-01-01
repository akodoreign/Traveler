"""Generate the Last Watch field assets under an isolated resource overlay."""
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh, pm, smdl
from court_frames import TEX
from desk_pose import desk_keys
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from foe_fidgets import motion_bytes
from hiruma_pose import SCALE, WIDTH
from human_fit import Mesh as Packed, motion, read
from kitsuki_hands import X, Y, Z, FINGERS, orientation
from payroll_props import precise
from quarry_motion import blend
from ushimo_motion import hands


def prop(folder, key, g):
    name = "watch_" + key
    data, lo, hi = smdl(precise(g), ["ink"])
    (folder / (name + ".mdl")).write_bytes(data)
    (folder / (name + ".pm")).write_text(pm(name, lo, hi, [("ink", .78, TEX["ink"])]), encoding="utf8")


def tetsubo(folder):
    # W164 itself, including the jade studs, rotated onto the two pairs of hands.
    g = Mesh()
    club = Packed(read("resource/native_weapons/W164.mdl"))
    assert club.bones == ["weapon"] and len(club.faces) == 1
    v = club.stream
    axes = np.array([[0., 0., -1.], [1., 0., 0.], [0., -1., 0.]])
    p = ((v[0] - [0., 39., 0.]) @ axes) * .01125
    g.tris("club", p, club.faces[0].astype(int).reshape(-1, 3), v[4], v[2][:, :3], v[1] @ axes)
    data, _, _ = smdl(precise(g), ["club"])
    (folder / "watch_club.mdl").write_bytes(data)
    desc = read("resource/native_weapons/W164.pm").replace(b"W164.mdl", b"watch_club.mdl")
    (folder / "watch_club.pm").write_bytes(desc)


def cloth(folder):
    # The folded linen strips wind down the old man's outstretched arm.
    for i in range(3):
        g = Mesh()
        direction = np.array([.053, .468, .882])
        p = np.array([-.119, .456, -.305]) + (.0315 - .0315*i) * direction
        r = .059 + .001*i
        g.tube("ink", p-.018*direction, p+.018*direction, r, 16, col=(225, 222, 204))
        g.tube("ink", p+.013*direction, p+.018*direction, r+.001, 16, col=(184, 166, 145))
        if i == 2:
            for dx, dz in [(-.08, .04), (-.064, -.065)]:
                g.tube("ink", p+[-.03, .011, 0.], p+[dx, .053, dz], .016, 8, col=(249, 233, 207))
        prop(folder, "wrap" + str(i), g)


def meadow(folder, horse):
    # Root-relative. The foreground is the right flank in the grazing shot.
    g = Mesh()
    points = horse.points
    for x, y, vx, vy, length in [(10., 45., -.29, -.088, .477), (14., 48., .31, .47, .442)]:
        hits = points[(abs(points[:, 0]-x)<1.) & (abs(points[:, 1]-y)<1.), 2]
        skin = hits.max()
        assert 11. < skin < 13.
        a = .019 * np.array([x, y, skin-2.])
        unit = np.array([vx, vy, 1.])
        unit /= np.linalg.norm(unit)
        b = a + length * unit
        g.tube("ink", a, b, .007, 8, col=(109, 68, 35))
        for side in (-1., 1.):
            g.tube("ink", b-.096*unit, b-.025*unit+[side*.017, 0., 0.], .013, 6, col=(237, 218, 163))
        g.tube("ink", b-.115*unit, b-.098*unit, .009, 8, col=(139, 32, 23))
    prop(folder, "arrows", g)
    g = Mesh()
    rng = np.random.default_rng(95)
    for _ in range(72):
        dx, dz, dy = rng.random(3)
        x, z = .803+.337*dx, -.174+.353*dz
        g.tube("ink", (x, -.055, z), (x+.09*dx, .155+.151*dy, z+.075*dz-.04), .008, 5,
               col=(164, 144, 71) if dy<.68 else (213, 197, 127))
    prop(folder, "grass", g)


def graze(folder):
    # EP116's battle pose shares the bridle weights with a foreleg. Remap only
    # the field instance. Keep the entire barrel, both arrows and hooves fixed.
    raw = read("resource/native_foe/EP116.mdl")
    horse = Packed(raw)
    meadow(folder, horse)
    x, y, z = horse.points.T
    def fade(x):
        t = np.clip(x, 0, 1)
        return t*t*(3.-2.*t)
    neck = fade((x-17.+.39*(y-52.))/22.)*fade((y-38.)/11.)
    assert not neck[(x<16.) & (y<50.)].any()
    weights = np.zeros((len(x),len(horse.bones)))
    weights[:, horse.bones.index("root")] = 1.-neck
    weights[:, horse.bones.index("head")] = neck
    horse.set_weights(weights)
    parts = motion("native_foe/EP116")
    assert all(b["parent"]<0 for b in parts)
    tracks = [[] for b in parts]
    nose = (x>42.) & (y<58.)
    lows = []
    for f in range(81):
        crop = sin(pi*f/40.)**2
        pitch = matrix(Z, -1.10-.111*crop)
        pivot = np.array([15.75, 53., 0.])
        stretch = np.array([20.+2.*crop, -3.-crop, 0.])
        for b, track in zip(parts,tracks):
            k = blend(b["keys"][0], b["keys"][0], 0.)
            r = b["bind"][:3,:3].copy()
            k["s"] = np.sign(k["s"])*np.linalg.norm(r,axis=1)
            k["p"] = b["bind"][3,:3].copy()
            if b["name"] == "head":
                k["p"] = (k["p"]-pivot)@pitch+pivot+stretch
                r = r@pitch
            k["q"] = quaternion(r/k["s"][:,None])
            if track and track[-1]["q"]@k["q"]<0:
                k["q"] = -k["q"]
            track.append(k)
        p = horse.points[nose]
        low = (p + neck[nose,None]*((p-pivot)@pitch+pivot+stretch-p))*.019
        lows.append(low[low[:,1].argmin()])
    print("muzzle", np.amin(lows,0), np.amax(lows,0))
    assert not neck[y<37.].any()
    assert np.amin(lows,0)[1] > .02
    assert all(np.array_equal(Packed(raw).stream[i], data)
               for i, data in horse.stream.items() if i not in (6,7))
    (folder/"watch_horse.mdl").write_bytes(horse.data)
    (folder/"watch_horse.mot").write_bytes(motion_bytes(parts,tracks))


def handoff(f, surface=False):
    lift = smooth(f,44,83)
    accept = smooth(f,114,150)
    # The wrist targets use a line about 1 cm below the shaft. Keep the
    # lower face of the studded mesh on the two different palm surfaces.
    offset = .009+.004*(1.-smooth(f,68,83)) if surface else 0.
    return np.array([0., .53+.133*lift-.112*accept+offset, .498-.128*lift-.108*accept])


def wrist(f, sign, role):
    # Coordinates are right, up and forward in each actor's seat.
    rest = np.array([sign*.149, .398, .235])
    if role == "veteran":
        if sign < 0:
            return rest, False
        return np.array([.116,.432,.35]), False
    if role == "aid":
        theta = (.5+.5*sign)*pi + smooth(f,7,66)*2*pi
        p = np.array([-.019+.082*cos(theta), .456+.072*sin(theta), .360-.037*sin(theta)])
        return rest + (p-rest)*(smooth(f,0,20)-smooth(f,72,95)), False
    king = role == "lord"
    if f < 40:
        return rest + (np.array([sign*.02,.062,.008]) if king else 0.), False
    c = handoff(f,surface=True)
    x = sign * (.254 if king else .142)
    # Right/left palm contact clearances measured at these four points on
    # the tapered W164 mesh. The iron rings have different radii.
    drop = (.0726 if x>0 else .0859) if king else (.0772 if x>0 else .0709)
    p = np.array([x, c[1]-drop, .74-c[2] if king else c[2]])
    hold = 1.-smooth(f,96,114) if king else smooth(f,56,84)
    return rest + (p-rest)*hold, True


def act(parts,role,f,errors):
    scale = {"lord":.01125*np.array([1.233,1.27,1.243]),
             "veteran":.01125*np.array([1.,.94,1.])}.get(role, SCALE)
    width = WIDTH if role in ("aid","hida") else np.ones(3)
    named = {b["name"]:b for b in parts}
    mat, goals, targets, palms = {}, {}, {}, {}
    for side, sign in [("N",1.),("F",-1.)]:
        p, carry = wrist(f, sign, role)
        # Bind -Y points along the fingers, X runs from little to index and
        # signed Z is the gripping side. Under the club keep both palms up.
        if carry:
            rot = orientation([.995,-.033,.055*sign], [0.,sign,0.])
        else:
            rot = orientation([.98,.0,.05*sign], [0., 0.,1.])
        palms[side] = rot
        target = np.array([p[2],p[1],-p[0]])/scale
        if not (role=="veteran" and sign==1.):
            target -= np.array([0.,-5.,0.]) @ rot
        targets[side] = target / width
    bow = 0.
    nod = 0.
    if f < 40:
        bow = sin(pi*f/39.)**2 * {"hida":.485,"lord":.075}.get(role, 0.)
    elif role=="hida":
        bow = .155*smooth(f,62,89)+.094*smooth(f,133,158)
    elif role=="lord":
        bow = .137*smooth(f,50,82)-.137*smooth(f,97,118)
    if role=="aid":
        bow = .18+.112*smooth(f,0,15)
        nod = -.27
    keys = []
    for b,k in desk_keys(parts,lift=9.):
        name = b["name"]
        parent = mat.get(b["parent"],np.eye(4))
        if name in ("spine","head"):
            pitch = -.052-bow if name=="spine" else .047+nod-.147*bow
            if role=="veteran":
                pitch -= .202
            r = (local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)
            k["q"] = quaternion(r@np.linalg.inv(parent[:3,:3]))
        if name.startswith("foot"):
            k["q"]=quaternion(b["bind"][:3,:3]@matrix(Z,-1.976)@np.linalg.inv(parent[:3,:3]))
        if name.startswith("upper"):
            side=name[-1]
            hands(b,named,(local_matrix(k)@parent)[3,:3],targets[side],goals)
        if name in goals:
            k["q"]=quaternion((goals[name]@np.linalg.inv(parent))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            side=name[-1] if name.startswith("hand") else name[-2]
            r=palms[side]
            if name.startswith(FINGERS):
                curl=.14
                if role in ("lord","hida") and f>=40:
                    curl=.172 if name.startswith("thumb") else .34
                r=matrix(X,(-1. if side=="N" else 1.)*curl*int(name[-1]))@r
            k["q"]=quaternion(b["bind"][:3,:3]@r@np.linalg.inv(parent[:3,:3]))
        mat[b["id"]]=local_matrix(k)@parent
        if name.startswith("hand"):
            errors.append((float(np.linalg.norm((mat[b["id"]][3,:3]-targets[side])*scale*width)),f,side))
        keys.append(k)
    return keys


def palms(folder):
    parts = motion("native_chara/town")
    tracks = [[] for b in parts]
    for role,n in (("hida",160),("lord",160),("veteran",1),("aid",96)):
        errors=[]
        for f in range(n):
            for track,k in zip(tracks,act(parts,role,f,errors)):
                if track and track[-1]["q"]@k["q"]<0:
                    k["q"]=-k["q"]
                track.append(k)
        print(role,max(errors))
        assert max(errors)[0]<.001
    (folder/"watch_hands.mot").write_bytes(motion_bytes(parts,tracks))


def build(overlay):
    folder = Path(overlay)/"resource/native_environment"
    folder.mkdir(parents=True,exist_ok=True)
    tetsubo(folder)
    cloth(folder)
    graze(folder)
    palms(folder)


if __name__ == "__main__":
    build(sys.argv[1])
