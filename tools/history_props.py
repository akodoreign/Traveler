"""Lacquer dinner stands, a pair of painted ancestors and the jade arrow."""
from math import cos, sin, pi
import numpy as np
from borders.mesh import Mesh
from court_frames import save, PROJECT, BLACK, CREAM, RED, GOLD, GREEN, DARK
from seal_props import box, PEARL, JADE, LACQUER
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from quarry_motion import blend
from ushimo_motion import hands


def tray():
    m=Mesh()
    for x in (-.36,.36):
        box(m,x,0.,0.,.054,.34,.306,DARK)
        box(m,x,0.,.026,.058,.342,.026,GOLD)
    box(m,0.,0.,.272,.834,.452,.037,LACQUER)
    box(m,0.,0.,.309,.858,.476,.022,GOLD)
    box(m,0.,0.,.331,.86,.48,.022,DARK)
    box(m,0.,0.,.353,.812,.432,.005,RED)
    for x,c,r in ((-.246,BLACK,.116),(.247,GREEN,.104)):
        for i in range(4):
            m.tube("ink",(x,.358+.023*i,.021),(x,.381+.023*i,.021),r*(.6+i*.136),14,c if i<3 else GOLD)
        m.tube("ink",(x,.45,.021),(x,.461,.021),r*.855,14,c)
        for i in range(7):
            a=i*2*pi/6.
            u,w=(0.,.021) if i==6 else (.046*cos(a),.021+.046*sin(a))
            m.tube("ink",(x+u,.456,w),(x+u,.485+(i==6)*.021,w),.034,6,PEARL if x<0. else (211,94+i*15,48))
    for z in (-.159,-.184): m.tube("ink",(-.29,.378,z),(.23,.375,z),.007,6,GOLD)
    return m


def cup():
    m=Mesh()
    for i,(r,c) in enumerate(((.057,GOLD),(.063,CREAM),(.073,GREEN),(.081,GREEN),(.084,JADE),(.086,GOLD))):
        y=(i-3)*.024
        m.tube("ink",(0.,y,0.),(0.,y+.024,0.),r,18,c)
    m.tube("ink",(0.,.072,0.),(0.,.082,0.),.074,18,DARK)
    return m


def arrow():
    m=Mesh()
    m.tube("ink",(-.51,.0,.0),(.4,.0,.0),.019,10,DARK)
    for x in (-.47,-.29,.325,.365):
        m.tube("ink",(x,0.,.0),(x+.025,0.,0.),.024,10,GOLD)
    for sign in (-1,1):
        for i in range(7):
            m.tube("ink",(-.44+i*.021,.0,.0),(-.50+i*.021,sign*(.065-i*.006),.0),.013,6,PEARL)
        for i in range(10):
            m.tube("ink",(.35,.009*sign*i,0.),(.54-i*.012,0.,0.),.015,7,JADE)
    return m


