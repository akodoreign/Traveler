"""The Wall at night. Local meshes in metres, and motion on the shipped rigs."""
from math import sin,cos,pi
from pathlib import Path
import sys
import numpy as np

from borders.mesh import Mesh
from broken_shrine_assets import reach
from borrowed_body_assets import bank
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
import human_fit as h
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from lion_wood import lathe
from river_charge_assets import art
from wall_rites_assets import rod,box

SENTRY="native_environment/wallwatch_sentry"
CLIMB="native_environment/wallwatch_climb"
GOLD=(205,156,65)
HONEY=(196,129,66)
WOOD=(98,49,25)
RED=(144,42,30)
INK=(32,27,42)
IRON=(87,99,117)
WHITE=(205,210,198)


def cord(g,p,r,c,sides=7):
    for a,b in zip(p,p[1:]):rod(g,a,b,r,c,sides)


def yari():
    g=Mesh()
    lathe(g,[(0.,0.),(.019,0.),(.017,.047),(.0123,.057),(.0123,1.613),(.022,1.62),
             (.014,1.684),(0.,1.684)],[IRON,INK,GOLD,WOOD,GOLD,IRON,WHITE])
    for i in range(11):
        y=1.477+i*.012
        rod(g,(0.,y,0.),(0.,y+.009,0.),.016,RED if i<9 else GOLD)
    for s in (-1,1):
        p=[(0.,1.664,0.),(.039*s,1.759,0.),(0.,2.084,0.),(0.,1.776,.012)]
        for b in (-1,1):
            q=[(x,y,z*b) for x,y,z in p]
            g.tris("ink",q,[(0,1,3),(1,2,3),(1,0,3),(2,1,3)],[(0.,0.)]*4,
                   WHITE if b*s<0 else (142,165,184))
    for i in range(4):
        l=.19-.027*i
        cord(g,[(0.,1.617,0.),(-.039-i*.006,1.56,.017),(-.044-i*.012,1.6-l,.014)],.004,RED)
    return g


def case():
    g=Mesh()
    lathe(g,[(0.,-.31),(.054,-.31),(.058,-.297),(.054,-.277),(.054,.242),
             (.059,.244),(.059,.3),(.054,.309),(0.,.309)],
          [WOOD,GOLD,INK,(103,58,32),GOLD,WOOD,GOLD,WOOD])
    for y in (-.262,-.235,.187,.219,.259,.29):
        rod(g,(0.,y,0.),(0.,y+.008,0.),.061 if y>.22 else .056,GOLD if y!=.187 else RED)
    # Leather keeper tabs on the armour, and raised seam on the oiled tube.
    for y in (-.231,.182):
        for s in (-1.,1.):
            rod(g,(s*.042,y,.0),(s*.097,y,.116),.014,WOOD)
            rod(g,(s*.049,y,.007),(s*.066,y,.046),.015,GOLD)
    rod(g,(0.,-.25,-.052),(0.,.23,-.052),.0039,HONEY)
    for i in range(23):
        y=-.191+i*.0165
        t=3.64*i
        rod(g,(.054*cos(t),y,.054*sin(t)),(.054*cos(t),y+.007,.054*sin(t)),
            .0026,(127,153,174))
    return g


def hooks():
    g=Mesh()
    # Back of the merlon to the outer lip at z13.05. An iron fluke
    # catches on the low seat between the crenellations.
    for side in (-1.,1.):
        p=[(0.,.019,.063),(.154*side,.014,.063),(.182*side,.004,-.018),
           (.158*side,-.114,-.064),(.129*side,-.16,.012)]
        cord(g,p,.018,IRON)
    rod(g,(0.,.02,.03),(0.,.024,.627),.022,IRON)
    cord(g,[(0.,.024,.575),(0.,.027,.782),(0.,-.048,.853),
            (0.,-.421,.875),(0.,-.422,1.572),(0.,-.492,1.65),(0.,-7.475,1.65)],.017,HONEY)
    for i in range(4):
        rod(g,(0.,.023,.49+i*.03),(0.,.023,.512+i*.03),.029,WOOD)
    for s in (-1.,1.):
        cord(g,[(0.,-.48,1.613),(s*.197,-.87,1.65),(s*.197,-7.46,1.65)],.013,HONEY)
    for i in range(16):
        a=.195*i
        rod(g,(0.,-.62-2*a,1.65),(0.,-.65-2*a,1.65),.026,WOOD)
    return g


