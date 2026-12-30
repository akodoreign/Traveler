"""Raked ink marks and personal belongings in the first watch at Osano-Wo."""
from math import sin,cos,pi,sqrt
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from drop_soup_motion import aim,local_matrix,matrix,quaternion,smooth,unit
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import box,precise
from quarry_motion import blend
from ushimo_motion import hands

PAPER=(241,219,176)
RED=(155,53,27)
INK=(39,36,47)
NAVY=(50,77,103)
SEA=(69,116,121)
WAX=(209,155,69)
TAU=2.*pi
CLAY=(108,61,42)
COPPER=(158,89,57)
PEARL=(230,231,212)
ASH=(58,43,41)
SILK=(212,205,177)
MOSS=(32,95,72)


def stroke(g,pts,c=INK,r=.0017,h=.004):
    for p,q in zip(pts,pts[1:]):
        line(g,(p[0],h,p[1]),(q[0],h,q[1]),r,c)


def rounded(g,x,y,z,r,h,c):
    for i in range(18):
        for j in range(7):
            quad=[]
            for k,l in ((i,j),(i+1,j),(i+1,j+1),(i,j+1)):
                u=k*TAU/18.
                v=(l/7.-.5)*pi
                quad.append((x+r*cos(v)*sin(u),y+h*sin(v),z+r*cos(v)*cos(u)))
            g.quad("ink",quad,col=c)


def stone():
    g=Mesh()
    rounded(g,0.,0.,0.,.025,.012,(32,30,43))
    rounded(g,.006,.011,.006,.005,.0012,(161,168,183))
    return g


def book():
    g=Mesh()
    for side in (-1.,1.):
        box(g,.071*side,-.008,0.,.142,.008,.19,NAVY)
        box(g,.07*side,.001,0.,.132,.013,.179,PAPER)
        for i in range(6):
            x=(.018+.02*i)*side
            for j in range(8):
                z=-.071+j*.019
                stroke(g,[(x-.005,z),(x+.005,z+.001),(x,z+.009)],INK,.0011,.009)
    line(g,(0.,.006,-.086),(0.,.006,.098),.003,RED)
    return g


def cup():
    g=Mesh()
    shape=[(.012,0.),(.033,.006),(.039,.023),(.057,.051),(.057,.057),(.053,.055),(.033,.021),(.001,.018)]
    for i in range(26):
        for j,c in enumerate([NAVY,(207,221,223),(251,251,246),NAVY,(251,251,246),(235,238,240),(189,203,209)]):
            quad=[]
            for k,l in ((i,j),(i,j+1),(i+1,j+1),(i+1,j)):
                a=k*TAU/26.
                r,y=shape[l]
                quad.append((r*sin(a),y,r*cos(a)))
            g.quad("ink",quad,col=c)
    return g


def legs(named,b,hip,ankle,out):
    foot,shin=named["foot"+b["name"][-1]],named["shin"+b["name"][-1]]
    a=np.linalg.norm(shin["bind"][3,:3]-b["bind"][3,:3])
    c=np.linalg.norm(foot["bind"][3,:3]-shin["bind"][3,:3])
    axis=unit(ankle-hip)
    length=np.clip(np.linalg.norm(ankle-hip),abs(a-c)+.02,a+c-.02)
    flat=(a*a+length*length-c*c)/(2*length)
    guide=np.array([1.,0.,0.])
    angle=unit(guide-axis*(guide@axis))
    knee=hip+axis*flat+angle*sqrt(a*a-flat*flat)
    out[b["name"]]=aim(b,shin,hip,knee)
    out[shin["name"]]=aim(shin,foot,knee,hip+axis*length)
    out[foot["name"]]=foot["bind"]


def rim(g,cx,y,z,r,w,c):
    for j in range(24):
        a=j*TAU/24
        b=a+TAU/24
        line(g,(cx+r*cos(a),y,z+r*sin(a)),(cx+r*cos(b),y,z+r*sin(b)),w,c)


