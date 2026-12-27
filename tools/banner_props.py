"""West wing trophy rail and the detachable Crane standard of Sorrow's Path."""
from math import atan2, cos, pi, sin
import numpy as np
from borders.mesh import Mesh
from court_frames import save, PROJECT, GOLD, BRONZE, CREAM, BLACK, DARK, RED
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from quarry_motion import blend
from ushimo_motion import hands

NAVY=(23,53,95)
TEAL=(40,105,138)
ICE=(130,192,215)
WHITE=(243,242,225)


def silk(g,x,w,h,base,ink,scorpion=False,main=False):
    # Fold the cloth and decoration over the same shallow flutes.
    def point(u,v,layer=0):
        d=.023*sin(13.*u+.4*v)+.014*sin(21.*u+1.)
        return x+u*w,1.324-(1.-v)*h,-.147+d-.014*layer

    def quad(a,b,c,d,layer,color):
        g.quad("ink",[point(u,v,layer) for u,v in (a,b,c,d)],col=color)

    def band(u1,u2,v1,v2,c,layer=0):
        n=max(1,int((u2-u1)*32))
        for j in range(n):
            a=u1+(u2-u1)*j/n
            b=u1+(u2-u1)*(j+1)/n
            quad((a,v1),(a,v2),(b,v2),(b,v1),layer,c)

    def stroke(points,thick,color,layer=2):
        # Match both edges at every join and subdivide long feather strokes
        # so each follows the folds underneath it.
        path=[points[0]]
        for (u,v),(a,b) in zip(points,points[1:]):
            n=1+int(max(abs(u-a),abs(v-b))*24)
            path.extend((u+(a-u)*i/n,v+(b-v)*i/n) for i in range(1,n+1))
        for i,(u,v) in enumerate(path):
            x0,y0=path[max(0,i-1)]
            x1,y1=path[min(i+1,len(path)-1)]
            t=atan2(y1-y0,x1-x0)
            dx=-sin(t)*thick/2
            dy=cos(t)*thick/2
            a,b=(u-dx,v-dy),(u+dx,v+dy)
            if i: quad(prev_a,prev_b,b,a,layer,color)
            prev_a,prev_b=a,b

    def arc(u,v,r,start,end,color,width,layer=2):
        angles=[start+(end-start)*j/48 for j in range(49)]
        path=[(u+r*cos(t),v+w*r*sin(t)/h) for t in angles]
        stroke(path,width,color,layer)

    def bead(u,v,r,col,layer):
        a,b,c=point(u,v,layer)
        g.tube("ink",(a,b,c+.005),(a,b,c-.009),r*w,14,col)

    band(-.5,.5,0.,1.,base)
    edge=GOLD if main or scorpion else CREAM
    for b in (.035,.93):
        band(-.48,.48,b,b+.019,edge,1)
    for sign in (-1,1):
        band(.46*sign-.011,.46*sign+.011,.0,1.,edge,1)
    for u in (-.42,-.21,0.,.21,.42):
        a,b,c=point(u,1.)
        g.box("ink",a-.042,a+.042,b-.02,b+.086,c-.024,-.071,col=base)
        bead(u,.976,.013,BRONZE,2)
    if scorpion:
        for s in (-1,1):
            stroke([(0.,.46),(.19*s,.57),(.21*s,.72)],.053,ink)
            stroke([(.26*s,.78),(.2*s,.68),(.12*s,.76)],.042,ink)
            for y in (.32,.39,.46):
                stroke([(0.,y),(.15*s,y-.04),(.22*s,y-.13)],.026,ink)
        for j in range(8):
            bead(-.085*sin(j*pi/7),.57-j*.045,.047,ink,3)
        stroke([(0.,.25),(.10,.17),(.28,.2),(.34,.4),(.31,.52)],.043,ink)
        bead(.305,.53,.035,GOLD,4)
        return
    # White crane with spread pinions, narrow throat and red crown.
    arc(0.,.566,.296,-.56*pi,1.45*pi,GOLD if main else ICE,.018)
    for s in (-1,1):
        for j in range(6):
            reach=.395-.031*j
            y=.792-.073*j
            stroke([(0.,.49),(.132*s,.579-.034*j),(s*reach,y)],.046,ink,3)
        stroke([(0.,.506),(s*.098,.44),(s*.166,.337)],.045,ink,3)
    bead(0.,.48,.071,ink,4)
    stroke([(0.,.48),(-.071,.572),(-.066,.682),(-.014,.725),(.043,.718)],.043,ink,4)
    bead(.041,.716,.033,ink,4)
    bead(.047,.743,.017,RED,5)
    stroke([(.054,.712),(.158,.63)],.017,GOLD,5)
    if main:
        for j in range(-2,3):
            arc(j*.19,.105,.095,0.,pi,ICE,.019)
            arc(j*.19,.105,.059,0.,pi,GOLD,.016)


