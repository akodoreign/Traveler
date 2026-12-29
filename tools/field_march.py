"""Broken guard post and coliseum, metres, for build_shadowlands_mazes.

Replace the single masonry group in its original stream. Never change XZ
collisions, diffuse material names, page positions, or terrain heights.
Re-run on a shipped SMDL or the original export to obtain identical geometry.
"""
from math import sin, cos, pi, sqrt, hypot
from random import Random
import struct
import numpy as np

from field_furniture import Mesh, box, bar, encode
from field_joinery import BOARD

ASH = (130, 125, 120)
PLANK = (147, 111, 93)
IRON = (49, 49, 55)
ROPE = (159, 119, 76)
RUST = (139, 57, 40)
STONE = 'kaiu_stone'


def rebuild(raw, masonry, group=4):
    """Preserve all other mesh streams exactly, including packed normals."""
    if raw[:9] != b'SMDL\x00\x01\x00\x00\x00' or raw[9] not in (3,4):
        raise ValueError('Review Shadowlands terrain format')
    channels = []
    pos = 14
    # The initial coast exporter and the lit finish differ by one colour channel.
    stride = 32 if raw[9]==3 else 36
    for role in ((0, 1, 4) if raw[9]==3 else (0, 1, 2, 4)):
        meta = struct.unpack_from('>6BI', raw, pos)
        count = struct.unpack_from('>I', raw, pos+10)[0]
        pos += 14
        if meta[0] != role or meta[4] != stride:
            raise ValueError('Unexpected vertex stream')
        dtype = {1: '>f4', 4: '>i2', 5: 'u1'}[meta[1]]
        v = np.frombuffer(raw, dtype, count*meta[3], pos).reshape(count, -1)
        channels.append((meta, v))
        pos += v.nbytes
    header = raw[pos:pos+5]
    pos += 5
    indices = []
    for _ in range(header[-1]):
        kind, size, count = struct.unpack_from('>BII', raw, pos+3)
        pos += 12
        indices.append(np.frombuffer(raw, {3:'>u2', 7:'>u4'}[kind], count, pos))
        pos += size + 4
    if not 0 <= group < len(indices) or len(raw)-pos != 14:
        raise ValueError('Review Shadowlands terrain groups')
    keep = np.unique(np.concatenate([a for j,a in enumerate(indices) if j != group]))
    remap = np.zeros(len(channels[0][1]), dtype='>u4')
    remap[keep] = np.arange(len(keep))
    P, N, UV, C, G = (np.concatenate(a) for a in masonry.parts[STONE][:5])
    attrib = {0:P, 1:np.rint(N*32767), 2:np.c_[np.rint(C), np.full(len(C),255)], 4:UV}
    total = len(keep)+len(P)
    out = bytearray(raw[:10]) + struct.pack('>I', total*stride)
    for meta,old in channels:
        new = attrib[meta[0]]
        out += struct.pack('>6BII',*meta,total)
        out += old[keep].tobytes()+new.astype(old.dtype).tobytes()
    out += header
    for j,i in enumerate(indices):
        v = (G+len(keep)).astype('>u4') if j==group else remap[i]
        out += struct.pack('>4BII',4,0,0,7,v.nbytes,v.size)+v.tobytes()+bytes(4)
    out += raw[pos:]
    return bytes(out)


