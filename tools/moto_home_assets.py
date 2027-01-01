"""Private paint pieces and hand animation for Benjiro on the Thunder Plain."""
from pathlib import Path
from math import cos, sin, atan2, acos, pi
import struct
import sys
import numpy as np

from borders.mesh import Mesh, pm
from borrowed_body_assets import bank
from broken_shrine_assets import orb
from chapel_cry_assets import hands
from court_frames import TEX
from drop_soup_motion import matrix, quaternion, local_matrix, smooth
from human_fit import mesh, motion, frame, POSITION, NORMAL, COLOR
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from quarry_motion import blend
from river_charge_assets import art

CAMP="native_environment/sorrow_camp"
FACE="native_human/side_morishu_modelled_portrait_face"
COAT="native_tailoring/L_moto_unicorn2"
RIDING="native_chara/mini2"
BRASS=(231,176,79)
VIOLET=(95,41,126)
IVORY=(220,210,173)


def paint(dst,cracked):
    # EP314 borrows this head. Trim only the exposed facial skin and keep
    # its local bone indices so the whites travel with the cheeks and brow.
    head = mesh(FACE)[0]
    triangles = head.faces[0]
    centers = head.points[triangles].mean(axis=1)
    x,y,z = centers.T
    a = np.abs(z)
    mask = (x>2.92)&(a<4.47)&(y>101.23)&(y<109.11)
    mask &= ((a-2.13)/1.67)**2+((y-107.36)/.77)**2>1.
    mask &= (a/1.95)**2+((y-103.36)/.89)**2>1.
    if cracked:
        # A forked crack from each smile line toward the outer cheek.
        line = a-1.61-.353*(y-102.61)-.138*np.sin(y*5.5)
        fissures = (np.abs(line)<.178)&(y<106.62)&(y>102.42)
        fissures |= (np.abs(a-2.31-.898*(y-104.39))<.156)&(a>2.31)
        mask &= ~fissures
    vertices,index = np.unique(triangles[mask].reshape(-1),return_inverse=True)
    assert 900<len(vertices)<4300
    xyz = head.points[vertices]
    surface = head.stream[NORMAL][vertices].astype(float)/32767.
    xyz += .114*surface
    # Preserve only the selected triangles, with a single matte material.
    raw = head.data
    data = bytearray(raw[:10])+struct.pack(">I",len(vertices)*raw[18])
    offset = 14
    for attr,stream in head.stream.items():
        block = stream[vertices].copy()
        if attr==POSITION:
            block[:] = xyz
        if attr==COLOR:
            block[:] = [238,232,218,255]
        data += raw[offset:offset+10]+struct.pack(">I",len(vertices))+block.tobytes()
        offset += 14+stream.nbytes
    data += bytes(4)+bytes([1])
    data += struct.pack(">4BII",4,0,0,3,index.size*2,index.size)
    data += index.astype(">u2").tobytes()+bytes(4)+raw[head.face_offsets[-1]:]
    name = "moto_cracked" if cracked else "moto_paint"
    (dst/(name+".mdl")).write_bytes(data)
    desc=pm(name,np.array([-20.,0.,-31.]),np.array([30.,121.,31.]),[("ink",.89,TEX["ink"])])
    (dst/(name+".pm")).write_bytes(desc.encode())


