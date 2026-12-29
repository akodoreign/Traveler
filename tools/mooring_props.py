"""The mooring at Cove Fort. Balance, steady, lift the sash and unfold a letter."""
from math import cos, pi, sin
from random import Random

from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import disk, line
from payroll_props import box, plane, precise

RICE = (251,233,181)
PAPYRUS = (214,180,115)
LACQUER = (174,35,17)
BRAID = (117,41,16)
JADE = (28,113,105)
GOLD = (224,160,31)
INK = (31,33,41)


def lion(g,x,y,z,r):
    disk(g,x,y,z,r,r,LACQUER)
    disk(g,x,y+.001,z,r*.62,r*.62,(204,63,18))
    for i in range(9):
        a=2*pi*i/9.
        line(g,(x+cos(a)*r*.46,y+.003,z+sin(a)*r*.46),
             (x+cos(a+.41)*r*.83,y+.003,z+sin(a+.41)*r*.83),.00165,GOLD)


def sealed():
    g=Mesh()
    for i in range(3):
        box(g,.008*(i-1),-.010*i,0.,.196,.009,.11,RICE if i!=1 else PAPYRUS)
    for s in (-1,1):
        box(g,0.,-.009,s*.056,.012,.033,.004,BRAID)
        box(g,0.,s*.016-.009,0.,.012,.005,.113,LACQUER)
    lion(g,0.,.011,0.,.024)
    return g


def signed():
    g=Mesh()
    box(g,0.,-.012,.016,.345,.018,.244,PAPYRUS)
    box(g,0.,.001,0.,.362,.007,.247,RICE)
    for s in (-1,1):
        box(g,s*.147,.006,0.,.008,.002,.247,PAPYRUS)
    box(g,.01,.006,0.,.315,.002,.003,PAPYRUS)
    rng=Random(222)
    for i in range(8):
        x=-.089+.031*i
        for j in range(6-i%3):
            z=-.094+.031*j
            for _ in range(2+j%2):
                a,b=[x+rng.uniform(-.009,.009) for k in range(2)]
                c,d=[z+rng.uniform(-.011,.011) for k in range(2)]
                if abs(a-b)+abs(c-d)>.005:
                    line(g,(a,.008,c),(b,.008,d),.00155,INK)
    lion(g,-.101,.008,.083,.026)
    return g


def talisman():
    g=Mesh()
    box(g,0.,0.,0.,.088,.158,.013,(255,199,82))
    for z in (-.009,.009):
        box(g,0.,.061,z,.085,.023,.003,LACQUER)
        box(g,0.,-.067,z,.085,.01,.003,LACQUER)
        for s in (-1,1):
            line(g,(.019*s,.037,z),(-.021*s,-.029,z),.004,INK)
            box(g,0.,s*.018,z,.058,.005,.005,INK)
    line(g,(0.,.08,0.),(0.,.112,0.),.006,BRAID)
    return g


def drop():
    g=Mesh()
    for i in range(5):
        a,b=i*pi*.4,(i+1)*pi*.4
        u,v=(.013*cos(a),0.,.013*sin(a)),(.013*cos(b),0.,.013*sin(b))
        plane(g,[u,v,(0.,.037,0.)],(169,220,231))
        plane(g,[v,u,(0.,-.016,0.)],(65,150,190))
    return g


