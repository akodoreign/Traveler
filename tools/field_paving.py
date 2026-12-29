"""Close narrow interior gaps in the existing paved, sand and snow surfaces.

Treat seams as holes in the planar union of the upward-facing triangles.
A visible edge can cross or overlap another one at an arbitrary point.
Split those edges before tracing a loop. Never bridge an open edge, move
the existing terrain or alter the collision map. The material comes from
a neighboring face. Unrelated structures, plank gaps and rail crossings
are deliberately excluded by the terrain and elevation allowlist.

Run python -B tools/field_paving.py to verify the baked assets, or add
--apply to regenerate them. Requires NumPy and SciPy.

"""
from collections import defaultdict
import math
import numpy as np


def cross(a, b):
    return a[..., 0]*b[..., 1] - a[..., 1]*b[..., 0]


def visible(p, q, corners):
    """Parameter intervals of p -> q not under another floor triangle."""
    sides = np.roll(corners, -1, 1) - corners
    base = cross(sides, p-corners)
    rate = cross(sides, q-p)
    parallel = np.abs(rate) < 1e-12
    # For an edge coincident with this one, only count the triangle on
    # the other side. The original face is on our right.
    same_side = parallel & ((base > 1e-11) |
                            ((np.abs(base) <= 1e-11) & (sides @ (q-p) > 0)))
    limits = -base / np.where(parallel, 1., rate)
    start = np.maximum(0., np.where(rate < -1e-12, limits, 0.).max(axis=1))
    end = np.minimum(1., np.where(rate > 1e-12, limits, 1.).min(axis=1))
    i = np.flatnonzero(~same_side.any(axis=1) & (end > start + 1e-9))
    t = 0.
    for j in i[np.argsort(start[i])]:
        if start[j] > t+1e-8:
            yield t, start[j]
        t = max(t, end[j])
    if t < 1.-1e-8:
        yield t, 1.


def perimeter(tri):
    """Return the segments left on the boundary of the triangle union."""
    # Cull shared edges and index nearby triangles by one-metre bin.
    _, indices = np.unique(tri.reshape(-1, 2), axis=0, return_inverse=True)
    ids = indices.reshape(-1, 3)
    edges = np.stack((ids, np.roll(ids, -1, 1)), 2).reshape(-1, 2)
    _, slots, cnt = np.unique(np.sort(edges, axis=1), axis=0,
                              return_index=True, return_counts=True)
    boxes = defaultdict(list)
    low, high = tri.min(1), tri.max(1)
    for i, ((x0,z0),(x1,z1)) in enumerate(zip(np.floor(low).astype(int), np.floor(high).astype(int))):
        for x in range(x0,x1+1):
            for z in range(z0,z1+1):
                boxes[x,z].append(i)
    boundary, point = {}, {}
    for edge in slots[cnt == 1]:
        face, side = divmod(edge,3)
        p,q = tri[face,side], tri[face,(side+1)%3]
        a,b = np.minimum(p,q), np.maximum(p,q)
        candidates = []
        for x in range(math.floor(a[0]),math.floor(b[0])+1):
            for z in range(math.floor(a[1]),math.floor(b[1])+1):
                candidates.extend(boxes[x,z])
        ii = np.asarray(sorted(set(candidates)),dtype=int)
        active = (low[ii] <= b).all(1) & (high[ii] >= a).all(1) & (ii != face)
        for t, u in visible(p, q, tri[ii[active]]):
            left, right = p + t*(q-p), p + u*(q-p)
            i,j = np.rint(np.array([left,right])*1.e6).astype('i8')
            if np.any(i != j):
                i,j = tuple(i),tuple(j)
                point[i],point[j] = left,right
                boundary[i,j] = face
    return boundary, point


