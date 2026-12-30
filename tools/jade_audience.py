"""The worn mat, glazed shields and Shizue's original engraved wood tablet."""
from math import atan2,cos,sin,pi,sqrt
import json
import re
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from drop_soup_motion import aim,local_matrix,matrix,quaternion,smooth,unit
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
import human_fit
from motfile import load
from payroll_props import box,precise
from quarry_motion import blend
from ushimo_motion import hands

GOLD=(238,192,113)
LIGHT=(253,228,169)
GREEN=(38,106,99)
SEA=(58,149,143)
BONE=(202,229,203)
NAVY=(30,55,61)
LACQUER=(92,40,31)
PATINA=(82,60,48)
SHADE=(52,37,34)
RED=(145,77,51)
LACE=(173,125,83)
PIECES=7

def rug():
    m=Mesh()
    # Four strips of tooled leather, each stitched to its neighbour.
    for i in range(4):
        x=(i-1.5)*1.175
        box(m,x,-.038,0,1.175,.073,4.94,(87+3*i,57+2*i,49+2*i))
        for j in (-1,1):
            edge=x+.563*j
            box(m,edge,-.001,0,.017,.005,4.82,SHADE)
            for k in range(-23,24):
                box(m,edge,.002,k*.098,.008,.004,.047,LACE)
    for side in (-1,1):
        for ofs,w,col in [(.022,.054,SHADE),(.079,.087,LACQUER),(.136,.013,LACE),(.177,.049,RED)]:
            box(m,0.,-.001,(2.475-ofs)*side,4.7,.009,w,col)
            box(m,(2.346-ofs)*side,-.001,0.,w,.009,4.95-2*ofs,col)
        for i in range(-12,13):
            for axis in (0,1):
                x,z=(2.267*side,.172*i)if axis else(.172*i,2.396*side)
                pts=[(x+.033,.004,z),(x,.004,z+.033),(x-.033,.004,z),(x,.004,z-.033)]
                m.quad("ink",pts[::-1],col=LACE)
    return m

def jade(section=None):
    # Each fracture runs through the enamel and both rims. The pieces
    # share their boundary vertices until the instant of impact.
    m=Mesh()
    layers=[(.001,.058,LIGHT),(.027,.051,GOLD),(.041,.036,NAVY),(.048,.032,SEA),
            (.088,.024,GREEN),(.129,.015,NAVY),(.136,.015,LIGHT),(.145,.021,GOLD),
            (.152,.025,SEA),(.177,.021,GREEN),(.188,.012,GOLD),(.197,.014,NAVY),(.201,.001,SHADE)]
    def point(p,j,u,back=False):
        r,d,_=layers[j]
        def edge(v):
            return (v+.12*sin(v*2*pi/PIECES+j*1.48)+.05*sin(j*2.1))*2*pi/PIECES
        a=edge(p)+(edge(p+1)-edge(p))*u
        return (r*cos(a),r*sin(a),.019 if back else -d)
    def tile(pts,col):
        m.quad("ink",pts,col=col)
        m.quad("ink",pts[::-1],col=col)
    for p in (range(PIECES)if section is None else [section]):
        for j,(_,_,c) in enumerate(layers[:-1]):
            for i in range(6):
                u=i/6.;v=(i+1)/6.
                col=c
                if j in (3,4)and i in (2,3):col=BONE
                if j==8 and i==2:col=GOLD
                tile([point(p,j,u),point(p,j,v),point(p,j+1,v),point(p,j+1,u)],col)
                tile([point(p,j,u,True),point(p,j,v,True),point(p,j+1,v,True),point(p,j+1,u,True)],GREEN)
                if j==len(layers)-2:
                    tile([point(p,j+1,u),point(p,j+1,v),point(p,j+1,v,True),point(p,j+1,u,True)],GOLD)
            if section is not None:
                for u in (0.,1.):
                    tile([point(p,j,u),point(p,j+1,u),point(p,j+1,u,True),point(p,j,u,True)],LIGHT)
    return m

def tablet(root):
    for old,tag in (("sgf_prop_plaque","wood"),("sgf_duty_engraving","duty")):
        src="resource/native_environment/"+old
        obj=human_fit.Mesh(human_fit.read(src+".mdl"))
        raw=human_fit.read(src+".pm")
        new="court_jade_"+tag
        v=obj.points.copy()
        if tag=="duty":
            v-=np.array([31.2,2.925,9.347])
            # The two nail shafts were buried in wood. Their broken tips
            # finish inside the plank now she has prised it off the cedar.
            v[:,2]=np.minimum(v[:,2],.087)
            rot=np.array([[1.,0.,0.],[0.,0.,1.],[0.,-1.,0.]])
        else:
            rot=np.array([[-1.,0.,0.],[0.,0.,1.],[0.,1.,0.]])
        obj.stream[human_fit.POSITION][:]=v@rot
        n=obj.stream[human_fit.NORMAL]
        n[:]=np.clip(n.astype(float)@rot,-32767,32767)
        lo=obj.points.min(0);hi=obj.points.max(0)
        bnd=json.dumps(np.r_[(hi+lo)*.5,(hi-lo)*.5].tolist()).encode()
        desc=raw.replace((old+".mdl").encode(),(new+".mdl").encode())
        desc=re.sub(rb"bnd = \[[^\]]+\]",b"bnd = "+bnd,desc,count=1)
        assert bnd in desc and (new+".mdl").encode()in desc
        write(root/(new+".mdl"),bytes(obj.data))
        write(root/(new+".pm"),desc)