def balance_tracks():
    """Set the supporting ankle and the forward toes on the same mooring line."""
    import numpy as np
    from drop_soup_motion import aim, local_matrix, matrix, quaternion, smooth, unit
    from quarry_motion import blend
    from motfile import load
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    seat=load(PROJECT/"resource/native_environment/taneo_chair.mot")["parts"]
    assert [b["name"] for b in parts]==[b["name"] for b in seat]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]

    def ankle(thigh,hip,foot_pos,goals):
        side=thigh["name"][-1]
        shin=named["shin"+side]
        foot=named["foot"+side]
        a=np.linalg.norm(shin["bind"][3,:3]-thigh["bind"][3,:3])
        c=np.linalg.norm(foot["bind"][3,:3]-shin["bind"][3,:3])
        axis=unit(foot_pos-hip)
        d=np.clip(np.linalg.norm(foot_pos-hip),abs(a-c)+.01,a+c-.01)
        along=(a*a+d*d-c*c)/(2.*d)
        pole=np.array([1.,0.,np.sign(hip[2])*.24])
        knee=hip+axis*along+unit(pole-axis*(pole@axis))*np.sqrt(a*a-along*along)
        goals[thigh["name"]]=aim(thigh,shin,hip,knee)
        goals[shin["name"]]=aim(shin,foot,knee,hip+axis*d)
        goals[foot["name"]]=foot["bind"]

    for t in range(258):
        # 0–87 balance and laugh. 88–159 seated, then reach to the sash.
        # 160–257 Rensei reaches, receives the packet and opens it.
        sitting=88<=t<160
        air=t<88
        v=t/87.*pi*2
        sway=sin(v)
        laugh=smooth(t,23,32)-smooth(t,46,67)
        hand=smooth(t,88,109)
        give=smooth(t,111,148)
        take=smooth(t,161,190)
        unfold=smooth(t,192,222)
        study=smooth(t,222,241)
        bend=((-sway*.052+.17*laugh) if air else
              (-.048-.14*hand-.22*give) if sitting else -.05-.29*take+.18*unfold)
        world,goals={},{}
        for i,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            src=seat[i]["keys"][0] if sitting else b["keys"][2186]
            key=blend(src,src,0.)
            tilt={"spine":bend,"head":.063*laugh-.04 if air else -.15-.12*study}.get(n)
            if tilt:
                mat=(local_matrix(key)@parent)[:3,:3]
                r=mat@matrix(np.array([0.,0.,1.]),tilt)
                if air:r=r@matrix(np.array([1.,0.,0.]),.074*sway)
                local=r@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if n.startswith("thigh") and air:
                hip=(local_matrix(key)@parent)[3,:3]
                side=np.sign(hip[2])
                ankle(b,hip,np.array([8.*side,6.1,.09*side]),goals)
            if n.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                side=np.sign(shoulder[2])
                if air:
                    goal=[7.+sway*4.,87.+sway*6.*side+5.*laugh,side*40.]
                elif sitting:
                    if n=="upperN":
                        goal=[19.-11.*hand+34.*give,42.+3.*hand+5.*give,-10.+7.*give]
                    else:
                        goal=[21.,37.+3.*give,10.]
                else:
                    goal=[11.+35.*take-22.*unfold,65.+4.*take+6.*unfold+1.3*study,
                          side*(15.-11.*take+8.*unfold)]
                hands(b,named,shoulder,np.array(goal),goals)
            if n in goals:
                local=goals[n]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    return motion_bytes(parts,rows)



def barefoot():
    """Scene-only draw lists. No shared clothes, textures or poses change."""
    import struct
    import numpy as np
    from human_fit import Mesh as Skin, read

    suit=Skin(read("resource/native_tailoring/L_masterless.mdl"))
    body=Skin(read("resource/native_human/shared_female.mdl"))
    visible=body.under(read("resource/native_human/under/L_masterless~shared_female.tri"))
    assert len(suit.faces[2])==12124 and len(body.faces[0])==9287
    # Remove the two shoes up to the wrapped cuff. Reveal both ankles from
    # the actor's own body, retaining the existing torso and neck trim.
    foot=suit.faces[2]
    pants=foot[suit.points[foot][:,:,1].mean(axis=1)>10.6]
    core=body.faces[0]
    bared=core[body.points[core][:,:,1].min(axis=1)<14.]
    full=np.unique(np.vstack((visible.faces[0],bared)),axis=0)
    # The two inner sleeve ties span from the belt to her cuffs when the
    # arms are level. Only suppress their stretched faces during balance.
    cloth=suit.faces[0]
    x,y,z=suit.points[cloth].transpose(2,0,1)
    limb=[n.startswith(("upper","hand","fore")) for n in suit.bones]
    pull=suit.weights()[:,limb].sum(axis=1)[cloth]
    loose=((y>66.75)&(y<67.5)&(x<-2.2)&(x>-3.2)&(abs(z)>7.9)&(abs(z)<8.8)&(pull>.1)).any(axis=1)
    assert len(cloth)==13049 and 32<loose.sum()<128

    def draw(rows):
        idx=rows.astype(">u2").tobytes()
        return struct.pack(">4BII",4,0,0,3,len(idx),rows.size)+idx+bytes(4)
    return bytes([3,1])+draw(pants)+bytes([1])+draw(full)+bytes([1])+draw(cloth[~loose])


def hawser():
    """Wrap the existing 2.28 m beam in hemp between its two brass caps."""
    g=Mesh()
    for a,b in ((5.456,5.687),(5.856,6.615),(6.786,7.743)):
        line(g,(0.,0.,a-6.18),(0.,0.,b-6.18),.086,(118,84,47))
        steps=int((b-a)*54)
        for i in range(5):
            last=None
            shade=[(217,177,112),(180,145,92),(189,150,87)][i%3]
            for j in range(steps+1):
                z=a+(b-a)*j/steps
                angle=i*2.*pi/5.+z*16.4
                p=(.071*cos(angle),.071*sin(angle),z-6.18)
                if last:line(g,last,p,.026,shade)
                last=p
    return g

def build(root):
    from hoshi_roofs import write
    for k,f in (("letters",sealed),("signature",signed),("hawser",hawser),("charm",talisman),("drop",drop)):
        save(root,"mooring_"+k,precise(f()))
    write(root/"mooring_line.mot",balance_tracks())
    write(root/"mooring_feet.tri",barefoot())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