def rock(m, rng, x, y, z, width, height, depth, heading=0., shade=1., torn=.025):
    """An irregular ashlar with worn arrises, a darker foot and exposed crown."""
    a, b = width*.5, depth*.5
    u = min(.067, height*.23, a*.21,b*.24)
    ring = [(-a+u,-b),(a-u,-b),(a,-b+u),(a,b-u),(a-u,b),(-a+u,b),(-a,b-u),(-a,-b+u)]
    col = rng.uniform(.79,1.)*shade
    rgb = np.array([252.,rng.uniform(224,243),rng.uniform(197,231)])*col
    corners = np.array([rng.uniform(-torn,torn)for _ in ring])
    c,s = cos(heading),sin(heading)
    rows = []
    for factor, y0, slope in ((.90,.0,0.),(1.,u,0.),(1.,height-u,1.),(.89,height,1.)):
        row = []
        for j,(dx,dz)in enumerate(ring):
            r = factor*rng.uniform(.966,1.034)
            row.append([x+r*(c*dx-s*dz),y+y0+slope*corners[j],z+r*(s*dx+c*dz)])
        rows.append(row)
    verts, faces, tint, uvs = [], [], [], []
    uvx,uvy = rng.random()*.6, rng.random()*.6
    for i in range(8):
        j = (i+1)%8
        # Winding follows the outward normals around the XZ ring.
        for k in range(3):
            pts = [rows[k][i],rows[k+1][i],rows[k+1][j],rows[k][j]]
            idx = len(verts)
            verts.extend(pts)
            faces.extend([(idx,idx+1,idx+2),(idx,idx+2,idx+3)])
            for p,light in zip(pts,[(.51,.82,1.)[k],(.82,1.,1.)[k],(.82,1.,1.)[k],(.51,.82,1.)[k]]):
                uvs.append((uvx+(.32*(p[0]-x)+.26*(p[2]-z)),uvy-.38*(p[1]-y)))
                tint.append(rgb*light)
    for row in (0,3):
        idx=len(verts)
        verts.extend(rows[row])
        uvs.extend((uvx+.37*(p[0]-x),uvy+.37*(p[2]-z))for p in rows[row])
        tint.extend([rgb*(.45 if not row else 1.)]*8)
        for j in range(1,7):
            f=(idx,idx+j,idx+j+1)
            faces.append(f[::-1]if row else f)
    m.tris(STONE,verts,faces,uvs,tint)


def rubble_wall(m,rng,a,b,high,d=.49):
    x,z=a
    dx,dz=b[0]-x,b[1]-z
    span=hypot(dx,dz)
    angle=0. if dx else pi/2
    for j in range(high):
        start=0.
        while start<span-.01:
            w=min(span-start,rng.uniform(.55,.99)if start or j%2==0 else .36)
            if span-start-w<.29:w=span-start
            t=(start+w*.5)/span
            h=.291 if j==high-1 else .301
            if j!=high-1 or t<.12 or t>.89 or rng.random()>.32:
                rock(m,rng,x+t*dx,1.976+j*.277,z+t*dz,w+.012,h,d*(1.-j*.023),angle,
                     torn=.075 if j==high-1 else .023)
            start+=w


def tower(m,trim,rng):
    # Short battered stump. Leave the winch, signal cloth and guard unobscured.
    x,z=33.75,14.75
    for j in range(6):
        s=1.5-.053*j
        for k in (-1,1):
            for h in (-1,1):
                rock(m,rng,x+h*s/4,1.986+j*.305,z+k*s/4,s*.50+.012,.34,s*.50+.013)
    for dx,dz,length in [(-.48,-.48,.76),(.48,-.48,1.04),(.48,.48,1.12),(-.48,.48,.43)]:
        px,pz=x+dx,z+dz
        box(trim,px,3.694,pz,.155,length+.095,.155,PLANK,BOARD)
        for dy in (.145,.208):
            box(trim,px,3.74+dy,pz,.176,.042,.176,IRON)
        bar(trim,(px-.033,3.78+length,pz),(px-.014,3.889+length,pz+.014),.029,PLANK,5)
    for n in range(7):
        box(trim,x,3.79,z+.169*(n-3),1.29-rng.random()*.17,.077,.161,(177,139,104),BOARD)
    for dx in (-.48,.48):
        bar(trim,(x+dx,3.974,z-.45),(x+dx,4.34,z+.45),.057,PLANK,6)
    for k in range(3):
        bar(trim,(x+.475,4.385+k*.048,z+.46),(x+.475,4.415+k*.05,z-.46),.018,ROPE,6)
    # Cracked lintel hanging on one corner.
    bar(trim,(x+.48,4.773,z+.48),(x-.64,4.054,z+.48),.094,PLANK,6)
    bar(trim,(x+.48,4.83,z+.59),(x-.64,4.111,z+.59),.026,RUST,6)


def plinth(m, spans):
    # Occupied half-metre cells have no top face below the previous solid wall.
    # Expose an unbroken mortar pad under the stones, even at a damaged edge.
    for x0, x1, z0, z1 in spans:
        m.box(STONE,x0,x1,1.91,2.043,z0,z1,s=1.9,col=(169,144,127))


