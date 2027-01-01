"""Veiled mourners, matching Shigeru's papers and the two contrasting mud clues."""
from math import cos, sin, pi, exp
from pathlib import Path
import sys

import numpy as np
import human_fit as h
from borders.mesh import Mesh
from broken_shrine_assets import orb,reach
from borrowed_body_assets import bank
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix,quaternion,matrix,smooth
from island_find_assets import stroke
from kitsuki_hands import X,Y,Z
from river_charge_assets import art
from root_walk import legs
from wall_rites_assets import box
import shrine_vigil_assets as vigil

BANK="native_environment/discovery_steps"
PAPER=(240,225,193)
GILT=(151,102,45)
PLUM=(77,41,96)
INK=(39,32,57)
STONE=(77,74,81)
WET=(121,119,124)
CLAY=(139,62,38)


def shroud():
    # Long axis west to east along one tread. Keep the silhouette clothed
    # and the face covered, even at the low reverse angle from the steps.
    g=Mesh()
    corners=[(-.729,.011,.022),(-.68,.042,.092),(-.63,.042,.108),
             (-.575,.038,.088),(-.507,.066,.15),(-.369,.077,.167),
             (-.245,.089,.176),(-.191,.092,.209),(-.09,.092,.218),
             (.017,.112,.23),(.094,.129,.203),(.241,.131,.209),
             (.337,.131,.231),(.432,.113,.22),(.468,.089,.191),
             (.555,.095,.192),(.628,.105,.177),(.689,.074,.143),(.733,.02,.055)]
    def body(t,j):
        x,y,z=corners[t]
        a=j*pi/18.
        folds=1.+(.026*sin(8*a+.41*t)+.019*cos(11*a-.29*t))
        return (x,max(.001,y+cos(a)*y*folds),z*sin(a)*folds)
    for t in range(len(corners)-1):
        for j in range(36):
            c=PLUM if t>8 else (117,94,128)
            if t in (1,11) or j in (8,27):c=GILT
            if t==10:c=(71,42,93)
            g.quad("ink",[body(t,j),body(t,j+1),body(t+1,j+1),body(t+1,j)],col=c)
    # A silk veil draped over the head, gathered at the neck and fanning
    # out onto the stone. The scalloped edge falls to the tread on three sides.
    def silk(i,j):
        u=i/22.
        v=j/17.-1.
        x=.284+.551*u+.023*v+.009*sin(v*11+2*u)
        z=(.241+.041*sin(pi*u))*v
        h=.259+.042*exp(-((x-.565)/.098)**2)
        h-=.034*exp(-((x-.458)/.072)**2)
        h+=.021*sin(14*v+7*u)+.009*sin(23*v-2*u)
        y=.003+h*(1.-smooth(abs(v),.28,1.))**.70*(1.-smooth(x,.558,.789))**.71
        return (x,y,z)
    for i in range(22):
        for j in range(34):
            c=(172,174,178) if i>0 else (143,144,146)
            g.quad("ink",[silk(i,j),silk(i,j+1),silk(i+1,j+1),silk(i+1,j)],col=c)
    for s in (-1,1):
        # The outer sleeves are folded across the obi.
        orb(g,.147,.195,.121*s,.158,.055,.073,PLUM,tilt=.061*s)
        stroke(g,[(x,.247-.56*(x-.135)**2,.116*s) for x in np.linspace(.064,.223,9)],.004,GILT)
    return g


def papers():
    # Desk-height insert only. No room transfer or interaction with the evidence.
    g=Mesh()
    wood=(91,43,26)
    box(g,0.,-.081,0.,2.18,.081,1.52,wood)
    for n in range(-5,6):
        box(g,0.,0.,n*.131,2.175,.006,.129,(113+n,56+n,36))
    for i in range(3):
        box(g,-.021,.006+i*.003,-.023+i*.019,.342,.003,.21,PAPER)
    for col in range(12):
        x=-.152+.019*col
        for k in range(8 if col<9 else 5):
            z=.095-.022*k
            stroke(g,[(x,.015,z),(x+.007,.015,z+.002),(x+.003,.015,z-.005),
                      (x+.002,.015,z-.012)],.0013,INK)
            if (col+4*k)%5>=2:
                stroke(g,[(x-.003,.015,z-.005),(x+.008,.015,z-.007)],.0011,INK)
    vermilion=(165,43,29)
    x,z=.107,-.045
    stroke(g,[(x+u,.015,z+v) for u,v in ((0,0),(.03,0),(.03,.04),(0,.04),(0,0))],.0025,vermilion)
    for i in range(3):stroke(g,[(x+.008+.008*i,.015,z+.009),(x+.008+.008*i,.015,z+.029)],.0017,vermilion)
    for n in range(3):
        x=.184+.071*n
        stroke(g,[(x,.036,-.159),(x,.036,.182)],.011,INK)
        stroke(g,[(x,.036,-.124),(x,.036,.149)],.029,PAPER)
        for z in [-.117,.137]:stroke(g,[(x,.036,z),(x,.036,z+.008)],.03,GILT)
        stroke(g,[(x,.036,-.005),(x,.036,.01)],.031,vermilion)
        for side in (-1,1):
            stroke(g,[(x,.067,0.),(x+.018*side,.078,.009),(x+.017*side,.073,-.006),(x,.067,0.)],.0028,vermilion)
    return g

