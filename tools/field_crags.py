"""Bake the weathered ridge behind M408. Run after tools/field_strata.py.

The unedited native terrain supplies the earth, road, and separate tunnel.
This script rebuilds only the rock bank behind the camp, with a closed
crest and talus. Running again replaces just the same sections.
"""
from pathlib import Path
import struct
import sys
import numpy as np
from numpy import sin, cos
from scipy.interpolate import PchipInterpolator

from field_strata import ROOT, lit, encode

sys.path.insert(0,str(Path(__file__).resolve().parents[1] /
                      '_art/sources/environment3d/scorpion-rework'))
import env_io
env_io.DT[5]=('u1',1)


def cliff(x0,x1,z0,z1,high,nx,nr,seed):
    # Continuous cross-sections. The crest recedes at the ends and in
    # vertical gullies. No dependence on the order of the native faces.
    path=np.linspace(x0-.075,x1+.075,nx)
    d=np.minimum(path-x0,x1-path)
    reach=min(3.68,(x1-x0)*.26)
    edge=np.exp(-np.maximum(d,0.)/reach)
    step=path+seed
    # Broad spurs with a fractured silhouette over finer erosion.
    # A wind-scoured bed, with capstone shelves and downcut channels.
    # Space them by the width of each outcrop, not by the tessellation grid.
    rng=np.random.default_rng(408+int(seed*10))
    ledges=np.array([[12.,.45],[13.18,.48],[14.33,.62],[16.4,.72],[18.8,.75],
                     [19.4,.58],[21.7,.56],[22.1,.62],[26.55,.79],[27.,.90],
                     [28.66,.92],[31.32,.81],[34.76,.82],[37.6,.60],[38.2,.56],
                     [42.1,.52],[43.79,.64],[46.,.61],[47.1,.78],[49.4,.76],
                     [50.7,.90],[53.1,.98],[55.,.97],[57.8,.85],[60.21,.78],
                     [62.62,.86],[64.,.74],[64.31,.63],[66.1,.74],[68.3,.53],[70.,.32]])
    upper=PchipInterpolator(*ledges.T)(path)
    for step_len,amp in ((1.35,.09),(.51,.036),(.24,.017)):
        knots=np.arange(x0-1.,x1+3.,step_len)
        knots+=rng.uniform(-.19,.19,size=len(knots))*step_len
        upper+=np.interp(path,knots,rng.uniform(-amp,amp,size=len(knots)))
    upper-=.19*np.exp(-(np.maximum(d,.0)/.55)**2)
    # Slanted fissures interrupt the larger beds. The profile and colour
    # are tied to the same world coordinates, including the lower outcrop.
    u=np.arange(x0-4,x1+5,.87)
    u+=rng.uniform(-.34,.34,size=len(u))
    breaks=rng.uniform(-.26,.24,size=len(u))
    lower=1.83
    crest=lower+(high-lower)*np.clip(upper,.19,.997)
    # Profile has a separate front face, rounded crown, and back face.
    rows=[]
    for side in (-1.,1.):
        for j in range(nr+(side>0)):
            t=j/nr
            q=t if side<0 else 1.-t
            x=path
            y=lower+(crest-lower)*q
            flow=x+seed+.15*sin(.64*x+.43*y)+.098*y
            bed=y+.26*sin(.37*x)+.12*cos(.92*x)
            grain=(.023*sin(5.11*bed)+.026*sin(14.29*bed+.91*flow)
                   +.049*cos(1.89*bed)+.023*sin(5.83*flow+.63*y))
            cut=path+.22*y+.091*y*sin(path*.61)
            flutes=(.166*cos(.61*flow)+grain+.128*sin(1.93*bed+.44*flow)
                    +np.interp(cut,u,breaks)-.06*abs(sin(3.52*flow)))
            foot=np.clip((y-lower)/.34,0,1)
            radius=(z1-z0)*.5
            centre=(z1+z0)*.5+foot*(.065*cos(.81*flow)+.081*sin(1.46*flow))
            rake=np.sqrt(max(0.,1.-q**7))
            width=radius+.111+foot*(flutes-.184-.238*q-.155*edge)
            offset=width*rake
            if y.min()<3.93:
                # Keep the skirt outside the soil cut, and leave a passable
                # margin to the occupied cells at both sides of the bank.
                limited=np.clip(offset,radius+.093-.386*foot,
                                radius+.116-.075*foot-abs(centre-(z0+z1)*.5))
                offset=np.where((y<3.93)&(q<.74),limited,offset)
            offset=np.minimum(offset,radius+.116-.075*foot-abs(centre-(z0+z1)*.5)
                              +.28*np.clip((y-3.95)*.75,0.,1.))
            offset=np.maximum(offset,0.)
            z=centre+side*offset
            rows.append(np.column_stack([x,y,z]))
    p=np.stack(rows,axis=1)
    # Lift through the crown with a single point on each section.
    ids=np.arange(p.shape[0]*p.shape[1]).reshape(p.shape[:2])
    a=ids[:-1].ravel()
    b=np.roll(ids[:-1],-1,axis=1).ravel()
    c=np.roll(ids[1:],-1,axis=1).ravel()
    e=ids[1:].ravel()
    faces=[np.c_[a,b,c],np.c_[a,c,e]]
    flat=p.reshape(-1,3)
    for col,sign in ((0,-1),(-1,1)):
        ring=ids[col,::sign]
        centre=p[col].mean(0)
        endid=len(flat)
        flat=np.vstack([flat,centre])
        faces.append(np.c_[ring,np.roll(ring,-1),np.full(len(ring),endid)])
    return flat,np.vstack(faces)


