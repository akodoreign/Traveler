"""The two treaty stones, a snowy offering basin and the commander's gift."""
import json
from math import sin,cos,pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save,BRONZE,GOLD,DARK
from stacks_props import box,line,WALNUT
from hoshi_roofs import write

ROOT=PROJECT/"resource/native_environment"
LION=(227,163,62)
BIRD=(199,56,27)
SLATE=(96,106,121)
FROST=(173,193,211)
SNOW=(221,237,245)


def water(m,x,y,z,r,h,tint,mat="silk"):
    m.tube(mat,(x,y,z),(x,y+h,z),r,24,col=tint)


def powder(m,x,y,z,r,h):
    count=18
    points,colors,uv,faces=[(x+.067*r,y+h,z)],[SNOW],[(.5,.5)],[]
    for j in range(1,7):
        a=j*pi/12
        for i in range(count):
            theta=i*2*pi/count
            size=r*sin(a)*(1+.041*cos(3*theta+x)-.08*sin(2*theta-z))
            height=h*cos(a)*(1+.053*sin(5*theta)*sin(a))-.009
            points.append((x+size*sin(theta)+.067*r*cos(a),y+height,z+size*.854*cos(theta)))
            colors.append(tuple(lo+(hi-lo)*cos(a) for lo,hi in zip(FROST,SNOW)))
            uv.append((.5+size*sin(theta),.5+size*cos(theta)))
            p=1+(j-1)*count+i
            q=1+(j-1)*count+(i+1)%count
            if j==1:faces.append((0,p,q))
            else:faces.extend(((p-count,p,q),(p-count,q,q-count)))
    m.tris("silk",points,faces,uv,colors)


def crest(m,x,tint):
    def disc(z1,z2,r,c):
        m.tube("ink",(x,.653,z1),(x,.653,z2),r,24,col=c)
    disc(-.196,-.224,.225,tint)
    disc(-.222,-.232,.197,DARK)
    def stroke(a,b,w=.014):
        line(m,(x+a[0],.653+a[1],-.237),(x+b[0],.653+b[1],-.237),w,tint)
    if x<0:
        # A mane around a lion mask.
        for i in range(12):
            a=(i+.5)*pi/6
            stroke((.096*sin(a),.096*cos(a)),(.159*sin(a-.19),.159*cos(a-.19)),.018)
        for s in [-1.,1.]:
            stroke((s*.071,.053),(s*.02,.024),.021)
            stroke((s*.041,-.047),(0.,-.06),.022)
        disc(-.234,-.25,.021,tint)
    else:
        # A rising bird on the second stone.
        for s in [-1.,1.]:
            for i in range(3):
                stroke((0.,-.04+i*.017),(s*(.155-.02*i),-.023+.064*i))
            stroke((0.,-.01),(.052*s,-.127))
        stroke((0.,-.068),(0.,.121),.022)
        stroke((0.,.12),(.044,.103))


def stones():
    m=Mesh()
    for x,tint in [(-.91,LION),(.91,BIRD)]:
        for r,y,h,color in ((.355,0.,.098,SLATE),(.311,.089,.084,FROST),(.263,.154,.844,SLATE),
                            (.304,.983,.079,FROST),(.339,1.05,.063,SLATE)):
            box(m,x-r,x+r,y,y+h,-r*.76,r*.76,color)
        for j in range(3):
            box(m,x-.205,x+.205,.263+j*.045,.278+j*.045,-.209,-.19,tint if not j else FROST)
        powder(m,x-.045,1.11,.006,.29,.077)
        powder(m,x+.17,1.109,.04,.167,.063)
        crest(m,x,tint)
    for i in range(14):
        def cord(j):
            return (-.913+j*.13,.98-.114*sin(pi*j/14),-.209)
        line(m,cord(i),cord(i+1),.015,BRONZE)
    for x in (-.53,-.254,0.,.258,.53):
        for j in range(3):
            dx=.046 if j%2 else 0.
            box(m,x-.045+dx,x+.032+dx,.836-.053*j,.902-.053*j,-.219-j*.007,-.212-j*.007,SNOW)
    # The water disk is below the lip. Keep an open rim around it.
    water(m,0.,.0,-.34,.376,.10,SLATE)
    water(m,0.,.087,-.34,.267,.178,(139,147,161))
    water(m,0.,.259,-.34,.411,.14,SLATE)
    water(m,0.,.394,-.34,.373,.023,(74,186,194))
    for i in range(24):
        def edge(j):
            return (.391*sin(j*pi/12),.423,-.34+.391*cos(j*pi/12))
        line(m,edge(i),edge(i+1),.034,FROST)
    for x in [-.78,.78]:
        powder(m,x,.011,-.35,.31,.116)
    return m


def flurry():
    m=Mesh()
    powder(m,0.,-.035,0.,.121,.084)
    powder(m,-.047,-.016,.018,.072,.057)
    return m


def cloud():
    m=Mesh()
    # One continuous surface. Closely layered caps flicker at field zoom.
    points,colors,uv,faces=[(0.,0.,0.)],[(74,66,98)],[(.5,.5)],[]
    for j,(rad,tint) in enumerate(((.14,(91,76,117)),(.245,(115,103,148)),(.35,(162,170,197)))):
        for i in range(30):
            a=i*pi/15
            r=rad*(1.+.046*sin(5*a+.4*j)+.017*cos(7*a))
            p=1+j*30+i
            q=1+j*30+(i+1)%30
            points.append((r*sin(a),0.,r*cos(a)))
            colors.append(tint)
            uv.append((.5+r*sin(a),.5+r*cos(a)))
            if j==0:faces.append((0,p,q))
            else:faces.extend(((p-30,p,q),(p-30,q,q-30)))
    m.tris("silk",points,faces,uv,colors)
    return m


