"""Fitted granite facing for the raised lawn and entrance steps on M343.

Called by field_route_uv.files after projection of the existing grass.
Keep the staircase and replace only its top landing and the eroded rim.
"""
import math
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from borders.mesh import Mesh
from borders.world import smdl
from field_strata import encode


def remove_old(ch,groups):
    # Eight fern-textured backing faces are offset from the lawn by 18.55 mm.
    # Identify them by the actual extents, never by ordinal in the face list.
    p = ch[0][groups[0]]
    lawn = ((p[:,:,1].min(1)==2.) & (p[:,:,1].max(1)==3.) &
            (p[:,:,2].min(1)>14.98) & (p[:,:,0].min(1)>27.98) & (p[:,:,0].max(1)<48.02))
    if lawn.sum()!=8:
        raise ValueError("Check the exterior of the terrace")
    groups[0] = groups[0][~lawn]

    # The old cap had been rounded through the level of the grass. Keep
    # the stairs and house foundations exactly as they were. Weld only for
    # component selection; material corners, UVs and normals stay separate.
    p = ch[0][groups[2]]
    idx = np.unique(p.reshape(-1,3),axis=0,return_inverse=True)[1].reshape(-1,3)
    a,b = idx.ravel(),np.roll(idx,1,1).ravel()
    graph = coo_matrix((np.ones(len(a)),(a,b)),shape=(a.max()+1,a.max()+1))
    _,label = connected_components(graph,directed=False)
    labels = label[idx[:,0]]
    strip = np.zeros(len(p),dtype=bool)
    for key in np.unique(labels):
        rows = labels==key
        if rows.sum()!=220:
            continue
        lo,hi = p[rows].min((0,1)),p[rows].max((0,1))
        if (14.87<lo[2]<14.95 and 15.20<hi[2]<15.28 and
                7.9<hi[0]-lo[0]<8.1 and (abs(lo[0]-28.)<.04 or abs(lo[0]-40.)<.04)):
            strip[rows] = True
    if strip.sum()!=880:
        raise ValueError("Check the two supported runs of granite")
    for key in np.unique(labels):
        rows = labels==key
        if rows.sum()!=80:
            continue
        lo,hi = p[rows].min((0,1)),p[rows].max((0,1))
        if (np.allclose(lo,[36.,1.9736328125,15.]) and
                np.allclose(hi,[40.,3.02734375,16.5400390625])):
            strip[rows] = True
    if strip.sum()!=960:
        raise ValueError("Check the placement of the landing")
    groups[2] = groups[2][~strip]


def facing(m,origin,axis,length,left,right):
    """Stagger hand-cut blocks between a closed backing and a mitred crown."""
    u = np.array(axis,float)
    north = np.array([0.,1.,0.])
    out = np.cross(north,u)

    def point(s,y,d):
        # Mitre the corners, with no diagonal projection into the stairs.
        if left and s==0.:
            s -= d
        if right and s==length:
            s += d
        return origin + s*u + y*north + d*out

    def quad(a,b,c,d,tone):
        pts = np.array([point(*v) for v in (a,b,c,d)])
        normal = np.cross(pts[1]-pts[0],pts[2]-pts[0])
        # Granite is tiled in metres, with V running down the wall.
        planes = [[2,1],[0,2],[0,1]][np.argmax(abs(normal))]
        uv = pts[:,planes] / [2.25,-2.25]
        m.quad('stone',pts,uv=uv,col=(tone,tone*.994,tone*.98))

    def slab(lo,hi,low,top,depth,tone,lip=False):
        # Face chamfer, arrises, and a real horizontal coping surface.
        front = [(lo+.013,low+.011,depth),(lo+.013,top-.013,depth),
                 (hi-.013,top-.013,depth),(hi-.013,low+.011,depth)]
        back = [(lo,low,.006),(lo,top,.006),(hi,top,.006),(hi,low,.006)]
        quad(*front,tone)
        for j in range(4):
            k = (j+1)%4
            quad(front[k],front[j],back[j],back[k],tone*(1.04 if j==1 else .85))
        if lip:
            quad(back[1],(lo,top,-.105),(hi,top,-.105),back[2],tone*1.035)
            quad((lo,3.,.006),(lo,3.,-.105),(lo,top,-.105),back[1],tone)
            quad((hi,3.,-.105),(hi,3.,.006),back[2],(hi,top,-.105),tone)
            quad((hi,3.,-.105),(hi,top,-.105),(lo,top,-.105),(lo,3.,-.105),tone*.91)

    quad((0.,2.,0.),(0.,3.038,0.),(length,3.038,0.),(length,2.,0.),133)
    quad((0.,3.038,0.),(0.,3.038,-.09),(length,3.038,-.09),(length,3.038,0.),142)
    for row,(low,top) in enumerate(zip([2.,2.335,2.65,2.956],[2.326,2.641,2.947,3.061])):
        s = 0.
        j = 0
        while s<length:
            h = math.sin((j+1)*5.19 + row*1.87 + length)
            span = (.48 if j==0 and row%2 else .88+.125*h)
            end = length if length-s<span+.39 else s+span
            lo = s if s==0 else s+.004
            hi = end if end==length else end-.004
            slab(lo,hi,low,top,.064 if row==3 else .043+.007*h,
                 209+17*math.cos(row*.85+j*11.23+length),row==3)
            s = end
            j += 1


