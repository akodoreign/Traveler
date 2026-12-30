"""Dyed paper, oiled bamboo, painted rings and a single blue parasol."""
from math import cos,sin,pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from drop_soup_motion import smooth,matrix,quaternion,local_matrix
from foe_fidgets import motion_bytes
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from payroll_props import box,plane,precise
from quarry_motion import blend
from ushimo_motion import hands
from valley_hands import rig

WARM=((186,48,44),(239,160,53),(147,66,102),(244,217,160),(51,131,108),(227,105,64))
BLUE=(23,86,185)
GOLD=(247,189,89)
SHELL=(255,236,193)
EDGE=(72,39,43)
SHAFT=(155,87,37)
BAMBOO=(211,146,69)


def rows():
    # The two bandits stand in the aisle, carrying the final pair.
    return [(i*.734,(j-1.5)*.715,WARM[(i*7+j*3+(j+i)%5)%6])
            for j in range(4)for i in range(-13,14) if not(j in (1,2)and abs(i)<=2)]


def paper(g,c,kind=0,x=0.,z=0.,held=False):
    n=32 if held else 16
    radius=.407 if held else .335
    crown=.902 if held else .695+.036*sin(x*2.57+z)
    base=-.207 if held else -.015
    def tip(j,r,h=0.):
        a=(j+kind*.4)*2*pi/n
        return (x+radius*r*cos(a),crown-(.119*r+.071*r*r)+h,z+radius*r*sin(a))
    def pole(lo,hi,r,col):
        g.tube('ink',(x,lo,z),(x,hi,z),r,10 if held else 6,col)
    pole(base,crown+.017,.012,SHAFT)
    pole(crown-.018,crown+.026,.023,EDGE)
    pole(crown+.024,crown+.037,.014,GOLD)
    if held:
        pole(base,base+.166,.017,EDGE)
        for i in range(3):pole(base+.02*i+.008,base+.02*i+.014,.018,GOLD)
    else:
        # Low cross feet keep the opened display upright on the road.
        for side in (0,1):
            box(g,x,.012+side*.021,z,.149 if side else .032,.021,.032 if side else .149,EDGE)
    for j in range(n):
        shade=tuple(int(k*(.81 if j%2 else 1.))for k in c)
        edges=(.039,.218,.689,.775,.878,.945,1.) if held else (.039,.24,.78,.86,1.)
        colors=(GOLD,shade,SHELL,shade,GOLD,EDGE) if held else (SHELL,shade,GOLD,shade)
        for a,b,ink in zip(edges,edges[1:],colors):
            plane(g,[tip(j,a),tip(j+1,a),tip(j+1,b),tip(j,b)],ink)
        if held:
            g.tube('ink',tip(j,.035,-.009),tip(j,.69,-.009),.004,5,BAMBOO)
            g.tube('ink',tip(j,.69,-.009),tip(j,1.02,-.004),.004,5,BAMBOO)
            if j%2==0:
                g.tube('ink',(x,crown-.331,z),tip(j,.69,-.009),.003,5,SHAFT)
                # Petal rosettes are painted on the sloping cloth.
                plane(g,[tip(j,.422,.005),tip(j+.31,.528,.005),tip(j,.61,.005),
                         tip(j-.31,.528,.005)],SHELL)


def bank(side):
    g=Mesh()
    for i,(x,z,c) in enumerate(rows()):
        if (i%2 if x==0 else int(x>0))!=side:continue
        paper(g,c,i%5,x-(5. if side else -5.),z)
    return g


def single(blue=False):
    g=Mesh()
    paper(g,BLUE if blue else WARM[0],held=True)
    return g


def restored():
    g=Mesh()
    # Eleven staggered columns of nine. The blue one stays with the bandit.
    for s in (-1,1):
        box(g,0.,.057,.264*s,1.135,.114,.062,SHAFT)
        box(g,.544*s,.304,0.,.037,.453,.587,SHAFT)
        for y in (.163,.43):
            box(g,0.,y,.307*s,1.127,.042,.033,EDGE)
    box(g,0.,.121,0.,1.116,.021,.583,BAMBOO)
    colors=[c for x,z,c in rows()]+[WARM[0]]
    assert len(colors)==99
    for i,c in enumerate(colors):
        a,b=divmod(i,9)
        x=.094*(a-5)
        z=.058*(b-4)
        y=.133
        def p(t,u):
            return (x+.016*u,y+t,z)
        g.tube('ink',p(0.,0.),p(.731,1.),.009,6,SHAFT)
        # Closed pleats, paper end, tie and handle.
        for lo,hi,r,col in ((.174,.591,.027,c),(.555,.574,.0278,GOLD),(.264,.292,.028,EDGE),
                           (.638,.731,.014,EDGE),(.144,.176,.014,BAMBOO)):
            g.tube('ink',p(lo,lo/.731),p(hi,hi/.731),r,7,col)
    return g


def dance():
    parts=rig('native_chara/town')
    named={b['name']:b for b in parts}
    rows=[[]for _ in parts]
    for i in range(214):
        beat=sin(2.*pi*i/40.) if i<120 else 0.
        ask=smooth(i,122,158)-smooth(i,165,197)
        world={};goals={}
        for b,tr in zip(parts,rows):
            n=b['name']
            parent=world.get(b['parent'],np.eye(4))
            k=blend(b['keys'][2186],b['keys'][2186],0.)
            if n in ('spine','head'):
                nod=(-.135*ask+.083*beat if n=='head'else -.092*ask-.056*beat)
                k['q']=quaternion((local_matrix(k)@parent)[:3,:3]@matrix(Z,nod)@np.linalg.inv(parent[:3,:3]))
            if n.startswith('upper'):
                x=np.array([24.+3.*ask,81.+6.*beat-7.*ask,18.+4.*beat]) if n[-1]=='F' else np.array([16.+7.*beat,62.+beat*7.,-15.-5.*beat])
                hands(b,named,(local_matrix(k)@parent)[3,:3],x,goals)
            if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
            if n=='handF' or (n.startswith(FINGERS) and n[-2]=='F'):
                rot=orientation([.99,.057,.016],[0.,0.,-1.])
                if n.startswith(FINGERS):rot=matrix(X,(.317 if n.startswith('thumb') else .678)*int(n[-1]))@rot
                k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
            if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
            tr.append(k)
            world[b['id']]=local_matrix(k)@parent
    return motion_bytes(parts,rows)


ART={'west':lambda:bank(0),'east':lambda:bank(1),'red':single,'blue':lambda:single(True),'folded':restored}


def files():
    return ['garden_rain_'+tag+ext for tag in ART for ext in ('.mdl','.pm')]+['garden_rain_pose.mot']


def build(root):
    for tag,make in ART.items():save(root,'garden_rain_'+tag,precise(make()))
    (root/'garden_rain_pose.mot').write_bytes(dance())


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
