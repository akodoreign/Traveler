"""Rebuild the eroded sandstone in both Temple District rooms.

Run python tools/field_strata.py. Requires NumPy + SciPy. H is a surface
survey of the native collision map at 0.5 m intervals, in voxel heights.
The temple has its own walls, so its footprint reads as courtyard floor.
Neither SMDL nor any previously rendered geometry is an input to the bake.
"""
from pathlib import Path
from hashlib import sha256
import struct
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1] / '_tools/rpgcobo-tool/project'
DENSITY = 2


def surface(height):
    # Average signed edge crossings in each occupied cube. All incident
    # surfaces share vertices, including the foot and top of each cliff.
    n = DENSITY
    h = height.repeat(n,axis=1).repeat(n,axis=0).T
    vol = h[:,None,:]*n > np.arange(10*n)[None,:,None]
    padded = np.pad(vol.astype(float),2)
    f = gaussian_filter(padded,(.781,.493,.781),mode='constant') - .50
    # Round concave corners away from the path. A checkerboard face would
    # make two separate sheets share one edge. Resolve it on the scalar
    # lattice, before solving even the first surface vertex.
    y0 = (np.arange(f.shape[1])-1.5)*(.5/n)
    f -= np.where((y0>1.5)&(y0<3.5), .164, np.where(y0>1.5,.085,0.))[None,:,None]
    clearance = np.pad(h==3,2)[:,None,:] & (y0>1.5)[None,:,None]
    f[clearance]=np.minimum(f[clearance],-.785)
    for _ in range(10):
        mask=f>0
        changed=False
        for u,v in ((0,2),(1,0),(1,2)):
            a=np.moveaxis(mask,(u,v),(0,1))
            d=np.moveaxis(f,(u,v),(0,1))
            cross=(a[:-1,:-1] == a[1:,1:]) & (a[1:,:-1] == a[:-1,1:]) & (a[1:,:-1] != a[:-1,:-1])
            if not cross.any():continue
            i,j,k=np.nonzero(cross)
            left=np.where(a[i,j,k],0,1)
            use=d[i,j+left,k]>d[i+1,j+1-left,k]
            d[i+use,j+np.where(use,1-left,left),k]=-.019
            mask=f>0
            changed=True
        if not changed:break
    mask = f > 0
    # Bring planar areas exactly back to grade. The relatively small
    # gradient noise elsewhere is applied to the shared manifold later.
    shape = np.array(f.shape)-1
    points = np.zeros((np.prod(shape),4),float)
    edges=[]
    for axis in range(3):
        u,v=(axis+1)%3,(axis+2)%3
        a,b=np.eye(3,dtype=int)[[u,v]]
        origin = np.argwhere(np.diff(mask,axis=axis))
        corners=origin[:,None,:]-np.array([a+b,b,a*0,a])[None,:,:]
        idx=np.ravel_multi_index(corners.transpose(2,0,1),shape)
        start=f[tuple(origin.T)]
        end=f[tuple((origin+np.eye(3,dtype=int)[axis]).T)]
        xyz=origin.astype(float)
        xyz[:,axis]+=start/(start-end)
        val=np.c_[xyz,np.ones(len(xyz))]
        for col in idx.T:np.add.at(points,col,val)
        idx[start<0]=idx[start<0,::-1]
        edges.append(idx)
    use=points[:,3]>0
    p=(points[use,:3]/points[use,3,None]-1.5)*(.5/n)
    quads=(np.cumsum(use)-1)[np.concatenate(edges)]
    a,b=quads.reshape(-1),np.roll(quads,-1,axis=1).reshape(-1)
    weights=np.bincount(a)
    initial=p.copy()
    # Smoothed estimate of position and normal, without collapsing narrow
    # tunnel walls. Ground centres stay level for Check and door geometry.
    central=(np.abs(initial[:,1]-1.5)<.07)
    upper=initial[:,1]>4.93
    bottom=initial[:,1]<.11
    for _ in range(5):
        av=np.column_stack([np.bincount(a,weights=k[b])/weights for k in p.T])
        p=.51*p+.49*av
        p[central,1]=1.5
        p[upper,1]=5.
        p[bottom,1]=0.
        p[:,[0,2]]=np.clip(p[:,[0,2]],initial[:,[0,2]]-.21,initial[:,[0,2]]+.21)
    x,y,z=p.T.copy()
    rock=(~central)&(~upper)&(~bottom)
    strength=np.clip(np.abs(y-1.5)*2.8,0.,1.)*rock
    # Uneven bedding planes. One shared noise field avoids visible seams
    # between front, sides and top when rotating around the courtyard.
    wave=np.sin(x*1.31+z*.29)*np.cos(z*.769-x*.16)
    rill=np.cos(6.13*y+.61*x+.38*z)
    p[:,0]+=(.047*np.sin(z*1.2+y*1.7)+.028*rill+.011*np.cos(z*6.3+y*.56))*strength
    p[:,2]+=(.053*np.sin(x*1.45+y*1.1)+.035*rill+.014*np.cos(x*5.3+y*.87))*strength
    p[:,1]+=(.096*wave+.022*np.cos(x*3.7+z*4.1)) * strength
    p[:,1]=np.clip(p[:,1],0.,5.)
    p[:,[0,2]]=np.clip(p[:,[0,2]],0.,np.array(height.shape[::-1])*.5)
    # The collision lattice is authoritative. Stabilise the exposed foot
    # against a fixed clearance envelope of every playable cell centre.
    floor=np.argwhere(height==3)[:,::-1]*.5+.25
    test=(p[:,1]>1.54)&(p[:,1]<3.74)
    loc=p[test][:,[0,2]]
    dist,ids=cKDTree(floor).query(loc)
    vec=loc-floor[ids]
    # Round the toe into the wall rather than raise the floor plane.
    adjust=vec*np.minimum(.89,np.maximum(0.,.289/np.maximum(dist,1.e-7)-1.))[:,None]
    p[test,0]+=adjust[:,0]
    p[test,2]+=adjust[:,1]
    toe=np.flatnonzero(test)[(dist<.301)&(p[test,1]<1.72)]
    p[toe,1]=1.5
    # Avoid collinear top triangles at very short edges by using the
    # shorter of the two possible diagonals, with consistent winding.
    q=p[quads]
    short=np.sum((q[:,1]-q[:,3])**2,axis=1)<np.sum((q[:,0]-q[:,2])**2,axis=1)
    quads[short]=np.roll(quads[short],1,axis=1)
    tri=quads[:,[0,1,2,0,2,3]].reshape(-1,3)
    return p,tri