def hat():
    g=Mesh()
    # Two faces joined at the rim, bound with darker willow ribs.
    lathe(g,[(0.,.169),(.095,.146),(.249,.075),(.428,.0),(.427,-.009),(.243,.061),
             (.089,.134),(0.,.153)],[(232,186,86),(223,169,72),(192,134,52),WOOD,
             (138,85,36),(162,97,36),(178,115,54)],52)
    for i in range(48):
        a=i*pi/24
        p=[(u*cos(a),y,u*sin(a)) for u,y in ((.057,.16),(.098,.146),(.248,.075),(.43,.0))]
        cord(g,p,.0039,(244,201,105) if i%3 else (153,93,32))
    for r,y in ((.074,.158),(.102,.147),(.347,.034),(.407,.009),(.426,.0)):
        cord(g,[(r*cos(a),y,r*sin(a)) for a in np.linspace(0.,pi*2.,49)],.0047,
             (126,70,29) if r>.11 else RED)
    return g


def drum():
    g=Mesh()
    for s in (-1.,1.):
        rod(g,(-.33,.018,.186*s),(.218,.85,.186*s),.037,WOOD)
        rod(g,(.33,.018,.186*s),(-.218,.85,.186*s),.037,WOOD)
    box(g,0.,.407,0.,.069,.064,.455,RED)
    for r,y,c in ((.424,0.,RED),(.409,.135,WOOD),(.371,.235,RED),(.348,.245,GOLD),(.32,.253,(232,201,143))):
        rod(g,(0.,.982,-y-.023),(0.,.982,y+.023),r,c,40)
    for s in (-1,1):
        for a in np.linspace(0.,2*pi,27)[:-1]:
            rod(g,(.333*cos(a),.982+.333*sin(a),s*.26),(.333*cos(a),.982+.333*sin(a),s*.281),.014,INK)
    return g


def map_scroll():
    g=Mesh()
    # x runs along the sheet, z up the valley. A faded river, the single
    # vermilion route over the pass, the lost castle and a family seal.
    box(g,0.,-.009,0.,.456,.009,.275,(224,186,113))
    for s in (-1.,1.):
        rod(g,(.225*s,.003,-.158),(.225*s,.003,.158),.013,WOOD)
        rod(g,(.225*s,.003,-.14),(.225*s,.003,.14),.014,(229,197,134))
        box(g,0.,0.,s*.124,.403,.001,.002,WOOD)
        box(g,.204*s,0.,0.,.002,.001,.25,WOOD)
    rng=np.random.default_rng(100)
    for i in range(23):
        x,z=rng.uniform(-.183,.184),rng.uniform(-.093,.086)
        r=.014+rng.random()*.02
        if abs(z+.16*x)<.048:continue
        cord(g,[(x-r*.59,.001,z),(x,.001,z+.711*r),(x+r*.55,.001,z)],.0016,(89,89,69))
    river=[(-.072+.033*sin(t*37.)+.016*sin(t*66.),.001,t) for t in np.linspace(-.124,.124,37)]
    cord(g,river,.003,(66,118,139))
    trail=[(-.185,.081),(-.138,.061),(-.11,.037),(-.042,.022),(-.008,-.015),
           (.03,.014),(.071,-.012),(.119,-.007),(.16,-.046)]
    cord(g,[(x,.004,z) for x,z in trail],.0028,(126,37,28))
    for x,z in trail[::2]:
        rod(g,(x,.003,z),(x,.007,z),.0058,RED)
    for i in range(3):
        box(g,.164,.002,-.054-i*.013,.062-.014*i,.004,.005,INK)
        box(g,.164,.001,-.059-i*.013,.042-.011*i,.005,.009,WOOD)
    for x in (-.184,-.176,-.167):
        box(g,x,.001,-.084,.004,.002,.028,RED)
    return g


def rain():
    g=Mesh()
    rng=np.random.default_rng(103)
    for _ in range(367):
        p=rng.uniform((-6.,-2.,-5.),(6.,3.,5.))
        rod(g,p,p+[-.022,.126,.009],.0014,(133,158,164),3)
    return g

