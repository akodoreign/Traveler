"""A broken fence stake caught in twisted rope. The original boar rig is unchanged."""
from pathlib import Path
from tempfile import TemporaryDirectory
from math import pi, sin, cos
import numpy as np
from borders.mesh import Mesh
from borders.world import smdl
from court_frames import PROJECT, save
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from human_fit import read
from motfile import load
from payroll_props import box, plane, precise
from quarry_motion import blend

SCALE=.019
X,Y,Z=np.eye(3)
ROOT=np.array([-30.,33.,0.])
COUNT=131


def brace():
    # Local to the root joint. The broad, broken end rides on the left flank.
    g=Mesh()
    def p(x,y,z):
        return (np.array([x,y,z])-ROOT)*SCALE
    def plank(x,y,z):
        return p(12.+.278*x-.96*y,36.+.96*x+.278*y,21.78+z)
    edge=[(-19.,-2.31),(15.1,-2.31),(18.2,-1.9),(14.5,-1.1),(17.8,-.61),
          (14.6,.17),(19.,1.2),(15.,1.45),(17.,2.31),(-19.,2.31)]
    for i in range(len(edge)):
        a,b=edge[i-1],edge[i]
        plane(g,[plank(*a,-1.26),plank(*b,-1.26),plank(*b,1.26),plank(*a,1.26)],(128,85,45))
    for s in (-1,1):
        plane(g,[plank(x,y,s*1.26)for x,y in edge],(172,108,53))
        for j in range(8):
            a=-1.84+.53*j
            line(g,plank(-17+j,a,s*1.29),plank(14-j*.7,a+.14,s*1.29),
                 .00115,(127,78,37) if j%2 else (201,142,88))
        for x in (-12.,9.):
            g.tube('ink',plank(x,.4,1.22),plank(x,.4,1.49),.007,10,(63,60,54))
    route=[(12,61,10),(12,63.2,4),(12,63.2,-4),(12,61,-9),(12,55,-13),
           (12,48,-16.9),(12,39,-18.3),(12,31,-18.),(12,24,-15.8),(12,19,-12.6),
           (12,14,-5.),(12,12,2),(12,11.4,15),(12,14,18.5),
           (12,21.2,20.2),(12,31.,21.),(12,41,20.15),(12,50,17),(12,56,13),(12,61,10)]
    for xoff in (-.4,.4):
        for i,(a,b) in enumerate(zip(route,route[1:])):
            v=p(*a)+X*xoff*SCALE
            u=p(*b)+X*xoff*SCALE
            line(g,v,u,.0096,(194,156,87))
            for j in range(6):
                t=(j+.3)/6.
                c=v+(u-v)*t
                line(g,c-X*.005,c+X*.005+Y*.0017,.0102,(143,106,62))
    for j in (-2.,-.75,.6,1.86):
        for a,b in [((-2.56,1.64),(2.56,1.64)),((2.56,1.64),(2.56,-3.0)),
                    ((-2.56,1.64),(-2.56,-3.))]:
            line(g,plank(j,*a),plank(j+.14,*b),.011,(203,161,86))
    return g


def roll(f):
    return -1.505*smooth(f,25,115)-.037*(smooth(f,91,110)-smooth(f,111,130))


def pose(parts,f):
    out=[]
    bend=smooth(f,6,83)
    basis=matrix(X,roll(f))
    for b in parts:
        k=blend(b['keys'][0],b['keys'][0],0.)
        n=b['name']
        if n=='head':
            # Settle the muzzle slowly, without the regular combat collapse.
            angle=.092*(1.-bend)+.105*(smooth(f,6,39)-smooth(f,39,92))
        elif n.startswith('front_'):angle=-.672*bend
        elif n.startswith('rear_'):angle=.54*bend
        elif n=='tail0':angle=.12*sin(f*.07)*(1.-bend)
        else:angle=0.
        turn=local_matrix(dict(k,s=np.ones(3)))[:3,:3]
        k['p']=ROOT+(k['p']-ROOT)@basis
        k['q']=quaternion(turn@matrix(Z,angle)@basis)
        out.append(k)
    return out


def skin(parts,points):
    # Evaluate the same blended surface that the engine will draw. Build a
    # sparse table per contributing joint and use its height component only.
    weights=points[7];ids=points[6]
    pieces=[]
    for i,b in enumerate(parts):
        ix,j=np.nonzero((weights>0)&(ids==i))
        v=np.column_stack((points[0][ix],np.ones(len(ix))))
        pieces.append((ix,(v@np.linalg.inv(b['bind']))*weights[ix,j,None]))
    def low(keys):
        height=np.zeros(len(weights))
        for (ix,v),key in zip(pieces,keys):
            yy=local_matrix(key)[:,1]
            height[ix]+=np.einsum('ij,j->i',v,yy)
        return height.min()
    return low


def fall():
    with TemporaryDirectory() as td:
        f=Path(td)/'boar.mot'
        f.write_bytes(read('resource/native_foe/EP439.mot'))
        parts=load(f)['parts']
    assert [b['name']for b in parts[:3]]==['root','head','tail0']
    v,_=smdl(read('resource/native_foe/EP439.mdl'))
    support=skin(parts,v)
    extras=brace()
    post=np.concatenate([np.concatenate(t[0]) for t in extras.parts.values()])
    tracks=[[]for b in parts]
    for f in range(COUNT):
        keys=pose(parts,f)
        low=support(keys)
        wood=(post@matrix(X,roll(f)))[:,1].min()/SCALE+ROOT[1]
        # Keep the support continuous through the shift from hoof to flank.
        lift=.049-min(low,wood)
        for k,tr in zip(keys,tracks):
            k['p'][1]+=lift
            k['p'][2]-=13.*smooth(f,24,112)
            if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
            tr.append(k)
    return motion_bytes(parts,tracks)


def files():
    return ['boar_collar.mdl','boar_collar.pm','boar_kneel.mot']


def build(root):
    save(root,'boar_collar',precise(brace()))
    (root/'boar_kneel.mot').write_bytes(fall())


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
