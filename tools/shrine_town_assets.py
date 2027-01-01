"""The fainted pilgrim, roof funding and back-gate key. World units in metres."""
from math import pi, cos, sin
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix, matrix, quaternion, smooth, unit
import human_fit as h
from kitsuki_hands import FINGERS, X, Y, Z, orientation
from river_charge_assets import art
from root_walk import legs
from wall_rites_assets import box,rod

PREFIX="shrine_town_"
CEDAR=(124,68,37)
RIDGE=(184,123,65)
BEAM=(77,42,30)
IRON=(62,65,73)
BRASS=(216,164,64)
GOLD=(244,206,102)
HEMP=(218,179,111)


def loop(g,x,y,z,r,t,c,n=20):
    def p(j):
        return (x+r*cos(2*pi*j/n),y+r*sin(2*pi*j/n),z)
    for j in range(n):rod(g,p(j),p(j+1),t,c,9)


def key():
    g=Mesh()
    # Grip centred at the top of the ring; bit 13 cm along local +X.
    loop(g,0.,-.017,0.,.021,.0047,GOLD)
    rod(g,(.017,-.017,0.),(.134,-.017,0.),.0055,BRASS)
    for x in (.029,.035,.081,.089):
        rod(g,(x-.002,-.017,0.),(x+.002,-.017,0.),.0084,GOLD)
    for x,l in ((.106,.015),(.117,.011),(.126,.017)):
        box(g,x,-.017-l,0.,.008,l,.006,GOLD)
    return g