def mesh():
    p,t=cliff(13.,69.,18.,20.5,8.,379,31,5.3)
    a,b=cliff(65.,69.,15.,18.74,3.5,39,12,12.2)
    p,t=np.vstack([p,a]),np.vstack([t,b+len(p)])
    channels,groups=lit(p,t)
    P,N,C,UV,S=channels
    x,y,z=P.T
    # Rust bands and dark, vertical wash. Preserve native texture density,
    # shadows and wetness behaviour on the side material.
    layer=y+.087*x+.159*np.sin(x*.93+z*.7)
    strata=(.88+.064*cos(4.17*layer)+.036*sin(12.4*layer+.76*x)
            +.051*cos(1.78*x+.41*y+.75*sin(x*.87))
            +.061*sin(3.77*x-.31*y)+.023*cos(8.12*x+y))
    light=np.clip((y-2.)/5.,0.,1.)+.21*N[:,1]/32767
    pigment=(np.array([127.,91.,63.])+light[:,None]*np.array([48.,44.,32.]))
    C[:,:3]=np.clip(np.rint(pigment*strata[:,None]),0,255)
    return channels,[np.vstack(groups[:2]),np.vstack(groups[2:])]


def pieces(raw,rim):
    channels,groups=env_io.parse_smdl(raw)
    expected=[0,1,2,4] if rim else [0,1,2,4,8]
    if list(channels)!=expected or len(groups)!=(2 if rim else 5):
        raise ValueError('Unexpected M408 source streams')
    p=channels[0]
    for i,g in enumerate(groups):
        f=g.reshape(-1,3)
        if rim or i>=3:
            # The cave mouth ends at z=13.02. Keep it and all outer borders.
            mid=p[f].mean(axis=1)
            x,y,z=mid.T
            pick=(x>11.)&(x<71.)&(z>14.)&(z<21.55)
            f=f[~pick]
        groups[i]=f
    use,indices=np.unique(np.vstack(groups).ravel(),return_inverse=True)
    groups=np.split(indices.reshape(-1,3),np.cumsum([len(g) for g in groups])[:-1])
    return [v[use]for v in channels.values()],groups


def build(raw,rim=False):
    streams,groups=pieces(raw,rim)
    if rim:
        # Original rim is pre-tangent. Preserve that layout and original
        # shader by copying its four packed attributes with a new count.
        count=len(streams[0])
        out=bytearray(raw[:10])+struct.pack('>I',36*count)
        pos=14
        for layer in streams:
            oldcount=struct.unpack_from('>I',raw,pos+10)[0]
            out+=raw[pos:pos+10]+struct.pack('>I',count)+layer.tobytes()
            pos+=14+oldcount*layer.shape[1]*layer.dtype.itemsize
        out+=bytes(4)+bytes([len(groups)])
        for tri in groups:
            out+=struct.pack('>4BII',4,0,0,7,4*tri.size,tri.size)
            out+=tri.astype('>u4').tobytes()+bytes(4)
        return bytes(out)+bytes(14)
    new,faces=mesh()
    for j,g in enumerate(faces,3):
        groups[j]=np.vstack([groups[j],g+len(streams[0])])
    return encode([np.vstack([a,b])for a,b in zip(streams,new)],groups)


if __name__=='__main__':
    for rim in (False,True):
        filename='m408_cm_ground'+('_rim'if rim else '')+'.mdl'
        target=ROOT/'resource/native_environment'/filename
        data=build(target.read_bytes(),rim)
        if data!=build(data,rim):
            raise ValueError('Unexpected geometry outside the rock bank')
        tmp=target.with_suffix('.crag.tmp')
        with tmp.open('xb')as h:h.write(data)
        tmp.replace(target)