def leg(b,named,world,hip,seat,targets):
    """Bend through the knees above the two planted ankles."""
    side=b['name'][-1]
    shin=named["shin"+side];foot=named["foot"+side]
    ankle,flat=world["foot"+side]
    axis=unit(ankle-hip)
    a=np.linalg.norm(shin["bind"][3,:3]-b["bind"][3,:3])
    bsize=np.linalg.norm(foot["bind"][3,:3]-shin["bind"][3,:3])
    d=np.linalg.norm(ankle-hip)
    along=(a*a+d*d-bsize*bsize)/(2*d)
    pole=np.array([1.,0.,.026 if side=="F"else -.026])
    knee=hip+axis*along+unit(pole-axis*(axis@pole))*sqrt(max(0.,a*a-along*along))
    targets[b["name"]]=aim(b,shin,hip,knee)
    targets[shin["name"]]=aim(shin,foot,knee,ankle)
    targets[foot["name"]]=flat

def royalty(parts,index):
    world={}
    for b in parts:
        world[b["id"]]=local_matrix(b["keys"][index])@world.get(b.get("parent"),np.eye(4))
    return {b["name"]:world[b["id"]] for b in parts}

def deck(frame):
    t=smooth(frame,163,211)
    return (.186+.18*t,.362-.2675*t)

def tracks():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for b in parts]
    catalog=json.loads(human_fit.read("resource/native_chara/roster.json"))
    scales=.01125*np.array(catalog['trav_shizue']['proportions'])
    a,z=royalty(parts,2186),royalty(parts,2360)
    checks=[]
    feet=[]
    for frame in range(264):
        u=smooth(frame,0,72)
        v=smooth(frame,72,89)-smooth(frame,89,105)
        cheek=smooth(frame,106,128)-smooth(frame,145,162)
        place=163<=frame<=240
        reach=smooth(frame,163,211)
        release=smooth(frame,211,240)
        recoil=smooth(frame,241,250)-smooth(frame,250,263)
        back=sin(u*pi)*.188+.067*v-.152*recoil
        if place:back=(.235+.627*reach)*(1.-release)
        gaze=.074*v-.085*recoil+(back*.63 if place else 0.)
        ankles={}
        for name in ("footF","footN"):
            flat=np.eye(4)
            qa,qb=quaternion(a[name][:3,:3]),quaternion(z[name][:3,:3])
            flat[:3,:3]=local_matrix({"q":unit(qa*(1.-u)+(qb if qa@qb>0. else -qb)*u),"s":[1]*3,"p":[0]*3})[:3,:3]
            ankles[name]=(a[name][3,:3]*(1.-u)+z[name][3,:3]*u,flat)
        targets={}
        w={}
        for j,b in enumerate(parts):
            name=b["name"]
            parent=w.get(b.get("parent"),np.eye(4))
            key=blend(b['keys'][2186],b['keys'][2360],u)
            full=local_matrix(key)@parent
            side=1 if name.endswith("F")else -1
            if name.startswith("thigh"):
                leg(b,named,ankles,full[3,:3],u,targets)
            if name in ("spine","head"):
                t= -back if name=="spine"else gaze
                twist=.087*cheek if name=="head"else 0.
                rot=full[:3,:3]@matrix(np.array([0.,0.,1.]),t)@matrix(np.array([0.,1.,0.]),twist)
                key["q"]=quaternion(rot@np.linalg.inv(parent[:3,:3])/np.array(key["s"])[:,None])
            point=None
            if name.startswith("upper"):
                if place:
                    x,y=deck(frame)
                    goal=np.array([x+.056,y+.021,.314*side])/scales
                    point=(1.-release)*goal+release*np.array([14.,26.,10.*side])
                    point[1]+=8.*sin(pi*release)
                    point[2]+=4.8*side*sin(pi*release)
                elif name=="upperN" and cheek>0:
                    point=(1.-cheek)*z["handN"][3,:3]+cheek*np.array([9.33,49.272,-6.074])
                    point[0]+=12.1*sin(pi*cheek)
                if point is not None:hands(b,named,full[3,:3],point,targets)
            if name in targets:
                key["q"]=quaternion((targets[name]@np.linalg.inv(parent))[:3,:3])
            if name in ("handF","handN")and (place or (name=='handN' and cheek>0.)):
                if place:
                    row=np.array([[0.,-1.,0.],[-1.,0.,0.],[0.,0.,-1.]])if side>0 else np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]])
                else:
                    row=np.array([[0.,0.,1.],[0.,-1.,0.],[1.,0.,0.]])
                key["q"]=quaternion(b["bind"][:3,:3]@row@np.linalg.inv(parent[:3,:3]))
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            w[b["id"]]=local_matrix(key)@parent
            if name in ankles:feet.append(np.linalg.norm(w[b["id"]][3,:3]-ankles[name][0]))
            if name.startswith("hand")and place and frame<=211:
                x,y=deck(frame)
                d=w[b["id"]][3,:3]*scales-np.array([x+.056,y+.021,.314*side])
                checks.append((float(np.linalg.norm(d)),frame,name))
            rows[j].append(key)
    assert max(feet)<.05,max(feet)
    assert max(checks)[0]<.001,max(checks)
    return motion_bytes(parts,rows)