def broom():
    g=Mesh()
    rod(g,(0.,.218,0.),(0.,1.294,0.),.013,RIDGE)
    for i in range(26):
        x=(i%13-6)*.016
        z=(i//13-.5)*.028
        a=[.104*x,.368,.217*z]
        b=[.61*x,.174,.73*z]
        tip=[1.14*x,.002+.006*sin(i*2.)**2,z-.017]
        c=(186+8*(i%5),134+9*(i%3),59+6*(i%4))
        for first,last in ((a,b),(b,tip)):rod(g,first,last,.009,c,6)
    for y,r in ((.347,.022),(.323,.026),(.253,.043),(.235,.046)):
        rod(g,(0.,y,0.),(0.,y+.012,0.),r,(113,42,25),14)
    return g


def herb():
    g=Mesh()
    rod(g,(-.015,0.,0.),(.045,-.006,0.),.0086,HEMP,9)
    for j in range(3):
        rod(g,(.041,-.005,.0),(.065-j*.004,-.006+.012*(j-1),.004*sin(j)),.0037,GOLD)
    return g


def purse():
    g=Mesh()
    for y,r,c in [(-.075,.035,(53,78,104)),(-.059,.041,(43,65,95)),
                  (-.042,.039,(55,84,109)),(-.024,.022,BRASS),(-.013,.027,(42,64,95))]:
        rod(g,(0.,y,.0),(0.,y+.019,.0),r,c,14)
    loop(g,.0,-.010,.0,.022,.0037,GOLD)
    return g

def post():
    g=Mesh()
    for x in (-.874,.874):
        box(g,x,0.,0.,.21,.13,.21,(112,109,104))
        box(g,x,.11,0.,.14,1.69,.14,CEDAR)
        box(g,x,1.534,0.,.193,.154,.188,BEAM)
        for y in (.278,1.223,1.609):
            box(g,x,y,0.,.159,.043,.159,IRON)
            for z in (-.08,.08):
                rod(g,(x,y+.022,z-.008),(x,y+.022,z+.008),.012,BRASS)
    box(g,0.,1.726,0.,2.09,.167,.244,CEDAR)
    box(g,0.,1.898,0.,2.243,.057,.311,IRON)
    box(g,0.,1.687,0.,2.12,.049,.24,RIDGE)
    return g

def door():
    g=Mesh()
    # Pivot on the upper road post, keyhole 1.263m from the hinge.
    for j in range(11):
        x=.069+.143*j
        c=(111+(j*17)%35,59+(j*11)%24,30+(j*9)%17)
        box(g,x,.024,0.,.14,1.604,.082,c)
        for r in (.026,-.048):
            box(g,x+r,.041,-.042,.003,1.55,.003,RIDGE)
    for z in (-.056,.056):
        for y in (.22,1.187):
            box(g,.785,y,z,1.56,.091,.03,IRON)
            for j in range(11):
                x=.069+.143*j
                rod(g,(x,y+.045,z-.022),(x,y+.045,z+.022),.013,BRASS)
        box(g,1.264,.614,z,.153,.219,.031,IRON)
        box(g,1.264,.646,z,.078,.15,.064,BRASS)
        rod(g,(1.264,.748,z-.037),(1.264,.748,z+.037),.019,(40,26,21))
        box(g,1.264,.698,z,.019,.051,.075,(40,26,21))
    for y in (.196,1.163):
        rod(g,(0.,y,0.),(0.,y+.182,0.),.057,IRON)
    return g

def frame():
    g=Mesh()
    # All four posts sit on the actual temple court; the beam ends stop
    # just in front of the shrine's original blue-tile eaves.
    for x in (-1.175,1.175):
        for z in (-.646,.646):
            box(g,x,0.,z,.143,.129,.143,(122,125,127))
            box(g,x,.125,z,.091,1.792+.093*z,.091,CEDAR)
            box(g,x,1.807+.093*z,z,.132,.055,.132,BEAM)
        rod(g,(x,1.847,-.80),(x,1.995,.789),.055,BEAM,8)
    for z in (-.646,.646):
        box(g,0.,1.843+.093*z,z,2.564,.093,.108,CEDAR)
    for x in (-.847,.87):
        rod(g,(x,1.847,-.80),(x,1.995,.789),.034,RIDGE,8)
    return g


def roof():
    g=Mesh()
    # Newly split cedar shakes laid in overlapping courses. The section
    # beneath the priest is deliberately clear on his first appearance.
    for j in range(6):
        z=.69-j*.289
        for k in range(14):
            x=(k-6.5)*.188
            c=(173+(17*k+j*19)%36,107+(k*13)%32,48+(k*3+j*13)%22)
            y=1.987+.093*z+.002*cos(4.*j+2.*k)
            box(g,x,y,z,.188,.034,.352,c)
            rod(g,(x-.033,y+.033,z-.123),(x-.033,y+.033,z+.089),.0037,HEMP,6)
            box(g,x,y+.021,z-.146,.059,.012,.012,BEAM)
    for x in (-1.344,1.344):
        rod(g,(x,1.922,-.975),(x,2.09,.879),.033,BEAM,8)
    return g


MODELS={"key":key,"broom":broom,"herb":herb,"purse":purse,
        "gate":post,"door":door,"frame":frame,"roof":roof}

TRAVELERS=("trav_natsuko","trav_rensei","trav_gendo","trav_shizue",
           "trav_haruki","trav_mitsue","trav_tamotsu","trav_sayo")
OLD="side_oldwoman"
DAUGHTER="side_pilgrimgirl"
PRIEST="side_oldpilgrim"
SUPPLY="native_environment/suitengu_kneel"
TRACKS=[("mother",OLD,147),("daughter",DAUGHTER,147),("priest",PRIEST,168)]
for traveler in TRAVELERS:
    TRACKS.extend([("kneel",traveler,147),("donate",traveler,108),("gate",traveler,91)])
SCALE={k:.01125*np.array(h.table("native_chara/roster.json")[k]["proportions"])
       for k in {a for _,a,_ in TRACKS}}


def posture(action,f):
    """Return seated base frame, spine tilt, nod and turn."""
    if action=="mother":
        u=smooth(f,101,143)
        # Lift her chin as the traveler loosens the collar, then sit upright.
        chin=smooth(f,46,81)
        return 125,.650-.569*u,.245-.662*chin+.335*u,0.
    if action=="daughter":
        u=smooth(f,76,141)
        return 125,.309-.186*u,.209-.178*u,.188-.352*u
    if action=="kneel":
        u=smooth(f,29,72)-smooth(f,105,140)
        return min(125,2*f),.084+.148*u,.242-.353*u,0.
    if action=="priest":
        if f<60:return -1,.219,.256,.163*sin(2*pi*f/59.)
        return -1,.219-.129*smooth(f,60,84),.256-.142*smooth(f,60,84),.0
    if action=="donate":
        return -1,.113+.074*sin(pi*f/107.),.212,.0
    if action=="gate":
        u=smooth(f,10,35)-smooth(f,58,84)
        return -1,.127+.106*u,.227+.068*u,-.169
    raise ValueError(action)


def mix(a,b,t):
    return np.asarray(a)+(np.asarray(b)-np.asarray(a))*t

def wrist(action,f,s,base):
    target=base+np.array([.076,-.258,.075*s])
    axis=[.127,-.901,.064*s]
    palm=-Z*s
    grip=.177
    if action=="mother":
        target=base+np.array([.065,-.249,.053*s])
        axis=[.32,-.838,.0]
    if action=="daughter":
        target=base+np.array([.207,-.076,-.083*s])
        axis=[.59,.483,-.042*s]
    if action=="kneel":
        rise=smooth(f,26,53)
        target=base+[.137,-.219,.073*s]
        if s<0:
            offer=smooth(f,64,90)-smooth(f,95,112)
            target=mix(target,base+[.213,-.057,.038],rise)
            target=mix(target,[.374,.530,-.041],offer)
            grip=.51-.34*smooth(f,90,105)
            axis=[1.,.041,0.]
            palm=Y
        else:
            target=mix(target,[.435,.496,.035],smooth(f,52,69)-smooth(f,76,100))
            axis=[.9,-.329,-.21]
    if action=="priest" and s<0:
        draw=sin(pi*f/30.) if f<60 else 0.
        target=[.176+draw*.074,.749,.133*draw-.249]
        axis=[.802,-.136,.096]
        grip=.665
    if action=="donate" and s<0 or action=="priest" and s>0:
        t=f if s<0 else f-60
        reach_coin=smooth(t,0,18)-smooth(t,27,49)
        reach_key=smooth(t,57,74)-smooth(t,84,106)
        meet=reach_coin+reach_key
        target=mix(base+[.122,-.193,.083*s],[.288,.811,.184*s],meet)
        palm=Y
        axis=[1.,-.07,0.]
        grip=.332
    if action=="gate" and s<0:
        lift=smooth(f,3,27)-smooth(f,60,87)
        engage=smooth(f,24,37)-smooth(f,54,64)
        rot=1.22*(smooth(f,37,43)-smooth(f,47,53))
        target=mix(base+[.135,-.186,-.056],[.218+.076*engage,.765,-.192],lift)
        axis=[1.,0.,0.]
        palm=Z@matrix(X,rot)
        grip=.594
    return np.asarray(target),orientation(axis,palm),grip

def pose(action,actor,f):
    parts,named=rig()
    size=SCALE[actor]
    seat,lean,nod,yaw=posture(action,f)
    # The table and latch are fixed. Taller visitors have to stoop.
    bend=0.
    if action in ("gate","donate"):
        u=smooth(f,0,15)-smooth(f,66 if action=="gate" else 85,89 if action=="gate" else 107)
        bend=max(0.,size[1]*92.-1.012)*u
        lean+=bend*1.148
    source=parts if seat<0 else h.motion(SUPPLY)
    sample=2186 if seat<0 else seat+126
    src={b["name"]:b["keys"][sample] for b in source}
    world,goals,hands,row={},{},{},[]
    for b in parts:
        n=b["name"]
        key=dict(src[n])
        p=world.get(b["parent"],np.eye(4))
        s=1 if n.endswith("F") else -1
        if action in ("mother","daughter") and n.startswith("skirt"):
            # Lay the long backs of these civilian robes over the heels.
            j=min(int(n[5]),8-int(n[5]))
            top,hem=[(.075,.058),(.202,.109),(.211,.241),(.255,.398),(.365,.363)][j]
            a=top if n.endswith("a") else hem
            key["q"]=quaternion(matrix(Z,a)@local_matrix(key)[:3,:3]/key["s"][0])
        if bend>0 and n=="pelvis":
            key["p"]=np.array(key["p"])-Y*.631*bend/size[1]
        if bend>0 and n.startswith("thigh"):
            foot=h.frame("native_chara/town",2186)["foot"+n[-1]]
            legs(b,named,(local_matrix(key)@p)[3,:3],foot[3,:3],goals,s,.17)
        if n in ("spine","head"):
            tilt=nod if n=="head" else lean
            rot=(local_matrix(key)@p)[:3,:3]@matrix(Z,-tilt)@matrix(Y,yaw*(.7 if n=="head" else .3))
            key["q"]=quaternion(rot@p[:3,:3].T)
        if n.startswith("upper"):
            shoulder=(local_matrix(key)@p)[3,:3]
            hand=hands[s]=wrist(action,f,s,shoulder*size)
            reach(b,named,shoulder,hand[0]/size,goals,np.array([-.31,-.91,.471*s]))
        if n in goals:key["q"]=quaternion((goals[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            s=1 if n[-1 if n.startswith("hand") else -2]=="F" else -1
            _,rot,grip=hands[s]
            if n.startswith(FINGERS):
                strength=.394 if n.startswith("thumb") else grip
                rot=matrix(X,s*strength*int(n[-1]))@rot
            key["q"]=quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        world[b["id"]]=local_matrix(key)@p
        row.append(key)
    return row,{b["name"]:world[b["id"]] for b in parts}


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for key,make in MODELS.items():
        art(folder,PREFIX+key,make())
    rows=(pose(track,actor,f)[0] for track,actor,n in TRACKS for f in range(n))
    (folder/(PREFIX+"hands.mot")).write_bytes(bank(rig()[0],rows))


if __name__=="__main__":
    build(Path(sys.argv[1]))
