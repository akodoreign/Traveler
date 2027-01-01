"""The cut shackle, a kitchen servant's hands, and the strip of veil in the Hida pit."""
from math import sin,cos,pi
from pathlib import Path
import sys
import numpy as np

from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from donjon_trail_assets import IRON,EDGE,SHINE,RUST,link
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
import human_fit as h
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from river_charge_assets import art
from wall_rites_assets import rod,box

HANDS="native_environment/puppet_hands"
WAKE="native_environment/puppet_wake"
KNEE="native_environment/suitengu_kneel"
GIANT="native_foe/EP113"
WORKER=.013*np.array([1.035,1.,1.035])
SCOUT=.01125*np.array(h.table("native_chara/roster.json")["trav_natsuko"]["proportions"])*[1.075,1.,1.075]
INK=(46,36,68)
IRIS=(118,92,143)
SILK=(188,167,194)
GOLD=(231,185,97)


def iron_ring(g,o,u,v,r,colour,start=0.,end=2.*pi,steps=40):
    """Sweep a forged hoop in the plane of the two semi-axes."""
    o,u,v=(np.asarray(a) for a in (o,u,v))
    axis=np.cross(u,v)
    axis/=np.linalg.norm(axis)
    p,n,f=[],[],[]
    for i,t in enumerate(np.linspace(start,end,steps+1)):
        c=o+u*cos(t)+v*sin(t)
        b=np.cross(v*cos(t)-u*sin(t),axis)
        b/=np.linalg.norm(b)
        for j in range(12):
            a=j*pi/6
            ray=b*sin(a)+axis*cos(a)
            p.append(c+ray*r)
            n.append(ray)
            if i==steps:continue
            k=12*i+j
            l=12*i+(j+1)%12
            f.extend(((k,l+12,k+12),(k,l,l+12)))
    g.tris("ink",p,f,[(0.,0.)]*len(p),col=colour,nor=n)


def cuffs():
    g=Mesh()
    # Both arms use the same stationary standing bones. The left wrist
    # leans forward and needs a larger oval for the knuckles.
    for x,z,a,b in ((.665,-.313,.209,.205),(-.699,.025,.138,.181)):
        for h in (.512,.534,.556,.578,.6):
            iron_ring(g,(x,h,z),X*a,Z*b,.0145,IRON if h not in (.512,.6) else EDGE)
        for t in np.linspace(0.,2*pi,9)[:-1]:
            v=np.array([cos(t),0.,sin(t)])
            p=np.array([x+a*v[0],.556,z+b*v[2]])
            rod(g,p,p+.022*v,.014,RUST)
    # Downward staple, with a bright cut end where the old link parted.
    iron_ring(g,(-.7,.49,-.171),X*.05,Y*.093,.018,IRON)
    end=3.77
    iron_ring(g,(-.7,.325,-.171),Y*.117,Z*.065,.019,IRON,.54,end)
    for t in (.54,end):
        v=np.array([0.,-.117*sin(t),.065*cos(t)])
        v=.002*v/np.linalg.norm(v)
        p=np.array([-.7,.325+.117*cos(t),-.171+.065*sin(t)])
        rod(g,p-v,p+v,.0192,SHINE)
    for y in (.509,.594):
        box(g,.665,y,-.557,.126,.025,.077,IRON)
        iron_ring(g,(.665,y+.013,-.604),X*.041,Z*.044,.012,EDGE)
    return g


def chain():
    g=Mesh()
    # One end is always bolted into the cell floor. The other is put
    # through the clevis and pinned only after victory.
    box(g,-.731,.0,-.581,.211,.028,.174,IRON)
    for s in (-1.,1.):
        rod(g,(-.731+s*.078,.026,-.581),(-.731+s*.078,.04,-.581),.012,EDGE)
    for j in range(5):
        link(g,-.611+j*.241,-.581,.0,1.23 if j%2 else .07)
    iron_ring(g,(-.719,.076,-.581),Z*.054,Y*.071,.017,EDGE)
    for j in range(2):
        iron_ring(g,(.546,.156+.21*j,-.598),Y*(.17 if j else .131),(X if j else Z)*.059,.018,IRON)
    iron_ring(g,(.601,.55,-.6),X*.096,Z*.044,.017,EDGE)
    return g


