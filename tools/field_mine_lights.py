"""Rebuild Iuchi andon and stone dressing from the visible mine surfaces.

Run python -B tools/field_mine_lights.py --apply after the environment build.
Check without --apply. Original packed rocks remain in use on high ledges.
"""
import argparse
import json
import math
import random

import numpy as np

from field_furniture import ENV, Mesh, TEXTURE
from field_surface import fine_furniture

ANDON = "scorp2_v_iuchi_diorama_andon"
QUARRY = "scorp2_r_warm_quarry_cut_rock"
TEXTURE["scree"] = "rs1_detail_rock.png"
# (original lamp count, original height, visible solid floor).
FLOORS = {
    "M399": (2,2.02,2.), "M400": (2,1.057,1.),
    "M401": (2,1.056,1.), "M402": (2,1.055,1.),
    "M404": (5,2.024,2.), "M405": (5,1.524,1.5),
    "M406": (6,1.524,1.5), "M407": (5,1.524,1.5),
    "M408": (5,2.03,2.), "M410": (2,2.03,2.),
    "M411": (4,1.03,1.), "M412": (4,1.03,1.),
    "M413": (4,2.022,2.),
}
# Move only obstructed lights. Keep the return path through M406 clear.
LIGHTS = {
    ("M404",42.75,17.75): (42.75,17.625),
    ("M404",63.25,12.75): (63.5,12.75),
    ("M406",27.25,11.25): (26.75,11.5),
    ("M406",42.75,16.75): (42.75,17.),
    ("M406",42.25,22.25): (42.25,20.75),
    ("M407",24.75,15.75): (24.75,15.5),
    ("M407",31.75,16.25): (31.375,15.875),
    ("M408",49.75,16.25): (49.75,16.),
    ("M410",61.25,8.25): (61.,8.25),
}
# Preserve the original extents to find the same deposits on a second build.
BANKS = {
    "M405": (
        (33.25, 6.196, 1.662),
        (26.75, 6.696, 1.662),
        (36.75, 6.696, 1.662),
        (40.25, 6.868, 1.9),
        (23.25, 7.196, 1.662),
        (31.25, 7.804, 1.662),
        (28.696, 9.25, 1.662),
        (39.75, 9.804, 1.662),
        (47.75, 12.368, 1.9),
        (31.25, 13.368, 1.9),
        (36.696, 12.75, 1.662),
        (28.36, 14.27, 1.19),
        (48.696, 15.25, 1.662),
        (37.632, 16.25, 1.9),
        (59.368, 18.25, 1.9),
        (25.32, 21.41, 1.33),
    ),
    "M406": (
        (28.25, 2.804, 1.662),
        (25.696, 7.75, 1.662),
        (33.25, 8.696, 1.662),
        (40.75, 11.696, 1.662),
        (21.75, 12.696, 1.662),
        (39.75, 13.304, 1.662),
        (32.75, 17.44, 1.197),
        (58.25, 16.868, 1.9),
        (23.75, 17.368, 1.9),
        (16.25, 19.868, 1.9),
        (40.75, 20.196, 1.662),
        (52.25, 20.368, 1.9),
        (40.804, 26.25, 1.662),
    ),
    "M407": (
        (26.25, 2.304, 1.662),
        (25.25, 7.696, 1.662),
        (30.696, 6.75, 1.662),
        (33.25, 10.196, 1.662),
        (50.368, 10.75, 1.9),
        (34.25, 16.868, 1.9),
        (30.196, 17.25, 1.662),
        (16.25, 22.868, 1.9),
        (50.75, 27.368, 1.9),
    ),
}


def seams(mid, terrain, floor):
    """Trace the actual cliff above the earth, even where a cut bends off-grid."""
    a,groups=terrain
    triangles=a[0][groups[-1]]
    left=triangles[:,:,1] < 1.57
    crossing=triangles[left.any(1)&~left.all(1)]
    normals=np.cross(crossing[:,1]-crossing[:,0],crossing[:,2]-crossing[:,0])
    patches=np.array(BANKS[mid])
    for p,q in zip(crossing,normals):
        n=q[[0,2]]
        if np.linalg.norm(n)<1e-6:
            continue
        n=n/np.linalg.norm(n)
        edges=[]
        for a,b in zip(p,p[[1,2,0]]):
            if (a[1]<1.57)!=(b[1]<1.57):
                edges.append((a+(b-a)*((1.57-a[1])/(b[1]-a[1])))[[0,2]])
        xz=(edges[0]+edges[1])*.5
        if np.all(np.sum((patches[:,:2]-xz)**2,axis=1)>(1.78*patches[:,2])**2):
            continue
        i,j=np.floor((xz+.23*n)*2).astype(int)
        if 0<=i<floor.shape[1] and 0<=j<floor.shape[0] and floor[j,i]:
            yield xz,n


def triplet(m, pts, color):
    # Planar UV on each facet, with the dominant normal axis omitted.
    a,b,c=pts
    normal=np.cross(b-a,c-a)
    if np.linalg.norm(normal)<1e-7:
        raise ValueError("Invalid rock face")
    axis=int(np.argmax(abs(normal)))
    uv=np.delete(pts,axis,axis=1)*(.86,-.86)
    m.tris("scree",pts,[(0,1,2)],uv,color)