def rings(boundary):
    """Walk counterclockwise around each isolated interior void in x,z."""
    boundary, point = boundary
    outgoing = defaultdict(list)
    for a,b in boundary:
        outgoing[a].append(b)
    used = set()
    for first in boundary:
        if first in used:
            continue
        a,b = first
        loop = []
        while (a,b) not in used:
            used.add((a,b))
            loop.append((a,b))
            if not outgoing[b]:
                break
            def turn(c):
                return (math.atan2(a[1]-b[1], a[0]-b[0]) -
                        math.atan2(c[1]-b[1], c[0]-b[0])) % math.tau
            a,b = b,min(outgoing[b],key=turn)
        if (a,b) != first or len(loop) < 3:
            continue
        points = np.asarray([point[p] for p,q in loop],dtype=float)
        nextp = np.roll(points,-1,0)
        area = .5*cross(points,nextp).sum()
        if area > 1.e-6:
            yield points, np.array([boundary[edge] for edge in loop]), area


def triangulate(points):
    """Triangulate a simple ring; produce upward-facing triangles."""
    active = np.arange(len(points))
    faces = []
    while len(active) >= 3:
        a, b, c = points[np.roll(active, 1)], points[active], points[np.roll(active,-1)]
        twice = cross(b-a, c-a)
        # Reject ears containing a different corner, including a point
        # on the diagonal. The largest valid ear resists roundoff.
        for j in np.argsort(-twice):
            if twice[j] < 1.e-10:
                return None
            local = [j-1, j, (j+1)%len(active)]
            other = points[np.delete(active,local)]
            if len(other):
                inside = ((cross(b[j]-a[j],other-a[j]) >= -1.e-11) &
                          (cross(c[j]-b[j],other-b[j]) >= -1.e-11) &
                          (cross(a[j]-c[j],other-c[j]) >= -1.e-11))
                if inside.any():
                    continue
            faces.append(active[local][::-1])
            active = np.delete(active, j)
            break
        else:
            return None
    return np.array(faces)


def overlaps(a, b):
    """A separating edge means two clockwise triangles share no interior."""
    for tri, other in ((a,b), (b,a)):
        axes = np.roll(tri, -1, axis=1) - tri
        dist = cross(axes[:,:,None,:], other[:,None,:,:]-tri[:,:,None,:])
        blocked = (dist >= -1.e-9).all(axis=2).any(axis=1)
        if tri is a:
            apart = blocked
        else:
            apart |= blocked
    return np.any(~apart)


def close_level(ch, groups, height, atlas, floor=None):
    p = ch[0]
    indices = np.concatenate(groups)
    slot = np.repeat(np.arange(len(groups)), [len(g) for g in groups])
    keep = np.all(p[indices,1] == height, axis=1)
    indices, slot = indices[keep], slot[keep]
    v = p[indices][:,:,[0,2]]
    keep = cross(v[:,1]-v[:,0],v[:,2]-v[:,0]) < -1.e-7
    indices, slot, v = indices[keep], slot[keep], v[keep]
    lower, upper = v.min(axis=1), v.max(axis=1)
    for pts, parent, area in rings(perimeter(v)):
        lengths = np.linalg.norm(np.roll(pts,-1,0)-pts,axis=1)
        if (area > .90 or len(pts) > 52 or area*2 > .175*lengths.sum()
                or np.ptp(pts,axis=0).max() > 12.):
            # Houses, island cutouts, wells and other planned openings.
            continue
        faces = triangulate(pts)
        if faces is None:
            continue
        # An isolated island inside a ring is a separate component.
        # Reject the whole ring on overlap, before rounding the vertices.
        near = np.flatnonzero(((upper > pts.min(0)) & (lower < pts.max(0))).all(1))
        if len(near) and any(overlaps(t[None], v[near]) for t in pts[faces]):
            continue
        # Check in the serialized
        # precision, discarding only tiny ears that would collapse on import.
        rounded = pts.astype('f4').astype('f8')
        a,b,c = rounded[faces].transpose((1,0,2))
        size = cross(c-a,b-a)
        if np.any(size < -1.e-7):
            continue
        faces = faces[size > 1.e-7]
        if floor is not None:
            # Suppress any ears centered under a house or on another level.
            col,row = np.floor(2*rounded[faces].mean(axis=1)).astype(int).T
            active = (row >= 0) & (row < len(floor)) & (col >= 0) & (col < floor.shape[1])
            faces = faces[active]
            faces = faces[np.abs(floor[row[active],col[active]]-height) < .125]
        if not len(faces):
            continue
        # At a near tie take ground before gravel; the surrounding
        # grass or snow extends over the gravel at the ragged road rim.
        span = np.bincount(slot[parent], weights=lengths)
        group = np.flatnonzero(span >= .85*span.max())[0]
        # Gaps are narrow. Match the parent material's planar UV transform
        # and the illumination baked into the adjoining vertices.
        support = indices[parent].ravel()
        distance = np.sum((pts[:,None,:]-p[support][:,[0,2]])**2,axis=2)
        tint = ch[2][support[distance.argmin(1)]] if 2 in ch else np.ones((len(pts),4))
        if atlas == "coast_verge":
            from coast_verge import project
            uv = project(np.column_stack((pts[:,0], np.full(len(pts),height), pts[:,1])))
        elif atlas:
            uv = pts / atlas
        else:
            uv = pts / [2.6,-2.6] + [0.,1.]
        y = np.full(len(pts), height)
        xyz = np.column_stack((pts[:,0], y, pts[:,1]))
        yield group, xyz, uv, tint, faces


