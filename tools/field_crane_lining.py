"""Finish the interior and signal lamps on the shared Crane story deck.

Run after the maritime pack. The packed crane_junk_story_deck.mdl remains
the immutable hull source. Rebuild into a separate model so an incremental
run cannot duplicate the lining or alter any vertices on the top rails.
"""
import argparse
import hashlib
from math import cos, sin, pi
import numpy as np

from borders import world
from field_furniture import ENV, Mesh
from field_surface import basic_mesh

HULL = "crane_junk_story_deck"
FITTED = "field_crane_inner_hull"
STOCK = "fa412dae758a2d482c02404987f076a3daa373f7e85abd17e4a8f3d806e8a036"
CASKETS = [(19.18,6.17),(37.49,6.18),(18.48,12.85),(36.80,12.81)]
STATIONS = [(20.52,6.20),(38.50,6.20),(20.52,12.80),(30.45,12.78)]
WOOD, INK, METAL, BRASS, PAPER = 2,3,5,6,7
OAK = (208,190,171)
BLUE = (163,172,183)
SABLE = (117,102,82)


def tube(m,mat,p,q,r,color,n=8):
    m.tube(mat,p,q,r,k=n,col=color)


def lamp(m,x,z):
    """Octagonal laced paper, curved metal eaves and the ship's brass cage."""
    def p(y,r=0.,a=0.):
        return (x+r*cos(a),2.012+y,z+r*sin(a))
    def stem(lo,hi,r,mat=INK,tint=BLUE):
        tube(m,mat,p(lo),p(hi),r,tint,12)
    def shade(mat,levels,tint,n=12):
        for (y,r),(h,w) in zip(levels,levels[1:]):
            for k in range(n):
                a=k*2*pi/n
                b=(k+1)*2*pi/n
                m.quad(mat,[p(y,r,a),p(h,w,a),p(h,w,b),p(y,r,b)],
                       [(0,1),(0,0),(1,0),(1,1)],tint)
    stem(-.014,.041,.097,METAL,SABLE)
    stem(.041,.068,.079,BRASS,OAK)
    stem(.065,.718,.047)
    for y in (.091,.498,.644):
        stem(y,y+.022,.056,BRASS,OAK)
    stem(.694,.753,.088,METAL,SABLE)
    stem(.744,.772,.112,BRASS,OAK)
    shade(PAPER,[(.756,.071),(.802,.095),(.94,.095),(.978,.073)],(255,218,178))
    for k in range(8):
        a=k*pi/4
        tube(m,METAL,p(.765,.10,a),p(.975,.10,a),.0065,SABLE,6)
    for y in (.805,.87,.938):
        shade(METAL,[(y,.097),(y+.006,.097)],(192,181,157))
    stem(.963,.989,.116)
    stem(.973,.987,.135,METAL,SABLE)
    shade(INK,[(.98,.132),(.999,.106),(1.037,.059),(1.054,.025)],BLUE)
    stem(1.036,1.07,.026,BRASS,OAK)
    stem(1.058,1.086,.018,METAL,SABLE)
    for k in range(10):
        def eye(i):
            a=i*2*pi/10
            return x+.029*cos(a),3.117+.029*sin(a),z
        tube(m,BRASS,eye(k),eye(k+1),.0058,OAK,6)


def hull_edges(v,faces,s):
    pts=v[faces].reshape(-1,3)
    low=pts[(abs(pts[:,1]-1.9902)<.001)&(s*(pts[:,2]-9.5)>.01)]
    out=[]
    for x,y,z in np.unique(low,axis=0):
        at=pts[(pts[:,0]==x)&(pts[:,2]==z)]
        out.append(np.array([x,at[:,1].max(),z]))
    if len(out)!=15:
        raise ValueError("Re-survey the deck cross sections")
    return out


def inner(m,L,R,s):
    # Interior teak strakes sit just inside the hull. A thin dark rebate
    # separates the boards. The cream binding remains above the last plank.
    def pt(t,f,depth):
        x,h,z=L*(1-t)+R*t
        return (x,2.003+f*(h-2.003),z-s*depth)
    n=max(1,round((max(L[1],R[1])-2.003)/.174))
    def panel(l,h,tint):
        pts=[pt(0,l,.009),pt(0,h,.009),pt(1,h,.009),pt(1,l,.009)]
        u=L[0]*.72;v=R[0]*.72
        uv=[(u,1.),(u,0.),(v,0.),(v,1.)]
        m.quad(WOOD,pts[::s],uv[::s],tint)
    for j in range(n):
        lo=j/n;hi=(j+1)/n
        panel(lo,hi,[(187,174,151),(217,198,169),(205,183,165)][j%3])
        if j:
            tube(m,METAL,pt(0,lo,.01),pt(1,lo,.01),.0044,SABLE,5)
    tube(m,WOOD,pt(0,.02,.02),pt(1,.02,.02),.024,OAK)
    tube(m,WOOD,pt(0,.986,.013),pt(1,.986,.013),.017,OAK)
    count=max(1,round((R[0]-L[0])/1.21))
    for j in range(count):
        t=j/count
        tube(m,WOOD,pt(t,.012,.027),pt(t,.974,.027),.025,OAK)
        for y in (.118,.852):
            tube(m,BRASS,pt(t,y,.038),pt(t,y,.057),.01,OAK,7)


