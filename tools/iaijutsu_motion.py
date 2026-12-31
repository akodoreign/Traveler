"""Build the one-cut duels from Traveler's shared rest rig and two-hand IK."""
from pathlib import Path
from tempfile import TemporaryDirectory
from math import sin, cos, pi
import numpy as np
from dawn_duel import legs, hands, blend, matrix, smooth, local_matrix, quaternion, motion_bytes
from borders.mesh import Mesh, smdl, pm
from fallen_maps_props import line
from payroll_props import precise
import human_fit as hf
from motfile import load


def motion():
    with TemporaryDirectory() as tmp:
        f = Path(tmp) / "town.mot"
        f.write_bytes(hf.read("resource/native_chara/town.mot"))
        parts = load(f)["parts"]
    named = {p["name"]: p for p in parts}
    keys = [[] for _ in parts]
    # Two sliding steps, a deeper waiting guard, draw, follow-through, recoil.
    for frame in range(241):
        cycle = min(1., frame / 64.)
        draw = smooth(frame, 96, 127)
        extend = smooth(frame, 127, 151)
        finish = smooth(frame, 151, 179)
        if frame >= 192:  # The defender recoils with sword still sheathed.
            draw = extend = finish = 0.
        recoil = smooth(frame, 192, 225)
        sink = smooth(frame, 64, 96)
        stride = sin(2*pi*cycle) if frame<64 else 0.
        drive = smooth(frame, 102, 147) * (1-.32*finish) if frame < 192 else 0.
        lean = .075+.064*sink+.126*drive-.32*recoil
        turn = -.32-.17*sink+.76*extend+.11*finish
        lowered = 4.5+3.4*sink+3.3*drive+abs(stride)*1.1
        world, target = {}, {}
        for j,b in enumerate(parts):
            name = b["name"]
            key = blend(b["keys"][2186], b["keys"][2186], 0.)
            parent = world.get(b["parent"], np.eye(4))
            if name in ("pelvis", "sheathed"):
                key["p"][1] -= lowered
            if name in ("spine", "head"):
                r = (local_matrix(key) @ parent)[:3,:3]
                r = r @ matrix(np.array([0.,0.,1.]), -lean if name=="spine" else lean*.72)
                r = r @ matrix(np.array([0.,1.,0.]), turn if name=="spine" else -.84*turn)
                key["q"] = quaternion(r @ np.linalg.inv(parent[:3,:3])/np.array(key["s"])[:,None])
            if name.startswith(("upper","thigh")):
                side = 1 if name.endswith("F") else -1
                origin = (local_matrix(key) @ parent)[3,:3]
                if name.startswith("thigh"):
                    lift = max(0.,side*cos(2*pi*cycle))**2 * sin(pi*cycle)**2
                    ankle = np.array([-side*(12.+3*sink+7*drive+6*stride),5.4+3.2*lift,side*9.])
                    legs(named,b,origin,ankle,target)
                else:
                    # Far hand pulls the scabbard back as the near hand clears it.
                    if side>0:
                        grip = [5.-11.*draw,70.-lowered*.45,16.]
                        angle, yaw = -.13, .04
                    else:
                        grip = [21.+14.*draw+6.*extend-9.*finish,74.-lowered*.45+8.*draw+9.*extend+4.*finish,
                                14.-9.*draw-12.*extend-19.*finish]
                        angle, yaw = -.13+.19*draw+.05*extend+.34*finish, -2.98+3.01*extend+.75*finish
                    axis = np.array([cos(angle)*cos(yaw),sin(angle),-cos(angle)*sin(yaw)])
                    normal = np.array([-sin(angle)*cos(yaw),cos(angle),sin(angle)*sin(yaw)])
                    basis = np.array([np.cross(axis,normal),normal,axis])
                    target["basis"+name[-1]] = basis
                    wrist = np.array(grip)-np.array([side*1.39,4.04,0.])@basis
                    hands(b,named,origin,wrist,target)
            if name in target:
                key["q"] = quaternion((target[name] @ np.linalg.inv(parent))[:3,:3])
            if name.startswith("hand"):
                key["q"] = quaternion(target["basis"+name[-1]] @ np.linalg.inv(parent[:3,:3]))
            if name.startswith(("thumb","index","middle","ring","little")):
                key = blend(b["keys"][55 if "F" in name else 68], b["keys"][2186], 0.)
            if keys[j] and keys[j][-1]["q"] @ key["q"] < 0:
                key["q"] = -key["q"]
            world[b["id"]] = local_matrix(key) @ parent
            keys[j].append(key)
    return motion_bytes(parts,keys)


def build(folder):
    folder.mkdir(exist_ok=True, parents=True)
    (folder/"iai_draw.mot").write_bytes(motion())
    wood=Mesh()
    line(wood,(-.13,0,0),(.1,0,0),.017,(102,54,30))
    line(wood,(.09,0,0),(.105,0,0),.037,(78,42,19))
    for i in range(18):
        def at(t):
            return (.105+.69*t,.027*t*t,0.)
        line(wood,at(i/18),at((i+1)/18),.019-.00037*i,(173,93,43))
    mdl,lo,hi=smdl(precise(wood),["ink"])
    (folder/"iai_wood.mdl").write_bytes(mdl)
    (folder/"iai_wood.pm").write_bytes(pm("iai_wood",lo,hi,[("ink",.91,"cm_white.png")]).encode())


if __name__ == "__main__":
    build(hf.PROJECT/"resource/native_environment")