def colors_at_rim(desc, rim_desc, rim, p, uv, colors, pieces):
    """Split narrow repairs at the same ash/earth boundary as pbr.fringe."""
    from borders.world import smdl
    from scipy.spatial import cKDTree
    import re
    names = re.findall(r'name = "([^"]+)"', desc)
    materials = re.findall(r'name = "([^"]+)"', rim_desc)
    ch, groups = smdl(rim)
    x,z = p[:,0],p[:,2]
    # Match the two world-space waves from pbr.skfx, with the grain term
    # at its mean. This is baked into a single surface, never two decals.
    sin = np.sin
    wobble = (.20*sin(1.35*x + 1.7*sin(1.35*z*.83+.6))*sin(1.35*z*1.13 + 1.9*sin(1.35*x*.71+2.1)) +
              .11*sin(3.9*x+17.3 + 1.3*sin((3.9*z+17.3)*1.21))*sin(3.9*z+17.3 + 1.5*sin((3.9*x+17.3)*.87+1.4)))
    fields = {}
    for material, group in zip(materials, groups):
        if material not in names or material not in ('ochre_ash','waste_ash','waste_earth'):
            continue
        vertices = np.unique(group)
        if len(vertices) < 3:
            continue
        dist, i = cKDTree(ch[0][vertices]).query(p, k=3)
        weights = 1. / (.001 + dist**2)
        alpha = np.average(ch[2][vertices[i],3], weights=weights, axis=1)
        fields[names.index(material)] = np.where(dist[:,0] < .33, alpha, 0.) + wobble - .50
    if not fields:
        return pieces, p, uv, colors

    vertices = list(np.column_stack([p,uv,colors]))
    output = defaultdict(list)
    for base, runs in pieces.items():
        for face in np.concatenate(runs):
            target = max(fields, key=lambda j: fields[j][face].max())
            f = fields[target][face]
            if target == base or f.max() <= 0:
                output[base].append(face)
                continue
            if f.min() >= 0:
                output[target].append(face)
                continue
            # Clip along the interpolated rim. Both materials share each
            # split point, with the original winding, tint and UV.
            halves = [[],[]]
            for j,v in enumerate(face):
                side = int(f[j] > 0.)
                if (f[j-1] > 0.) != side:
                    a,b = vertices[face[j-1]], vertices[v]
                    cut = a + (b-a)*(f[j-1]/(f[j-1]-f[j]))
                    for half in halves:
                        half.append(len(vertices))
                    vertices.append(cut)
                halves[side].append(v)
            for slot, poly in zip((base,target), halves):
                for j in range(2,len(poly)):
                    output[slot].append([poly[0],poly[j-1],poly[j]])
    values = np.asarray(vertices)
    bits = values[:,[0,2]].astype('f4').astype('f8')
    pieces = {}
    for k,rows in output.items():
        faces = np.asarray(rows)
        a,b,c = bits[faces].transpose((1,0,2))
        keep = cross(c-a,b-a) > 1.e-7
        if keep.any():
            pieces[k] = [faces[keep]]
    return pieces, values[:,:3], values[:,3:5], values[:,5:]


