"""Rebuild Shiro Izumida from the original half-metre collision plan.

Run python -B tools/field_izumida.py. No changes to the map, lighting, event
pages or walkable cells. Wall normals point into the playable hall.
"""
from collections import defaultdict
from math import cos, sin, hypot, pi
import numpy as np
from field_furniture import (ENV, TEXTURE, Mesh, box, bar, encode, BLACK, PALE,
                             BRASS, CHESTNUT, BRONZE, RED, LACQUER)
from field_joinery import BOARD
from field_reception import turn

TEXTURE.update(floor='castle_rs1_imperial_floor.png', shoji='castle_rs1_imperial_plaster.png',
               rail='castle_rs1_imperial_wood.png', roof='bdr_roof_hiruma.png')
ASH=(48,42,39)
GILT=(173,122,57)
SOOT=(32,24,22)


# Keep the full swing of both hinged coffer lids clear on the rear corners.
CLEARANCE={'M334':((28.,11.5,1.08),), 'M335':((37.,13.,1.08),(41.,14.,.42))}


def outline(walk,fixtures=()):
    """Trace the edge once. Eliminate internal faces before fitting timber."""
    edges=defaultdict(list)
    for z,x in zip(*np.nonzero(walk)):
        for dx,dz,a,b in [(0,-1,(x,z),(x+1,z)),(1,0,(x+1,z),(x+1,z+1)),
                          (0,1,(x+1,z+1),(x,z+1)),(-1,0,(x,z+1),(x,z))]:
            if not (0<=z+dz<walk.shape[0] and 0<=x+dx<walk.shape[1] and walk[z+dz,x+dx]):
                edges[a].append(b)
    while edges:
        p=min(edges)
        line=[p]
        while True:
            q=edges[p].pop()
            if not edges[p]:del edges[p]
            if q==line[0]:break
            line.append(q)
            p=q
        raw=np.array(line,dtype=float)*.5
        # A single rounded quarter-cell corner removes staircase highlights.
        smooth=.50*raw+.25*np.roll(raw,1,0)+.25*np.roll(raw,-1,0)
        active=[0]
        def fit(i,j):
            segment=smooth[np.arange(i,j+1)%len(smooth)]
            t=segment[-1]-segment[0]
            rel=segment-segment[0]
            err=np.linalg.norm(rel-np.outer(np.clip(rel@t/max(t@t,.0001),0.,1.),t),axis=1)
            k=int(np.argmax(err))
            if err[k]>.099 and 0<k<j-i:
                fit(i,i+k)
                fit(i+k,j)
            else:
                active.append(j)
        fit(0,len(raw))
        curve=smooth[active[:-1]]
        # Fit a supporting chord to each turn before adding framing. Keep
        # a full character footprint at every original walkable tile centre.
        centres=np.argwhere(walk)[:,::-1]*.5+.25
        radii=np.full(len(centres),.239)
        if fixtures:
            centres=np.vstack([centres,np.asarray(fixtures)[:,:2]])
            radii=np.r_[radii,np.asarray(fixtures)[:,2]]
        for _ in range(8):
            for i in range(len(curve)):
                j=(i+1)%len(curve)
                a,b=curve[i],curve[j]
                tangent=b-a
                t=np.clip((centres-a)@tangent/(tangent@tangent),0.,1.)
                near=centres-a-np.outer(t,tangent)
                dist=np.linalg.norm(near,axis=1)
                k=int(np.argmin(dist-radii))
                if dist[k]<radii[k]-.002:
                    shift=near[k]*(radii[k]/dist[k]-1)
                    curve[i]-=shift
                    curve[j]-=shift
        yield raw,curve