def patch():
    g=Mesh()
    # A small, folded fragment of Rensei's well-traveled map.
    box(g,0.,0.,0.,.175,.004,.121,PAPER)
    box(g,-.064,.003,0.,.046,.003,.122,(217,193,154))
    stroke(g,[(-.042,-.059),(-.041,.058)],CLAY,.001,.005)
    stroke(g,[(-.078,.039),(.027,.039),(.056,.005),(.082,.005)],SEA,.0016,.007)
    for z in (.011,-.019):
        for x in (-.069,-.032,.004):rim(g,x,.007,z,.009,.0016,INK)
    stroke(g,[(.016,-.045),(.018,-.018),(.059,-.018),(.059,-.037)],RED,.0017,.007)
    return g


def kettle():
    g=Mesh()
    rounded(g,0.,-.086,0.,.088,.068,INK)
    for y,r in [(-.067,.081),(-.046,.064),(-.031,.050),(-.125,.066)]:
        rim(g,0.,y,0.,r,.0045,COPPER)
    rounded(g,0.,-.029,0.,.052,.018,ASH)
    rounded(g,0.,-.011,0.,.014,.008,COPPER)
    for sign in (-1.,1.):
        line(g,(sign*.076,-.064,0.),(sign*.064,.019,0.),.006,COPPER)
        line(g,(sign*.064,.019,0.),(sign*.027,.035,0.),.006,COPPER)
    line(g,(-.037,.035,0.),(.037,.035,0.),.01,CLAY)
    line(g,(0.,-.092,.062),(0.,-.067,.121),.021,INK)
    line(g,(0.,-.067,.121),(0.,-.015,.16),.013,COPPER)
    return g


def vapor():
    g=Mesh()
    for j in range(2):
        def knot(i):
            a=i*.44+j*pi
            return (.011*sin(a),i*.01,.013*cos(a)+.014*(j-.5))
        for i in range(14):
            line(g,knot(i),knot(i+1),.0031-.000163*i,SILK)
    return g


def stream():
    g=Mesh()
    line(g,(0.,0.,0.),(0.,1.,0.),.0052,(229,211,169))
    return g


def crate():
    g=Mesh()
    for i in range(5):
        x=-.18+i*.09
        box(g,x,.136,0.,.088,.268,.358,(91+5*i,57+2*i,35))
    for z in (-.18,.18):
        for y in (.024,.232):box(g,0.,y,z,.456,.037,.024,CLAY)
    for x in (-.161,.161):
        box(g,x,.135,0.,.029,.279,.395,INK)
        for z in (-.195,.195):
            for y in (.024,.231):rounded(g,x,y,z,.007,.008,COPPER)
    return g


def lid():
    g=Mesh()
    for i in range(4):
        x=-.1845+.123*i
        box(g,x,0.,0.,.122,.027,.372,(63+i*7,44+i*6,42+i*3))
        for j in range(3):
            z=-.173+.085*j+.007*i
            stroke(g,[(x-.043,z),(x-.044,z+.025),(x-.037,z+.06)],ASH,.001,.014)
    for i in range(9):
        x=(i-4)*.038
        stroke(g,[(x,-.152),(x,.152)],SILK,.0013,.014)
        stroke(g,[(-.152,x),(.152,x)],SILK,.0013,.014)
    # Weathered Crane stamp, split at one end by a charred nail.
    rim(g,-.199,.014,-.086,.032,.0028,RED)
    for s in (-1.,1.):
        for j in range(3):
            stroke(g,[(-.199,-.065),(-.199+s*(.023-.006*j),-.088-.005*j),(-.199,-.085)],PAPER,.001,.015)
    stroke(g,[(-.199,-.065),(-.199,-.102),(-.184,-.098)],PAPER,.002,.015)
    for s in (-1.,1.):
        box(g,.229*s,.001,0.,.028,.031,.375,ASH)
        for z in (-.152,.152):rounded(g,s*.221,.016,z,.005,.004,COPPER)
    return g