def kitsuki_aprons(ch,groups,floor):
    """Exclude the two granite plinths before looking for holes at the eaves.

    Cutouts under these shops are open to the narrow slits west of the
    foundations. Bound the cutouts at the visible stone edges, using two
    temporary rectangles in the union only, never in the output mesh.
    """
    floor = floor.copy()
    p, colors = ch[0],ch[2]
    grass = np.unique(groups[6])
    granite = p[np.unique(groups[2])]
    # Both doorsteps are on the same grass surface. Surveyed collision
    # has floor at 2 m, clear headroom, then roof at 6 m in the eaves.
    # A single top-height raster incorrectly reports just the roof.
    pos = []
    for x0 in (16.,52.):
        x,z = granite[:,0],granite[:,2]
        base = granite[(x>x0-.25)&(x<x0+6.25)&(z>11.75)&(z<15.25)&(granite[:,1]<2.5)]
        left,front = base[:,[0,2]].min(0)
        right,back = base[:,[0,2]].max(0)
        if not np.allclose([left,front,right,back], [x0-.0185546875,11.9814453125,x0+6.0185546875,15.0185546875]):
            raise ValueError('Check the new granite footprint on M343')
        # Only the front strip touches the affected seams.
        for x,z in ((left,front),(left,12.5),(right,12.5),(right,front)):
            pos.append((x,2.0185546875,z))
        for col in [int(2*x0)-1,int(2*x0)+12]:
            if not np.array_equal(floor[23:25,col],[6.,6.5]):
                raise ValueError('Check the eaves on M343')
            floor[23:25,col] = 2.
    d2 = ((np.asarray(pos)[:,None,:]-p[grass])**2).sum(axis=2)
    tint = colors[grass[d2.argmin(axis=1)]]
    support = {0: np.vstack([p,pos]), 2: np.vstack([colors,tint])}
    patches = groups.copy()
    walls = np.array([[0,1,2],[0,2,3],[4,5,6],[4,6,7]])+len(p)
    patches[6] = np.vstack([patches[6],walls])
    return support, patches, floor


def generate(desc, model, heights, atlas, key, floor, rim=None):
    from borders.world import smdl
    from field_strata import encode
    import re
    ch, groups = smdl(model)
    if key == 'field_seams_m343':
        ch, groups, floor = kitsuki_aprons(ch,groups,floor)
    pieces, positions, colors, textures = defaultdict(list), [], [], []
    count = 0
    for height in heights:
        for slot, pos, uv, col, faces in close_level(ch, groups, height, atlas, floor):
            pieces[slot].append(faces+count)
            count += len(pos)
            positions.append(pos)
            colors.append(col)
            textures.append(uv)
    if not count:
        raise ValueError("No gaps found for "+key)
    p = np.concatenate(positions)
    texture, light = np.concatenate(textures), np.concatenate(colors)
    if rim:
        pieces,p,texture,light = colors_at_rim(desc, *rim, p, texture, light, pieces)
        count = len(p)
    normal = np.tile([0.,32767.,0.], (count,1))
    tangent = np.tile([32767.,0.,0.,-32767. if atlas else 32767.], (count,1))
    color = np.rint(light*255)
    faces = [np.concatenate(pieces[s]) for s in sorted(pieces)]
    model = encode([p, normal, color, texture, tangent], faces)
    blocks = re.findall(r'\{\s*name\s*=.*?\}', desc, re.S)
    if len(blocks) != len(groups):
        raise ValueError("Review changed materials on "+key)
    center, span = (p.min(0)+p.max(0))*.5, np.ptp(p, axis=0)*.5 + .025
    bounds = np.r_[center,span].round(5).tolist()
    pm = ('return {\nmodeldata = "' + key + '.mdl"\nbnd = ' + str(bounds)
          + '\nmaterial = [\n' + ''.join('  '+blocks[k]+'\n' for k in sorted(pieces)) + ']\n}\n')
    return {key+'.mdl': model, key+'.pm': pm.encode('utf8')}