def backing(m,curve):
    """A close-fitting subfloor under the angled cuts, including the chest recess."""
    depths=np.unique(curve[:,1])
    edge=list(zip(curve,np.roll(curve,-1,0)))
    for z0,z1 in zip(depths,depths[1:]):
        if round(z0*128)==round(z1*128):continue
        mid=(z0+z1)*.5
        crosses=[]
        for a,b in edge:
            if min(a[1],b[1])<mid<max(a[1],b[1]):
                slope=(b[0]-a[0])/(b[1]-a[1])
                crosses.append((a[0]+(z0-a[1])*slope,a[0]+(z1-a[1])*slope))
        crosses.sort(key=sum)
        assert len(crosses)%2==0
        for left,right in zip(crosses[::2],crosses[1::2]):
            poly=[(left[0],z0),(left[1],z1),(right[1],z1),(right[0],z0)]
            tri=[]
            if right[1]-left[1]>.007:tri.append((0,1,2))
            if right[0]-left[0]>.007:tri.append((0,2,3))
            if tri:m.tris('floor',[(x,1.478,z) for x,z in poly],tri,np.array(poly)/2.45,(190,173,155))


def walls(m,raw,curve,mid):
    tang=np.roll(curve,-1,0)-curve
    length=np.linalg.norm(tang,axis=1)
    normals=np.column_stack((-tang[:,1],tang[:,0]))/length[:,None]
    mitre=normals+np.roll(normals,1,0)
    mitre/=np.maximum(.78,(mitre*normals).sum(1))[:,None]
    # Cut away walls between the front camera and the playable floor.
    heights=[]
    for q in curve:
        i=int(np.argmin(np.linalg.norm(q-raw,axis=1)))
        dx=raw[(i+4)%len(raw),0]-raw[i-4,0]
        heights.append(1.5+1.98-1.19*max(0.,min(1.,(dx+.27)/1.64)))
    for i,L in enumerate(length):
        j=(i+1)%len(curve)
        a,b=curve[i],curve[j]
        c=(a+b)/2
        if min(a[0],b[0])>65.49:continue
        if c[0]<14.74 and abs(c[1]-(11. if mid=='M334' else 10.))<.91:continue
        niche=mid=='M335' and 44.7<c[0]<45.62 and 8.5<c[1]<9.3
        if niche:continue
        def point(k,d,y):
            coord=curve[k]-mitre[k]*d
            return (coord[0],y,coord[1])
        def band(lo,hi,depth,color,mat='ink',relative=False):
            ya,yb=heights[i],heights[j]
            lowa,lowb=(ya+lo,yb+lo)if relative else (lo,lo)
            higha,highb=ya+hi,yb+hi
            if hi>0 and not relative:higha=highb=hi
            verts=[point(i,depth,lowa),point(j,depth,lowb),point(j,depth,highb),point(i,depth,higha)]
            m.quad(mat,verts,[(0,1),(L*.72,1),(L*.72,0),(0,0)],color)
        band(1.32,1.865,.015,(156,123,104),'floor')
        band(1.544,1.625,-.002,BLACK)
        band(1.783,1.868,0,LACQUER)
        band(1.85,1.876,-.004,GILT)
        band(1.866,-.103,.018,(226,207,189),'shoji')
        # Transom lattice, tenoned into the upper rails of the taller panels.
        if min(heights[i],heights[j])>3.155 and L>.77:
            band(-.518,-.472,.002,LACQUER,'ink',True)
            band(-.471,-.453,.001,GILT,'ink',True)
            band(-.454,-.135,.009,(247,220,155),'shoji',True)
            count=int(np.ceil(L/.229))
            for k in range(1,count):
                t=k/count
                x,z=(1.-t)*a+t*b
                y=heights[i]*(1.-t)+heights[j]*t
                box(m,x,y-.488,z,.031,.363,.031,LACQUER)
            band(-.315,-.298,-.002,CHESTNUT,'ink',True)
            band(1.979,2.012,.001,CHESTNUT)
            band(2.012,2.025,0.,BRONZE)
        band(-.14,-.036,.0,(205,162,133),'rail',True)
        band(-.046,-.021,-.009,GILT,'ink',True)
        band(-.028,.02,-.012,BLACK,'ink',True)
        def cap(front,back,h0,h1,tint,mat):
            m.quad(mat,[point(i,front,heights[i]+h0),point(j,front,heights[j]+h0),
                        point(j,back,heights[j]+h1),point(i,back,heights[i]+h1)],
                   [(0,0),(L,0),(L,1),(0,1)],tint)
        cap(-.012,.123,.02,.071,(151,86,58),'ink')
        cap(.123,.374,.071,-.041,(90,96,129),'stone')
        m.quad('rail',[point(j,.374,1.34),point(i,.374,1.34),
                       point(i,.374,heights[i]-.041),point(j,.374,heights[j]-.041)],
               col=(131,118,101))
        # Posts relieve long spans without cluttering the carved corners.
        step=max(1,int(np.ceil(L/1.46)))
        for r in range(step):
            t=r/step
            x,z=(a-mitre[i]*.033)*(1.-t)+(b-mitre[j]*.033)*t
            y=heights[i]*(1.-t)+heights[j]*t
            box(m,x,1.39,z,.116,y-1.374,.116,(189,151,124),'rail')
            box(m,x,1.49,z,.139,.139,.139,BLACK)
            if y>2.79:
                box(m,x,y-.18,z,.135,.041,.135,BRONZE)
                box(m,x,1.812,z,.128,.076,.128,BLACK)
                box(m,x,1.887,z,.134,.036,.134,GILT)


