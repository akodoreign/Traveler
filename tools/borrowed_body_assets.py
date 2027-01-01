"""O-Tamai and the Red-shadow Oni, field forms with their original rigs."""
from math import sin, cos, pi
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from foe_fidgets import motion_bytes
from human_fit import motion
from chapel_cry_assets import hands
from kitsuki_hands import X, Y, Z, orientation, FINGERS
from river_charge_assets import art


def prowl(parts, f):
    # Independent bind pivots on EP134. The shoulders break the surface first.
    # Reach with the near claw, then roll the opposite shoulder forward.
    emerge = smooth(f, 0, 19)
    haul = smooth(f, 20, 55)
    stand = smooth(f, 51, 85)
    breath = sin(f * .131) * smooth(f, 63, 80)
    pivot = np.array((0., 83., 0.))
    pitch = -.92 + .22 * haul + .63 * stand
    roll = .088 * sin((f-11)*.106) * (1.-stand)
    torso = matrix(Z, pitch) @ matrix(Y, roll)
    # The upper arm ends 50 units above the floor on contact and remains
    # planted while the other claw reaches. The legs rise through the shadow.
    move = np.array((-39. + 6.*emerge + 23.*haul + 9.*stand,
                     -31. + 71.*emerge + 9.*haul + 36.23*stand,
                     1.48*sin(.15*f)*(1.-stand)))
    out = []
    for b in parts:
        name = b["name"]
        anchor = b["bind"][3, :3]
        rot = torso
        if name == "head":
            rot = matrix(Z, pitch*.24 + .031*breath) @ matrix(Y, -.183*(1.-emerge))
        elif name.startswith("arm"):
            j = int(name[3:])
            reach = smooth(f, 3, 16) if j == 1 else smooth(f, 17, 33)
            draw = smooth(f, 17, 38) if j == 1 else smooth(f, 34, 55)
            angle = -.43 + 1.13*reach - .66*draw + .08*stand + .032*breath
            if j == 1:
                angle += .14*smooth(f,27,33)*(1.-smooth(f,40,53))
            rot = matrix(Z, angle) @ matrix(X, .058*j)
        elif name.startswith("leg"):
            rot = matrix(Z, -.28*(1.-stand))
        s = np.array([-1., -1., -1.])
        q = quaternion(-b["bind"][:3, :3] @ rot)
        out.append(dict(p=(anchor-pivot) @ torso + move, s=s, q=q))
    # Fix the base of the near claw through the weight transfer. These
    # fingertips are rigid points on EP134, in its bind coordinates.
    tip = np.array((15.2031, 33.0186, -40.8154, 1.))
    amount = smooth(f, 21, 29)*(1.-smooth(f, 47, 70))
    arm = next(i for i,b in enumerate(parts) if b["name"] == "arm1")
    planted = (tip @ np.linalg.inv(parts[arm]["bind"]) @ local_matrix(out[arm]))[:3]
    for key in out:
        key["p"] += (np.array((.5, .15, -44.)) - planted) * amount
    return out


def bank(parts, rows):
    tracks = [[] for _ in parts]
    for row in rows:
        for track, k in zip(tracks, row, strict=True):
            k["q"] = np.asarray(k["q"])
            if track and track[-1]["q"] @ k["q"] < 0:
                k["q"] = -k["q"]
            track.append(k)
    return motion_bytes(parts, tracks)


def wake():
    # A dark pool with narrow red seams at the point where the oni emerges.
    g = Mesh()
    for i in range(36):
        a, b = i*pi/18., (i+1)*pi/18.
        def edge(angle):
            radius = .911 + .047*sin(angle*8.) + .031*cos(angle*5.)
            return (.69*radius*cos(angle), .001, radius*sin(angle))
        g.tris("ink", [(0.,.001,0.),edge(b),edge(a)], [(0,1,2)], [(0,0),(1,0),(1,1)],
               col=[(17,4,13),(99,9,24),(99,9,24)])
        if i%3:
            g.tube("ink", edge(a), edge(b), .006, 6, col=(165,18,35))
    return g