def landing(m):
    # The old rounded slab crossed the lawn by up to 27 mm. Keep the
    # walkable surface at the highest part of that slab, with fine joints.
    m.box('stone',36.,40.,1.974,3.023,15.,16.54,col=(171,171,170))
    for row in range(3):
        z0 = 15.+row*1.54/3.+.005
        z1 = z0+1.54/3.-.010
        xs = [36.,36.47,37.48,38.49,39.50,40.] if row==1 else [36.,37.,38.,39.,40.]
        for j,(x0,x1) in enumerate(zip(xs,xs[1:])):
            tone = 217 + 14*math.sin(2.31*j + 4.19*row)
            col = (tone,tone*.996,tone*.99)
            uv = np.array([[x0,z0],[x0,z1],[x1,z1],[x1,z0]])
            reach = [[1.,1.],[1.,-1.],[-1.,-1.],[-1.,1.]]
            sides = []
            for inset,height in ((.005,3.023),(.013,3.028)):
                q = uv+np.asarray(reach)*inset
                sides.append(np.column_stack((q[:,0],np.full(4,height),q[:,1])))
            def face(pts):
                m.quad('stone',pts,np.asarray(pts)[:,[0,2]]/[2.25,-2.25],col)
            rim,top = sides
            face(top)
            for i in range(4):
                face([rim[i-1],rim[i],top[i],top[i-1]])


def masonry(data):
    ch,groups = smdl(data)
    remove_old(ch,groups)
    m = Mesh()
    facing(m,[28.,0.,15.],[1.,0.,0.],8.,True,False)
    facing(m,[40.,0.,15.],[1.,0.,0.],8.,False,True)
    facing(m,[48.,0.,15.],[0.,0.,1.],13.,True,True)
    facing(m,[28.,0.,28.],[0.,0.,-1.],13.,True,True)
    facing(m,[48.,0.,28.],[-1.,0.,0.],20.,True,True)

    landing(m)
    p,n,t,c,tri = [np.concatenate(a) for a in m.parts['stone'][:5]]
    # Keep the rear trim inside the surveyed map bounds.
    p[:,2] = np.where(p[:,2]>28.,28.+(p[:,2]-28.)*.25,p[:,2])
    # Each face uses independent UV derivatives, including bevels.
    edge = np.diff(p[tri],axis=1)
    uv = np.diff(t[tri],axis=1)
    slope = np.linalg.solve(uv,edge)
    tangent = slope[:,0]
    tangent /= np.linalg.norm(tangent,axis=1)[:,None]
    sign = np.sign((np.cross(n[tri[:,0]],tangent)*slope[:,1]).sum(1))
    basis = np.empty((len(p),4))
    basis[tri] = np.column_stack((tangent,sign))[:,None,:]
    if not np.all(np.isfinite(basis)) or not np.all(abs(sign)==1):
        raise ValueError("Degenerate terrace face")
    used,order = np.unique(np.concatenate(groups).ravel(),return_inverse=True)
    offsets = np.cumsum([len(g) for g in groups])[:-1]
    groups = np.split(order.reshape(-1,3),offsets)
    groups[2] = np.vstack((groups[2],tri+len(used)))
    colors = np.column_stack((c,np.full(len(p),255.)))
    return encode([np.vstack([ch[0][used],p]),
                   np.rint(np.vstack([ch[1][used],n])*32767.),
                   np.rint(np.vstack([ch[2][used]*255.,colors])),
                   np.vstack([ch[4][used],t]),
                   np.rint(np.vstack([ch[8][used],basis])*32767.)],groups)