def powder():
    # G434. Follow the right cheek on the original native skin from
    # the lower eyelid to the outside corner of the mouth.
    from borders.mesh import pm
    import struct
    h=human_fit
    m=h.Mesh(h.read("resource/native_human/side_empress_modelled_portrait_face.mdl"))
    face=m.points[m.faces[0]]
    a,b,c=face[:,0],face[:,1],face[:,2]
    ab=b-a;ac=c-a
    det=ab[:,1]*ac[:,2]-ab[:,2]*ac[:,1]
    def surface(y,z):
        dy=y-a[:,1];dz=z-a[:,2]
        with np.errstate(divide='ignore',invalid='ignore'):
            v=(dy*ac[:,2]-dz*ac[:,1])/det
            w=(ab[:,1]*dz-ab[:,2]*dy)/det
        valid=(v>=0.)&(w>=0.)&(v+w<=1.)
        x=np.max(a[valid,0]+v[valid]*ab[valid,0]+w[valid]*ac[valid,0])
        assert x>2.75
        return (x+.036,y,z)
    pts=[];faces=[]
    for j in range(19):
        u=j/18.
        width=.025+.172*sin(pi*u)
        for side in (-1,1):
            pts.append(surface(103.18+1.586*u, -1.58-1.834*u+width*side))
        k=2*j
        if j:faces.extend([(k-2,k,k+1),(k-2,k+1,k-1)])
    pos=np.array(pts)
    f=np.array(faces,dtype=">u2")
    if np.cross(pos[f[0,1]]-pos[f[0,0]],pos[f[0,2]]-pos[f[0,0]])[0]<0:
        f=f[:,::-1]
    f=np.concatenate((f,f[:,::-1]),axis=0).astype(">u2")
    vn=np.tile([.824,-.101,-.553],(len(pts),1))
    colors=np.tile([255,245,235,255],(len(pts),1))
    uv=np.full((len(pts),2),.5)
    count=len(pos)
    weights=np.zeros((count,4),"u1")
    weights[:,0]=255
    idx=np.zeros((count,4),"u1")
    idx[:,0]=m.bones.index("head")
    streams=[(0,1,0,3,pos.astype(">f4")),(1,4,1,3,np.rint(vn*32765).astype(">i2")),
             (2,5,1,4,np.array(colors,dtype="u1")),(4,1,0,2,np.array(uv,dtype=">f4")),
             (6,5,0,4,idx),(7,5,1,4,weights)]
    raw=bytearray(b"SMDL\0\1\0\0\0")+bytes((len(streams),))+struct.pack(">I",count*40)
    # Match the original face's aligned vertex layout. The unlit colour takes the 4 bytes before the bone indices.
    for role,kind,norm,width,block in streams:
        offset={0:0,1:12,4:20,2:28,6:32,7:36}[role]
        raw.extend(struct.pack(">6BII",role,kind,norm,width,40,0,offset,count))
        raw.extend(block.tobytes())
    raw+=bytes(4)+bytes((1,))+struct.pack(">4BII",4,0,0,3,f.nbytes,f.size)+f.tobytes()+bytes(8)
    raw+=bytes((len(m.bones),))+b"".join(struct.pack(">H",len(x))+x.encode() for x in m.bones)+bytes(9)
    check=h.Mesh(raw)
    assert check.bones==m.bones and np.all(check.weights()[:,m.bones.index("head")]==1.)
    np.testing.assert_array_equal(check.faces[0],f)
    assert check.faces[0].max()<count
    spec=pm("court_jade_line",np.array([-19.,-4.,-22.]),np.array([24.,122.,22.]),[("powder",.94,"mini_paper.png")])
    return bytes(raw),spec.encode()

def build(root):
    face,header=powder()
    write(root/'court_jade_line.mdl',face)
    write(root/'court_jade_line.pm',header)
    save(root,"court_jade_mat",precise(rug()))
    save(root,"court_jade_halo",precise(jade()))
    for i in range(PIECES):
        save(root,"court_jade_chip"+str(i),precise(jade(i)))
    tablet(root)
    write(root/"court_jade_seats.mot",tracks())

if __name__=="__main__":build(PROJECT/"resource/native_environment")