def floors(m,spec):
    # The unplayed area beyond the cutaway is in deep shade.
    m.box('stone',0.,spec.w*.5,0.,1.33,0.,spec.d*.5,s=3.,
          col=(58,61,77),faces='t')
    for z,row in enumerate(spec.hgt==2):
        cuts=np.flatnonzero(np.diff(np.r_[False,row,False]))
        for left,right in cuts.reshape(-1,2):
            x0,x1=left*.5-.31,right*.5+.31
            z0=z*.5

            y=1.50
            # Grain follows the hall, with each run bounded by the real walls.
            m.box('floor',x0,x1,1.34,y,z0,z0+.5,s=2.45,
                  col=(238,232,223) if z%2 else (246,241,227),faces='t')
            m.box('ink',x0,x1,y-.016,y+.009,z0,z0+.014,col=(71,44,36),faces='t')
            # Finishing boards reach just underneath the rounded end walls.
            for dz in (-1,1):
                k=z+dz
                missing=~(spec.hgt[k,left:right]==2)
                runs=np.flatnonzero(np.diff(np.r_[False,missing,False]))
                for i,j in runs.reshape(-1,2):
                    zz=z0+(.5 if dz>0 else -.30)
                    m.box('floor',(left+i)*.5-.24,(left+j)*.5+.24,1.34,1.49,zz,zz+.3,s=1.7,
                          col=(193,176,152),faces='t')
    if spec.mid=='M334':
        for side in (-1,1):
            z=9.+side*.826
            box(m,57.95,1.494,z,15.79,.026,.083,BLACK)
            box(m,57.95,1.508,z+side*.042,15.79,.019,.025,GILT)


def gate(m,x,z):
    """A recessed doorway at the existing west-facing transfer."""
    box(m,x-.356,1.294,z,1.381,.20,2.16,(229,215,191),'floor')
    box(m,x-.98,1.38,z,.128,2.13,2.222,(18,16,21))
    for sign in (-1,1):
        xx=x-.09
        zz=z+sign*.954
        box(m,x-.46,1.396,zz,.99,2.019,.201,(171,142,124),'rail')
        box(m,xx,1.407,zz,.219,2.135,.192,LACQUER)
        for y in (1.5,1.753,3.199):
            box(m,xx,y,zz,.243,.046,.224,BRONZE)
        bar(m,(x+.022,2.366,zz),(x+.206,2.365,zz),.024,BLACK,6)
        bar(m,(x+.17,2.27,zz),(x+.17,2.363,zz),.011,BLACK,5)
        turn(m,x+.17,zz,[(1.927,.078,BLACK),(1.957,.122,BRASS),(2.061,.144,PALE),
                           (2.229,.117,PALE),(2.267,.081,BRASS)],10)
    box(m,x-.213,3.387,z,.831,.194,2.295,(224,188,138),'rail')
    box(m,x-.234,3.583,z,1.033,.109,2.528,ASH)
    for i in range(-7,8):
        dz=.162*i
        bar(m,(x-.771,3.715,z+dz),(x+.306,3.715,z+dz),.061,(66,64,68),6)
    for j in range(4):
        box(m,x+.04+j*.109,1.502,z,.058,.015,1.545,LACQUER)