SCOUT=.01125*np.array(h.table("native_chara/roster.json")["trav_natsuko"]["proportions"])*[1.075,1.,1.075]
ROUTE=list(reversed(vigil.LAND))
# The longer toe box must seat farther back on the penultimate riser.
ROUTE[7]=(12.891,5.7666)
ROUTE[8]=(13.17,5.8631)
ROUTE[10]=(13.803,6.1147)
FRAMES=13
Y0=ROUTE[0][1]


def foot(t,s):
    j=2*int(np.floor((t-(s>0))/2.))+int(s>0)
    a,b=ROUTE[max(j,0)],ROUTE[min(j+2,12)]
    u=smooth(t-j,1.,2.)
    z=a[0]+(b[0]-a[0])*u
    y=a[1]+(b[1]-a[1])*smooth(u,0.,.061 if j==9 else .126 if j in (6,10) else .219)+.12*sin(pi*u)
    return np.array([z-9.65,y-Y0,s*.073])


def climb(f):
    # Independent planted feet on the same flight that Kage uses later.
    t=f/FRAMES
    parts,named=rig()
    feet=[foot(t,s) for s in (-1,1)]
    hip=(feet[0]+feet[1])*.5+[.062+.037*sin(pi*t)**2,.763,.015*sin(pi*t)]
    for j,p in enumerate(feet):
        dx,dy,dz=(p-hip)/SCOUT
        reach_x=51.28**2-dx**2-(dz-(2*j-1)*5.6)**2
        hip[1]=min(hip[1],p[1]+SCOUT[1]*(5.81+max(.0,reach_x)**.5))
    out,world,keys={},{},[]
    for b in parts:
        n=b["name"]
        k=dict(b["keys"][2186])
        parent=world.get(b["parent"],np.eye(4))
        s=1 if n.endswith("F") else -1
        if n=="pelvis":k["p"]=hip/SCOUT
        if n.startswith("thigh"):
            ankle=feet[int(s>0)]/SCOUT+Y*5.852
            legs(b,named,(local_matrix(k)@parent)[3,:3],ankle,out,s,0.)
        if n in ("head","spine"):
            a=(.139 if n=="head" else -.216)*(1.-smooth(t,10.,12.))
            k["q"]=quaternion(local_matrix(k)[:3,:3]@matrix(Z,a))
        if n.startswith("upper"):
            swing=(feet[0]-feet[1])[0]*.29*s
            hand=hip+np.array([.175+swing,.161+swing*.31,.211*s])
            reach(b,named,(local_matrix(k)@parent)[3,:3],hand/SCOUT,out,np.array([-.86,-.26,.14*s]))
        if n in out:
            k["q"]=quaternion(out[n][:3,:3]@parent[:3,:3].T/k["s"][0])
        world[b["id"]]=local_matrix(k)@parent
        keys.append(k)
    keys[0]["p"]=np.asarray(keys[0]["p"])-np.array([4.7,vigil.HEIGHT-Y0,0.])*(t/12.)/SCOUT
    return keys

# Worn thresholds fill the clay band between the two original flights.
# Their upper lips sit underneath the planted soles from both motions.
TREADS=((12.744,12.82,5.668),(12.82,13.099,5.766),
        (13.099,13.139,5.823),(13.139,13.34,5.863),
        (13.34,13.374,5.896),(13.374,13.49,5.944))


def steps():
    g=Mesh()
    for i,(z0,z1,h0) in enumerate(TREADS):
        for j in range(6):
            a=30.842+.661*j
            y=h0-vigil.HEIGHT
            c=[(61,68,87),(64,71,91),(67,76,93)][(i+j)%3]
            box(g,a-32.827+.331,y-.274,(z0+z1)*.5-14.35,.661,.274,z1-z0,c)
            # Narrow worn bevels around the heel prints. Keep the two
            # depressions under his heels in the adjoining presentation.
            if i in (1,3):
                lo,hi=(31.993,32.128) if i==1 else (31.855,32.02)
                for left,right in ((a,min(a+.661,lo)),(max(hi,a),a+.661)):
                    if right<=left:continue
                    dz,dy=(.055,.033) if i==1 else (.055,.023)
                    box(g,(left+right)*.5-32.827,y-.09,z1-.5*dz-14.35,right-left,.09+dy,dz,c)
            for p in range(6):
                x=a+(p+.51)*.111
                xr=x+.048*cos(15.21*p)
                z=z0+.37*(z1-z0)+.015*sin(51.04*x)
                stroke(g,[(x-32.827,y,z-14.35),(xr-32.827,y,z-14.35+.005)],.0008,(57,59,71))
            stroke(g,[(a-32.827,y-.008,z0-14.35),(a-32.166,y-.008,z0-14.35)],.003,(88,86,104))
    return g