def unit(a):
    return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-10)


def lit(p,tri):
    v=p[tri]
    face=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    nrm=np.zeros_like(p)
    for i in range(3):np.add.at(nrm,tri[:,i],face)
    nrm=unit(nrm)
    # Slabs on the court and on the intact parapet, natural rock below.
    ctr=v.mean(1)
    horizontal=unit(face)[:,1]>.74
    slab=horizontal & ((abs(ctr[:,1]-1.5)<.035)|(abs(ctr[:,1]-5.)<.03))
    material=np.where(slab,0,np.where(horizontal,1,3))
    material[np.argmin(ctr[:,1])]=2 # preserve the native accent material under the room
    axis=np.where(horizontal,1,np.abs(face).argmax(axis=1))
    # Split only for floor/rock boundaries and projection seams. Normals
    # remain shared; the tangent frame is rebuilt for the correct UV plane.
    keys=tri+len(p)*(axis+3*(material==0))[:,None]
    keys,remap=np.unique(keys.reshape(-1),return_inverse=True)
    choice,idx=np.divmod(keys,len(p))
    P=p[idx]
    N=nrm[idx].copy()
    X,Y,Z=P.T
    direction=choice%3
    U=np.where(direction==0,Z,X)
    V=np.where(direction==1,Z,Y)
    UV=np.stack([U/2.4,1-V/2.4],axis=1)
    T=np.eye(3)[np.where(direction==0,2,0)]
    T=unit(T-N*np.sum(T*N,axis=1,keepdims=True))
    B=np.eye(3)[np.where(direction==1,2,1)]
    sign=np.where(np.sum(np.cross(N,T)*B,axis=1)>0,-1.,1.)
    S=np.c_[T,sign]
    # Local ochre, lighter over the exposed upper rim.
    tone=np.clip((Y-1.5)/3.5,0,1)
    daylight=np.clip(N[:,1]*.147+.938,.63,1.07)
    lines=np.sin(10.2*Y+.31*X+.25*Z)
    mottling=1.+.036*np.cos(1.4*X+.48*Y)*np.sin(1.32*Z)+.033*lines
    rock=np.array([117.,84.,70.])+tone[:,None]*np.array([45.,31.,22.])
    paved=np.array([129.,104.,83.])+tone[:,None]*np.array([65.,53.,43.])
    C=np.where((choice>=3)[:,None],paved,rock*(daylight*mottling)[:,None])
    C=np.c_[np.clip(np.rint(C),0,255),np.full(len(C),255)]
    return [P,np.rint(N*32767),C,UV,np.rint(S*32767)], [remap.reshape(-1,3)[material==j]for j in range(4)]