def robe():
    m=Mesh()
    red=(137,49,31)
    for i,c in enumerate(((99,43,36),red,(189,67,41))):
        box(m,-.162,.162,-.047+.025*i,-.019+.025*i,-.113,.113,c)
    for s in (-1,1):
        x=s*.139
        box(m,x-.054,x+.054,.02,.057,-.103,.09,red)
        line(m,(s*.088,.049,.11),(0.,.054,-.056),.022,GOLD)
    box(m,-.197,.197,-.059,-.046,-.012,.016,WALNUT)
    box(m,-.197,.197,.061,.069,-.012,.016,BRONZE)
    for x in [-.193,.193]:box(m,x-.008,x+.008,-.058,.066,-.012,.016,BRONZE)
    return m


def wash_motion():
    from drop_soup_motion import local_matrix,matrix,quaternion,smooth
    from quarry_motion import blend
    from motfile import load
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for t in range(141):
        sit=smooth(t,0,28)-smooth(t,111,140)
        down=smooth(t,24,58)-smooth(t,61,88)
        wipe=smooth(t,57,88)-smooth(t,99,121)
        up=.18*sin(pi*(t-88)/11.) if 88<t<99 else 0.
        world,goals={},{}
        for i,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            key=blend(b["keys"][2186],b["keys"][2360],sit)
            tilt={"spine":-.06-.702*down-.314*wipe,"head":-.168-.26*wipe+up}.get(n)
            if tilt:
                w=(local_matrix(key)@parent)[:3,:3]
                basis=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(basis/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                reach=24.+8.*sit+13.*down-6.*wipe
                height=57.-19.*sit-29.*down+8.*wipe+10.*up
                p=np.array([reach,height,np.sign(shoulder[2])*(13.-6.*down-6.*wipe)])
                hands(b,named,shoulder,p,goals)
            if n in goals:
                local=goals[n]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
        rows[0][-1]["p"][1]+=max(0.,5.4-min(world[named[k]["id"]][3,1] for k in ("footN","footF")))
    return motion_bytes(parts,rows)


def offer_motion():
    """Two-handed transfer across the difference in height between the three adults."""
    from drop_soup_motion import local_matrix,matrix,quaternion,smooth
    from quarry_motion import blend
    from motfile import load
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    # x, y, half separation of wrists and upper-body pitch in the rig's forward plane.
    ready=(7.,62.,14.,-.08)
    offered=(29.,64.,8.7,-.53)
    tonic=(28.,62.8,6.2,-.56)
    for start,end in (((16.,68.,9.,-.11),offered),
                      (ready,(28.,81.,10.,-.17)),
                      ((14.,67.,7.,-.05),(27.,78.,7.3,-.16)),
                      (ready,tonic),(tonic,(15.,90.5,10.2,-.04))):
        for t in range(40):
            u=smooth(t,1,36)
            x,y,spread,pitch=np.array(start)+(np.array(end)-start)*u
            world,goals={},{}
            for i,b in enumerate(parts):
                n=b["name"]
                parent=world.get(b["parent"],np.eye(4))
                base=b["keys"][2186]
                key=blend(base,base,0.)
                tilt={"spine":pitch,"head":-.177-.36*pitch}.get(n)
                if tilt:
                    w=(local_matrix(key)@parent)[:3,:3]
                    basis=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                    key["q"]=quaternion(basis/np.array(key["s"])[:,None])
                if n.startswith("upper"):
                    shoulder=(local_matrix(key)@parent)[3,:3]
                    target=np.array([x,y,np.sign(shoulder[2])*spread])
                    hands(b,named,shoulder,target,goals)
                if n in goals:
                    local=goals[n]@np.linalg.inv(parent)
                    key["q"]=quaternion(local[:3,:3])
                if rows[i] and rows[i][-1]["q"]@key["q"]<0.:key["q"]=-key["q"]
                world[b["id"]]=local_matrix(key)@parent
                rows[i].append(key)
    return motion_bytes(parts,rows)


def clear_lamp(scene):
    # Move only the lantern that occupied the Lion stone, with its pool.
    lamp,light = [row for row in scene["placements"] if row[0]=="treaty_snow_lantern"
                  and row[1] in (63.75,63.13) and row[3]==11.75], [
                  row for row in scene["poolLights"] if row[0] in (63.75,63.13) and row[2]==11.75]
    if len(lamp)!=1 or len(light)!=1 or lamp[0][1]!=light[0][0]:
        raise ValueError("Review the existing treaty lantern and its point light")
    lamp[0][1]=light[0][0]=63.13


def index(source):
    d=json.loads(source)
    if json.dumps(d,indent=2).encode()!=source:
        raise ValueError("Unexpected environment formatting")
    clear_lamp(d["M285"])
    return json.dumps(d,indent=2).encode()


def art():
    for name,model in (("stones",stones()),("snow",flurry()),("cloud",cloud()),("robe",robe())):
        save(ROOT,"dusk_"+name,model)
    write(ROOT/"dusk_wash.mot",wash_motion())
    write(ROOT/"dusk_offer.mot",offer_motion())
    file=ROOT/"index.json"
    write(file,index(file.read_bytes()))


if __name__=="__main__":art()
