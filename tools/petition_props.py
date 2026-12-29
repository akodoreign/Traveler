"""The Masters' lacquer masks, council register and the yoriki's lunch."""
from math import cos, pi, sin
import numpy as np

from borders.mesh import Mesh
from court_frames import save, PROJECT, GOLD, BRONZE, CREAM, BLACK, DARK, RED
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from quarry_motion import blend
from ushimo_motion import hands

JADE=(23,112,90)
IVORY=(253,239,195)
INK=(19,18,26)


def mask(index):
    # Head-local. A lacquer shell that wraps around both temples. The
    # eyebrow cuts and gold ridge follow its camber rather than a flat card.
    g=Mesh()
    c=[(163,80,22),(22,91,158),(110,64,127),(179,36,28),(49,132,114)][index]

    def ring(i,t):
        w,h,z,y=[(.137,.156,.035,.107),(.139,.157,.063,.107),(.131,.15,.088,.107),
                 (.127,.147,.092,.107),(.094,.11,.129,.108),(.06,.07,.143,.11),(.002,.002,.154,.108)][i]
        return (w*cos(t)*(1+.18*sin(t)),y+h*sin(t),z)
    for j in range(6):
        for i in range(48):
            a=i*pi/24
            b=(i+1)*pi/24
            shade=[DARK,BRONZE,GOLD,c,c,c][j]
            g.quad("ink",[ring(j,a),ring(j,b),ring(j+1,b),ring(j+1,a)],col=shade)

    def stripe(chain,w,tint):
        for a,b in zip(chain,chain[1:]):
            g.tube("ink",a,b,w,7,col=tint)
    for s in (-1,1):
        stripe([(.015*s,.133,.154),(.073*s,.165,.142),(.116*s,.177,.11)],.012,IVORY)
        stripe([(.023*s,.119,.155),(.063*s,.127,.146),(.092*s,.137,.133)],.013,INK)
        stripe([(.043*s,.068,.149),(.075*s,.084,.138),(.103*s,.102,.122)],.007,GOLD)
        stripe([(.051*s,.045,.139),(.073*s,.058,.132)],.005,IVORY)
        stripe([(.117*s,.171,.092),(.143*s,.191,.056),(.135*s,.16,.005)],.009,BRONZE)
        stripe([(.135*s,.16,.005),(.135*s,.143,-.079)],.009,DARK)
    stripe([(-.03,.036,.142),(0.,.029,.15),(.03,.036,.142)],.007,INK)
    stripe([(0.,.136,.154),(0.,.084,.167)],.012,GOLD)
    # One symbol for each element. Earth, Water, Void, Fire and Air.
    if index==0:
        stripe([(-.043,.183,.144),(0.,.222,.13),(.043,.183,.144),(-.043,.183,.144)],.006,GOLD)
    if index==1:
        for h in (.187,.207):
            stripe([(-.045+.015*i,h+.007*sin(i),.144-.007*abs(i-3)) for i in range(7)],.005,IVORY)
    if index==2:
        stripe([(.027*cos(i*pi/10),.199+.027*sin(i*pi/10),.143-.012*sin(i*pi/10)) for i in range(21)],.006,GOLD)
    if index==3:
        for x in (-.023,0,.023):
            stripe([(x,.182,.144),(x-.009,.201,.139),(x+.008,.234-abs(x),.129)],.005,GOLD)
    if index==4:
        stripe([(-.041,.19,.14),(.023,.194,.14),(.036,.21,.136),(.01,.217,.134)],.006,IVORY)
    return g


def register():
    m=Mesh()
    m.box("ink",-.175,.175,-.025,.014,-.106,.106,col=(44,53,68),faces="nsewtb")
    m.box("ink",-.168,.168,.014,.028,-.095,.095,col=IVORY)
    for i in range(12):
        x=-.146+.024*i
        for j in range(4+i%3):
            z=-.074+.025*j
            m.box("ink",x,x+.009,.0282,.034,z,z+.019,col=INK if i else RED)
    m.box("ink",.11,.148,.029,.035,.039,.075,col=RED)
    return m