def watch():
    m,trim,rng=Mesh(),Mesh(),Random(174)
    # All pads correspond to STONEW at y2 on the original map.
    for a,b,h in [((26.,12.25),(28.1,12.25),5),((28.1,12.25),(30.6,12.25),3),
                  ((30.6,12.25),(32.,12.25),2),((32.,12.25),(35.,12.25),5),
                  ((26.25,12.5),(26.25,16.5),4),((34.75,12.5),(34.75,15.),7),
                  ((28.,16.25),(31.,16.25),4)]:
        rubble_wall(m,rng,a,b,h)
    plinth(m,[(26.,35.,12.,12.5),(26.,26.5,12.5,16.5),(34.5,35.,12.5,15.),
              (28.,31.,16.,16.5),(33.,34.5,14.,15.5)])
    tower(m,trim,rng)
    for x,z in [(26.24,12.25),(34.77,12.24),(26.23,16.27),(28.17,16.24)]:
        box(trim,x,2.,z,.176,1.73,.164,PLANK,BOARD)
        for y in (3.397,3.456,3.515,3.574):
            box(trim,x,y,z,.194,.038,.183,ROPE)
    return m,trim


def column(m,trim,rng,x,z,n):
    for j in range(n):
        base = 1.975 + .324*j
        r = .49 if j==0 or j==n-1 else .407 if j in (1,n-2) else .369
        if j in (0,1,n-1):
            rock(m,rng,x,base,z,1.98*r,.355,1.98*r,.02,rng.uniform(.88,1.))
        else:
            m.tube(STONE,(x,base,z),(x,base+.343,z),r,k=12,col=(210,202,194),s=.71)
            m.tube(STONE,(x,base+.07,z),(x,base+.13,z),r+.012,k=12,col=(164,140,117))
    # Remnants of two heavy iron ties on the pillar, plus aged binding.
    for level in (2.69,1.97+(n-1)*.324):
        trim.tube('ink',(x,level,z),(x,level+.071,z),.414,k=12,col=IRON)
        for a in range(0,12,2):
            u,v=cos(a*pi/6),sin(a*pi/6)
            bar(trim,(x+.402*u,level+.035,z+.402*v),(x+.429*u,level+.035,z+.429*v),.021,ROPE,5)


def waystone(m, trim, rng):
    # M175 #5 inspects the worn Hiruma mon packed with jade grit. Keep the
    # entire marker in the collision cells of the rear bow. The event itself
    # remains an invisible, quest-controlled Check on its original footprint.
    x, z = 36.5, 16.714
    rock(m,rng,x,1.969,z,.847,.304,.378,shade=.88)
    box(trim,x,2.221,z,.661,.86,.264,(61,78,92))
    rock(m,rng,x,3.056,z,.769,.134,.361,shade=.84,torn=.008)
    for s in (-1,1):
        box(trim,x+.306*s,2.271,z-.114,.047,.74,.073,(89,88,92))
    for y in (2.318,2.982):
        box(trim,x,y,z-.13,.605,.027,.039,(135,127,105))
    y=2.64
    for r,col,d in ((.258,(129,135,135),.032),(.236,(40,54,69),.047)):
        trim.tube('ink',(x,y,z-.103),(x,y,z-.123-d),r,k=24,col=col)
    # Rounded shell and opposed iron pincers, abraded edges and thin jade seams.
    trim.tube('ink',(x,y,z-.154),(x,y,z-.184),.114,k=8,col=(156,76,57),squash=.77)
    for side in (-1,1):
        for d in (-.051,.002,.048):
            bar(trim,(x+side*.081,y+d,z-.173),(x+side*.177,y+d-.041,z-.174),.012,(137,146,141),5)
        pts=[(.075,.046),(.153,.091),(.163,.14),(.104,.135)]
        for (a,b),(c,d) in zip(pts,pts[1:]):
            bar(trim,(x+side*a,y+b,z-.185),(x+side*c,y+d,z-.186),.023,(173,174,159),7)
    for u,v in [(.166,2.338),(-.15,2.825)]:
        for j,(dx,dy) in enumerate([(-.024,.037),(.038,.021),(-.07,.065),(.008,.021)]):
            depth=z-.135
            bar(trim,(x+u,v,depth),(x+u+dx,v+dy,depth),.007 if j==1 else .011,(83,173,126),5)
            u,v=u+dx,v+dy