def bucket():
    g=Mesh()
    box(g,0.,-.251,0.,.154,.017,.152,CLAY)
    for i in (-1.,1.):
        box(g,i*.08,-.188,0.,.013,.143,.164,COPPER)
        box(g,0.,-.188,i*.083,.169,.143,.011,CLAY)
        line(g,(i*.082,-.146,0.),(i*.05,.005,0.),.007,INK)
        for j in (-1.,1.):box(g,0.,-.212,i*.088,.175,.023,.01,ASH)
    line(g,(-.051,.005,0.),(.051,.005,0.),.009,WAX)
    for i in range(3):
        for j in range(3):
            y=-.12+.019*sin(i+2*j)
            box(g,.046*(i-1),y,.045*(j-1),.04,.059,.041,(36,115+14*i,92+15*j))
    return g


def arrows():
    g=Mesh()
    for i in range(10):
        x=i*.022-.12
        y=.015+.012*(i%2)
        line(g,(x,y,-.234),(x,y,.225),.0066,WAX)
        for s in (-1.,1.):
            line(g,(x,y,-.194),(x+.006*s,y+.011,-.228),.005,NAVY)
            line(g,(x,y,.193),(x+.006*s,y,.213),.004,INK)
    return g


def allies():
    g=Mesh()
    # Spear trestle and strung bow rack share the ward.
    for z in (-.74,.74):
        box(g,0.,.416,z,.071,.832,.068,CLAY)
        box(g,0.,.047,z,.57,.094,.123,ASH)
    for y in (.146,.754):
        box(g,0.,y,0.,.062,.053,1.506,ASH)
    for i in range(4):
        z=-.63+i*.155
        line(g,(0.,.069,z),(0.,1.425,z),.016,WAX)
        line(g,(0.,1.14,z),(0.,1.25,z),.022,NAVY)
        line(g,(0.,1.25,z),(0.,1.42,z),.024,SILK)
        line(g,(0.,1.42,z),(0.,1.51,z),.01,SILK)
        for j in range(28):
            def pt(k):
                t=k/28.
                return (.004,.047+1.294*t,-z+.143*sin(pi*t))
            line(g,pt(j),pt(j+1),.012,NAVY)
        line(g,pt(0),pt(28),.0023,PEARL)
    box(g,-.034,1.272,0.,.037,.896,.028,CLAY)
    box(g,-.035,1.732,0.,.05,.043,1.821,CLAY)
    for i in range(7):
        z=-.765+i*.255
        box(g,-.068,1.595,z,.015,.275,.122,RED)
        for j in range(4):
            y=1.65-.041*j
            line(g,(-.078,y,z-.035),(-.078,y+.022,z+.031),.005,WAX)
    return g