def rice():
    m=Mesh()
    # Small rounded triangle pressed in both palms.
    def point(t,z,s):
        r=.083*(1.-.121*sin(3.*t))*s
        return (r*cos(t),r*sin(t)*1.01,z)
    for side in (-1,1):
        levels=[(0.,1.),(.031,.976),(.048,.855),(.055,.602),(.058,.002)]
        for (z,s),(v,r) in zip(levels,levels[1:]):
            for j in range(33):
                a,b=j*2*pi/33,(j+1)*2*pi/33
                m.quad("ink",[point(a,z*side,s),point(b,z*side,s),point(b,v*side,r),point(a,v*side,r)][::side],
                       col=(248,245,219) if j%3 else (231,228,202))
        for j in range(28):
            x=.056*cos(j*2.4)*((j+1)/28)**.5
            y=.018+.053*sin(j*2.4)*((j+1)/28)**.5
            z=side*(.056-.006*((x/.06)**2+(y/.08)**2))
            m.tube("ink",(x,y,z),(x+.005*cos(j),y+.006*sin(j),z),.0039,5,col=(255,255,239))
    m.box("ink",-.037,.037,-.077,-.014,-.06,.06,col=(24,46,39),faces="nsewtb")
    return m


def sash():
    m=Mesh()
    # Silk from his left shoulder across the front to his right waist.
    anchors=[(.146,.425,-.086),(.146,.461,.01),(.141,.442,.097),
             (.099,.353,.156),(.018,.25,.183),(-.076,.142,.19),(-.159,.021,.14),(-.18,-.006,.04)]
    def point(i,t):
        x,y,z=anchors[i]
        return x+t,y-(.58*t if i>=2 else 0.),z
    for i in range(len(anchors)-1):
        for a,b,c in [(-.05,-.04,GOLD),(-.04,.04,JADE),(.04,.05,GOLD)]:
            q=[point(i,a),point(i+1,a),point(i+1,b),point(i,b)]
            for face in [q,q[::-1]]: m.quad("ink",face,col=c)
    m.tube("ink",(.042,.287,.174),(.042,.287,.198),.044,22,col=GOLD)
    m.tube("ink",(.042,.287,.198),(.042,.287,.202),.028,22,col=JADE)
    return m


def poses(parts):
    """A sweeping sleeve, registry check and a bite stopped halfway."""
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for t in range(160):
        act=t//40
        u=smooth(t%40,1,32)
        world,aim={},{}
        for i,b in enumerate(parts):
            name=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            key=blend(base,base,0.)
            bend=0.
            if name=="spine": bend=(-.045,-.16,-.055,-.063)[act]*u
            if name=="head": bend=(.021,-.16,-.104,.032)[act]*u
            if bend:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),bend)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                side=np.sign(shoulder[2])
                dest=(6.,48.,19.*side)
                start=np.array([1.3,61.62,13.73*side])
                if act==0 and side>0:
                    dest=(19.+11.*sin(pi*u),79.+17.*sin(pi*u),-4.+38.*u)
                if act==1: dest=(11.,70.,10.*side)
                if act==2:
                    # Keep the palms close at each end of the lift.
                    start=np.array([16.,73.,5.8*side])
                    dest=(15.,94.,5.1*side)
                if act==3: dest=(15.,69.,5.2*side)
                fraction=u if act or side<0 else smooth(t,1,11)
                hands(b,named,shoulder,start+(np.array(dest)-start)*fraction,aim)
            if name in aim:
                local=aim[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.: key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    return rows


if __name__=="__main__":
    from foe_fidgets import motion_bytes
    from hoshi_roofs import write
    from motfile import load
    root=PROJECT/"resource/native_environment"
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    write(root/"isawa_petition.mot",motion_bytes(parts,poses(parts)))
    for i in range(5): save(root,f"isawa_mask{i}",mask(i))
    for name,g in (("register",register()),("rice",rice()),("sash",sash())):
        save(root,"isawa_"+name,g)