NAMES=("trav_natsuko","side_sachiko","side_ryoichi")
SIZE=[.01125*np.array(h.table("native_chara/roster.json")[name]["proportions"])*
      ([1.075,1.,1.075] if not i else [1.,1.,1.]) for i,name in enumerate(NAMES)]
PARTS=h.motion("native_environment/vigil_steps")
BONES={p["name"]:p for p in PARTS}
BASE=(-.0016,.00528,.00506)
COIL=(.0465,.039)
PAPER=.966
AIM=np.array([.353,1.009,-.21])
GAP=.674


def sentry(who,f):
    # Frame groups: 0-80 lean to alert, 81-160 brace, 161-240 draw the
    # injured arm in, 241-320 open map. Sachiko 321..400 looks down and
    # signals the breach. Ryoichi 401..460 points then 461..580 binds.
    size=SIZE[who]
    base=Y*BASE[who]
    t=sin(f*.0733)
    take=smooth(f,5.,73.)
    brace=smooth(f,84.,152.)
    hurt=smooth(f,171.,226.)
    chart=smooth(f,242.,320.)
    bind=smooth(f,462.,495.)-smooth(f,546.,580.)
    wave=smooth(f,324.,356.)-smooth(f,377.,400.)
    point=smooth(f,403.,428.)-smooth(f,437.,456.)
    listen=smooth(f,282.,317.)
    if who==0:
        bend=.186-.142*take+.069*brace+.029*hurt-.078*chart
        gaze=.067-.092*take+.267*brace+.26*hurt-.153*chart
        turn=.481*(smooth(f,0.,36.)-smooth(f,44.,80.))+.363*listen
    elif who==1:
        bend=.024+.234*wave
        gaze=.11+.297*wave
        turn=.61-.64*wave
    else:
        bend=.057+.223*bind+.038*point
        gaze=.127-.206*point+.282*bind
        turn=.342-.617*point-.45*bind
    def wrist(s):
        free=np.array([.117,.709*size[1]/.01125,s*.184])
        fingers=[.523,-.79,-.057*s]
        twist=Z
        if who==0 and f<=160:
            if s<0:
                # The blade stays upright. Only the upper hand slides
                # along the haft while the scout rises off it.
                grip=np.array([.298,1.013+.098*take,-.151])
                return grip+[-COIL[0],0.,s*COIL[1]],orientation([1,0,0],Z),.552,1.057
            free+=np.array([.098,.13,-.1])*(1.-take)+np.array([.015,.092,.0])*brace
        if who==0 and 160<f<=240:
            if s<0:
                free=AIM
                fingers=[.922,.055,-.09]
            else:
                free+=np.array([.11,.185,-.12])*hurt
                fingers=[.68,.71,-.16]
        if who==0 and f>=241:
            free=np.array([.241,PAPER-.039,s*(.135+.034*chart)])
            fingers=[1.,.041,.0]
            return free,orientation(fingers,Z),.067,.27
        if who==1:
            if s>0:
                free+=np.array([.256,.333,-.046])*wave
                fingers=[.574+.383*wave,-.718+.536*wave,-.12]
            else:
                free+=np.array([.107,.126,-.037])*wave
        if who==2:
            if f>460:
                # One palm underneath the forearm. The other closes
                # over the linen, sliding back across the last turn.
                pull=smooth(f,492.,537.)
                center=np.array([GAP-.229,1.018,.21])
                if s>0:
                    goal=center+[-.104,.0747-.014*pull,.062]
                    fr=[.991,-.102,-.14]
                else:
                    goal=center+[-.105,-.0733,-.031]
                    fr=[.832,.032,.482]
                free+=(goal-free)*bind
                if s>0:free[2]+=.128*sin(pi*bind)
                fingers=np.asarray(fingers)*(1.-bind)+np.asarray(fr)*bind
            elif s>0:
                free+=np.array([.236,.359,.002])*point
                fingers=[.523+.4*point,-.79+point,.083]
        return free,orientation(fingers,twist),.146,.33
    goals,world,keys={},{},[]
    for b in PARTS:
        n=b["name"]
        k=dict(b["keys"][374])
        p=world.get(b["parent"],np.eye(4))
        if n in ("spine","head"):
            rot=(local_matrix(k)@p)[:3,:3]@matrix(Z,-bend if n=="spine" else -gaze-.037*t)
            if n=="head":rot=rot@matrix(Y,turn)
            goals[n]=rot
        if n.startswith(("upper","hand")+FINGERS):
            s=1 if n[-2 if n.startswith(FINGERS) else -1]=="F" else -1
            target,rot,other,thumb=wrist(s)
            if n.startswith("upper"):
                reach(b,BONES,(local_matrix(k)@p)[3,:3],(target-base)/size,goals,
                      np.array([-.431,-.638,.47*s]))
            else:
                if n.startswith(FINGERS):
                    rot=matrix(X,(thumb if n.startswith("thumb") else other)*s*int(n[-1]))@rot
                goals[n]=b["bind"][:3,:3]@rot
        if n in goals:
            k["q"]=quaternion(goals[n][:3,:3]@np.linalg.inv(p[:3,:3]))
            if f==0 and k["q"][np.argmax(np.abs(k["q"]))]<0:k["q"]=-k["q"]
        world[b["id"]]=local_matrix(k)@p
        keys.append(k)
    return keys