def motion():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for i in range(60*17):
        shot,step=divmod(i,60)
        t=smooth(step,2,55)
        pulse=sin(pi*t)
        bend,turn=0.,0.
        seated=shot in (9,10)
        wrist=lambda s:(8.,61.+.8*pulse,s*14.)
        if shot==1:
            # Natsuko raises the cup and holds it still for the kettle.
            bend=.418*t
            wrist=lambda s:(13.+9.*t,65.,4.865*s)
        if shot==2:
            # Rensei draws the corner from the opposite sleeve.
            turn=-.198*t
            bend=.052*pulse
            wrist=lambda s:(14.+7.*t,74.+4.*t,-9.+19.*t)if s>0 else(15.-4.*t,73.-8.*t,-12.)
        if shot in (3,15,16):
            lift=t if shot==3 else 0.
            bend=.164*lift
            wrist=lambda s:(18.+4.4*lift,82.+15.*lift,s*5.15)
        if shot==4:
            bend=.418-.223*t
            wrist=lambda s:(22.-10.5*t,65.+22.5*t,4.865*s)
        if shot==5:
            bend=.197-.247*t
            wrist=lambda s:(11.5-.58*t-2.96*t*t,87.5+10.6*t,4.865*s)
        if shot==6:
            turn=.187*pulse
            bend=.418-.175*t
            wrist=lambda s:(22.-6.*t,65.+3.*t,4.865*s)
        if shot==7:
            bend=.182+.134*pulse
            wrist=lambda s:(21.,72.+3.*pulse,8.*s)
        if shot in (8,13,14):
            bend=.136*pulse if shot!=13 else 0.
            wrist=lambda s:(11.,56.,21.)if s>0 else(4.,57.,-14.)
        if seated:
            bend=.099+.092*pulse
            turn=.252*t if shot==10 else 0.
            wrist=lambda s:(17.,40.+2.*pulse,19.*s)
        if shot==11:
            bend=.075+.572*t
            wrist=lambda s:(15.+20.*t,69.-26.*t,7.-4.*t)if s>0 else(9.,55.,-14.)
        if shot==12:
            turn=-.44*t
            bend=-.12*t
            wrist=lambda s:(14.+7.*t,63.+13.*t,17.*s)
        world,out={},{}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            if shot>=13 and (name in ("pelvis","sheathed") or name.startswith(("thigh","shin","foot","toe"))):
                # Use the same stride length as the field locomotion track,
                # preserving the bucket and kettle grips with the upper body.
                distance=(0.,1.52,0.,0.)[shot-13]+(1.52,1.47,1.46,1.15)[shot-13]*min(1.,step/58)
                stride=32.*(distance-int(distance))
                idx=2153+int(stride)
                gait=blend(b["keys"][idx],b["keys"][idx+1],stride-int(stride))
                weight=1.
                if shot==15:weight=1.-smooth(step,45,58)
                if shot==16:weight=smooth(step,0,9)
                key=blend(base,gait,weight)
            if seated and name in ("pelvis","sheathed"):
                key["p"][1]-=21.
            if name in ("spine","head"):
                r=(local_matrix(key)@p)[:3,:3]@matrix(np.array([0.,0.,1.]),-bend*(.33 if name=="head"else .67))
                if name=="head":r=r@matrix(np.array([0.,1.,0.]),turn)
                key["q"]=quaternion(r@np.linalg.inv(p[:3,:3])/np.array(key["s"])[:,None])
            if name.startswith("upper")or(seated and name.startswith("thigh")):
                side=1. if name[-1]=="F"else -1.
                origin=(local_matrix(key)@p)[3,:3]
                if name.startswith("upper"):hands(b,named,origin,np.array(wrist(side)),out)
                else:legs(named,b,origin,np.array([22.,5.4,8.*side]),out)
            if name in out:key["q"]=quaternion((out[name]@np.linalg.inv(p))[:3,:3])
            if shot in (1,3,4,5,6,15,16) and name in ("handF","handN"):
                side=1 if name=="handF"else -1
                # Both palms turn under the porcelain. The monk grips the arched handle.
                if shot in (3,15,16):
                    basis=matrix(np.array([1.,0.,0.]),side*1.21)
                else:
                    basis=np.array([[0.,0.,side],[-1.,0.,0.],[0.,-side,0.]])
                    if shot==5:basis=basis@matrix(np.array([0.,0.,1.]),.489*t)
                key["q"]=quaternion(b["bind"][:3,:3]@basis@np.linalg.inv(p[:3,:3]))
            if shot in (1,4,5,6) and name.startswith(("index","middle","little","thumb","ring")):
                key["q"]=quaternion((b["bind"]@np.linalg.inv(parts[b["parent"]]["bind"]))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)


FORMS={"cup":cup,"scrap":patch,"kettle":kettle,"steam":vapor,"stream":stream,"seat":crate,
       "lid":lid,"carry":bucket,"quiver":arrows,"allies":allies,"stone":stone,"book":book}


def build(root):
    for tag,fn in FORMS.items():
        save(root,"first_watch_"+tag,precise(fn()))
    write(root/"first_watch.mot",motion())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
