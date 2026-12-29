"""Rebuild the casework in both Doji archive rooms and the stairs in M232. All positions are in metres."""
import struct

import numpy as np

from field_furniture import BLACK, BRONZE, BRASS, INDIGO, LACQUER, PALE, RED, Mesh, box, bar, ENV


# Each footprint equals the existing collision slab. Narrow aisles and the wax box stay clear.
BAYS = [(x, z, n, False) for z in (5.75, 8.75) for x, n in ((5.5, 4), (8.25, 2))]
BAYS.extend((x, z, n, True) for x in (14.25, 18.25) for z, n in ((6.5, 4), (9.75, 3)))
SEALED = [(x, z, n, False) for z in (5.75, 8.25) for x, n in ((5.5, 4), (8.75, 3), (17.5, 4), (21., 4))]
COLORS = [INDIGO, (93, 107, 109), LACQUER, (52, 88, 81), (127, 86, 49), (72, 44, 47)]


def bay(n, seed):
    m = Mesh()
    length = .75*n if n != 3 else 2.5
    spacing = length/n
    box(m, 0, .03, 0., length-.024, 1.889, .026, (48, 29, 27))
    for y, h, d, tint in [(0, .1, .46, BLACK), (.076, .072, .488, LACQUER),
                          (1.853, .059, .469, LACQUER), (1.912, .022, .478, BRONZE),
                          (1.934, .061, .496, (76, 44, 33))]:
        box(m, 0, y, 0, length, h, d, tint)
    for i in range(n+1):
        x = (i-n/2)*(length-.063)/n
        box(m, x, .13, 0, .061, 1.73, .471, (99, 55, 34))
        for y in (.18, 1.753):
            box(m, x, y, -.234, .052, .054, .023, BRONZE)
    for row in range(4):
        floor = .14 + .427*row
        box(m, 0, floor, -.015, length-.03, .048, .452, (107, 54, 32))
        box(m, 0, floor+.006, -.244, length-.027, .013, .01, BRONZE)
    # Fill both faces without widening the collision slab.
    for side in (0, 1):
        contents = books(n, seed+side*47, spacing)
        m.add(contents, yaw=side*np.pi)
    return m


