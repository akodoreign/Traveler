"""Furnish the five castle guest floors with fitted futons and tatami seats.

Run python -B tools/field_guest_floor.py --apply after building the original
castle terrain, the inns and the market placements. This reads the source
castle bodies from their original packed names, never from a fitted mesh.
"""
import argparse
import hashlib
import json
import math

import numpy as np

from field_furniture import ENV, bar, BLACK, BRASS, BRONZE, PALE
from field_inns import DYES
from field_reception import raised_mat
from field_surface import basic_mesh, fine_furniture


SUITES = {
    'M502': ('m502_hida_castle', 'crab'),
    'M507': ('m507_doji_castle', 'crane'),
    'M512': ('m512_akodo_castle', 'lion'),
    'M517': ('m517_isawa_castle', 'phoenix'),
    'M527': ('m527_kitsuki_castle', 'dragon'),
}
BODIES = {
    '94755bc777437487b8054572c2843345c3ada66d9b9454feb29543504ff986fb': 'field_guest_rooms.mdl',
    '6752cc3eeaee29c19853be6736599d409e499a6b7fc6e4f1d65f5fa7db1890ef': 'field_guest_doji.mdl',
}
BEDS = [(x,z) for x in (10.5,14.5,35.5,39.5) for z in (13.75,24.75)]
MATS = [(x,z) for x in (10.75,35.75) for z in (10.5,21.5)]


def seat(dye):
    """Two cushions with tucked edges and knotted corners on the half metre step."""
    m = raised_mat(1.5, 1., dye, 3)
    for x in (-.34, .34):
        points, faces, colors = [], [], []
        n = 24
        for j, (y,w,d,tone) in enumerate((
                (.512, .245, .250, BLACK), (.533, .267, .263, dye),
                (.551, .270, .266, BRASS), (.560, .269, .265, dye),
                (.591, .234, .231, dye), (.612, .156, .157, dye),
                (.606, .032, .034, dye), (.597, .015, .015, BRONZE))):
            for i in range(n):
                a = 2*math.pi*i/n
                u,v = math.cos(a), math.sin(a)
                points.append((x+w*math.copysign(abs(u)**.46,u), y, d*math.copysign(abs(v)**.46,v)))
                colors.append(tone)
                if j:
                    k = (j-1)*n+i
                    l = (j-1)*n+(i+1)%n
                    faces.extend(((k,k+n,l),(l,k+n,l+n)))
        top = len(points)-n
        for i in range(1,n-1):
            faces.extend(((0,i,i+1), (top,top+i+1,top+i)))
        m.tris('ink', points, faces, [(.5,.5)]*len(points), colors)
        bar(m,(x,.595,0),(x,.601,0),.017,PALE,8)
        for sx in (-1,1):
            for sz in (-1,1):
                bar(m,(x+sx*.221,.55,sz*.221),(x+sx*.277,.517,sz*.273),.009,BRASS,5)
    return m


