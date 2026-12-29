"""Remove the fused scan base from the council table. Rebuild its four feet.

Read the original packed mesh. The table's authored size, position, top,
scrolls, aprons, and every original face above the cut stay in place.
Run with --apply to rebuild the fitted model and its original PM binding.
"""
import argparse
import hashlib
import struct

import numpy as np

from borders.world import KIT, PRJ, read, smdl

TABLE = 'castle_council_table'
FITTED = 'castle_council_feet.mdl'
SOURCE = '5374cef417d6c0675a121a06da4a8d2bc8b0e07ffe4c5b807575a3787a099e47'
CUT = .052
# At unit scale the highest table anchor is 5.92 mm above its tatami.
SOLE = -.008


def encode(vertices, faces):
    take, ids = np.unique(faces, return_inverse=True)
    if len(take) > 65535:
        raise ValueError('Council table index size')
    payload = bytearray(b'SMDL\x00\x01\x00\x00\x00\x04')
    payload += struct.pack('>I',36*len(take))
    v = np.asarray(vertices)[take]
    for role,kind,width,offset,values in (
        (0,1,3,0,v[:,:3].astype('>f4')),
        (1,4,3,16,np.rint(v[:,3:6]*32767.).astype('>i2')),
        (2,5,4,24,np.rint(v[:,6:10]*255.).astype('u1')),
        (4,1,2,28,v[:,10:12].astype('>f4')),
    ):
        payload += struct.pack('>6BII',role,kind,int(kind!=1),width,36,0,offset,len(take))
        payload += values.tobytes()
    payload += bytes(4)+bytes([1])
    payload += struct.pack('>4BII',4,0,0,3,ids.size*2,ids.size)
    payload += ids.astype('>u2').tobytes()+bytes(18)
    return bytes(payload)


def rebuild(raw):
    if hashlib.sha256(raw).hexdigest()!=SOURCE:
        raise ValueError('Review the original council table')
    ch, (tri,) = smdl(raw)
    v = list(np.column_stack([ch[j] for j in (0,1,2,4)]))
    levels = ch[0][tri,1]
    faces = list(map(tuple,tri[levels.min(1)>CUT]))
    edge, ring = {}, []

    def corner(a,b):
        a,b = sorted((a,b))
        if (a,b) not in edge:
            t = (CUT-v[a][1])/(v[b][1]-v[a][1])
            q = v[a]+(v[b]-v[a])*t
            q[1] = CUT
            q[3:6] /= np.linalg.norm(q[3:6])
            edge[a,b] = len(v)
            v.append(q)
        return edge[a,b]

    for t in tri[(levels.min(1)<CUT)&(levels.max(1)>CUT)]:
        outline = []
        for a,b in zip(t,np.roll(t,-1)):
            if v[a][1]>CUT:
                outline.append(a)
            if (v[a][1]>CUT)!=(v[b][1]>CUT):
                outline.append(corner(a,b))
        for j in range(1,len(outline)-1):
            faces.append((outline[0],outline[j],outline[j+1]))
        for a,b in zip(outline,outline[1:]+outline[:1]):
            if v[a][1]==v[b][1]==CUT:
                ring.append((a,b))

    # Keep the UV splits of the existing carved wood. The bevel follows
    # the exact leg outline at the cut, including its soft corners.
    def foot(i):
        return (v[i][0]>0, v[i][2]>0)

    pins = {}
    for k in {foot(i) for i,_ in ring}:
        p = np.array([v[i][[0,2]] for i,_ in ring if foot(i)==k])
        if len(p)<20 or np.ptp(p,axis=0).max()>.064:
            raise ValueError('Review the separation at the feet')
        pins[k] = .5*(p.max(0)+p.min(0))
    if len(pins)!=4:
        raise ValueError('Expected four legs')

    for a,b in ring:
        if foot(a)!=foot(b):
            raise ValueError('Fused plinth still present')
        pin = pins[foot(a)]
        uv = v[b][10:]-v[a][10:]
        # Sample less than one texel inward along the foot. UV islands at
        # the bottom of the scan also contain the discarded pale plinth.
        shift = np.array([uv[1],-uv[0]])*.0005/max(np.linalg.norm(uv),1.e-8)
        i,j = a,b
        for y,scale,tone in ((.024,1.075,.94),(.019,1.085,.85),(SOLE,1.028,.74)):
            for m in (a,b):
                q = v[m].copy()
                q[[0,2]] = pin+(q[[0,2]]-pin)*scale
                q[1] = y
                q[3:6] *= [1.,.32,1.]
                q[3:6] /= np.linalg.norm(q[3:6])
                q[6:9] *= tone
                q[10:] += shift*((CUT-y)/(CUT-SOLE))
                v.append(q)
            u,w = len(v)-2,len(v)-1
            faces.extend(((j,i,u),(j,u,w)))
            i,j = u,w
        q = (v[i]+v[j])*.5
        q[[0,2]] = pin
        q[3:6] = [0.,-1.,0.]
        q[10:] += shift
        v.append(q)
        faces.append((j,i,len(v)-1))
    return encode(v,faces)


def files():
    key = TABLE+'.pm'
    pm = (PRJ/KIT/key).read_bytes().replace((TABLE+'.mdl').encode(),FITTED.encode())
    pm = pm.replace(b'0.0, 0.25, 0.0, 0.535, 0.25, 0.275',
                    b'0.0, 0.246, 0.0, 0.535, 0.254, 0.275')
    if pm.count(FITTED.encode())!=1 or pm.count(b'0.246, 0.0, 0.535, 0.254')!=1:
        raise ValueError('Review the council table binding')
    return {key:pm, FITTED:rebuild(read(KIT+TABLE+'.mdl'))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    args = parser.parse_args()
    for key, data in files().items():
        p = PRJ/KIT/key
        if args.apply:
            temp = p.with_suffix(p.suffix+'.new')
            with temp.open('xb') as handle:
                handle.write(data)
            temp.replace(p)
        if p.read_bytes()!=data:
            raise ValueError('Rebuild '+key)
        print(key,'verified')


if __name__=='__main__':
    main()