def staple():
    g=Mesh()
    rod(g,(0.,-.162,0.),(0.,.006,0.),.022,EDGE)
    rod(g,(0.,-.012,0.),(0.,.012,0.),.037,(173,119,61))
    rod(g,(0.,.012,0.),(0.,.021,0.),.029,GOLD)
    return g


def straw():
    rng=np.random.default_rng(429)
    g=Mesh()
    for _ in range(471):
        t=rng.uniform(0.,2.*pi)
        a=rng.random()**.5
        x,z=a*cos(t)*.883,a*sin(t)*.525
        d=rng.uniform(-1.,1.)+.3*sin(7.*x)
        length=rng.uniform(.039,.171)
        y=rng.uniform(.003,.014)
        color=rng.choice([(122,83,38),(178,132,63),(157,112,58),(196,151,82)])
        u=np.array([cos(d)*length,0.,sin(d)*length])
        p=np.array([x,y,z])
        rod(g,p-u,p+u,.0027,tuple(map(int,color)),5)
    return g


def wake():
    # EP113 is built on six independently bound bones. Root and legs
    # stay seated against the original soles. Let the head lift and the
    # back straighten, keeping each cuff seated on its wrist.
    parts=h.motion(GIANT)
    rows=[]
    for i in range(106):
        row=[]
        for b in parts:
            # The original creature has a reflected bind. Convert only the
            # rotation to a quaternion. Its signed scale remains on the key.
            k=dict(b["keys"][0])
            if b["name"]=="head":
                nod=.71-.85*smooth(i,8.,38.)+.2*smooth(i,38.,57.)+.325*smooth(i,58.,82.)
                turn=.26*smooth(i,9.,29.)-.51*smooth(i,38.,65.)+.18*smooth(i,69.,98.)
                k["q"]=quaternion((local_matrix(k)[:3,:3]/np.array(k["s"])[:,None])@matrix(Z,-nod)@matrix(Y,turn))
            if b["name"]=="root":
                k["q"]=quaternion((local_matrix(k)[:3,:3]/np.array(k["s"])[:,None])@matrix(Z,-.079*(1.-smooth(i,1.,45.))))
            row.append(k)
        rows.append(row)
    return bank(parts,rows)


def tilt(t):
    return sin(2*pi*t/80.)


