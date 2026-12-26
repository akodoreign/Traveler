"""Two roles for the same belt throw. Keep the actor rigs and dress bindings."""
from math import sin, pi

import numpy as np

from drop_soup_motion import aim, local_matrix, matrix, quaternion, smooth, unit
from motfile import load


def blend(a,b,t):
    qa,qb=np.array(a["q"]),np.array(b["q"])
    return dict(p=np.array(a["p"])*(1.-t)+np.array(b["p"])*t,
                s=a["s"],q=unit(qa*(1.-t)+(qb if qa@qb>=0 else -qb)*t))


def tracks(parts):
    named={b["name"]:b for b in parts}
    out=[[] for b in parts]
    for frame in range(254):
        first=frame<30
        dropped=frame<140
        t=frame-(30 if dropped else 140)
        pull=smooth(t,0,13)-smooth(t,24,35)
        lift=smooth(t,13,22)-smooth(t,22,37)
        turn=smooth(t,19,39)-smooth(t,76,96)
        laugh=(smooth(t,50,55)-smooth(t,67,71))*(.5+.5*sin((t-51.)*.8))
        if first:
            bend=1.-smooth(frame,0,22)
        elif dropped:
            bend=.23*(smooth(t,0,15)-smooth(t,16,26))+.33*(smooth(t,75,87)-smooth(t,87,101))
        else:
            bend=.54*(smooth(t,0,15)-smooth(t,16,29))+.28*lift
        targets,world={},{}
        for index,b in enumerate(parts):
            ident=b["name"]
            base=b["keys"][2186]
            key=blend(base,b["keys"][808],bend)
            parent=world.get(b["parent"],np.eye(4))
            local=local_matrix(key)
            if ident=="pelvis" and dropped and not first:
                p=key["p"]
                p[0]+=3.*pull-30.*turn
                p[1]=p[1]*(1.-turn)+(12.+3.*laugh)*turn+9.*lift
                local[:3,:3]=local[:3,:3]@matrix(np.array([0.,0.,1.]),(pi*.5-.15*laugh)*turn)
                # The rig's reflected root keeps its negative scale. Only a
                # proper rotation can be converted back to a quaternion.
                key["q"]=quaternion(local[:3,:3]/np.array(key["s"])[:,None])
            if ident.startswith("upper") and not first:
                hand=ident[-1]
                fore=named["fore"+hand]
                fist=named["hand"+hand]
                shoulder=(local@parent)[3,:3]
                sign=np.sign(shoulder[2])
                to_belt=np.array([34.,57.,sign*12.])
                rest=shoulder+np.array([7.,-31.,sign*4.])
                if not dropped:
                    to_belt+=np.array([6.*lift,12.*lift,0.])
                    rest+=lift*np.array([20.,35.,sign*3.])
                else:
                    rest=rest*(1.-turn)+turn*np.array([-49.,6.+3*sign,sign*31.])
                goal=rest*(1.-pull)+to_belt*pull
                upper=np.linalg.norm(fore["bind"][3,:3]-b["bind"][3,:3])
                lower=np.linalg.norm(fist["bind"][3,:3]-fore["bind"][3,:3])
                axis=unit(goal-shoulder)
                length=np.clip(np.linalg.norm(goal-shoulder),abs(upper-lower)+.01,upper+lower-.01)
                along=(upper**2+length**2-lower**2)/(2*length)
                pole=np.array([-.32,-.44,sign])
                pole=unit(pole-axis*(pole@axis))
                elbow=shoulder+along*axis+pole*np.sqrt(upper**2-along**2)
                targets[ident]=aim(b,fore,shoulder,elbow)
                targets[fore["name"]]=aim(fore,fist,elbow,shoulder+axis*length)
            if ident in targets:
                local=targets[ident]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if out[index] and out[index][-1]["q"]@key["q"]<0.:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            out[index].append(key)
        # Blending the deep squat with the turn changes the ankle height
        # nonlinearly. Keep both boots above the dirt through the roll up.
        sole=min(world[named[k]["id"]][3,1] for k in ("footN","footF"))
        if sole<5.5:
            out[parts.index(named["pelvis"])][-1]["p"][1]+=5.5-sole
    for b,track in zip(parts,out):
        # The walking player's origin is 0.4 m higher than the field NPC.
        player=[dict(k) for k in track]
        if b["name"]=="pelvis":
            for k in player:
                k["p"]=k["p"]-np.array([0.,29.,0.])
        track.extend(player)
    return out


def write_props(project):
    from foe_fidgets import motion_bytes
    import quarry_clues
    quarry_clues.write_props(project)
    parts=load(project/"resource/native_chara/town.mot")["parts"]
    if len(parts) not in (50,66) or parts[49]["name"]!="littleF3":
        raise ValueError("Review the quarry action rig")
    data=motion_bytes(parts,tracks(parts))
    path=project/"resource/native_environment/quarry_sumai.mot"
    if not path.exists() or path.read_bytes()!=data:
        path.write_bytes(data)
