"""Two cast halves of Nashiko’s mask and 1,000 lights at the glade."""
from math import cos,sin,sqrt,exp,pi
from random import Random

import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import precise

# Local Y points out of the porcelain. The level backing rim is its support
# plane. The two shells meet on one irregular break until impact.
EDGE=(111,85,78)
GILT=(231,175,72)
BRASS=(152,94,33)
LIP=(139,33,44)
EYE=(34,28,47)
K=36
J=60

def fracture(j):
    # A deterministic, shared profile, with no nonjoining UV seam.
    k=Random(7334+j).uniform(-.0017,.0017)
    return (.0037*sin(j*.73)+.0021*cos(j*.34)+k)*sin(pi*j/J)

def shape(i,j,side):
    t=i/K
    theta=-1.404+j*(2.808/J)
    z=.136*sin(theta)
    if 7<i<24:
        arc=sin(pi*(i-8)/15)
        if 24<j<41:z+=.004*arc*sin((j-24)*pi/17)
    width=(.096+.018*sin(theta))*cos(theta)
    x=side*t*width+(1.-t)*fracture(j)
    cheek=.038*(1.-t*t)**.87*cos(theta)**1.75
    # Crease each brow below a thin metal leaf. Lip and bridge share the
    # contour all the way up to the fresh crack in the centre.
    def relief(x0,z0,r,d):return exp(-((abs(x)-x0)/r)**2-((z-z0)/d)**2)
    value=(.0063+cheek+.008*relief(.041,-.029,.028,.031)
           +.005*relief(.047,.041,.037,.018)+.014*relief(0.,.002,.014,.053)
           +.019*relief(.001,-.024,.012,.013)+.004*relief(.006,-.058,.021,.012))
    return np.array((x,value,z))

def stone(g,i,j,side,size):
    p=shape(i,j,side)
    dx=shape(i+1,j,side)-shape(i-1,j,side)
    dz=shape(i,j+1,side)-shape(i,j-1,side)
    normal=np.cross(dz,dx)*side
    normal/=np.linalg.norm(normal)
    right=dx*side/np.linalg.norm(dx)
    basis=np.vstack((right,normal,np.cross(right,normal)))
    # Open-work bezel with a bevelled sapphire and pale facet.
    bands=[(1.055,-.0028),(1.011,.0007),(.814,.0026),(.788,.0015),(.625,.0042),(.293,.0064)]
    colours=[BRASS,GILT,(241,190,99),(29,45,102),(29,91,148),(110,181,202)]
    pos=[];faces=[];tint=[]
    for i,(r,y)in enumerate(bands):
        for j in range(10):
            angle=pi*j/5
            pos.append(p+np.array((size*r*cos(angle),y,size*r*sin(angle)))@basis)
            tint.append(colours[i])
            a=i*10+j
            b=i*10+(j+1)%10
            if i:faces.extend(((a-10,a,b),(a-10,b,b-10)))
    c=len(pos)
    pos.append(p+.00685*normal);tint.append((209,231,238))
    for j in range(10):faces.append((c,c-10+(j+1)%10,c-10+j))
    pos.append(p-.0029*normal);tint.append(BRASS)
    for j in range(10):faces.append((c+1,j,(j+1)%10))
    g.tris("ink",pos,faces,[(.5,.5)]*len(pos),tint)

def shell(side):
    face=Mesh()
    pos=[];tint=[];faces=[];edge={}
    # The left and right lids mirror one another. Holes go right through
    # the ceramic and have an enamelled interior edge.
    def hole(i,j):
        return (8<=i<23 and 32<=j<34 or 10<=i<21 and j==34)
    def vertex(i,j):
        p=shape(i,j,side)
        x,y,z=p
        colour=(238,231,211)
        if i>=K-1 or j in (0,J):colour=(188,156,104)
        if .049<z<.081 and 8<=i<28 and j==41+(i-8)//7:colour=GILT
        if .044<z<.078 and 8<=i<28 and j==40+(i-8)//7:colour=EYE
        if j==32 and 5<=i<=25:colour=EYE
        if j==35 and 10<=i<=21:colour=GILT
        if j==21 and i<=6:colour=LIP
        if j==20 and i<=5:colour=(165,43,61)
        if j==19 and i<=3:colour=(80,34,48)
        if j==23 and 3<=i<5:colour=EDGE
        if j in (12,13,14)and i in (18,19):colour=(197,60,51)
        pos.append(p);tint.append(colour)
    for j in range(J+1):
        for i in range(K+1):vertex(i,j)
    shift=len(pos)
    for p in pos[:shift]:
        pos.append([p[0],max(.0,p[1]-.009),p[2]])
        tint.append((140,128,111))
    for j in range(J):
        for i in range(K):
            if hole(i,j):continue
            a=j*(K+1)+i
            panel=[a,a+K+1,a+K+2,a+1]
            if side<0:panel.reverse()
            a,b,c,d=panel
            faces.extend(((a,b,c),(a,c,d),(a+shift,c+shift,b+shift),(a+shift,d+shift,c+shift)))
            for u,v in zip(panel,panel[1:]+panel[:1]):
                if (v,u)in edge:del edge[v,u]
                else:edge[u,v]=True
    for a,b in edge:
        faces.extend(((a,b+shift,b),(a,a+shift,b+shift)))
    # Do not let hidden eye-aperture points influence the asset bounds.
    live,ids=np.unique(np.asarray(faces).ravel(),return_inverse=True)
    pts=np.asarray(pos)[live]
    tri=ids.reshape(-1,3)
    rgb=np.asarray(tint)[live]
    for i in range(3):assert np.all(tri[:,i]!=tri[:,(i+1)%3])
    face.tris("ink",pts,tri,[(.5,.5)]*len(pts),rgb)
    for i,j,r in [(7,46,.0091),(15,44,.0064),(22,43,.0052),(27,41,.0045),(29,23,.0043)]:
        stone(face,i,j,side,r)
    return face