def encode(channels,faces):
    layout=[(0,1,0,3,0,'>f4'),(1,4,1,3,16,'>i2'),(2,5,1,4,24,'u1'),
            (4,1,0,2,28,'>f4'),(8,4,1,4,36,'>i2')]
    total=len(channels[0])
    b=bytearray(b'SMDL\x00\x01\x00\x00\x00\x05')+struct.pack('>I',44*total)
    for arr,(role,kind,norm,width,off,fmt) in zip(channels,layout):
        assert np.isfinite(arr).all() and arr.shape==(total,width)
        b+=struct.pack('>6BII',role,kind,norm,width,44,0,off,total)
        b+=arr.astype(fmt).tobytes()
    b+=bytes(4)+bytes([len(faces)])
    for tri in faces:
        assert tri.min()>=0 and tri.max()<total
        b+=struct.pack('>4BII',4,0,0,7,4*tri.size,tri.size)
        b+=tri.astype('>u4').tobytes()+bytes(4)
    return bytes(b)+bytes(14)


def fringe(channels,groups):
    # Same reach and alpha convention as ground_edges.cpp. Reuse the exact
    # paving triangles and normals so the overlay cannot float or leave a gap.
    p,_,c,_,_=channels
    stones=np.unique(np.r_[groups[1],groups[3]])
    floor=groups[0]
    reach=.9
    d,idx=cKDTree(p[stones]).query(p)
    use=floor[d[floor].min(axis=1)<reach]
    take,faces=np.unique(use.ravel(),return_inverse=True)
    copy=[channel[take].copy() for channel in channels]
    copy[2][:,:3]=c[stones[idx[take]],:3]
    copy[2][:,3]=np.rint(np.clip(1.-d[take]/reach,0,1)*255)
    return copy,[faces.reshape(-1,3)]


def build(mid,root=ROOT):
    bw=(root/'data/mapdata'/(mid+'.bw')).read_bytes()
    if sha256(bw).hexdigest()!=STAMP[mid]:
        raise ValueError('Resurvey room collision heights before baking '+mid)
    h=np.full((52,136),10,dtype=int)
    for j,row in enumerate(H[mid]):
        for x in range(0,len(row),3):
            h[j,int(row[x:x+2],16)]=int(row[x+2])
    return lit(*surface(h))


def bake(mid,root=ROOT):
    return encode(*build(mid,root))


def files(mid,root=ROOT):
    mesh=build(mid,root)
    name=mid.lower()+'_rs1_ground'
    return {name+'.mdl':encode(*mesh),name+'_rim.mdl':encode(*fringe(*mesh))}


STAMP = {'M365': 'd09fd5d96c3e530703447a29192ebf2a60a2280028906206f837bf724dac5418', 'M366': 'afdf21d2cf525ddad072616fdb16380562ce546ba0f40ed3e4821c457619b0ce'}

