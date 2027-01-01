"""The welcome dinner. World metres. East wall faces west; animals face +X."""
from math import sin,cos,pi
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh
from broken_shrine_assets import orb, reach
from wall_rites_assets import box, rod
from wall_watch_assets import cord
from river_charge_assets import art
from lion_wood import lathe
from borrowed_body_assets import bank
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from valley_hands import rig
from human_fit import motion

ASH=(54,39,37)
SOOT=(33,28,33)
RED=(158,49,28)
SUN=(250,167,52)
GOLD=(214,145,63)
OAK=(154,90,45)
BARK=(98,53,35)
PAPER=(231,191,132)
RICE=(251,223,171)
PLUM=(67,34,58)
BLUE=(41,62,80)
JASPER=(74,113,109)
WARM=(255,219,104)
MOSS=(54,85,76)

def plaster():
    # Back of the split screen, with timber running behind its paper panels.
    g=Mesh()
    for s in (-1,1):
        box(g,.11,0.,1.69*s,.056,3.,1.57,BARK)
        for i in range(10):
            box(g,.077,0.,s*(1.+.157*i),.028,2.96,.148,OAK if i%2 else (133,73,37))
        for z in (.976,2.32):
            box(g,.0,0.,z*s,.171,3.06,.168,ASH)
            for y in (.025,.104,2.15):
                box(g,.0,y,z*s,.18,.037,.176,GOLD)
    for y in (.05,1.45,2.48):
        for s in (-1,1):
            box(g,-.022,y,s*1.676,.104,.096,1.32,BARK)
    box(g,.07,2.64,0.,.21,.33,4.875,BARK)
    for y in (2.61,2.89):box(g,-.038,y,0.,.026,.027,4.88,GOLD)
    box(g,.272,.0,.0,.04,2.68,2.15,SOOT)
    return g


def screen():
    g=Mesh()
    box(g,0.,0.,.0,.036,2.525,.886,PAPER)
    for i in range(6):
        box(g,-.019,0.,-.402+.16*i,.042,2.53,.016,BARK)
    for i in range(15):
        box(g,-.018,i*.176,0.,.046,.018,.89,OAK)
    for z in (-.429,.429):
        box(g,-.033,0.,z,.083,2.55,.065,BARK)
    for y in (.0,.394,2.483):
        box(g,-.034,y,0.,.09,.072,.897,BARK)
    box(g,-.031,0.,.0,.07,.43,.834,RED)
    for i in range(5):
        box(g,-.068,.086,-.307+.154*i,.008,.297,.145,(124,39,22))
    rod(g,(-.071,1.43,.0),(-.072,1.43,.0),.265,RED,36)
    for k in range(8):
        a=k*pi*.25
        rod(g,(-.077,1.43+.13*cos(a),.13*sin(a)),(-.078,1.43+.13*cos(a),.13*sin(a)),.049,GOLD,16)
    return g


def beam():
    g=Mesh()
    # Origin at the west end. A splintered, charred break and fire at the eastern end.
    box(g,1.206,0.,0.,2.412,.142,.178,BARK)
    for i in range(7):
        z=-.077+.025*i
        fleck=.056+.043*(i%3)
        x=2.331-fleck+.022*(i%4)
        box(g,x*.5,.142,z,x,.002,.024,((115,53,28),(146,65,30),(103,45,27))[i%3])
        for j in range(2):
            length=.093+.165*sin(1.2*i+j*4.1)**2
            box(g,2.343+length*.5,.07*j,z,length,.076,.024,ASH if i%2 else (127,72,40))
    for x in (.174,.24,1.47,1.54):
        box(g,x,-.005,0.,.038,.153,.19,(57,45,40))
        for s in (-1,1):rod(g,(x,.075,s*.09),(x,.075,s*.097),.012,GOLD)
    return g

def door():
    g=Mesh()
    for i in range(8):box(g,0.,.0,-.438+.125*i,.049,1.422,.122,OAK if i%3 else BARK)
    for h in (.19,1.19):box(g,.035,h,0.,.021,.108,1.045,ASH)
    for z in (-.334,.334):
        for h in (.24,1.23):rod(g,(-.024,h,z),(-.038,h,z),.018,GOLD)
    for i in range(4):
        rod(g,(.046,.238+i*.016,-.456),(.046,1.133+i*.016,.456),.012,BARK)
    return g