MIC=.01125*np.array(h.table("native_chara/roster.json")["side_michio"]["proportions"])


def brush(f):
    from kitsuki_hands import orientation
    # Two short strokes against the knees while he straightens his robe.
    parts,named=rig()
    a=smooth(f,0.,21.)*(1.-smooth(f,55.,85.))
    u=smooth(f,20.,39.)-smooth(f,46.,67.)
    out,world,keys={},{},[]
    for b,key in zip(parts,vigil.kneel(0),strict=True):
        n=b["name"]
        parent=world.get(b["parent"],np.eye(4))
        s=1 if n.endswith("F") else -1
        if n in ("spine","neck","head"):
            bend=(-1.268 if n=="spine" else .213 if n=="neck" else .321)*a
            key["q"]=quaternion((local_matrix(key)@parent)[:3,:3]@matrix(Z,bend)@parent[:3,:3].T/key["s"][0])
        if n.startswith("upper"):
            x=np.interp(u,[0.,.18,.32,.55,.8,1.],([.181,.170,.169,.170,.170,.172] if s<0 else [.178,.176,.175,.178,.180,.180]))
            # Compensate for the irregular embroidered fold on each side.
            offsets=([0,0,0,-.9,-2,-2.9,-2.2,-1.1,-.7,.1,1.1,1.9,2.7,3.1,3.,1.6,.4,0.,0.,0.]
                     if s<0 else [-.8,-.8,-.7,-.4,1.,2.6,3.6,5.2,5.8,5.5,4.9,3.9,1.3,-1.,-1.6,-1.1,-.8,-.5,-.3,-.2])
            x+=np.interp(u,[smooth(j,0.,19.) for j in range(20)],offsets)*.001
            wrist=np.array([x,.509-.046*u,s*(.068+.052*u)])
            reach(b,named,(local_matrix(key)@parent)[3,:3],wrist/MIC,out,np.array([-.93,.08,.51*s]))
        if n.startswith("hand"):
            hand=np.eye(4)
            hand[:3,:3]=h.bind()[n][:3,:3]@orientation([-.135,-1.,.134*s],X*s)
            out[n]=hand
        if n in out:
            goal=quaternion(out[n][:3,:3]@parent[:3,:3].T/key["s"][0])
            q=np.asarray(key["q"])
            q=q*(1.-a)+a*(goal if q@goal>0. else -goal)
            key["q"]=q/np.linalg.norm(q)
        world[b["id"]]=local_matrix(key)@parent
        keys.append(key)
    return keys


def cloth_front(body,coords):
    # Cast out from the front-facing silk at the sampled height and width.
    tris=coords[np.concatenate(body.faces).astype(int).reshape(-1,3)]
    tris=tris[tris[:,:,0].max(axis=1)>.018]
    a=tris[:,0]
    b=tris[:,1]-a
    c=tris[:,2]-a
    denom=b[:,1]*c[:,2]-b[:,2]*c[:,1]
    denom[abs(denom)<1.e-12]=np.nan
    bins={}
    for i,(y,z) in enumerate(a[:,1:]):
        yy,zz=tris[i,:,1],tris[i,:,2]
        for k in range(int(np.floor(yy.min()*35)),int(np.floor(yy.max()*35))+1):
            for j in range(int(np.floor(zz.min()*35)),int(np.floor(zz.max()*35))+1):
                bins.setdefault((k,j),[]).append(i)
    cached={k:(a[t],b[t],c[t],denom[t]) for k,t in bins.items()}
    def surface(y,z):
        key=(int(np.floor(y*35)),int(np.floor(z*35)))
        if key not in cached:return 0.
        a,b,c,denom=cached[key]
        d=y-a[:,1]
        e=z-a[:,2]
        u=(d*c[:,2]-e*c[:,1])/denom
        v=(e*b[:,1]-d*b[:,2])/denom
        mask=(u>=0.)&(v>=0.)&(u+v<=1.)
        return np.max(a[mask,0]+u[mask]*b[mask,0]+v[mask]*c[mask,0],initial=0.)
    return surface

