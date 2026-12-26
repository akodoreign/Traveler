"""The altar and reunion. Stock town armatures for EP348 and EP331.

The brush follows the right grip. On the way into the cleft a hand and
the opposite knee advance together, with the free arm taking the weight.
"""
from math import sin, cos, tau

import numpy as np
from drop_soup_motion import aim, local_matrix, matrix, quaternion, unit
from motfile import load


def tracks(parts):
    named = {b["name"]: b for b in parts}
    out = [[] for _ in parts]
    for frame in range(144):
        embrace = frame >= 84
        crawl = 54 <= frame < 84
        phase = tau * ((frame-54)/30 if crawl else frame/54)
        targets, world = {}, {}
        for i,b in enumerate(parts):
            key = dict(b["keys"][0 if embrace else 2186 if crawl else 808])
            name = b["name"]
            local = local_matrix(key)
            parent = world.get(b["parent"],np.eye(4))
            if crawl and name == "pelvis":
                key["p"] = np.array([0.,22.+cos(phase*2),1.2*sin(phase)])
            if crawl and name in ("spine","neck"):
                angle = -1.46+.04*sin(phase*2) if name=="spine" else .75
                local[:3,:3] = (local @ parent)[:3,:3] @ matrix(np.array([0.,0.,1.]),angle) @ np.linalg.inv(parent[:3,:3])
                key["q"] = quaternion(local[:3,:3])
            if name.startswith("upper") or (crawl and name.startswith("thigh")):
                arm = name.startswith("upper")
                joint,tip = (named[k+name[-1]] for k in (("fore","hand") if arm else ("shin","foot")))
                start = (local@parent)[3,:3]
                sign = np.sign(start[2])
                if not arm:
                    # Rest one bent knee on the floor while the other slides.
                    step = np.array([13.-5.*sign*sin(phase),5.+3.*max(0.,-sign*cos(phase)),sign*11.])
                    knee = start+unit(step-start)*np.linalg.norm(joint["bind"][3,:3]-b["bind"][3,:3])
                    targets[name]=aim(b,joint,start,knee)
                    targets[joint["name"]]=aim(joint,tip,knee,knee+np.array([-25.,2.,-sign*2.]))
                else:
                    if crawl:
                        end = np.array([35.+sign*12.*sin(phase),5.+5.*max(0.,sign*cos(phase)),sign*13.])
                        pole = np.array([-1.,-.2,.56*sign])
                    elif embrace:
                        # Satomi's hands close over his shoulders first. His
                        # lower arms reach around her waist under her sleeves.
                        if frame<114:
                            end = np.array([31.+sin(phase), 84.+.6*cos(phase), sign*11.])
                            pole = np.array([-.24, -.84, sign])
                        else:
                            end = np.array([28.+sin(phase), 69.+.6*cos(phase), sign*13.])
                            pole = np.array([-.24, -.91, sign])
                    else:
                        end = (np.array([25.,34.,-3.6]) if sign<0 else
                               np.array([24.+3.*sin(phase),47.+sin(phase*2),4.+cos(phase)]))
                        pole = np.array([-.8,-.8,sign*.9])
                    upper = np.linalg.norm(joint["bind"][3,:3]-b["bind"][3,:3])
                    lower = np.linalg.norm(tip["bind"][3,:3]-joint["bind"][3,:3])
                    axis = unit(end-start)
                    length = np.clip(np.linalg.norm(end-start),abs(upper-lower)+.01,upper+lower-.01)
                    along = (upper**2+length**2-lower**2)/(2*length)
                    pole = unit(pole-axis*(pole@axis))
                    elbow = start+along*axis+pole*np.sqrt(upper**2-along**2)
                    targets[name]=aim(b,joint,start,elbow)
                    targets[joint["name"]]=aim(joint,tip,elbow,start+axis*length)
            if name in targets:
                local = targets[name]@np.linalg.inv(parent)
                key["q"] = quaternion(local[:3,:3])
            key["q"] = np.asarray(key["q"])
            if out[i] and out[i][-1]["q"]@key["q"]<0.:
                key["q"] = -key["q"]
            world[b["id"]] = local_matrix(key)@parent
            out[i].append(key)
    return out


def write_motion(project):
    from foe_fidgets import motion_bytes
    parts = load(project/"resource/native_chara/town.mot")["parts"]
    if len(parts) not in (50,66) or parts[49]["name"]!="littleF3":
        raise ValueError("Review EP348's armature")
    data = motion_bytes(parts,tracks(parts))
    path = project/"resource/native_environment/ryozo.mot"
    if not path.exists() or path.read_bytes()!=data:
        path.write_bytes(data)