def aft(m):
    """Close the 0.72 m gap where the old rails continue beyond the bulwarks."""
    # x, y of original outer edge, half-beam, y of cap, cap half-beam.
    sections=[(14.279785,1.837891,.848633,2.089844,.814941),
              (14.470215,1.817383,1.242188,2.080078,1.192871),
              (15.,1.878418,2.121094,2.169922,2.037109)]
    def point(i,s,top):
        x,l,w,h,r=sections[i]
        return (x,h if top else l,9.5+s*(r if top else w))
    def both(pts):
        uv=[(0.,1.),(0.,0.),(1.,0.),(1.,1.)]
        for d in (-1,1):
            m.quad(WOOD,pts[::d],uv[::d],OAK)
    for s in (-1,1):
        for i in (0,1):
            both([point(i,s,False),point(i,s,True),point(i+1,s,True),point(i+1,s,False)])
        # Close the side of the reveal beneath the original curved cap.
        both([point(2,s,False),point(2,s,True),(15.,2.147949,9.5+s*1.941895),
              (15.,1.990234,9.5+s*1.941895)])
    both([point(0,-1,False),point(0,-1,True),point(0,1,True),point(0,1,False)])
    tube(m,WOOD,point(0,-1,True),point(0,1,True),.069,OAK)
    m.quad(WOOD,[(14.279785,2.013184,8.682),(14.279785,2.013184,10.318),
                 (14.470215,2.013184,10.720215),(14.470215,2.013184,8.279785)],
           [(0,1),(0,0),(1,0),(1,1)],OAK)


def finish(m,v,g):
    aft(m)
    for s in (-1,1):
        edges=hull_edges(v,g[1],s)
        for L,R in zip(edges,edges[1:]):
            inner(m,L,R,s)
        # The old planks end 72 mm shy of the transom at station 16.65.
        # A timber sill follows the turn, joining the vertical lining to
        # the horizontal boards without a coplanar overlap.
        for L,R in zip(edges[1:3],edges[2:4]):
            def sill(p,d):
                return (p[0],2.015,p[2]-s*d)
            pts=[sill(L,.164),sill(L,-.016),sill(R,-.016),sill(R,.164)]
            m.quad(WOOD,pts[::s],[(0,1),(0,0),(1,0),(1,1)],OAK)
    for x,z in STATIONS:
        lamp(m,x,z)


def fitted(data):
    if hashlib.sha256(data).hexdigest()!=STOCK:
        raise ValueError("Re-survey the Crane deck before replacing the lining")
    attrs,faces=world.smdl(data)
    v=attrs[0]
    groups=[[g] for g in faces]
    # The four old post, strap, paper and cap boxes only. Keep cabin paper
    # and metalwork, and never weld, simplify or move the handrail mesh.
    for mat in (INK,BRASS,PAPER,8):
        tris=v[faces[mat]]
        keep=np.ones(len(tris),dtype=bool)
        for x,z in CASKETS:
            here=((np.abs(tris[:,:,0]-x)<.23)&(np.abs(tris[:,:,2]-z)<.21)&
                  (tris[:,:,1]>1.90)&(tris[:,:,1]<3.38)).all(axis=1)
            if here.sum()!=12:
                raise ValueError("Unexpected lantern shape")
            keep&=~here
        groups[mat]=[faces[mat][keep]]
    # Build proper reverse faces, including the small cream fillet under
    # the rounded cap. Preserve its UVs and invert its per-vertex normals.
    channels={k:[a] for k,a in attrs.items()}
    off=len(v)
    for mat in (1,4):
        outer=faces[mat]
        ids,indices=np.unique(outer,return_inverse=True)
        for k,src in attrs.items():
            channels[k].append(-src[ids] if k==1 else src[ids])
        groups[mat].append(indices.reshape(-1,3)[:,::-1]+off)
        off+=len(ids)
    m=Mesh()
    finish(m,v,faces)
    for mat,(pos,norm,uv,col,idx,count) in m.parts.items():
        colors=np.column_stack((np.rint(np.concatenate(col))/255.,np.ones(count)))
        for k,a in ((0,np.concatenate(pos)),(1,np.concatenate(norm)),(2,colors),(4,np.concatenate(uv))):
            channels[k].append(a)
        groups[mat].append(np.concatenate(idx)+off)
        off+=count
    cells=[np.concatenate(f) for f in groups]
    used,remap=np.unique(np.concatenate(cells),return_inverse=True)
    groups=np.split(remap.reshape(-1,3),np.cumsum([len(g) for g in cells[:-1]]))
    return basic_mesh({k:np.concatenate(a)[used] for k,a in channels.items()},groups)


def files(read):
    pm=read(HULL+".pm")
    out=pm.replace((HULL+".mdl").encode(),(FITTED+".mdl").encode())
    if out.count((FITTED+".mdl").encode())!=1:
        raise ValueError("Check hull descriptor")
    return {HULL+".pm":out,FITTED+".mdl":fitted(read(HULL+".mdl"))}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply",action="store_true")
    args=parser.parse_args()
    for name,data in files(lambda n:world.read(world.KIT+n)).items():
        dst=ENV/name
        if dst.exists() and dst.read_bytes()==data:
            continue
        if not args.apply:
            raise SystemExit("Rebuild "+name)
        with dst.with_suffix(".hull.tmp").open("xb") as output:
            output.write(data)
        dst.with_suffix(".hull.tmp").replace(dst)