# Approved surfaces and matching half-metre floor surveys.
SURFACES = {
    "M420": ("m420_cakon_paddy_hut_lit", [2.10546875], None,
             "01ed7674bd76e497bcc4deabc16000b11d640638c98151ec6ddb487ea1c1d334"),
    "M421": ("m421_cakon_paddy_hut_lit", [2.10546875], None,
             "48df483bc067526a170439ac11342a8755d63efc1b968b1a98cb47093ec828b4"),
    "M887": ("m887_cakon_paddy_hut_lit", [0.60546875], None,
             "3e2a53c0a00f102271e6db384497484f95a1e12c03ec2c49126563a0f7a58bee"),
    "M101": ("m101_garrison_cut_terrain", [1.51904296875], [62.0, 34.0],
             "ef6dd59800b3ba6b056b558c1a6f52856137bb3de0ef67bc60bef16443814b26"),
    "M102": ("m102_cm_ground", [1.5185546875], 'coast_verge',
             "91b4d9695fece067a61b11bc17bb050f284559fe1cd3bd5c0821e36fe445343a"),
    "M343": ("m343_shiro_kitsuki_exterior", [2.0185546875, 3.0185546875], [76.0, 28.0],
             "a6789740f0424fb825566d0f1d41bf9bb7e02d665f51eeb0fb8881e9de70b458"),
    "M440": ("m440_oracle_shrine_exterior", [2.01904296875], [56.0, 23.0],
             "658f030e620b91728b214d24d93e1863a8f7c5ebb35b68c6a1cadffaddc15d64"),
    "M140": ("m140_hida_overland", [2.0185546875], None,
             "77870cd52a90fb16b65222805d2ca952f177d6372febc8af1b45abfe83cac172"),
    "M171": ("m171_march_maze_lit", [2.0185546875], None,
             "24be10bdb02779ed0d80dc8d16a6cd27cc7879b2a8bbb28d49cf6b78c883cb96"),
    "M172": ("m172_march_maze_lit", [2.0185546875], None,
             "c02b1f18becc06e4d2d63c9147f9c4385adcee85c8963fb3fc4bd41b37ab1a63"),
    "M173": ("m173_march_maze_lit", [2.0185546875, 2.5185546875, 3.0185546875, 3.5185546875], None,
             "55991c0c82b9ffae23ac079d0d87c7482c20b4cb142ea6bc85e764d43d59e934"),
    "M174": ("m174_march_maze_lit", [2.0185546875], None,
             "9675d327b17d3634297eb13cb1bd07088adbc651a713dd705953f4e0a972c461"),
    "M175": ("m175_march_maze_lit", [2.0185546875], None,
             "16e8741e981d765c515f60085a07229b54833a128e40fafb4cb50a2c39dec9e6"),
    "M176": ("m176_march_maze_lit", [2.0185546875], None,
             "e139ab681134da2a8206c07cc1cb646a521294166ab8bd80f988641d0fbd76fd"),
    "M177": ("m177_march_maze_lit", [2.0185546875], None,
             "364d34ca757714ea4c68f4163715ba46c3897765b4976ac64316264755247738"),
    "M472": ("m472_cm_ground", [2.0185546875], None,
             "1b2055470c22e9990d9bf1bae940576fc8b865beb4e6f0fbd5c7e1714560da98"),
    "M439": ("m439_oracle_shrine_exterior", [2.0185546875], [68.0, 26.0],
             "0f17a5b85528851d2bfd43ce5f6acaa3ea64e70035f8b986be10cc06ce6241fd"),
    "M441": ("m441_oracle_shrine_exterior", [1.0185546875], [81.0, 23.0],
             "17b1aed57f67ce446864ba47920be7b7592dcf819cf16558785628e1840246fb"),
    "M141": ("m141_hida_overland", [2.0185546875], None,
             "b96072334cb5f62e3430d6f81ac3f26df532b42f0884cdd0f3c262d92af4df72"),
    "M151": ("m151_hida_overland", [2.0185546875], None,
             "d46273db209b2394ae79a4ec5e114b983a415591ea2353f8cf01fc9ab5ae63a5"),
    "M473": ("m473_cm_ground", [2.0185546875], None,
             "aac78f7e89fa3c4f53861d523c793f19ac370caa9d6a260ad3288f2f79127670"),
    "M288": ("m288_phoenix_overland", [2.0185546875], None,
             "e8987f70cc126081032d2925dded2b054e6b9b452062a0c8700295fefd9f9ac0"),
}