def portrait(crowned):
    # Layered cut-paper silhouettes on a freestanding gilt screen.
    m=Mesh()
    for x in (-.65,.65):
        box(m,x,0.,0.,.111,.61,.084,DARK)
        box(m,x,0.,0.,.068,.069,2.54,BLACK)
    box(m,0.,0.,.142,1.62,.062,2.33,DARK)
    box(m,0.,-.034,.207,1.506,.020,2.202,GOLD)
    box(m,0.,-.047,.272,1.385,.017,2.072,CREAM)
    # The packed model rounds to 1/128 m. Keep each paint layer at
    # least one full step apart or the pigments flicker when zoomed.
    layer=8
    def ink(points,c):
        nonlocal layer
        layer+=1
        depth=layer/128.
        vertices=[(x,y,-depth) for x,y in points]
        for i in range(1,len(vertices)-1):
            tri=[vertices[0],vertices[i],vertices[i+1],vertices[0]]
            m.quad("ink",tri,col=c)
            m.quad("ink",tri[::-1],col=c)
    def disk(x,y,r,c):
        ink([(x+cos(k*pi/15)*r,y+sin(k*pi/15)*r) for k in range(30)],c)
    disk(0.,1.685,.552,RED if crowned else GREEN)
    ink([(-.46,.415),(.46,.415),(.377,1.39),(-.32,1.39)],BLACK)
    disk(0.,1.586,.36,BLACK)
    disk(.0,1.547,.266,(240,192,131))
    ink([(-.34,1.698),(.34,1.698),(.24,1.878),(-.27,1.878)],BLACK)
    if crowned:
        ink([(-.25,1.82),(.28,1.82),(.11,2.11),(.0,2.17),(-.126,2.08)],BLACK)
    else:
        disk(.0,1.99,.12,BLACK)
    for sign in (-1.,1.):
        layer=15
        def mark(a,c): ink([(sign*x,y) for x,y in a],c)
        mark([(.02,1.612),(.21,1.649),(.112,1.606),(.03,1.591)],BLACK)
        mark([(.046,1.55),(.186,1.58),(.116,1.548)],DARK)
        mark([(.0,.99),(.21,1.318),(.5,1.106),(.616,.427),(.0,.375)],GREEN if crowned else RED)
        mark([(.0,.92),(.31,1.26),(.248,1.34),(-.085,1.02)],GOLD)
        if crowned:
            mark([(.0,1.821),(.43,2.21),(.307,1.865)],GOLD)
            for j in range(5):
                z=1.14-j*.071
                mark([(.29,z),(.51,z-.04),(.555,z-.092),(.32,z-.055)],GOLD if j==0 else DARK)
        else:
            disk(.304*sign,1.814,.058,GOLD)
            disk(.424*sign,.746,.086,GOLD)
            disk(.424*sign,.746,.05,RED)
    ink([(-.061,1.42),(.057,1.42),(.0,1.402)],RED)
    if crowned: ink([(-.143,1.36),(.143,1.36),(.016,1.116)],BLACK)
    return m


def courtesy(parts):
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    # Preserve the inn's reading frames. The last 50 are a separate
    # two-handed catch for the shorter recipient across the dinner stand.
    for frame in range(261):
        catch=frame>=211
        t=frame-111 if catch else frame
        # Lower the tea bowl, release it, then draw both sleeves back.
        # The next two tracks exchange the arrow between two kneeling actors.
        cup=t<51
        player=100<=t<150
        offer=51<=t<150
        lower=smooth(t,3,31)
        withdraw=smooth(t,32,50)
        reach=(smooth(t,52,72)-smooth(t,79,99) if not player else
               smooth(t,100,120)-smooth(t,127,149))
        glance=smooth(t,150,170)
        answer=t>=181
        look=smooth(t,181,197)-.16*smooth(t,198,209)
        world,target={},{}
        for i,b in enumerate(parts):
            name=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2360 if cup or offer or answer else 2186]
            key=blend(base,base,0.)
            tilt=0.
            if name=="spine":
                if cup: tilt=-.10-.20*lower*(1.-withdraw)
                if offer: tilt=-.07-.29*reach
                if answer: tilt=-.08+.19*look
            if name=="head":
                tilt=-.06-.21*(lower-withdraw) if cup else -.09*reach if offer else -.24+.34*glance
                if answer: tilt=-.072+.41*look
            if tilt:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if name.startswith("upper") and (cup or offer):
                joint=(local_matrix(key)@parent)[3,:3]
                sign=np.sign(joint[2])
                if cup:
                    goal=(16.+14.*lower-16.*withdraw,48.-18.*lower-3.*withdraw,
                          sign*(7.3+7.*withdraw))
                else:
                    goal=(14.+22.*reach,35.+10.*reach,sign*((16. if player else 8.)+3.*(1.-reach)))
                    if catch: goal=(14.+26.*reach,35.+20.*reach,sign*(16.+3.*(1.-reach)))
                    elif not player: goal=(goal[0],35.+5.*reach,goal[2])
                hands(b,named,joint,np.array(goal),target)
            if name in target:
                local=target[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.: key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
        # Both receivers stand on the field floor. Body seating already removes collider height.
    return rows


if __name__=="__main__":
    from foe_fidgets import motion_bytes
    from hoshi_roofs import write
    from motfile import load

    root=PROJECT/"resource/native_environment"
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    write(root/"history_courtesy.mot",motion_bytes(parts,courtesy(parts)))
    for key,m in [("place",tray()),("tea",cup()),("prize",arrow()),
                  ("lord",portrait(True)),("lady",portrait(False))]:
        save(root,"history_"+key,m)
