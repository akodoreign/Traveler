"""Fit the Cakon barge jump, shove, climb and hand-to-hand props in metres."""
from math import cos, sin, pi
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from camp_shadows_assets import rig
from drop_soup_motion import aim, local_matrix, matrix, quaternion, smooth, unit
import human_fit as h
from kitsuki_hands import FINGERS, X, Y, Z, orientation
from lion_wood import lathe
from river_charge_assets import art
from root_walk import legs
from wall_rites_assets import rod

PREFIX="cakon_"
SAYO="trav_sayo"
MAN="side_bargeman"
BUSHI="side_soshiofficer"
FISH="side_fishseller"
THUG="side_drunksailor"
# Each range is a continuous track sampled at 30Hz. Local +X faces forward.
TRACKS=[
    ("leap",SAYO,97),("call",MAN,97),
    ("answer",SAYO,42),("challenge",BUSHI,42),
    ("hand",SAYO,54),("take",BUSHI,54),
    ("tie",SAYO,54),("wound",BUSHI,54),
    ("fall",FISH,91),("left",THUG,91),("right",THUG,91),
    ("climb",FISH,149),("herb",SAYO,149),
]
SCALE={k:.01125*np.array(h.table("native_chara/roster.json")[k]["proportions"])
       for k in {a for _,a,_ in TRACKS}}
LIFT={k:(.0 if k==SAYO else .4287*d[1]) for k,d in SCALE.items()}
DECK=1.7717
BOARDS=2.0752
WATER=1.5791
BED=1.0752


def parabola(f):
    u=np.clip((f-19.)/19.,0.,1.)
    return DECK+(BOARDS-DECK)*u+4.905*(19/30)**2*u*(1.-u),4.61+1.65*u


def climb(f):
    return BED+smooth(f,4,60),5.23+.88*smooth(f,46,87)


def stance(track,f):
    # Pelvic compression, lean, head angle, twist and airborne offsets of each foot.
    down=lean=pitch=turn=0.
    feet=np.array([[.004,0.,-.068],[-.014,0.,.068]])
    if track=="leap":
        load=smooth(f,3,14)-smooth(f,14,19)
        land=smooth(f,36,41)-smooth(f,42,56)
        air=sin(pi*np.clip((f-19.)/19.,0.,1.))
        down=.115*load+.123*land+.011*air
        lean=.309*load+.357*land+.146*air
        pitch=-.54*lean+.133*smooth(f,52,72)+.071*sin(pi*smooth(f,74,95))
        turn=-.228*(smooth(f,42,55)-smooth(f,57,79))
        feet[0]+=[.162*air,.108*air,0.]
        feet[1]+=[-.136*air,.164*air,0.]
        for j in (0,1):
            feet[j,1]+=.068*sin(pi*smooth(f,48+10*j,58+10*j))
    elif track=="call":
        lean=.095*(smooth(f,5,33)-smooth(f,55,86))
        pitch=.10-.388*smooth(f,16,32)+.093*smooth(f,44,69)
    elif track in ("challenge","answer"):
        pitch=.13*sin(pi*f/41) if track=="challenge" else -.081
        turn=.061*sin(pi*f/41)
    elif track in ("hand","take","tie","wound"):
        lean=(.164 if track=="tie" else .108)*sin(pi*smooth(f,0,50))
        pitch=.28*smooth(f,1,18)-.245*smooth(f,36,53)
    elif track=="fall":
        wave=smooth(f,22,37)-smooth(f,42,58)
        down=.16*(smooth(f,45,51)-smooth(f,54,72))
        lean=-.361*wave+.279*smooth(f,52,69)
        pitch=-.182*wave
        feet[1,1]=.118*sin(pi*smooth(f,25,43))
        feet[0,1]=.082*sin(pi*smooth(f,29,48))
    elif track in ("left","right"):
        push=smooth(f,11,25)-smooth(f,34,58)
        lean=.164*push
        pitch=.361*smooth(f,31,55)
        feet[0,0]=.077
        feet[1,0]=-.089
    elif track=="climb":
        turn=-.19*(smooth(f,82,95)-smooth(f,95,114))
        bend=smooth(f,11,39)-smooth(f,43,79)
        lean=.18+1.052*bend-.125*smooth(f,68,97)
        down=.229*(smooth(f,19,37)-smooth(f,45,71))
        pitch=-.411*bend+.22*smooth(f,96,128)
        # Pull one foot onto the plank between the hands. Hold its world
        # position while the trailing foot steps through.
        level,z=climb(f)
        lift=smooth(f,15,33)
        step=smooth(f,31,39)
        release=smooth(f,65,87)
        fold=lift-smooth(f,36,58)
        brace=np.array([5.23+.104*fold+(.374-.104*fold)*step-z,
                        (BOARDS-level)*lift+.061*(lift-smooth(f,35,39)),-.059-.026*fold])
        feet[0]=brace+(feet[0]-brace)*release
        feet[0,1]+=.081*sin(pi*release)
        swing=sin(pi*smooth(f,42,71))
        feet[1]+=[.155*swing,.138*swing,0.]
    elif track=="herb":
        pitch=.38*(1.-smooth(f,5,65))+.203*smooth(f,100,130)
        lean=.193*(1.-smooth(f,4,67))+.102*smooth(f,99,127)
    return down,lean,pitch,turn,feet