# Each triple is the cell column in hexadecimal and one decimal height.
H = {
    'M365': [
        '356365376385395626635',
        '356365376385395626635',
        '356365376385395626635',
        '356365376385395626635',
        '356365376385395626635',
        '3453553653763853953a53b53e63f6616625635645656665675685696',
        '3053153253353463563653763853953a53b63c63d53e63f54054155f56066156266356456566656756856956a6',
        '2d62e52f53063153253353453563653753863953a63b53c53d53e53f54054154255e55f66056156256356456566656756866966a5',
        '2052162252d62e52f53053163253363463563653753853953a63b53c53d53e63f64054154265d55e55f66056156266356456556656756856956a6',
        '1f52062162252352452552652c62d62e52f53053153253353453553653753853953a63b53c53d63e63f54054154254365d55e55f66056156256366466556656756856956a5',
        '1d51e51f52052162252352462562652752852c52d52e62f53063153263353453553663753853963a63b53c53d63e53f54064154254365d55e55f56056156256356456556666766866956a5',
        '1c51d51e51f52052152252362462552652762862952a52b52c52d52e62f53053153253353453553653763853953a53b53c63d53e53f54054154254355055165255c65d65e55f56056166266356456566666756856956a6',
        '1b51c61d51e51f52062152252352452552652752852952a62b52c62d52e52f53053153263363453553653753853963a53b53c53d53e53f64054154264364464564f55055165255355455565655755855b65c55d65e55f56056166256356456556656756866966a5',
        '1b61c61d61e61f52052152252352462552652752852952a52b62c52d52e62f53053153263353463533633733833933a53b53c53d53e53f54064154254354454564654764b54c54d54e64f55055165255355455555655755855955a55b55c55d55e65f56056156236336456556656756866956a6',
        '1b51c51d51e51f52052162252352462562662752852952a52b52c52d62e62f53053153253353433533633733833933a33b33c53d53e33f34054164254354464554664754854964a64b54c54d54e54f55065165255355455555665755855965a55b55c55d55e55f56056136236336436536636736836936a6',
        '1b51c51d51e51f52062152262362462552652762852952a52b62c62d52e52f53033133233333433533633733833933a33b33c33d33e33f34034134254364454564654754854964a54b54c64d54e54f55055155265355455555655765855965a55b55c65d65e55f36036136236336436536636736836936a36b7',
        '1b51c51d51e51f52052152252352452562662752852952a62b62c52d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134234354454554664754854954a54b54c54d54e64f55055165255355455555655755855955a65b55c55d65e35f36036136236336436536636736836936a3',
        '1b51c61d61e51f52032132232352452562662762862952a52b52c52d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134234364464554654754854954a54b64c64d54e54f55065165265365465555665765855955a55b55c55d35e35f36036136236336436536636736836936a3',
        '1b61c51d61e51f32032132232332432532632752852952a52b62c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134234334454554654754864954a54b54c54d54e54f55055155255355455555655755855955a65b55c55d35e35f36036136236336436536636736836936a36b7',
        '1b61c51d31e31f32032132232332432532632732832952a52b52c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134234334454554654754854954a54b54c64d64e54f55065155265355465555655755855955a55b55c55d35e35f36036136236336436536636736836936a3',
        '1b61c31d31e31f32032132232332432532632732832932a32b32c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134234334454564664754864954a54b54c64d54e64f55035135235355455565665765855955a55b55c35d35e35f36036136236336436536636736836936a3',
        '0070170270370470570670770870970a70b70c70d70e70f71071171271371471571671771871971a71b31c31d31e31f32032132232332432532632732832932a32b32c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134234334434534654764864954a64b64c54d64e54f35035135235335435535635735835955a55b35c35d35e35f3603613623633643653663673683693',
        '1b31c31d31e31f32032132232332432532632732832932a32b32c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134234334434534634734864954a54b34c34d34e34f35035135235335435535635735835935a35b35c35d35e35f3613623633643653663673683693',
        '1b31c31d31e31f32032132232332432532632732832932a32b32c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134234334434534634734834934a34b34c34d34e34f35035135235335435535635735835935a35b35c35d35e3623643657667677',
        '1d31e31f32032132232332432532632732832972f33033133233333433533633733833933a33b33c33d33e33f34034234334434534634734834934a34b34c34d34e34f35035135235335435535635735835935a35b35c35d35e7647',
        '1d31e31f32032132232332432532632732833173233333433533633733833933a33b33c33d33e33f34034134234374474534634734834934a34b34c34d34e34f35035135235335435535635735835935a35b3',
        '1e31f32032132232332432532632873173233333433533633733833933a33b33c33d33e33f34034134234574674834934a34b34c34d34e34f35035135235335435535635735835935a35b35c7',
        '1f72032132573333433533673773873933a33b33c33d33e33f34034134234834934a34b34c34d34e34f35035135235335435535635735835935a35b3',
        '3373833933a33b33c33d33e33f34034134234334934a34b34c34d34e34f35035135235335435535635735835935a35b3',
        '3933a33b33c33d33e33f34034134234a34b34c34d34e34f35035135235335435535635735835935a3',
        '3933a33b33c33d33e33f34034134234a74b74d34e34f3503513523533543553563573583593',
        '3933a33b33c33d33e33f34034134234d34e34f3503513523533543553563573583',
        '4e34f3587',
        '4e7',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
    ],
    'M366': [
        '2c62d52e52f53053163263353453553653763853963a53b53c53d53e53f6406',
        '2c62d52e52f53053163263353453553653763853963a53b53c53d53e53f6406',
        '2c62d52e52f53053163263353453553653763853963a53b53c53d53e53f6406',
        '2c62d52e52f53053163263353453553653763853963a53b53c53d53e53f6406',
        '2c62d52e52f53053163263353453553653763853963a53b53c53d53e53f6406',
        '2b52c52d52e52f53063163253363453553663753853963a63b53c53d63e63f5405415625636',
        '2b62c52d62e52f63053153263353453563653753863953a63b63c63d53e63f5405415426615626635646655666676686',
        '2b52c52d62e52f63063153253353463553653753853963a63b53c53d53e53f5406415426605616625635645656665675685695',
        '2b52c52d52e52f63053163253363453563653753853953a63b53c53d53e53f54064164255f56056156256356456566656756866956a6',
        '1d51e51f52052162252352462562652b52c52d52e52f33033133233333433533633733833933a33b33c33d33e53f54064164254354464a64b55e55f56066156256356456556666756866966a5',
        '1d51e61f62062162252362452552652a62b52c52d62e52f33033133233333433533633733833933a33b33c33d33e53f54054164254354454564654954a54b54c54d64e54f65065155255365455d65e65f66056166256366456566666756866966a5',
        '1d51e51f52052152262362452562652752862952a52b62c52d52e32f33033133233333433533633733833933a33b33c33d33e33f54064154254354454564654754854964a64b54c54d64e54f55055155255355455555d55e55f56066156256356456556656766856966a6',
        '1c51d51e61f52062152262352452562652762852952a52b62c52d32e32f33033133233333433533633733833933a33b33c33d33e33f34054164254354454554654754854954a54b64c54d64e54f65055155255355455555655a55b55c55d65e55f56056156266356466556656766856966a6',
        '1c51d51e51f52052152262362462562652762852952a52b52c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034154254354454554664754864954a54b54c54d54e54f65055155265355455555655755865955a65b55c55d55e55f56056166266356466556656756866966a5',
        '1c61d51e61f52062152252362452552652752852952a62b32c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134264354454554654764854954a54b64c54d54e54f55055165255365465555655765855955a55b55c55d65e65f66056156236336466566656756856966a5',
        '1c51d51e51f62052162252352452552662762852962a62b32c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134234354454554654764854964a64b54c64d54e54f55065165255365465555665765865955a65b55c55d55e65f66056136236336436536636736836956a5',
        '1c51d51e51f52052152262362452552652752852952a52b32c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134234354454564654754854954a54b54c54d64e54f65055165265355455555655755855955a55b55c65d55e55f56036136236336436536636736836936a6',
        '1c51d51e51f62052152252352452552662752852962a62b32c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134234354454554664754854964a54b54c64d54e54f55055155255355455565655755865955a55b55c55d55e55f36036136236336436536636736836936a36b7',
        '1c51d31e31f32032132232332432532632762852962a62b32c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134234334434554664754854954a34b34c54d54e54f55055155265365455565655765855965a55b55c55d55e35f36036136236336436536636736836936a3',
        '1c51d31e31f32032132232332432532632752852952a32b32c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134234334434534634754854934a34b34c34d34e34f35035135235335435555655755855955a55b65c65d35e35f36036136236336436536636736836936a36b7',
        '1c51d31e31f32032132232332432532632732832932a32b32c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034134234334434534634734834934a34b34c34d34e34f35035135235335435535655755855955a55b65c55d35e35f36036136236336436536636736836936a3',
        '1c31d31e31f32032132232332432532632732832932a32b32c32d32e32f33033133233333433533633733833933a33b33c33d33e33f34034174234334434534634734834934a34b34c34d34e34f35035135235335435535635765855955a35b35c35d35e35f36036136236336436536636736836936a3',
        '1c31d31e31f32032132232332432532632732832932a32b32c32e32f33033133233333433533633733833933a33b33c33d33e34274374434534634734834934a34b34c34d34e34f35035135235335435535635735835935a35b35c35d35e35f36036136236336436536636736836936a3',
        '1b71c31d31e31f32032132232332432532632732832932a32b72e73233333433533633733833933a33b73d73e74434534634734834934a34b34c34d34e34f35035135235335435535635735835935a35b35c35d35e35f36036136236336436536636736836936a3',
        '1c31d31e31f32032132232332432532632732833273373433533633733833934434534634734834934a34b34c34d34e34f35035135235335435535635735835935a35b35c35e75f7603613623633643653663673683693',
        '1b71c31d31e31f32032132232332432532632733573773974374434534634734834934a34b34c34d34e34f35035135235335435535635735835935a75b75c7613623633643653663673683',
        '1e31f32032132232332432532774474534634734834934a34b34c34d34e34f3503513523533543553563573623633643667677687',
        '1e71f72232332432574474534634734834934a34b34c34d34e34f3503513523533543553563573587',
        '4734834934a34b34c34d34e34f3503513523533543553563577',
        '4974a74b34c34d34e34f3503513533543',
        '4c34d34e3517537',
        '4c7',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
        '',
    ],
}

if __name__ == '__main__':
    for mid in H:
        for filename,data in files(mid).items():
            target=ROOT/'resource/native_environment'/filename
            tmp=target.with_suffix('.strata.tmp')
            with tmp.open('xb') as out:out.write(data)
            tmp.replace(target)