def actor(kind,f):
    """World target positions refer to wrists in the actor's local coordinates."""
    scout=kind in ("bind","comfort","end")
    fallen=kind in ("last","breath")
    parts=h.motion("native_environment/quarry_sumai" if fallen else KNEE)
    byname={b["name"]:b for b in parts}
    size=SCOUT if scout else WORKER
    roll=tilt(f) if kind=="rock" else 0.
    lean=smooth(f,3.,27.) if scout else 0.
    close=smooth(f,20.,37.)
    lower=smooth(f,24.,48.)
    if kind=="bind":lean=1.-smooth(f,46.,64.)
    elif kind=="end":lean-=.33*smooth(f,38.,54.)
    aims,poses,keys={},{},[]
    for b in parts:
        n=b["name"]
        side=n[-1] if not n.startswith(FINGERS) else n[-2]
        s=1 if side=="F" else -1
        p=poses.get(b["parent"],np.eye(4))
        k=dict(b["keys"][80 if fallen else 251])
        if fallen and n=="pelvis":
            k["p"]=np.array([0.,13.69,0.])
            rot=local_matrix(k)[:3,:3]/np.array(k["s"])[:,None]
            k["q"]=quaternion(rot@matrix(Y,pi))
        if n in ("spine","head"):
            if kind=="rock":
                pitch=.127+.175*roll if n=="spine" else .023-.087*roll
            elif fallen:
                pitch=-.005-.011*tilt(f) if n=="spine" else -.131-.058*tilt(f)
                if kind=="last":pitch*=1.-lower
            else:
                pitch=(.161+(.986 if kind=="comfort" else .682)*lean if kind!="bind" else .18+.182*lean) if n=="spine" else .21+.07*lean
            rot=(local_matrix(k)@p)[:3,:3]@matrix(Z,-pitch)
            if fallen and n=="head":rot=rot@matrix(X,-.66+.26*lower)
            k["q"]=quaternion(rot@p[:3,:3].T)
        if (not fallen or side=="F") and n.startswith(("upper","fore","hand")+FINGERS):
            if fallen:
                wrist=np.array([.419,.061,-.36])
                axis=[1.,.04,-.004]
                twist=Z
                curl=.184+.137*close if kind=="breath" else .32*(1.-lower)+.042*lower
            elif kind=="rock":
                wrist=np.array([.294+.041*roll,.594-.018*roll,s*.133])
                axis=[1.,.141,-.05*s]
                twist=[0.,.93*s,.16*s]
                curl=.49
            elif kind=="bind" and s<0:
                wrist=np.array([.159+.149*lean,.695+.144*(1.-close)-.297*(1.-lean)+.06*sin(pi*lean),-.151])
                axis=[.91,-.322,0.]
                twist=Z
                curl=.201
            elif kind=="comfort" and s>0:
                wrist=np.array([.211+.184*lean,.412-.241*lean,.145])
                axis=[1.,-.49,0.]
                twist=-Z
                curl=.128
            elif kind=="end" and s>0:
                wrist=np.array([.216+.211*lean,.448-.188*lean,.057-.116*lean])
                axis=[1.,-.286,-.098]
                twist=-Z
                curl=.23
            else:
                wrist=np.array([.198,.374,s*.118])
                axis=[1.,-.52,s*.225]
                twist=-Z*s
                curl=.163
            if n.startswith("upper"):
                start=(local_matrix(k)@p)[3,:3]
                guide=[-.86,-.21,-.18] if fallen else [.144,-.73,-.42] if kind=="bind" and s<0 else [-.59,-.612,.77*s]
                reach(b,byname,start,wrist/size,aims,np.array(guide))
            if n in aims:k["q"]=quaternion((aims[n]@np.linalg.inv(p))[:3,:3])
            if n.startswith(("hand",)+FINGERS):
                rot=orientation(axis,twist)
                if n.startswith(FINGERS):
                    if n.startswith("thumb"):curl=.32
                    rot=matrix(X,s*curl*int(n[-1]))@rot
                k["q"]=quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        poses[b["id"]]=local_matrix(k)@p
        keys.append(k)
    return keys,{b["name"]:poses[b["id"]] for b in parts}


RUNS=(("rock",81),("breath",60),("last",60),("bind",65),("comfort",60),("end",60))


def hands():
    parts=h.motion(KNEE)
    return bank(parts,[actor(k,t)[0] for k,n in RUNS for t in range(n)])


def veil():
    # A narrow double-sided strip. It is rolled where the fingers close
    # around it, then opens into a hanging silk panel between the hands.
    g=Mesh()
    def one(z,t):
        slack=max(0.,1.-(z/.109)**2)**2
        tail=max(0.,(abs(z)-.154)/.076)
        wave=slack*(.016*sin(123*z+1.1*t)+.007*cos(61*z))
        return np.array([wave+.012*t+.004*sin(t*pi+1.3)-.024*tail*tail,
                         -.109*slack-.126*tail*tail+t*(.004+.037*slack+.018*tail)+.002*sin(z*110),
                         z+.006*t*tail])
    for j in range(16):
        color=GOLD if j in (1,14) else INK if j in (0,2,13,15) else SILK if j in (5,9) else IRIS
        p=[];faces=[]
        for i,z in enumerate(np.linspace(-.23,.23,93)):
            for t in (j*.125-1.,(j+1)*.125-1.):
                p.append(one(z,t))
            if i:
                n=i*2
                faces.extend(((n-2,n-1,n),(n,n-1,n+1)))
        for v in (faces,[tuple(reversed(t)) for t in faces]):
            g.tris("ink",p,v,[(0.,0.)]*len(p),col=color)
    for s in (-1,1):
        rod(g,(0.,0.,s*.088),(0.,0.,s*.163),.009,IRIS)
        for j in range(-3,4):
            a=one(.23*s,j/4.)
            rod(g,a,a+[.006,-.023-.003*cos(j),.005*s],.0014,GOLD)
    return g


def build(folder):
    folder=Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    for name,make in (("veil",veil),("cuffs",cuffs),("iron",chain),("pin",staple),("straw",straw)):
        art(folder,"puppet_"+name,make())
    (folder/"puppet_wake.mot").write_bytes(wake())
    (folder/"puppet_hands.mot").write_bytes(hands())


if __name__=="__main__":
    build(sys.argv[1])