def shell(attrs, groups):
    """Only remove old voxel beds, their blanket caps and the raised tatami.
    Keep the broad council rug, its trim, screens, floors and stairs byte exact.
    """
    groups = list(groups)
    for i,centers,ext,count in [(3,MATS,(.771,.521),10), (4,BEDS,(.521,.771),22),
                                 (6,BEDS,(.46,.71),12)]:
        pos = attrs[0][groups[i]]
        mask = np.zeros(len(pos),dtype=bool)
        for x,z in centers:
            inside = ((abs(pos[:,:,0]-x) <= ext[0]) & (abs(pos[:,:,2]-z) <= ext[1]) &
                      (pos[:,:,1]>=4.999) & (pos[:,:,1]<=5.651)).all(1)
            if inside.sum()!=count or (mask & inside).any():
                raise ValueError(f'Unexpected room geometry at {x},{z} in group {i}')
            mask |= inside
        groups[i] = groups[i][~mask]
    if len(groups[4]):
        raise ValueError('Unexpected extra linen')
    keep = np.unique(np.concatenate(groups))
    body = {k:v[keep] for k,v in attrs.items()}
    groups = [np.searchsorted(keep,t) for t in groups]

    # A bound linen underlay covers the exact footprint of each former solid.
    # Its lower fold sits inside the floor, above the underlying collision.
    pts, uv, triangles, tint = [], [], [], []
    for x,z in BEDS:
        start = len(pts)
        for j,(w,d,y,c) in enumerate((
                (.527,.778,5.011,(.15,.11,.085)), (.527,.778,5.076,(.18,.11,.07)),
                (.508,.758,5.076,(.80,.58,.31)), (.472,.727,5.076,(.30,.21,.13)))):
            for k,(s,t) in enumerate(((-1,-1),(-1,1),(1,1),(1,-1))):
                pts.append((x+s*w,y,z+t*d))
                uv.append((s*w,t*d))
                tint.append((*c,1.))
                if j:
                    a = start+4*(j-1)+k
                    b = start+4*(j-1)+(k+1)%4
                    triangles.extend(((a,b,a+4),(b,b+4,a+4)))
        triangles.extend(((start+12,start+13,start+14),(start+14,start+15,start+12)))
    p = np.asarray(pts)
    f = np.asarray(triangles)
    normals = np.zeros_like(p)
    a,b,c = p[f].transpose(1,0,2)
    direction = np.cross(b-a,c-a)
    for k in range(3):
        np.add.at(normals,f[:,k],direction)
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    groups[4] = len(keep)+f
    for k,v in ((0,p),(1,normals),(2,tint),(4,uv)):
        body[k] = np.vstack((body[k],v))
    return basic_mesh(body,groups)


def files(index, pmread, modelread):
    from borders.world import smdl
    db = json.loads(index)
    changes = {}
    for mid,(base,clan) in SUITES.items():
        if db[mid]['terrain'] != base:
            raise ValueError(f'Unexpected terrain in {mid}')
        desk = 'field_guest_mat_'+clan
        bed = 'field_futon_'+clan
        additions = [[bed,x,5.,z,1.,math.pi] for x,z in BEDS]
        additions += [[desk,x,5.,z,1.,0.] for x,z in MATS]
        # These five complete floor meshes have no freeblock scenery. Disable
        # only the redundant coarse renderer, including its stair-stepped rugs.
        db[mid]['hideStockScenery'] = True
        placements = db[mid]['placements']
        got = [r for r in placements if r[0] in (bed,desk)]
        if got and got != additions:
            raise ValueError(f'Review existing room props in {mid}')
        if not got:
            placements.extend(additions)
        # Weft is only 2 mm high. The ordinary 1/128 m coordinate grid
        # flattened 164 triangles per seat, including the gilt piping.
        changes.update(fine_furniture(desk, seat(DYES[clan])))
        old = base+'.mdl'
        raw = modelread(old)
        new = BODIES[hashlib.sha256(raw).hexdigest()]
        if new not in changes:
            changes[new] = shell(*smdl(raw))
        pm = base+'.pm'
        data = pmread(pm).replace(old.encode(),new.encode())
        if data.count(new.encode()) != 1:
            raise ValueError(f'Review model binding for {mid}')
        changes[pm] = data
    changes['index.json'] = json.dumps(db,ensure_ascii=False,indent=2).encode()
    return changes


if __name__ == '__main__':
    from borders.world import KIT, read
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    args = parser.parse_args()
    patch = files((ENV/'index.json').read_bytes(),lambda k:(ENV/k).read_bytes(),lambda k:read(KIT+k))
    for name, data in patch.items():
        path = ENV/name
        if not path.exists() or path.read_bytes() != data:
            if not args.apply:
                raise SystemExit(f'Rebuild the guest floor {name}')
            tmp = path.with_suffix('.guest.tmp')
            with tmp.open('xb') as f:
                f.write(data)
            tmp.replace(path)