def east_gate(m):
    # The horizontal road meets the broad edge relay at x=65, z=9.
    for s in (-1,1):
        z=9.+s*.952
        box(m,65.,1.4,z,.203,2.27,.194,LACQUER)
        for y in (1.49,1.782,3.247):
            box(m,65.,y,z,.24,.058,.217,BRONZE)
        for x in (64.74,65.26):
            box(m,x,3.348,z,.14,.253,.183,(188,142,105),'rail')
    box(m,65.,3.421,9.,.966,.235,2.32,BLACK)
    box(m,65.,3.658,9.,1.115,.057,2.562,ASH)
    for i in range(-7,8):
        z=9.+.164*i
        bar(m,(64.418,3.752,z),(65.582,3.752,z),.067,(57,67,81),7)
    for d in (-1,1):
        box(m,65.+d*.32,1.503,9.,.079,.024,1.66,LACQUER)


def burned_map(m):
    """Charred coast and the three landing arrows in the scorched floor."""
    path=[(24.25,8.25),(25.32,9.47),(26.48,10.22),(27.11,11.23),(28.25,12.25),
          (29.39,12.19),(30.61,11.65),(32.02,11.72),(33.25,11.25),(34.06,10.64),
          (34.68,9.5),(35.42,9.12),(36.25,8.25)]
    def stripe(a,b,w,h,c):
        dx,dz=b[0]-a[0],b[1]-a[1]
        u,v=-w*dz/hypot(dx,dz),w*dx/hypot(dx,dz)
        m.quad('ink',[(a[0]-u,h,a[1]-v),(a[0]+u,h,a[1]+v),
                      (b[0]+u,h,b[1]+v),(b[0]-u,h,b[1]-v)],col=c)
    # Ragged dark scorch, including small irregular char flakes.
    for j,(a,b) in enumerate(zip(path,path[1:])):
        for n in range(17):
            u=(n+.43)/17
            x,z=a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u
            rr=(.09+.073*sin(5.33*n+3.1*j))
            for d in (-1,1):
                sx,sz=x+rr*cos(n*2.51),z+d*(.191+rr*.52)
                stripe((sx,sz),(sx+rr*.9,sz+.013),.006+rr*.129,1.519,(62,39,28))
    for c,w,y in [((76,46,30),.197,1.518),(SOOT,.073,1.529),((146,72,37),.021,1.537)]:
        for a,b in zip(path,path[1:]):
            stripe(a,b,w,y,c)
    for x,z in [(26.75,10.25),(31.25,10.25),(34.75,9.25)]:
        for c,w,y in [(SOOT,.106,1.551),((216,139,65),.029,1.564)]:
            end=(x-.206,z+.514)
            for base in [(x+.134,z-.551),(x-.33,z+.19),(x+.108,z+.302)]:
                stripe(base,end,w,y,c)


def barrel(m,x,y,z):
    turn(m,x,z,[(y,.247,BLACK),(y+.047,.262,ASH),(y+.291,.298,BLACK),
                (y+.549,.265,ASH),(y+.604,.25,BLACK)],12)
    for k in range(12):
        a=pi*k/6
        for l,h in ((.045,.295),(.547,.295)):
            bar(m,(x+.263*cos(a),y+l,z+.263*sin(a)),
                (x+.299*cos(a),y+h,z+.299*sin(a)),.008,(101,68,53),4)
    for h,r in [(.067,.28),(.243,.303),(.496,.286)]:
        bar(m,(x,y+h,z),(x,y+h+.035,z),r,BRONZE,12)