def stain(actor,patches):
    # Conform the evidence to the rendered costume at its real idle pose.
    g=Mesh()
    model=h.mesh(h.game_person(actor)[1]["path"])[0]
    scale=.01125*np.array(h.table("native_chara/roster.json")[actor]["proportions"])
    surf=cloth_front(model,h.skin(model.points,model.weights(),model.bones,h.frame(vigil.BANK,374))*scale)
    for i,(y,z,dy,dz,c) in enumerate(patches):
        points=[]
        tri=[]
        for a in range(28):
            angle=pi*a/14.
            bump=1.+.15*sin(7*angle+i)+.10*cos(4*angle-i)
            for j in range(8):
                vv=y+dy*cos(angle)*j/7*bump+(.049 if actor=="side_kuhime" else 0.)
                ww=z+dz*sin(angle)*j/7*bump
                x=surf(vv,ww)
                if x==0.:raise ValueError((actor,vv,ww))
                points.append((x+.00076+.000135*i,vv,ww))
                if j:
                    k=a*8+j
                    p=((a+1)%28)*8+j
                    tri.append((k-1,k,p))
                    if j>1:tri.append((k-1,p,p-1))
        g.tris("ink",points,tri,[(0.,0.)]*len(points),col=c)
    return g


def collar():
    return stain("side_mutsuye",[(1.003,-.062,.041,.033,(43,17,13)),
        (1.016,-.058,.027,.031,(17,8,12)),(.993,-.039,.024,.019,(13,9,10)),
        (.968,-.034,.026,.007,(23,8,11)),(.938,-.032,.008,.006,(43,18,17)),
        (1.05,-.069,.007,.006,(25,11,12)),(.986,-.101,.008,.006,(39,17,13))])


def hem():
    return stain("side_kuhime",[(.066,.039,.044,.097,STONE),
        (.096,-.047,.03,.057,STONE),(.132,-.067,.029,.029,WET),
        (.067,.083,.015,.021,WET),(.049,.011,.017,.04,(85,85,91)),
        (.089,.112,.018,.009,(188,179,173)),(.135,.057,.009,.008,WET),
        (.162,-.011,.013,.006,STONE),(.123,.097,.004,.005,WET)])



def clay():
    g=Mesh()
    # A low streak rubbed into the stone, with the clay crumbling at its edges.
    for n in range(18):
        x=.204*sin(19.03*n)
        z=.04*sin(5.53*n)+x*.089
        radius=.035+.017*cos(1.323*n)
        center=(x,.0052+.001*sin(n*8),z)
        def edge(j):
            a=j*pi/7.
            r=radius*(1.+.259*cos(5*a+.052*n))*(.24 if n>9 else 1.)
            return (x+1.637*r*sin(a),.001,z+r*cos(a))
        for j in range(14):
            tint=[(98,30,18),(93,29,18),(87,24,14),(104,34,17)][(n+3*j)%4]
            g.tris("ink",[center,edge(j),edge(j+1)],[(0,1,2)],[(0.,0.),(0.,1.),(1.,1.)],col=tint)
    for n in range(43):
        orb(g,.22*cos(n*19.3),.004,.059*sin(n*13.27),.006,.003,.004,(107,44,22),sides=6,rings=3)
    return g

def folded():
    # Still before the ring. One palm closes over the other at her sash.
    scale=.01125*np.array(h.table("native_chara/roster.json")["side_mutsuye"]["proportions"])
    from kitsuki_hands import orientation
    out,world,keys={},{},[]
    parts,named=rig()
    for b,key in zip(parts,vigil.kneel(0),strict=True):
        n=b["name"]
        parent=world.get(b["parent"],np.eye(4))
        s=1 if n.endswith("F") else -1
        if n.startswith("upper"):
            wrist=np.array([.179+s*.016,.747-.012*s,.058*s])
            reach(b,named,(local_matrix(key)@parent)[3,:3],wrist/scale,out,np.array([-.6,-.83,.25*s]))
        if n.startswith("hand"):
            value=np.eye(4)
            value[:3,:3]=h.bind()[n][:3,:3]@orientation([.04,-.283,-s],X*s)
            out[n]=value
        if n in out:
            key["q"]=quaternion(out[n][:3,:3]@parent[:3,:3].T/key["s"][0])
        world[b["id"]]=local_matrix(key)@parent
        keys.append(key)
    return keys
def frames():
    for f in range(157):yield climb(f)
    for f in range(86):yield brush(f)
    yield folded()


def build(folder):
    folder.mkdir(exist_ok=True,parents=True)
    for fn in (shroud,papers,clay,hem,collar,steps):
        art(folder,"discovery_"+fn.__name__,fn())
    (folder/"discovery_steps.mot").write_bytes(bank(rig()[0],frames()))


if __name__=="__main__":build(Path(sys.argv[1]))
