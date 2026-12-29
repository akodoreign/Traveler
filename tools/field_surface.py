"""Write a native four-channel scenery mesh without requantizing its UVs.

These models store float positions, signed-short normals, RGBA vertex colors
and float UVs. AoS stride is 36 bytes. Input attributes have normalized
values. Faces are separate per material and use the same vertex table.
"""
import struct

import numpy as np


def basic_mesh(attributes, groups):
    size = len(attributes[0])
    if set(attributes)!={0,1,2,4}:
        raise ValueError('Expected a basic position, normal, color and UV mesh')
    b = bytearray(b'SMDL\x00\x01\x00\x00\x00\x04')+struct.pack('>I',size*36)
    for role,kind,width,offset,dtype,scale in (
        (0,1,3,0,'>f4',1.),(1,4,3,16,'>i2',32767.),
        (2,5,4,24,'u1',255.),(4,1,2,28,'>f4',1.)):
        a = attributes[role]
        if a.shape!=(size,width) or not np.isfinite(a).all():
            raise ValueError('Invalid vertex array')
        if kind!=1:
            if np.abs(a).max()>1.000001 or (kind==5 and a.min()<0):
                raise ValueError('Out of range vertex attribute')
            a = np.rint(a*scale)
        b += struct.pack('>6BII',role,kind,int(kind!=1),width,36,0,offset,size)
        b += a.astype(dtype).tobytes()
    b += bytes(4)+bytes([len(groups)])
    for f in groups:
        if f.ndim!=2 or f.shape[1]!=3 or f.min()<0 or f.max()>=size:
            raise ValueError('Invalid index')
        kind,dtype = (7,'>u4') if max(size,f.size)>65535 else (3,'>u2')
        data = f.astype(dtype).tobytes()
        b += struct.pack('>4BII',4,0,0,kind,len(data),f.size)+data+bytes(4)
    return bytes(b+bytes(14))


def fine_furniture(name, mesh):
    """Keep sub-centimetre ink, lashings and rounded ends at authored precision."""
    from field_furniture import TEXTURE, pm
    indices = []
    offset = 0
    for _, _, _, _, faces, count in mesh.parts.values():
        indices.append(np.concatenate(faces).reshape(-1,3)+offset)
        offset += count
    pos, normals, uv, color = [np.concatenate([np.concatenate(part[i]) for part in mesh.parts.values()])
                                for i in range(4)]
    rgba = np.column_stack((np.rint(color)/255., np.ones(len(color))))
    model = basic_mesh({0:pos, 1:normals, 2:rgba, 4:uv}, indices)
    materials = [(key,.78,TEXTURE[key]) for key in mesh.parts]
    descriptor = pm(name,pos.min(0),pos.max(0),materials)
    text = ''.join(row.replace('0xff000000','0xff480000') if 'name = "washi"' in row else row
                   for row in descriptor.splitlines(keepends=True))
    return {name+".mdl":model, name+".pm":text.encode()}