def arena():
    m,trim,rng=Mesh(),Mesh(),Random(175)
    # Two disconnected bows. The east and west entrances stay open all day.
    # West tips end at the shale rather than crossing through its face.
    floor = [(32.5,36.), (30.5,38.), (30.,32.5,36.,38.5),
             (29.5,31.,37.5,39.), (29.5,30.5,38.,40.),
             (29.5,31.,38.,40.5), (30.,31.,38.,39.,39.5,40.5), (39.5,40.5)]
    rear = floor[:4]+[(29.5,31.,38.,40.), (29.5,30.,38.5,40.5),
                     (39.5,40.5),(39.5,40.5)]
    plinth(m,[(x0,x1,z+i*.5,z+i*.5+.5)
               for z,rows in [(6.5,floor),(14.,reversed(rear))]
               for i,row in enumerate(rows) for x0,x1 in zip(row[::2], row[1::2])])
    backs=[(29.48,15.96,.455),(30.3,16.56,.682),(31.27,16.99,.86),(32.4,17.17,.61),
           (33.55,17.48,.78),(34.8,17.57,.77),(35.68,17.36,.67),(36.47,17.07,.61),(36.9,17.03,.75),
           (37.93,16.61,.66),(38.9,15.81,.65),(39.94,15.05,.88),(40.,14.08,.67)]
    fronts=[(29.5,8.54,.49),(30.3,7.96,.68),(31.32,7.51,.865),(32.34,7.28,.71),
            (33.5,7.05,.85),(34.65,6.98,.88),(35.65,7.15,.64),(36.47,7.44,.61),(37.08,7.46,.79),
            (38.02,8.05,.61),(39.19,8.93,.625),(40.10,9.50,.59),(40.0,10.39,.65)]
    for side,line in enumerate((backs,fronts)):
        line=np.array(line)
        d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(line[:,:2],axis=0),axis=1))]
        def point(t):
            return np.array([np.interp(t,d,col)for col in line.T])
        for j in range(6):
            t=0.
            while t<d[-1]-.005:
                w=min(rng.uniform(.60,.904)if t or j%2==0 else .324,d[-1]-t)
                if d[-1]-t-w<.37:w=d[-1]-t
                x,z,depth=point(t+w/2)
                dx,dz,_=point(t+w)-point(t)
                angle=np.arctan2(dz,dx)
                # Damaged top courses. The foreground wall is lower so hub events read clearly.
                high=np.interp((t+w*.5)/d[-1],[0.,.10,.21,.28,.42,.54,.7,.82,.93,1.],
                               [3.,6.,5.,3.,5.,6.,4.,5.,5.,3.] if not side else [3.,5.,4.,2.,3.,4.,3.,4.,5.,2.])
                if j < int(high+rng.uniform(-.3,.7)):
                    rock(m,rng,x,1.97+j*.317,z,w+.045,.355,depth*(1.-.037*j),angle,
                         torn=.052 if j>2 else .026)
                t+=w
    for x,z,n in [(30.5,9.5,6),(38.5,9.5,8),(30.5,16.,10),(38.5,16.,10)]:
        column(m,trim,rng,x,z,n)
    waystone(m,trim,rng)
    # Where the old arena teeth met the west cliff the terrain exporter culled
    # the corresponding inward rock faces. Close both sockets from inside with
    # a recessed retaining wall. The cliff still owns the external silhouette.
    for z in (7.39,14.33):
        m.box(STONE,28.895,29.256,1.92,4.37,z,z+2.94,s=1.73,col=(122,100,95))
        for n in range(8):
            step=2.86/(3+n%2)
            for j in range(3+n%2):
                rock(m,rng,29.247,1.978+.308*n,z+(j+.5)*step,step+.017,.334,
                     rng.uniform(.303,.401),pi/2,shade=.74)
    return m,trim


def create(mid,raw,group=4):
    if mid=='M174':m,trim=watch()
    elif mid=='M175':m,trim=arena()
    elif mid=='M177':
        from field_wall_road import fortress
        m,trim=fortress()
    else:raise ValueError(mid)
    return rebuild(raw,m,group),encode('field_'+mid.lower()+'_ruins',trim)