def rise(parts, f):
    # EP133 wears the tailored ronin layers. Keep their original knee and
    # ankle support while the empty hands open and reach towards Shizue.
    lift = smooth(f, 4, 74)
    head = smooth(f, 21, 56)
    spread = smooth(f, 11, 64) - .58 * smooth(f, 74, 98)
    point = smooth(f, 104, 130) - smooth(f, 143, 168)
    source = round(43 + 83*lift)
    named = {b["name"]: b for b in parts}
    world, solved, row = {}, {}, []
    for b in parts:
        name = b["name"]
        k = dict(b["keys"][source])
        parent = world.get(b["parent"], np.eye(4))
        if name in ("spine", "head"):
            nod = -.27 + .28*head + .018*sin(.131*f) - .095*point
            angle = nod if name == "head" else -.073 + .131*lift - .124*point
            rot = (local_matrix(k) @ parent)[:3,:3] @ matrix(Z, angle)
            k["q"] = quaternion(rot @ np.linalg.inv(parent[:3,:3]))
        if name.startswith("upper"):
            shoulder = (local_matrix(k) @ parent)[3,:3]
            s = 1. if name=="upperF" else -1.
            reach = point if s<0 else 0.
            gather = spread * (.5 if s>0 else 1.)
            palm = shoulder + np.array([11.+13.*gather+15.*reach,
                -27.+14.*gather+18.*reach, s*(6.+12.*gather-12.*reach)])
            hands(b, named, shoulder, palm, solved, .16)
        if name in solved:
            k["q"] = quaternion((solved[name] @ np.linalg.inv(parent))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            side = name[-1] if name.startswith("hand") else name[-2]
            s = 1. if side=="F" else -1.
            reach = point if s<0 else 0.
            rot = orientation([.39+.34*spread+.68*reach, -.9+1.15*spread+.31*reach,
                               s*(.47*spread-.25*reach)], [-.61, .89, s*.95])
            if name.startswith(FINGERS):
                curl = .12 + (.233*reach if not name.startswith("index") else -.057*reach)
                rot = matrix(X, curl*int(name[-1])*s) @ rot
            k["q"] = quaternion(b["bind"][:3,:3] @ rot @ np.linalg.inv(parent[:3,:3]))
        world[b["id"]] = local_matrix(k) @ parent
        row.append(k)
    return row


def truce():
    # Sheathed katana. A white cord seals the guard to the lacquered mouth.
    g = Mesh()
    def a(t):
        return np.array((-.105+.021*t, .008+.186*t+.092*t*t, t))
    ink = (24, 54, 99)
    brass = (202, 153, 83)
    linen = (241, 233, 209)
    for i in range(14):
        u = -.59+.05*i
        g.tube("ink", a(u), a(u+.05), .017, 12, col=ink)
    for u, v, radius, color in (
        (-.601, -.572, .018, brass), (.079, .11, .0183, brass),
        (.11, .119, .045, (38, 42, 53)), (.119, .124, .043, brass),
        (.124, .334, .014, ink), (.333, .347, .0152, brass),
    ):
        g.tube("ink", a(u), a(v), radius, 14, col=color)
    for i in range(12):
        u = .131+.016*i
        g.tube("ink", a(u), a(u+.0055), .0158, 12, col=linen)
    for s in (-1., 1.):
        g.tube("ink", a(.072)+[s*.016, 0., 0.], a(.11)+[s*.045, 0., 0.], .005, 9, col=linen)
        g.tube("ink", a(.11)+[s*.045, 0., 0.], a(.145)+[s*.016, 0., 0.], .005, 9, col=linen)
    for u in (.056, .068, .138, .15):
        g.tube("ink", a(u), a(u+.011), .022, 14, col=linen)
    return g


def build(root):
    dst = Path(root)/"resource/native_environment"
    dst.mkdir(parents=True, exist_ok=True)
    art(dst, "tamai_shadow", wake())
    art(dst, "tamai_peace", truce())
    for asset, source, fn, count in (
        ("tamai_oni", "native_foe/EP134", prowl, 91),
        ("tamai_lion", "native_environment/chapel_rite", rise, 178),
    ):
        parts = motion(source)
        (dst/(asset+".mot")).write_bytes(bank(parts, (fn(parts, f) for f in range(count))))


if __name__ == "__main__":
    build(sys.argv[1])