def lantern():
    g=Mesh()
    # Silk over thin metallic ribs, suspended from a crook in the lintel.
    lathe(g,[(0.,0.),(.083,0.),(.083,.042),(.115,.096),(.132,.219),
             (.12,.345),(.079,.388),(.079,.422),(0.,.422)],
          [ASH,RED,SUN,WARM,WARM,SUN,RED,ASH])
    for j in range(14):
        y=.071+.0215*j
        r=.133-.022*((y-.217)/.149)**2
        lathe(g,[(r,y),(r+.001,y+.0035)],[(206,109,41)])
    for h in (.017,.383):rod(g,(0.,h,0.),(0.,h+.009,0.),.087,GOLD,24)
    rod(g,(0.,.419,0.),(0.,1.12,0.),.0063,ASH)
    return g


def fire():
    g=Mesh()
    for i in range(6):
        l,x,z=[(1.01,.0,.0),(.626,-.127,.021),(.697,.123,.02),(.476,.152,-.097),
               (.533,.014,-.117),(.594,-.06,.117)][i]
        row=[]
        for j,r in enumerate((.057,.101,.073,.057,.036,.026,.006,.0)):
            y=l*j/7.
            row.append((x+.059*sin(1.317*j+i),y,z+.027*cos(j+i),r))
        for j in range(7):
            for k in range(10):
                def point(s,t):
                    a,b,c,d=row[s]
                    return a+d*cos(pi*.2*t),b,c+d*sin(pi*.2*t)
                v=[point(j,k+1),point(j,k),point(j+1,k),point(j+1,k+1)]
                g.quad("ink",v,col=(WARM,WARM,SUN,(255,124,30),(248,83,19),RED,RED)[j])
    return g


def smoke():
    g=Mesh()
    for i in range(10):
        a=i*.71
        d=.112+.0235*i
        shade=49+8*i
        orb(g,.071*sin(a),.159*i,.11*cos(a),d,d*.83,d*.80,
            (shade+8,shade,shade+2),tilt=.22*cos(a),sides=14,rings=7)
    return g


def cat():
    g=Mesh()
    fur=(178,76,36)
    gleam=(251,193,114)
    # Ginger cat with a white bib. Its chest rests against the crook of Ide's arm.
    orb(g,-.039,.08,0.,.185,.092,.079,fur,.08)
    for s in (-1,1):
        orb(g,-.144,.042,s*.048,.077,.055,.031,fur,-.09)
        orb(g,.082,.001,s*.049,.024,.091,.022,fur,.21)
        orb(g,.098,-.07,s*.049,.031,.021,.024,RICE)
    orb(g,.11,.115,.0,.065,.108,.068,gleam,-.1)
    orb(g,.139,.178,0.,.069,.063,.079,fur)
    orb(g,.165,.158,.0,.047,.036,.052,RICE)
    for s in (-1,1):
        p=[(.15,.225,s*.015),(.13,.208,s*.069),(.113,.281,s*.07),(.091,.203,s*.053)]
        for a,b,c,col in [(0,1,2,gleam),(3,0,2,fur),(1,3,2,fur)]:
            for sign in (-1,1):
                g.tris("ink",p,[(a,b,c)[::sign]],[(0.,0.)]*4,col)
        orb(g,.198,.185,s*.032,.007,.012,.012,(93,127,51))
        orb(g,.203,.185,s*.032,.004,.010,.003,SOOT)
        orb(g,.207,.191,s*.034,.0024,.0024,.0024,RICE)
        for y in (.152,.159,.166):
            rod(g,(.206,y,s*.029),(.214,y-.012,s*.091),.0007,PAPER,5)
        for i in range(4):
            rod(g,(-.015-.042*i,.155,s*.011),(.006-.042*i,.112,s*.073),.007,BARK)
    orb(g,.211,.163,.0,.006,.004,.009,(192,98,82))
    q=[(-.171,.091,0.),(-.236,.103,0.),(-.267,.068,0.),(-.28,-.017,.013),
       (-.253,-.068,.03),(-.226,-.069,.042)]
    for i,(a,b) in enumerate(zip(q,q[1:])):
        rod(g,a,b,.019-.0018*i,fur if i%2 else BARK)
    return g