def lights():
    # One cluster has 40 flecks. The road emits 25 individually timed
    # instances. A soft moving glow surrounds each instance in the scene.
    rng=Random(6379)
    t=Mesh()
    for j in range(40):
        a=rng.uniform(0,2*pi)
        y=rng.uniform(-.488,.488)
        d=(.049+.335*rng.random())*(1.-.483*abs(y))
        p=np.array([cos(a)*d,y,sin(a)*d])
        r=.0038+.009*rng.random()**2
        x=np.array([r,0.,0.]);z=np.array([0.,1.45*r,0.])
        t.quad("ink",[p-x,p+z,p+x,p-z],col=rng.choice([(241,231,176),(134,237,255),(199,229,251)]))
    return t

def build(root):
    from hoshi_roofs import write
    write(root/"court_jade_caught.mot",faces())
    for tag,mesh in [('porcelainL',shell(-1)),('porcelainR',shell(1)),('orison',lights())]:
        save(root,'court_jade_'+tag,precise(mesh))




def faces():
    from drop_soup_motion import local_matrix,matrix,quaternion,smooth
    from foe_fidgets import motion_bytes
    from motfile import load
    from quarry_motion import blend
    from ushimo_motion import hands
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for _ in parts]
    for frame in range(360):
        segment,i=divmod(frame,120)
        first=segment==0
        reply=segment==1
        listen=segment==2
        sweep=(sin(i*pi/46.)*.51+sin(i*pi/23.)*.36)*(1.-smooth(i,87,119))
        sigh=smooth(i,77,119)
        pinch=smooth(i,0,29)*(1.-smooth(i,68,117))
        lower=smooth(i,5,37)
        wonder=smooth(i,42,105)
        world={};out={}
        for b,track in zip(parts,rows):
            parent=world.get(b["parent"],np.eye(4))
            key=blend(b["keys"][2186],b["keys"][2186],0.)
            name=b["name"];side=1. if name.endswith("F")else -1.
            if name in ("head","spine"):
                head=name=="head"
                tilt=(.316*sweep-.134*sigh)if first else(.061*pinch-.14*smooth(i,35,70)*pinch)if reply else-.359*lower+.676*wonder
                yaw=.384*sweep-.083*sigh if first else-.184*pinch if reply else .209*side*wonder
                orient=(local_matrix(key)@parent)[:3,:3]
                orient=orient@matrix(np.array([0.,0.,1.]),tilt*(.713 if head else .287))
                orient=orient@matrix(np.array([0.,1.,0.]),yaw*(.79 if head else .21))
                key["q"]=quaternion(orient@np.linalg.inv(parent[:3,:3])/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                wrist=(8.+sigh*8.,61.+10.*sigh,side*(14.-sigh*4.))if first else(
                    (6.+14.*pinch,61.+21.*pinch,14.-6.*pinch)if reply and side>0 else
                    (6.+.87*wonder,61.+2.43*wonder,side*(14.+1.12*wonder)))
                hands(b,named,(local_matrix(key)@parent)[3,:3],np.array(wrist),out)
            if name in out:key['q']=quaternion((out[name]@np.linalg.inv(parent))[:3,:3])
            if track and track[-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            track.append(key)
            world[b["id"]]=local_matrix(key)@parent
    return motion_bytes(parts,rows)



if __name__=='__main__':build(PROJECT/'resource/native_environment')