def files(mid):
    import hashlib
    import re
    from borders.world import KIT, PRJ, read, blocks
    def load(name):
        item = PRJ / KIT / name
        return item.read_bytes() if item.is_file() else read(KIT+name)

    name, levels, atlas, digest = SURFACES[mid]
    desc = load(name+'.pm').decode('utf8')
    model = load(re.search(r'modeldata = "([^"]+)"',desc).group(1))
    if hashlib.sha256(model).hexdigest() != digest:
        raise ValueError("Review the changed surface of "+mid)
    if mid == "M887":
        # gen_maps.battle_hut_inside is a battle-only arena outside the
        # travel survey. Its rear 38 rows carry the raised clay wall.
        top = np.full((128,128), .5)
        top[90:, :] = 4.5
    else:
        top = blocks(mid)['top']*.5
    if atlas and atlas != "coast_verge" and [top.shape[1]*.5, top.shape[0]*.5] != atlas:
        raise ValueError("Check atlas scale for "+mid)
    if mid == "M102":
        # Only fill where both instances of the shared surface have a floor.
        top = np.where(top == blocks('M105')['top']*.5,top,-1.)
    rim = None
    if name.endswith('_march_maze_lit'):
        rim_desc = load(name+'_rim.pm').decode('utf8')
        rim = (rim_desc, load(re.search(r'modeldata = "([^"]+)"',rim_desc).group(1)))
    return generate(desc, model, levels, atlas, 'field_seams_'+mid.lower(), top, rim)


def main():
    from argparse import ArgumentParser
    import json
    from borders.world import KIT, PRJ
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    args = parser.parse_args()
    index = json.loads((PRJ / KIT / 'index.json').read_bytes())
    for mid in SURFACES:
        key = 'field_seams_'+mid.lower()
        # The coast road uses one terrain and the same gaps by day and night.
        for room in (mid, 'M105') if mid == 'M102' else (mid,):
            entry = index[room]
            if (entry['terrain'] != SURFACES[mid][0] or
                [r for r in entry['placements'] if r[0] == key] != [[key,0.,0.,0.,1.,0.]]):
                raise ValueError("Check native environment placements on "+room)
        for name,data in files(mid).items():
            target = PRJ / KIT / name
            if args.apply:
                tmp = target.with_suffix(target.suffix+'.new')
                with tmp.open('xb') as out:
                    out.write(data)
                tmp.replace(target)
            if data != target.read_bytes():
                raise ValueError("Rebuild "+name)
        print(mid, 'verified')


if __name__ == '__main__':
    main()