def rail():
    g=Mesh()
    g.box("wood",-5.93,3.93,1.393,1.505,-.08,.02,col=DARK)
    g.box("ink",-5.88,3.88,1.411,1.436,-.093,-.07,col=BRONZE)
    holders=[(-5.07,.94),(-3.55,1.09),(-1.89,1.13),(0.,1.59),(1.9,1.08),(3.19,.80)]
    for x,w in holders:
        for s in (-1,1):
            u=x+s*w*.336
            # The hooks stay when the whole crossbar is stolen.
            g.box("ink",u-.052,u+.052,1.269,1.462,-.071,.014,col=BRONZE)
            g.box("ink",u-.042,u+.042,1.291,1.333,-.195,-.059,col=GOLD)
            g.box("ink",u-.042,u+.042,1.323,1.356,-.199,-.172,col=GOLD)
        if x:
            pole(g,x,w)
    for i,(x,w) in enumerate(holders):
        if x==0.: continue
        scorpion=i in (0,5)
        silk(g,x,w,[1.1,.98,1.11,0.,1.1,.95][i],RED if scorpion else [TEAL,NAVY,TEAL][i%3],
             BLACK if scorpion else WHITE,scorpion=scorpion)
    return g


def pole(g,x,w):
    r=w*.5+.065
    g.tube("wood",(x-r,1.37,-.131),(x+r,1.37,-.131),.031,10,DARK)
    for s in (-1,1):
        g.tube("ink",(x+s*r,1.37,-.131),(x+s*(r+.064),1.37,-.131),.047,10,GOLD)


def crane():
    g=Mesh()
    pole(g,0.,1.59)
    silk(g,0.,1.59,1.24,NAVY,WHITE,main=True)
    return g


def poses(parts):
    """Accusation, command to stop, Atsuko's composure, general's bow."""
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for t in range(160):
        act=t//40
        u=smooth(t%40,1,32)
        world,aim={},{}
        for i,b in enumerate(parts):
            name=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            key=blend(base,base,0.)
            bend=0.
            if name=="spine": bend=(-.19,-.03,.05,-.46)[act]*u
            if name=="head": bend=(.21,.11,.15,-.18)[act]*u
            if bend:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),bend)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                side=np.sign(shoulder[2])
                dest=(6.,48.,19.*side)
                if act==0 and side>0: dest=(52.,81.+5.*sin(u*pi),13.)
                if act==1 and side<0: dest=(37.,89.+9.*sin(u*pi),-29.)
                if act==2: dest=(17.,63.+3.*side,1.*side)
                if act==3: dest=(22.,43.,15.*side)
                start=np.array([5.,46.,18.*side])
                hands(b,named,shoulder,start+(np.array(dest)-start)*u,aim)
            if name in aim:
                local=aim[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.: key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    return rows


if __name__=="__main__":
    from foe_fidgets import motion_bytes
    from hoshi_roofs import write
    from motfile import load
    root=PROJECT/"resource/native_environment"
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    write(root/"akodo_ruling.mot",motion_bytes(parts,poses(parts)))
    for key,model in (("akodo_rail",rail()),("sorrow_standard",crane())):
        save(PROJECT/"resource/native_environment",key,model)