def store(room):
    m=Mesh()
    # Recess the entire powder rack behind the far wall at the clue.
    box(m,44.,1.35,5.115,2.62,.144,.90,(188,157,112),'floor')
    box(m,44.,1.43,4.744,2.62,1.953,.104,(151,145,141),'rail')
    for s in (-1,1):
        box(m,44.+s*1.146,1.41,5.108,.276,2.017,.86,LACQUER)
    box(m,44.,3.333,5.119,2.69,.17,1.005,BLACK)
    for i in range(3):
        for j in range(3):
            x,z,y=43.36+.624*i,5.169,1.491+.61*j
            if (i,j)!=(1,2):
                barrel(m,x,y,z)

    tangent=np.array((2.375,0.,-1.125))
    tangent/=np.linalg.norm(tangent)
    R=np.array([tangent,(0.,1.,0.),(tangent[2],0.,-tangent[0])])
    for name,(ps,ns,uv,cs,tri,_) in m.parts.items():
        for p,n,u,c,t in zip(ps,ns,uv,cs,tri):
            pos=(p-[44.,0.,5.554])@R+[45.1875,0.,8.9375]
            room.tris(name,pos,t[:,::-1]-t.min(),u,c,n@R)


def ash_bowl(m,x,z):
    # Three smouldering braziers, lit by the existing M334 light pools.
    turn(m,x,z,[(1.49,.251,BLACK),(1.55,.196,ASH),(1.606,.112,BLACK),
                (1.68,.29,BRONZE),(1.72,.309,BLACK),(1.758,.307,BRONZE),
                (1.761,.272,SOOT)],14)
    for j in range(7):
        a=j*2*pi/7
        p=(x+.208*cos(a),1.79+.032*(j%3),z+.193*sin(a))
        q=(x-.16*cos(a),1.781,z-.175*sin(a))
        bar(m,p,q,.041,ASH if j%3 else (195,68,17),5)
        bar(m,p,(p[0],p[1]+.018,p[2]),.04,(251,126,34),6)
    for j in (-1,0,1):
        bar(m,(x+.056*j,1.859,z),(x+.086*j,1.941+.082*(1-abs(j)),z+.034),.033,(251,149,43),5)


def eaves():
    # Continuous rows of tiles replace the old stair-stepped plaster surround.
    m=Mesh()
    m.box('stone',-16.,82.,0.,1.34,-15.,43.,s=4.,col=(67,74,86),faces='t')
    for i in range(58):
        z=i-15.
        m.quad('roof',[(-16.,1.352,z),(-16.,1.417,z+1.),(82.,1.417,z+1.),(82.,1.352,z)],
               [(0,1),(0,0),(62,0),(62,1)],(98,99,115))
        box(m,33.,1.345,z,98.,.082,.062,(35,44,50))
    return m


def edge_files():
    b=encode('field_izumida_tiles',eaves())
    pm=b.pop('field_izumida_tiles.pm')
    for mid in ('M334','M335'):
        b['bdr_'+mid+'.pm']=pm
    return b


def assets(G):
    keg=Mesh()
    barrel(keg,0.,0.,0.)
    yield 'field_izumida_keg',keg
    for mid in ('M334','M335'):
        spec,_=G.make(mid)
        m,rim=Mesh(),Mesh()
        floors(m,spec)
        for raw,curve in outline(spec.hgt==2,CLEARANCE[mid]):
            backing(m,curve)
            walls(m,raw,curve,mid)
        if mid=='M334':
            gate(m,14.5,11.)
            east_gate(m)
            for x,z in [(26.25,8.25),(30.25,10.25),(38.25,13.25)]:
                ash_bowl(rim,x,z)
            box(m,73.,1.37,9.,15.,.129,2.,(196,177,156),'floor')
        else:
            gate(m,14.25,10.)
            burned_map(rim)
            store(m)
        yield mid.lower()+'_rs1_ground',m
        yield mid.lower()+'_rs1_ground_rim',rim


if __name__=='__main__':
    import gen_maps as generator
    files=edge_files()
    for name,mesh in assets(generator):
        files.update(encode(name,mesh))
    for name,b in files.items():
        (ENV/name).write_bytes(b)
