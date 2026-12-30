"""A patch of grey spider silk and pearls in two grades of nacre."""
from math import sin,cos,pi
from random import Random
from borders.mesh import Mesh
from court_frames import PROJECT,save
from fallen_maps_props import line
from payroll_props import precise

PALE=(181,188,198)
SILVER=(206,212,221)
SLATE=(118,128,140)

def web():
    rng=Random(4496)
    g=Mesh()
    nodes=[]
    for i in range(22):
        a=i*2.*pi/22.
        edge=rng.uniform(.925,1.105)
        pts=[]
        for j in range(9):
            u=(j+.24)/8.3*edge
            x=u*1.622*cos(a)
            z=u*1.756*sin(a)
            y=.028+.012*x+.006*z+.004*sin(6.*x-3.*z)+rng.uniform(.001,.009)
            v=(x,y,z)
            if j:line(g,pts[-1],v,.0046,PALE if j%3 else SILVER)
            pts.append(v)
        nodes.append(pts)
    for i,row in enumerate(nodes):
        prior=nodes[i-1]
        for j in range(1,9):
            if rng.random()<.083:continue
            v=row[j]
            w=prior[j]
            mid=((v[0]+w[0])*.479,(v[1]+w[1])*.5-.007,(v[2]+w[2])*.479)
            line(g,w,mid,.0036,SLATE if (j+i)%4 else PALE)
            line(g,mid,v,.0038,PALE)
            if i%4==0 and j>=3:line(g,prior[j-1],v,.003,SILVER)
    return g

def pearl(black):
    g=Mesh()
    tones=[(7,8,15),(9,13,19),(13,17,23),(21,27,34),(41,54,66)] if black else [
        (136,114,108),(182,173,153),(221,218,201),(241,222,185),(250,248,213)]
    def p(i,j):
        a=2.*pi*i/20.
        t=pi*((j+.01)/12.02-.5)
        r=(.050 if black else .066)*(1.+.014*sin(5.*a)*cos(t))
        return r*cos(t)*cos(a),1.038*r*sin(t),r*cos(t)*sin(a)
    for i in range(20):
        for j in range(12):
            light=round(1.+2.35*sin((j+1)/12.*pi*.79)+.86*cos((i+4)*pi*.1))
            col=tones[max(0,min(4,light))]
            if i in (13,14)and j in (7,8):col=(233,249,255)
            if i==3 and j==7:col=(106,158,151)if black else(217,243,245)
            v=[p(i,j),p(i,j+1),p(i+1,j+1),p(i+1,j)]
            g.quad("ink",v,col=col)
            g.quad("ink",v[::-1],col=col)
    return g

def coils():
    """Interlocking stone spirals on the slanted rock behind the offering bowl."""
    g=Mesh()
    for sign in (-1,1):
        previous=None
        for i in range(43):
            u=i/42.
            t=3.7*pi*u+.9*sign
            r=.104-.092*u
            x=sign*(.107+r*cos(t))
            y=sign*r*sin(t)
            z=.21566*y+.00328*x
            current=(x,y,z)
            if previous:
                line(g,previous,current,.014,(46,87,73))
                line(g,(previous[0],previous[1]+.003,previous[2]-.009),
                     (x,y+.003,z-.009),.007,(114,169,125))
            previous=current
    return g

def separate(root):
    """Keep all 480 original triangles, material assignments and UVs, with eight ground pivots."""
    import re,struct
    import numpy as np
    from human_fit import Mesh as Model,read
    from hoshi_roofs import write
    src=read("resource/native_environment/smi_curtain_closed.mdl")
    header=read("resource/native_environment/smi_curtain_closed.pm").decode()
    parts=[(0,0,56),(1,0,56),(1,56,112),(0,56,144),
           (1,112,168),(1,168,224),(0,144,200),(1,224,280)]
    for i,(group,start,end)in enumerate(parts):
        m=Model(src)
        assert list(map(len,m.faces))==[200,280] and not m.bones
        offset=np.array([(49.50,49.84,50.19,50.39,50.65,50.84,51.18,51.52)[i],2.,17.32])
        m.stream[0][:]=(m.points-offset)*32.
        indexes=m.faces[group][start:end]
        target=m.points[indexes.ravel()]
        mean=(target.min(0)+target.max(0))*.5
        half=(target.max(0)-target.min(0))*.5+.002
        blocks=[m.data[:m.face_offsets[0]]]
        for j,a in enumerate(m.face_offsets[:-1]):
            chunk=indexes.tobytes() if group==j else b""
            blocks.extend([m.data[a:a+4],struct.pack(">II",len(chunk),len(chunk)//2),chunk,bytes(4)])
        payload=b"".join(blocks)+m.data[m.face_offsets[-1]:]
        check=Model(payload)
        assert np.array_equal(check.faces[group],indexes)
        assert np.max(np.abs(check.points[indexes]/32+offset-Model(src).points[indexes]))<1e-5
        name="brood_root"+str(i)
        pm=header.replace("smi_curtain_closed.mdl",name+".mdl")
        pm=re.sub(r"bnd = \[.*?\]","bnd = "+repr([round(float(x),6)for x in [*mean,*half]]),pm)
        write(root/(name+".mdl"),payload)
        write(root/(name+".pm"),pm.encode())

def build(root):
    separate(root)
    save(root,"brood_relief",precise(coils()))
    for key,g in (("web",web()),("pearl",pearl(False)),("gift",pearl(True))):
        save(root,"brood_"+key,precise(g))

if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