def books(n, seed, spacing):
    m = Mesh()
    for row in range(4):
        floor = .14 + .427*row
        for i in range(n):
            x = (i-(n-1)/2)*spacing
            y = floor+.05
            k = seed*37+row*17+i*7+(seed+row+i)%4
            if k%5==0:
                # End grain and cores visible at the mouths of the rolled manuscripts.
                for j in range(5):
                    dx = x + (j%3-1)*.164 + .077*(j//3)
                    yc = y+.082+.146*(j//3)
                    bar(m, (dx, yc, -.213), (dx, yc, -.023), .077, PALE if (j+k)%3 else INDIGO, 12)
                    bar(m, (dx, yc, -.21), (dx, yc, -.23), .033, BRONZE)
            elif k%3==1 or k%7==0:
                # Stitched spines with uneven paper slips. Leave a gap at either end.
                left = x-.273
                for j in range(5+(k%2)):
                    w = .061+.012*((k+2*j)%4)
                    dx = left+w/2
                    depth = .163+.013*((k+j)%4)
                    h = .23+.028*((j+3*k)%5)
                    tone = COLORS[(j+k)%len(COLORS)]
                    box(m, dx, y, -.021-depth/2, w, h, depth, tone)
                    box(m, dx, y+h-.105, -.026-depth, w*.53, .083, .015, PALE)
                    if (j+k)%3:
                        for yy in (.027, .055):
                            box(m, dx, y+yy, -.027-depth, w, .012, .014, BRONZE)
                    left += w+.011
            elif k%4==0:
                # Divided document box and an ivory title slip.
                box(m, x, y, -.119, .567, .229, .2, COLORS[k%6])
                box(m, x, y+.223, -.122, .587, .052, .2, LACQUER)
                box(m, x, y+.073, -.224, .174, .097, .015, PALE)
                box(m, x, y+.102, -.234, .11, .02, .012, BLACK)
            else:
                for j in range(2+(k%3)):
                    dx = x + .037*((k+2*j)%3-1)
                    yc = y+.079*j
                    w = .49-(k*j)%4*.015
                    box(m, dx, yc, -.127, w, .076, .18, COLORS[(k+j)%6])
                    box(m, dx, yc+.012, -.218, w-.026, .045, .015, PALE)
                    for side in (-1, 1):
                        box(m, dx+.144*side, yc, -.227, .021, .076, .016, RED if k%2 else BRONZE)
    return m


def steps(m):
    # Retain the original 1.5 x 1.5 m stair envelope behind stair portal 2.
    # The three deep risers still meet the playable collision treads exactly.
    for i in range(3):
        y, z = 1.0 + i*.5, 10.5 + i*.5
        h = y - 1. + .425
        box(m, 23.25, 1., z+.266, 1.459, h, .46, (66, 31, 24))
        for j in range(3):
            x = 22.78 + .47*j
            box(m, x, y+.055, z+.029, .423, .315, .018, (104, 57, 37))
            box(m, x, y+.086, z+.016, .367, .25, .014, (76, 41, 34))
            box(m, x, y+.111, z+.008, .312, .19, .014, (116, 69, 46))
            for side in (-1, 1):
                bar(m, (x+side*.179, y+.205, z+.021), (x+side*.179, y+.205, z+.001), .016, BRONZE)
        box(m, 23.25, y+.42, z+.248, 1.5, .038, .494, BLACK)
        for j in range(2):
            box(m, 23.25, y+.458, z+.122+.25*j, 1.49, .042, .242, (134+12*j, 79, 41))
        for side in (-1, 1):
            box(m, 23.25+side*.69, y+.428, z+.023, .067, .048, .043, BRASS)
        box(m, 23.25, y+.435, z+.009, 1.446, .011, .014, BRONZE)


def cases(sealed=False):
    m = Mesh()
    for idx, (x, z, n, side) in enumerate(SEALED if sealed else BAYS):
        mesh = bay(n, idx)
        # The two long book aisles face toward their respective reading spots.
        angle = 0 if not side else (1 if x==18.25 else -1)*np.pi/2
        m.add(mesh, at=(x, 1., z), yaw=angle)
    if sealed:
        steps(m)
    return m


def join(raw, sealed=False):
    """Preserve every other material, vertex channel and UV from the stock Crane room."""
    head = 14
    assert raw[:10]==b'SMDL\0\1\0\0\0\5'
    specs = []
    old = {}
    for _ in range(5):
        role, typ, unit, width, stride, pad, offset, count = spec = struct.unpack_from(">6BII", raw, head)
        head += 14
        assert stride==44
        specs.append(spec)
        v = np.frombuffer(raw, {1:">f4", 4:">i2", 5:"u1"}[typ], count*width, head).reshape(count,width)
        old[role]=v
        head+=v.nbytes
    assert raw[head:head+4]==bytes(4)
    ng=raw[head+4]
    assert ng in (4,5)
    head+=5
    groups=[]
    for i in range(ng):
        a,b,c,fmt,size,indices=struct.unpack_from(">4BII",raw,head)
        assert (a,b,c)==(4,0,0)
        head+=12
        tri=np.frombuffer(raw,{3:">u2",7:">u4"}[fmt],indices,head).reshape(-1,3)
        if i<4:
            groups.append(tri)
        head+=size+4
    assert raw[head:]==bytes(14)
    xyz=old[0][groups[0]]
    inside=np.zeros(len(xyz),bool)
    for x,z,n,side in (SEALED if sealed else BAYS):
        length=2.5 if n==3 else .75*n
        sx,sz=(.5,length) if side else (length,.5)
        inside|=((abs(xyz[:,:,0]-x)<=sx*.5+.0001)&(abs(xyz[:,:,2]-z)<=sz*.5+.0001)).all(1)
    if sealed:
        x,y,z = xyz.transpose(2,0,1)
        interior = (x>=22.499)&(x<=24.001)&(y>=.999)&(y<2.51)&(z>=10.499)&(z<=12.001)
        stairs = interior.all(1)
        assert stairs.sum()==(36 if ng==4 else 0)
        inside |= stairs
    expected = 3800+36 if sealed else 3296
    assert inside.sum()==(expected if ng==4 else 0), inside.sum()
    groups[0]=groups[0][~inside]
    unique=np.unique(np.concatenate(groups).reshape(-1))
    groups=[np.searchsorted(unique,g) for g in groups]
    v,n,uv,col,tri,count=cases(sealed).parts['ink']
    normals=np.concatenate(n)
    tangent=np.cross(normals,(0.,1.,0.))
    flat=np.linalg.norm(tangent,axis=1)<.001
    tangent[flat]=(1.,0.,0.)
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    attrs={0:np.concatenate(v),1:np.rint(normals*32767),2:np.c_[np.concatenate(col),np.full(count,255)],
           4:np.concatenate(uv),8:np.c_[np.rint(tangent*32767),np.full(count,32767)]}
    groups.append(np.concatenate(tri)+len(unique))
    count+=len(unique)
    out=bytearray(raw[:10])+struct.pack(">I",count*44)
    for spec in specs:
        k=spec[0]
        out+=struct.pack(">6BII", *spec[:-1],count)
        out+=old[k][unique].tobytes()
        out+=attrs[k].astype(old[k].dtype).tobytes()
    out+=bytes(4)+bytes([len(groups)])
    for g in groups:
        fmt=3 if max(g.max(),g.size)<65536 else 7
        b=g.astype(">u2" if fmt==3 else ">u4").tobytes()
        out+=struct.pack(">4BII",4,0,0,fmt,len(b),g.size)+b+bytes(4)
    return bytes(out+bytes(14))


def generate(raw, pm, sealed=False):
    out=join(raw, sealed)
    if b'archive_casework' not in pm:
        assert pm.endswith(b']\n}\n')
        pm=pm[:-4]+b'  { name = "archive_casework" tec = "pbr.basic" mtype = 0 basecol = 0xffffffff rough = 0.81 metal = 0.0 mparam = 0xff000000 texmap = 0 texture0 = "tex/cm_white.png" texture1 = null texture2 = null }\n]\n}\n'
    return out,pm


if __name__=="__main__":
    for mid in ("m232", "m233"):
        target=ENV/(mid+"_rs1_room.mdl")
        mat=target.with_suffix(".pm")
        model,metadata=generate(target.read_bytes(),mat.read_bytes(),sealed=mid=="m232")
        target.write_bytes(model)
        mat.write_bytes(metadata)