def blanket(g,mounted):
    # The same ring and welt on a fitted horse blanket and the folds on
    # the road. Both patterns follow the fabric rather than a flat panel.
    for side in (-1,1):
        def corner(u,v,bias=0.):
            if mounted:
                x=-.246+.452*u
                z=.226+.006*sin(16*u+v)-.01*(1-u)**2-(.037-.022*(1-u)**2)*v**4+bias
                y=.653+.227*v+.012*u+.008*sin(8*u+.5)*(1-v)
            else:
                x=(u-.5)*(.498-.1*v)+.006*sin(12*u+v)
                z=.158-.083*v+.009*sin(22*u+1.7*v)+bias
                edge=.061+.104*cos(z*pi/.232)+.119*(abs(x)/.206)**3+.009
                y=(.004+.021*sin(13*u+v)**2)*(1-v)+v*edge
            return (x,y,side*z)
        for i in range(32):
            for j in range(13):
                u,v=i/32,j/13
                color=IVORY if i in (1,30) or j in (1,11) else VIOLET
                points=[corner(u,v),corner(u+1/32,v),corner(u+1/32,v+1/13),corner(u,v+1/13)]
                g.quad("ink",points[::side],col=color)
                if not mounted:g.quad("ink",points[::-side],col=color)
            g.tube("ink",corner(i/32,0.),corner((i+1)/32,0.),.0035,6,col=BRASS)
            if mounted:
                a,b=corner(i/32,1.),corner((i+1)/32,1.)
                g.quad("ink",[b,a,corner(i/32,1.,-.028),corner((i+1)/32,1.,-.028)][::-side],col=VIOLET)
        def ring(t):
            return corner((.237 if mounted else .5)+(.072*cos(t)),.49+(.14 if mounted else .24)*sin(t),.003)
        for k in range(24):
            g.tube("ink",ring(k*pi/12),ring((k+1)*pi/12),.0045,7,col=BRASS)
        orb(g,*corner(.237 if mounted else .5,.72 if mounted else .84,.004),.01,.01,.008,BRASS)
    return g


def saddle():
    # Dyed saddle blanket, raised seat, bound wooden bows, copper rings.
    g=Mesh()
    leather=(86,37,29)
    seam=(148,77,34)
    blanket(g,False)
    for i in range(25):
        def point(k,t,u):
            h=-.1+k*.008
            side=(u-.5)*.41
            height=.061+.104*cos(h*pi/.232)+.119*(abs(side)/.206)**3
            return (side,height+t,h)
        # Narrow amber welts on both sides of the arched leather.
        for j in range(12):
            low,high=j/12,(j+1)/12
            colour=seam if i in (0,1,23,24) or j in (0,11) else leather
            g.quad("ink",[point(i,.016,low),point(i+1,.016,low),
                          point(i+1,.016,high),point(i,.016,high)],col=colour)
            if j in (0,11):
                side=0 if not j else 1
                g.quad("ink",[point(i,-.066,side),point(i,.016,side),
                    point(i+1,.016,side),point(i+1,-.066,side)],col=seam)
    for side in (-1,1):
        for k in (-1,1):
            g.tube("ink",(k*.206,.117,0.),(k*.221,.226,side*.073),.016,9,col=leather)
            g.tube("ink",(k*.221,.226,side*.073),(k*.22,.246,0.),.015,9,col=BRASS)
            g.quad("ink",[(k*.203,.016,0.),(k*.209,.016,.126*side),
                          (k*.208,.191,.078*side),(k*.204,.214,0.)][::k*side],col=leather)
    return g


def smoke():
    g=Mesh()
    for i in range(7):
        h=i*.071
        r=.109-.008*i
        orb(g,.041*sin(1.4*i),h,.028*cos(1.7*i),r,.081,r*.91,
            (207-i*7,210-i*6,205-i*5),sides=10,rings=6)
    return g