def wrist(track,f,s):
    rest=np.array([.084,.724,.197*s])
    axis=np.array([.206,-.94,.05*s])
    palm=np.array([0.,0.,-1.*s])
    curl=.238
    if s==-1 and track in ("leap","answer","hand"):
        lift=sin(pi*smooth(f,9,41)) if track=="leap" else 0.
        at=np.array([.143,.768+.097*lift,-.29-.044*lift])
        u=smooth(f,0,18) if track=="hand" else 0.
        v=smooth(f,29,52) if track=="hand" else 0.
        at+=(np.array([.29,.817,-.154])-at)*u
        at+=(rest-at)*v
        return at,orientation([1.,-.135,0.],Z),.66-.45*v
    if track=="take" and s==1:
        u=smooth(f,6,23)
        v=smooth(f,30,52)
        at=rest+(np.array([.29,.817,.246])-rest)*u
        at+=(np.array([.142,.774,.284])-at)*v
        return at,orientation([1.,-.135,0.],-Z),.235+.43*u
    if track=="leap":
        spread=sin(pi*smooth(f,10,46))
        rest+=np.array([.086,.223,.197])*spread
        axis+=np.array([.039,.528,.829])*spread
    if track in ("call","challenge") and s<0:
        warn=(smooth(f,10,31)-smooth(f,63,88)) if track=="call" else sin(pi*smooth(f,0,41))
        rest+=np.array([.216,.383,-.018])*warn
        axis+=np.array([.788,1.151,0.])*warn
        curl-=.195*warn
    if track in ("tie","wound"):
        u=smooth(f,0,15)
        if track=="wound" and s==1:
            return rest+u*(np.array([.311,.881,.083])-rest),orientation(X,-Y),.29
        if track=="tie":
            up=smooth(f,14,24)-smooth(f,32,46)
            at=np.array([.299,.868+.056*s+.039*up,-.081+.056*s])
            return rest+u*(at-rest),orientation(X,-Y*s),.29
    if track in ("left","right"):
        contact=(track=="left" and s==1) or (track=="right" and s==-1)
        if contact:
            u=smooth(f,1,24)-smooth(f,33,51)
            at=np.array([.317,.907,s*.148])
            rest+=(at-rest)*u
            axis+=u*np.array([.795,1.126,0.])
            curl-=.202*u
        else:
            rest+=np.array([-.146,.061,s*.081])*sin(pi*smooth(f,7,48))
    if track=="fall":
        u=smooth(f,19,41)-smooth(f,46,65)
        rest+=np.array([.104,.348,s*.094])*u
        axis+=np.array([.137,1.278,s*.612])*u
    if track=="climb":
        level,z=climb(f)
        v=smooth(f,39,57)
        brace=np.array([5.52-z,BOARDS+.036-level,s*.155])
        rest=brace+(rest-brace)*v
        axis=X+(axis-X)*v
        palm=-Y+(palm+Y)*v
        curl=.029+.179*v
    if (track=="herb" and s==-1) or (track=="climb" and s==1):
        receive=track=="climb"
        u=smooth(f,100 if receive else 93,124)
        v=smooth(f,131,148)
        aim=np.array([.290,.808 if receive else .851,s*.151])
        end=np.array([.211,.947,.151]) if receive else rest
        at=rest+(aim-rest)*u
        at+=(end-at)*v
        return at,orientation(axis+(X-axis)*u,palm+((Y if receive else -Y)-palm)*u),curl*(1.-.64*u)
    return rest,orientation(axis,palm),curl