def pigeon():
    g=Mesh()
    pearl=(171,179,188)
    slate=(88,98,137)
    neck=(45,116,124)
    eye=(229,101,31)
    orb(g,-.028,.101,.0,.124,.061,.057,slate,.224)
    orb(g,.005,.104,.0,.083,.065,.059,pearl,.3)
    orb(g,.056,.145,.0,.052,.068,.047,neck,-.262)
    orb(g,.059,.173,.0,.044,.049,.042,slate,-.248)
    orb(g,.074,.209,.0,.039,.036,.035,BLUE)
    rod(g,(.099,.204,0.),(.144,.198,.0),.007,SOOT,7)
    orb(g,.111,.21,.0,.011,.005,.009,pearl)
    for s in (-1,1):
        orb(g,.085,.212,s*.032,.007,.007,.004,eye)
        orb(g,.086,.212,s*.035,.004,.004,.002,SOOT)
        for z in (.008,.022,.034):
            orb(g,-.15,.09,z*s,.104,.009,.011,BLUE if z!=.022 else slate,.095)
        rod(g,(-.009,.065,.024*s),(-.029,.028,.024*s),.005,RED)
        rod(g,(-.029,.028,.024*s),(-.018,.004,.024*s),.004,RED)
        for z in (-.013,.0,.013):
            rod(g,(-.018,.004,.024*s),(.019,.003,.024*s+z),.0025,RED,7)
        rod(g,(-.018,.004,.024*s),(-.041,.003,.024*s),.0025,RED,7)
        # Woven ankle cuff supports the message case, even in flight.
        rod(g,(-.027,.027,.024*s),(-.023,.037,.024*s),.007,GOLD)
    return g


def wing(s):
    g=Mesh()
    for i in range(11):
        t=i/10
        col=((76,91,118),(114,127,149),(151,162,175))[i%3]
        orb(g,-.081+.12*t,-.014,.113*s,.018,.009,.122-.029*t,col,.12)
        orb(g,-.081+.12*t,-.003,.052*s,.019,.011,.072,(45,53,78),.11)
    orb(g,-.014,.007,.036*s,.086,.022,.067,(133,143,166),.15)
    return g


def scroll():
    g=Mesh()
    box(g,0.,-.054,0.,.217,.108,.002,RICE)
    for s in (-1,1):
        rod(g,(s*.103,-.059,.0),(s*.103,.059,.0),.006,PAPER)
    for i in range(13):
        for j in range(5):
            if (i+j*3)%9==2:continue
            x=.082-.013*i;y=.034-.014*j
            for k in range(2+(i+j)%2):
                rod(g,(x-.004,y+.003-.003*k,-.002),(x+.003,y+.004-.003*k,-.002),.00088,ASH,5)
    box(g,-.078,-.046,-.0015,.017,.014,.0015,RED)
    return g


def tube(long=False):
    g=Mesh()
    s=2.8 if long else 1.
    for x1,x2,r,c in ((-.059,.055,.012,BARK),(-.037,.033,.0124,BLUE),(.036,.044,.013,GOLD),
                      (-.05,-.045,.014,GOLD),(.052,.065,.013,RED)):
        rod(g,(x1*s,0.,0.),(x2*s,0.,0.),r*s,c,18)
    return g

def cup():
    g=Mesh()
    lathe(g,[(0.,.0),(.029,.0),(.029,.008),(.023,.009),(.038,.034),
             (.04,.037),(.037,.04),(.033,.037),(.029,.032),(.0,.032)],
          [BARK,ASH,GOLD,RED,PLUM,GOLD,SUN,RED,(234,190,141)])
    lathe(g,[(.031,.021),(.033,.024)],[GOLD])
    return g


from human_fit import table
from root_walk import legs
from camp_shadows_assets import rig as town

# Frames are addressed by key within this single bank. All footsteps and
# gestures are measured in metres before conversion to each person's rig.
ANGLES={"ide":"trav_tamotsu","judge":"side_norie","tsune":"side_tsune","clerk":"side_clerk",
        "child":"side_kitechild","rin":"side_akodorin","iuchi":"side_hiroichi"}
SIZE={k:np.array(table("native_chara/roster.json")[key]["proportions"])*.01125 for k,key in ANGLES.items()}
SIZE["ide"]*=np.array([1.14,1.,1.14])
PACES=8
STRIDE=.316
FRAMES=8*11+1


def travel(f):
    # Smooth start and stop without slowing down in the middle.
    t=f/11.
    return t*t*.5 if t<1. else t-.5 if t<=7 else 7.-.5*(8.-t)**2