def chip(m, rand, loc, normal, width, height, depth):
    """Fractured slab seated at y=1.5m with a buried base and a sloping top."""
    rings=[]
    k=7
    tangent=np.array([normal[1],-normal[0]])
    phase=rand.random()
    radii=[rand.uniform(.83,1.) for _ in range(k)]
    for y,f in ((-.042,.88),(.37*height,1.),(.92*height,.66)):
        ring=[]
        for i,r in enumerate(radii):
            a=i*(2*math.pi/k)+phase
            u=f*width*r*math.cos(a)
            v=f*depth*r*math.sin(a)
            x,z=loc+tangent*u+normal*v
            level=y+(.1*height*rand.uniform(-1.,1.) if y>0 else 0.)
            ring.append(np.array([x,1.5+level,z]))
        rings.append(ring)
    base=rand.uniform(.83,1.18)*np.array([153.,116.,80.])
    cap=np.array([loc[0],1.5+height,loc[1]])
    for i in range(k):
        j=(i+1)%k
        for a,b,f in ((rings[0],rings[1],.74),(rings[1],rings[2],1.)):
            triplet(m,[a[i],b[i],b[j]],base*f)
            triplet(m,[a[i],b[j],a[j]],base*f)
        triplet(m,[rings[2][i],cap,rings[2][j]],base*1.12)


def stones(mid, room, terrain, floor):
    cells=np.stack(np.where(floor),axis=1)[:,::-1]*.5+.25
    anchors=np.array([q[1:4:2] for q in room["placements"] if q[0]==ANDON])
    rand=random.Random(int(mid[1:]))
    rim=list(seams(mid,terrain,floor))
    rand.shuffle(rim)
    positions=[]
    m=Mesh()
    for loc,n in rim:
        if np.min(np.linalg.norm(anchors-loc,axis=1))<.66:
            continue
        if positions and np.min(np.linalg.norm(np.array(positions)-loc,axis=1))<.237:
            continue
        width=rand.uniform(.118,.289)
        depth=rand.uniform(.127,.212)
        h=rand.uniform(.105,.467)
        # Reserve the same 38 cm wide lane as the portal contact test.
        # A compact upright prism also excludes every interior point.
        tangent=np.array([n[1],-n[0]])
        center=loc-.108*n
        nearby=cells[np.linalg.norm(cells-center,axis=1)<.64]
        if not len(nearby):
            continue
        offsets=abs((nearby-center)@np.stack([tangent,n],axis=1))
        if np.any(np.linalg.norm(np.maximum(offsets-[width,depth],0.),axis=1)<.191):
            continue
        chip(m,rand,center,n,width,h,depth)
        positions.append(loc)
    if not positions:
        raise ValueError(f'{mid}: no edge available for the mine scree')
    return m


def files(index, read_surface, floor_mask):
    db=json.loads(index)
    changes={}
    for mid,(count,old,floor) in FLOORS.items():
        room=db[mid]
        poses=room['placements']
        lamps=[q for q in poses if q[0]==ANDON]
        if len(lamps)!=count:
            raise ValueError(f'{mid}: unexpected lamp count')
        for lamp in lamps:
            x,y,z=lamp[1:4]
            if y not in (old,floor):
                raise ValueError(f'{mid}: check the floor at {x}, {z}')
            lights=[r for r in room['poolLights'] if (r[0],r[2])==(x,z)]
            if len(lights)!=1:
                raise ValueError(f'{mid}: ambiguous light at {x}, {z}')
            X,Z=LIGHTS.get((mid,x,z),(x,z))
            lamp[1:4]=[X,floor,Z]
            lights[0][:3]=[X,round(lights[0][1]+floor-y,7),Z]
        for (code,_,_),pair in LIGHTS.items():
            if code==mid and sum((q[1],q[3])==pair for q in lamps)!=1:
                raise ValueError(f'{mid}: check lamp placement at {pair}')
        if mid in BANKS:
            name='field_mine_scree_'+mid.lower()
            pattern=[name,0.,0.,0.,1.,0.]
            piles=[p for p in poses if p[0]==QUARRY and p[2]==1.4]
            expected=tuple((r[1],r[3],r[4]) for r in piles)
            fitted=[p for p in poses if p[0]==name]
            if expected==BANKS[mid] and not fitted:
                room['placements']=[p for p in poses if p not in piles]+[pattern]
            elif piles or fitted!=[pattern]:
                raise ValueError(f'{mid}: check original quarry placements')
            mesh=stones(mid,room,read_surface(room['terrain']),floor_mask(mid))
            changes.update(fine_furniture(name,mesh))
    changes['index.json']=json.dumps(db,ensure_ascii=False,indent=2).encode()
    return changes


if __name__=='__main__':
    from borders.world import model, blocks
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    output=files((ENV/'index.json').read_bytes(),lambda k:model(k)[:2],lambda m:blocks(m)['top']==3)
    for name,data in output.items():
        path=ENV/name
        if path.exists() and path.read_bytes()==data:
            continue
        if not args.apply:
            raise SystemExit(f'Please rebuild {name}')
        tmp=path.with_suffix('.lights.tmp')
        with tmp.open('xb') as out:
            out.write(data)
        tmp.replace(path)