def pose(track,actor,f):
    scale=SCALE[actor]
    parts,named=rig()
    down,lean,pitch,yaw,feet=stance(track,f)
    hip=np.array([-.041*lean,59.082*scale[1]-down,.0])
    for j,foot in enumerate(feet):
        x,y,z=(foot-hip)/scale
        height=np.sqrt(max(0.,51.82**2-x*x-(z-(j*2-1)*5.5)**2))
        hip[1]=min(hip[1],foot[1]+scale[1]*(8.+height))
    hands=[wrist(track,f,s) for s in (-1,1)]
    world,goals,row={},{},[]
    for b in parts:
        n=b["name"]
        key=dict(b["keys"][2186])
        p=world.get(b["parent"],np.eye(4))
        s=1 if n.endswith("F") else -1
        if n in ("pelvis","sheathed"):
            key["p"]=hip/scale
        if n.startswith("thigh"):
            ankle=feet[int(s>0)]/scale+Y*6.
            start=(local_matrix(key)@p)[3,:3]
            if track=="climb" and s<0 and 12<f<61:
                # Open the leading knee sideways to clear the plank. Keeping
                # it straight ahead would fold the shin through the rail.
                out=smooth(f,12,23)-smooth(f,40,61)
                axis=unit(ankle-start)
                guide=np.array([1.-.78*out,.28*out,-.118-.84*out])
                angle=unit(guide-axis*(guide@axis))
                span=np.linalg.norm(ankle-start)
                forward=(26.5**2-25.5**2+span**2)/(2.*span)
                knee=start+axis*forward+angle*np.sqrt(max(0.,26.5**2-forward**2))
                shin,foot=named["shinN"],named["footN"]
                goals[n]=aim(b,shin,start,knee)
                goals["shinN"]=aim(shin,foot,knee,ankle)
                goals["footN"]=foot["bind"]
            else:
                legs(b,named,start,ankle,goals,s,min(.47,down*3.))
        if n.startswith("skirt") and n.endswith("b") and max(down,*feet[:,1])>.001:
            # Follow the advancing knee with the front panels, leaving the
            # two side seams loose as they fold under compression.
            u=sin(int(n[-2])*pi/4.)
            v=cos(int(n[-2])*pi/4.)
            tuck=min(.118,max(down,*feet[:,1]))
            delta=np.array([tuck*(.41+.52*v),tuck,0.16*tuck*u])
            key["p"]=np.array(key["p"])+(delta/scale)@p[:3,:3].T
        if n in ("spine","head"):
            head=n=="head"
            tilt=(pitch-.31*lean if head else lean)
            rot=(local_matrix(key)@p)[:3,:3]@matrix(Z,-tilt)@matrix(Y,yaw*(.77 if head else .23))
            key["q"]=quaternion(rot@p[:3,:3].T)
        if n.startswith("upper"):
            target=(hands[int(s>0)][0]-Y*LIFT[actor])/scale
            guide=np.array([-.31,-.91,.25*s])
            if track=="climb" and f<39:guide=np.array([-.48,-.31,s*.664])
            reach(b,named,(local_matrix(key)@p)[3,:3],target,goals,guide)
        if n in goals:key["q"]=quaternion((goals[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            s=1 if n[-1 if n.startswith("hand") else -2]=="F" else -1
            _,rot,curl=hands[int(s>0)]
            if n.startswith(FINGERS):
                amount=.42 if n.startswith("thumb") else curl
                rot=matrix(X,s*amount*int(n[-1]))@rot
            key["q"]=quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        world[b["id"]]=local_matrix(key)@p
        row.append(key)
    return row,{b["name"]:world[b["id"]] for b in parts}


def reed(g,path,r,c):
    for a,b in zip(path,path[1:]):
        rod(g,a,b,r,c,8)


def leaf(g,start,tip,width,c):
    point=np.array(start)
    delta=np.array(tip)-point
    side=np.cross(delta,Y)
    side=side/np.linalg.norm(side)*width
    arc=point+.46*delta+Y*.008
    for sign in (-1,1):
        q=arc+side*sign
        p=[point,q,np.array(tip),arc]
        g.quad("ink",p,col=c)
        g.quad("ink",p[::-1],col=c)


def herbs():
    g=Mesh()
    # The loop is wrapped twice, with room at the crown for two hands.
    wheat=(194,132,60)
    reedbrown=(123,72,35)
    lathe(g,[(0.,-.298),(.112,-.298),(.142,-.196),(.142,-.184),(.132,-.184),
             (.129,-.208),(0.,-.208)],[reedbrown,wheat,reedbrown,(213,159,76),reedbrown],48)
    for j in range(9):
        y=-.291+.012*j
        a=.118+.00342*j
        lathe(g,[(a-.004,y-.004),(a,y),(a-.002,y+.004)],[(137,88,43),(223,171,102)],48)
    for i in range(24):
        u=i*pi/12
        rod(g,(.113*cos(u),-.296,.113*sin(u)),(.143*cos(u),-.191,.143*sin(u)),.0031,reedbrown,6)
    for s in (-1,1):
        reed(g,[(0.,-.215,.139*s),(0.,-.092,.139*s),(0.,-.037,.126*s),
                (0.,-.010,.103*s),(0.,0.,.079*s)],.008,wheat)
    rod(g,(0.,0.,-.082),(0.,0.,.082),.011,reedbrown)
    for i in range(16):
        z=i*.010-.080
        rod(g,(0.,0.,z),(0.,0.,z+.004),.0118,wheat)
    for j in range(3):
        profile=[(.026*sin(t)*(1.+.14*cos(t)),-.183-.033*cos(t)) for t in np.linspace(0,pi,13)]
        lathe(g,profile,[(244-6*j,226-12*j,191-11*j)],18,x=.035+.041*(j==2),z=-.074+.057*j)
    for i in range(13):
        t=i*2.4
        stem=(-.036,-.208,.04*sin(t))
        tip=(-.074+.089*cos(t),-.084-.038*cos(t*2),.116*sin(t))
        rod(g,stem,tip,.0021,(93,114,48),6)
        leaf(g,stem,tip,.029,[(53,98,38),(123,151,63),(85,139,52)][i%3])
    return g


def leaf_stem():
    g=Mesh()
    rod(g,(-.063,0.,0.),(.066,0.,0.),.0036,(128,126,52))
    for j in range(5):
        x=j*.017-.034
        s=(-1)**j
        leaf(g,(x-.023,0.,.0),(x+.042,.017,.048*s),.016,(102,147-8*j,50))
    return g


def saya():
    g=Mesh()
    # Plain, with a small bronze throat and iron guard.
    def at(x):return (x,.17*x+.347*x*x,.0)
    reed(g,[at(x) for x in np.linspace(-.58,.06,27)],.021,(56,33,25))
    rod(g,at(.023),at(.063),.024,(141,91,53))
    rod(g,at(.058),at(.069),.044,(39,35,32),24)
    rod(g,at(.068),at(.265),.016,(49,42,36))
    for i in range(9):
        x=.075+.021*i
        rod(g,at(x),at(x+.01),.0176,(151,137,104))
    rod(g,at(.25),at(.269),.019,(142,92,43))
    return g


def strip():
    g=Mesh()
    for i in range(4):
        x=-.044+.014*i
        rod(g,(x,0.,0.),(x+.018,0.,0.),.0415+i*.0006,(239-7*i,226-8*i,193-7*i),24)
    reed(g,[(-.017,.018,-.035),(.007,.014,-.071),(.02,-.022,-.054)],.009,(239,222,193))
    return g


def splash():
    g=Mesh()
    # Broken arcs around the impact, separate curved jets and flying droplets.
    for i in range(21):
        a=i*2*pi/21
        x,z=cos(a),sin(a)
        def at(r,y):return (r*x,y,r*z)
        h=.141+.224*sin(a*5+.9)**2
        reed(g,[at(.194,0.),at(.263,h*.56),at(.342,h)],.009,(185,230,216))
        rod(g,at(.362,h+.033),at(.377,h+.048),.012,(222,246,231),7)
        for r in [.245,.376,.552]:
            if sin(a*3.+r*23.)<-.61:continue
            reed(g,[(r*cos(t),.016,r*sin(t)) for t in np.linspace(a,a+.270,4)],.007,
                 (145,206,202) if r>.45 else (221,245,238))
    return g


MODELS={"herbs":herbs,"saya":saya,"leaf":leaf_stem,"strip":strip,"splash":splash}


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for name,make in MODELS.items():
        art(folder,PREFIX+name,make())
    rows=(pose(track,actor,f)[0] for track,actor,n in TRACKS for f in range(n))
    (folder/(PREFIX+"wharf.mot")).write_bytes(bank(rig()[0],rows))


if __name__=="__main__":
    build(Path(sys.argv[1]))