def feet(f,s,d):
    p=travel(f)
    k=2*np.floor((p+.5-(s>0))*.5)+int(s>0)
    q=smooth(p,k+.5,k+1.5)
    x=(1.-q)*max(.0,k)+q*min(k+2.,7.)-p
    return np.array([x*d*STRIDE+.011*s,.065*sin(pi*q),s*.091])


def pitch(j,f):
    t=smooth(f,0.,42.)
    if j=="glass": return .06,-.04+.19*t
    if j=="catch":return .2+.24*sin(pi*t),.3-.15*t
    if j=="carry":return .094+.054*sin(.22*f),.19-.18*t
    if j=="drag":return .096+.034*cos(pi*travel(f)),.084
    if j=="judge":return .357+.008*sin(.21*f),.284
    if j in ("clerk","child","run"):return .205,.05
    if j=="approach":return .104+.11*(1.-t),-.117*(1.-t)
    if j=="dust":return .077+.204*sin(pi*t),.196*sin(pi*t)
    return .056+.013*sin(.17*f),.037+.038*sin(.15*f)


def grip(j,f,s):
    t=smooth(f,0.,42.)
    walk=travel(f) if j in ("drag","judge","clerk","child","run","approach","carry") else .0
    swing=.12*s*sin(pi*walk)
    p=[.116+swing,.719+.06*abs(swing),.191*s]
    axis=[.42,-1.,.011*s]
    normal=Z
    curl=.109
    if j=="drag":
        p=[.351 if s>0 else .370,(.983 if s>0 else .933)+.002*cos(2.*pi*walk),.082*s]
        axis=[1.,.29,-.17*s]
        normal=[0.,1.,0.]
        curl=.52
    if j=="judge":
        p=[.207+swing,.617,.152*s]
    if j in ("clerk","child","run","approach","carry"):
        p=[.179+swing,.758+.44*swing,.184*s]
        axis=[1.,swing+.05,.0]
        if j=="child":p[1]-=.138
        if s>0 and j in ("clerk","child"):
            p=[.211,.99 if j=="clerk" else .814,.023]
            axis=[-.20,.32,-1.]
            normal=Y
    if j in ("host","drink") and s<0:
        u=smooth(f,6.,29.)
        p=[.309-.108*u, .82+.275*u, -.146+.077*u]
        axis=[1.,.23,.39];normal=Y;curl=.283
    if j in ("carry","cat"):
        if s>0:
            p=[.239,.888,.126];axis=[.9,.21,-.51];normal=-Y;curl=.224
        elif j=="cat":
            u=sin(pi*t)
            p=[.152+.118*u,.781+.307*u,-.217+.115*u]
            axis=[.73,.57*u,.0]
    if j in ("catch","read"):
        loose=1.-smooth(f,.0,21.) if j=="catch" else .0
        lift=smooth(f,23.,42.) if j=="catch" else 1.
        p=[.343+.106*(1.-lift),.732+.328*lift,.124*s]
        p[1]+=.106*loose
        p[2]+=.046*s*loose
        axis=[.5,.09+.31*lift,-.51*s]
        normal=X;curl=.292
    if j=="dust" and s<0:
        u=sin(pi*t)
        p=[.158+.111*u,.784+.246*u,-.146+.095*u]
        axis=[1.,.28*u,.26*u];normal=-Y
    if j=="glass":
        p=[(.246 if s>0 else .371)-.061*t,1.085-.277*t,.044*s]
        axis=[.701,.37,-.76*s];normal=-Y;curl=.324
    return np.array(p),orientation(axis,normal),curl