def kneel(parts,f):
    j=111+min(100,f)
    world,goals={},{}
    names={b["name"]:b for b in parts}
    wave=smooth(f,126.,156.)-smooth(f,208.,244.)
    swipe=smooth(f,159.,200.)
    row=[]
    for b in parts:
        name=b["name"]
        k=dict(b["keys"][j])
        parent=world.get(b["parent"],np.eye(4))
        ref=local_matrix(k)@parent
        # The long rear panels spread behind him as he sits on his heels.
        if name in ("skirt3a","skirt4a","skirt5a"):
            v=names[name[:-1]+"b"]["keys"][j]["p"]
            end=np.asarray(v)@ref[:3,:3]
            if end[1]+ref[3,1]<3.1:
                turn=0 if name=="skirt4a" else 2
                radius=np.hypot(end[1],end[turn])
                diff=acos((ref[3,1]-3.1)/radius)-atan2(abs(end[turn]),-end[1])
                axis=Z if turn==0 else X
                sign=-1 if name!="skirt5a" else 1
                spin=ref[:3,:3]@matrix(axis,sign*diff)@np.linalg.inv(parent[:3,:3])
                k["q"]=quaternion(spin/np.asarray(k["s"])[:,None])
        if name=="head":
            lift=smooth(f,89.,126.)
            turn=matrix(Z,-.201+.36*lift-.072*wave)@matrix(Y,-.19*lift+.173*wave)
            rot=ref[:3,:3]@turn@np.linalg.inv(parent[:3,:3])
            k["q"]=quaternion(rot/np.asarray(k["s"])[:,None])
        if name=="upperF" and wave>0.:
            shoulder=ref[3,:3]
            target=np.array([20.34-2.64*smooth(f,169.,179.),60.3-5.35*swipe,-11.7+16.6*swipe])
            hands(b,names,shoulder,target,goals,.08)
        if name in goals:
            other=dict(k,q=quaternion((goals[name]@np.linalg.inv(parent))[:3,:3]))
            k=blend(k,other,wave)
        if wave>0. and (name=="handF" or (name.startswith(FINGERS) and name[-2]=="F")):
            r=orientation([.24,.41,-1.],[-1.,.2,-.25])
            if name.startswith(FINGERS):
                r=matrix(X,.128*int(name[-1]))@r
            alt=b["bind"][:3,:3]@r@np.linalg.inv(parent[:3,:3])
            k=blend(k,dict(k,q=quaternion(alt)),wave)
        row.append(k)
        world[b["id"]]=local_matrix(k)@parent
    return row,{b["name"]:world[b["id"]] for b in parts}


def ride(parts,f):
    # Preserve both wrists and all the saddle motion. Wrap each finger
    # round a rein crossing the hand, following the authored palm frame.
    world,hand,row={},{},[]
    for b in parts:
        name=b["name"]
        k=dict(b["keys"][f])
        parent=world.get(b["parent"],np.eye(4))
        if name.startswith(FINGERS):
            side=name[-2]
            sign=1 if side=="F" else -1
            curl={"index":.77,"little":.788,"middle":.996,"ring":1.028}
            angles=(.31,.57) if name.startswith("thumb") else (curl[name[:-2]],1.91,2.82)
            angle=angles[int(name[-1])-1]
            rot=b["bind"][:3,:3]@matrix(X,sign*angle)@hand[side]@np.linalg.inv(parent[:3,:3])
            k["q"]=quaternion(rot)
        world[b["id"]]=local_matrix(k)@parent
        if name in ("handN","handF"):
            hand[name[-1]]=np.linalg.inv(b["bind"][:3,:3])@world[b["id"]][:3,:3]
        row.append(k)
    return row,{b["name"]:world[b["id"]] for b in parts}


def build(dst):
    dst.mkdir(exist_ok=True,parents=True)
    for cracked in (False,True):paint(dst,cracked)
    art(dst,"moto_saddle",saddle())
    art(dst,"moto_cloth",blanket(Mesh(),True))
    rein=Mesh()
    rein.tube("ink",(-.5,0.,0.),(.5,0.,0.),.00545,9,col=(67,31,20))
    art(dst,"moto_rein",rein)
    art(dst,"moto_smoke",smoke())
    parts=motion(CAMP)
    (dst/"moto_home.mot").write_bytes(bank(parts,(kneel(parts,f)[0] for f in range(245))))
    parts=motion(RIDING)
    (dst/"moto_ride.mot").write_bytes(bank(parts,(ride(parts,f)[0] for f in range(78))))


if __name__=="__main__":
    build(Path(sys.argv[1]))