def people():
    return bank(PARTS,(sentry(0 if f<321 else 1 if f<401 else 2,f) for f in range(581)))


def attack():
    parts=h.motion("native_foe/EP100")
    def goblin(f):
        phase=sin(2*pi*f/60)
        grab=1.-smooth(f,61.,86.)
        fall=smooth(f,92.,144.)
        roll=matrix(Z,-1.83*pi*fall)@matrix(X,.73*sin(pi*fall))
        origin=np.array([0.,33.,0.])
        pose=[]
        for b in parts:
            n=b["name"]
            s=1 if n.endswith("-1") else -1
            if n.startswith("arm"):
                rot=matrix(X,-.21*s*grab)@matrix(Z,(2.081+.48*s*phase)*grab+
                     (.44+.49*s)*sin(pi*fall)+.3*(1.-grab))
            elif n.startswith("leg"):
                rot=matrix(Z,-.31*phase*s-.51*fall*s)
            else:rot=np.eye(3)
            t=b["bind"]
            q=quaternion(-t[:3,:3]@rot@roll)
            if f==0 and q[np.argmax(np.abs(q))]<0:q=-q
            pose.append(dict(q=q,s=(-1.,-1.,-1.),p=origin+(t[3,:3]-origin)@roll))
        return pose
    return bank(parts,(goblin(f) for f in range(145)))

def stain():
    g=Mesh()
    # A dark patch along the raised seam, seen from the injured side.
    cols=[(104,25,21),(167,50,37),(131,31,29)]
    for i in range(6):
        x=.221+i*.014
        y=1.031-i*.004
        z=-.259+.0028*i
        rod(g,(x,y,z),(x+.015,y-.004,z+.002),.004+.004*sin(i*.71),cols[i%3])
        if i in (1,3):
            cord(g,[(x,y,z),(x+.003,y-.014,z-.001),(x-.004,y-.021,z+.005)],.003,cols[0])
    return g


def linen():
    g=Mesh()
    # Tapered windings along +Z. The director scales this length from
    # the wrist back towards the elbow while Ryoichi turns his thumb.
    for j,c in enumerate(((189,169,141),WHITE,(233,215,175),(210,203,175),(178,164,148))):
        r=.035+.0023*j
        rod(g,(0.,0.,-.054+.022*j),(0.,0.,-.031+.022*j),r,c,24)
        rod(g,(0.,0.,-.055+.022*j),(0.,0.,-.052+.022*j),r+.001,(161,139,111),24)
    return g


PIECES={"yari":yari,"case":case,"hooks":hooks,"hat":hat,"wound":stain,
        "linen":linen,"map":map_scroll,"rain":rain,"drum":drum}


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for name,make in PIECES.items():art(folder,"wallwatch_"+name,make())
    (folder/"wallwatch_sentry.mot").write_bytes(people())
    (folder/"wallwatch_climb.mot").write_bytes(attack())


if __name__=="__main__":
    build(Path(sys.argv[1]))