def pose(role,j,f):
    size=SIZE[role]
    parts,named=town()
    walk=j in ("drag","judge","clerk","child","run","approach","carry")
    pace=travel(f) if walk else .0
    sole=[feet(f,s,-1 if j in ("drag","judge") else 1) if walk
          else np.array([s*.035,.0,s*.092]) for s in (-1,1)]
    lean,nod=pitch(j,f)
    hip=np.array([.0,57.34*size[1]-.03*abs(lean),(.005 if j=='judge' else .017)*cos(pi*pace) if walk else .0])
    for i,ankle in enumerate(sole):
        x,y,z=(ankle-hip)/size
        hip[1]=min(hip[1],ankle[1]+size[1]*(5.92+max(.0,51.73**2-x*x-(z-(i*2-1)*5.6)**2)**.5))
    world,goals,row={},{},[]
    for b in parts:
        n=b['name']
        k=dict(b['keys'][2186])
        parent=world.get(b['parent'],np.eye(4))
        s=1 if n[-2 if n.startswith(FINGERS) else -1]=="F" else -1
        if n in ("pelvis","sheathed"):k["p"]=hip/size
        if n in ("spine","head"):
            yaw=.067*sin(f*.11)+(.172 if j=="cat" else 0.)
            goals[n]=(local_matrix(k)@parent)[:3,:3]@matrix(Z,-lean if n=="spine" else -nod)@matrix(Y,yaw if n=="head" else 0.)
        if n.startswith("thigh"):
            ankle=sole[int(s>0)]/size+Y*6.
            legs(b,named,(local_matrix(k)@parent)[3,:3],ankle,goals,s,0.)
        if n.startswith(("upper","hand")+FINGERS):
            wrist,rot,curl=grip(j,f,s)
            if n.startswith("upper"):
                reach(b,named,(local_matrix(k)@parent)[3,:3],wrist/size,goals,np.array([-.45,-.65,.383*s]))
            else:
                if n.startswith(FINGERS):rot=matrix(X,curl*s*int(n[-1]))@rot
                goals[n]=b['bind'][:3,:3]@rot
        if n in goals:
            k['q']=quaternion((goals[n][:3,:3]@np.linalg.inv(parent[:3,:3]))/np.array(k['s'])[:,None])
        if j=="host" and f==0:
            q=np.array(k['q'])
            if q[np.argmax(np.abs(q))]<0:k['q']=-q
        world[b["id"]]=local_matrix(k)@parent
        row.append(k)
    return row


# Separate bank: the four rear joints rotate under the hock in the stock pony rig.
def kick(parts,f):
    from quarry_motion import blend
    lift=smooth(f,4.,15.)-smooth(f,31.,43.)
    lash=smooth(f,15.,20.)-smooth(f,22.,35.)
    keys=[]
    for b in parts:
        k=blend(b['keys'][0],b['keys'][0],0.)
        n=b["name"]
        pivot=np.array([22.,.0,.0])
        alpha=-.054*lift
        if n.startswith("rear_leg"):
            pivot=b["bind"][3,:3]
            alpha=-.385*lift-.792*lash
            k["p"]=k["p"]+[.0,3.4*lift,.0]
        elif n.startswith("front_leg"): alpha=.0
        elif n in ("neck","head"):
            pivot=np.array([22.,58.,0.]);alpha=-.337*lift
        elif n.startswith("tail"):
            pivot=parts[3]['bind'][3,:3];alpha=-.262*lift
        turn=matrix(Z,alpha)
        if n.startswith("tail"):turn=turn@matrix(Y,.617*lift)
        k["p"]=pivot+(k["p"]-pivot)@turn
        k["q"]=quaternion(local_matrix(dict(k,s=np.ones(3)))[:3,:3]@turn)
        if f==0 and k["q"][np.argmax(np.abs(k["q"]))]<0:k["q"]=-k["q"]
        keys.append(k)
    return keys


CLIPS=[
    ("ide","host",43), ("tsune","drink",43), ("ide","drag",FRAMES), ("judge","judge",FRAMES),
    ("ide","run",FRAMES), ("clerk","clerk",FRAMES), ("child","child",FRAMES), ("ide","cat",43),
    ("tsune","catch",43), ("tsune","read",43), ("rin","approach",FRAMES), ("rin","dust",43),
    ("iuchi","glass",43), ("ide","carry",FRAMES)]


def gestures(folder):
    pony=rig("native_foe/EP172")
    (folder/"ide_inn_kick.mot").write_bytes(bank(pony,(kick(pony,f) for f in range(44))))
    frames=(pose(role,j,f) for role,j,end in CLIPS for f in range(end))
    (folder/"ide_inn_rescue.mot").write_bytes(bank(town()[0],frames))

FIGURES={"cup":cup,"east":plaster,"panel":screen,"beam":beam,"door":door,
         "lantern":lantern,"fire":fire,"smoke":smoke,"cat":cat,"pigeon":pigeon,
         "wing_n":lambda:wing(-1.),"wing_f":lambda:wing(1.),"tube":tube,"letter":scroll,"glass":lambda:tube(True)}


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    gestures(folder)
    for name,make in FIGURES.items():art(folder,"ide_inn_"+name,make(),name in ("lantern","fire"))


if __name__=="__main__":
    build(Path(sys.argv[1]))
