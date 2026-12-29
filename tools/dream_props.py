"""The White Gravel children's game, its broken counterpart, camellias and warning."""
from math import sin, cos, tau

from borders.mesh import Mesh
from court_frames import save, PROJECT, GOLD
from petition_props import INK, IVORY
from camellia_props import skin
from torii_props import box, line, poses

CRIMSON=(212,28,49)
RIM=(142,23,42)
JADE=(47,110,92)
PAPER=(236,217,172)


def board(side,seat=False):
    """Build to a common centre so the splinters join at the start of the memory."""
    g=Mesh()
    cut=[-.018,.036,-.032,-.016,.025,.061,.024,-.027,.012,.025,-.013]
    for i,dx in enumerate(cut):
        z=(i-5)*.094
        x=.188+dx+side*.002
        lo,hi=sorted((side*.517,x))
        box(g,lo,hi,.005,.173,z-.047,z+.047,(158,77,27))
        box(g,lo,hi,.165,.207,z-.047,z+.047,(239,166,77))
        if abs(i-5)<=4:
            lo,hi=sorted((side*.379,x))
            box(g,lo,hi,.207,.211,z-.004,z+.004,INK)
    for i in (range(-4,2) if side<0 else range(3,5)):
        x=.094*i
        box(g,x-.004,x+.004,.207,.211,-.38,.38,INK)
    for i,dx in enumerate(cut[1:-1]):
        if side*dx<0.:
            z=(i-4)*.094
            box(g,.185,.191,.207,.211,z-.047,z+.047,INK)
    for x,z,pale in [(-3,-2,1),(-2,-2,0),(-3,-3,0),(-1,0,1),(-1,3,0),(3,-2,0),
                     (3,2,1),(2,1,0),(2,2,1),(2,3,0),(1,2,0),(3,3,0)]:
        if seat and x<=0 and abs(z)<3: continue
        if (x-1.5)*side>0:
            line(g,(x*.094,.211,z*.094),(x*.094,.237,z*.094),.042,IVORY if pale else INK)
    return g


def scroll():
    g=Mesh()
    box(g,-.244,.244,-.01,.009,-.109,.123,PAPER)
    for z in [-.109,.142]:
        box(g,-.244,.244,-.01,.009,z-.019,z,(32,61,67))
    for side in [-1.,1.]:
        x=side*.232
        line(g,(x,0,-.154),(x,0,.161),.028,(101,45,25))
        for end in [-1.,1.]:
            line(g,(x,0,end*.126),(x,0,end*.144),.029,GOLD)
    for i in range(8):
        for j in range(4+i%3):
            x=.169-i*.046
            z=.096-j*.034
            line(g,(x-.01,.013,z),(x+.01,.013,z-.01),.0031,INK)
            line(g,(x,.013,z+.003),(x+.004,.013,z-.021),.0026,INK)
            if j%2: line(g,(x-.012,.013,z-.019),(x+.011,.013,z-.012),.0026,INK)
    box(g,-.184,-.149,.009,.012,-.099,-.066,RIM)
    return g


def bloom(g,x,y,z,pale):
    inner=(246,218,183) if pale else CRIMSON
    outer=IVORY if pale else RIM
    for i in range(9):
        a=i*tau/9
        r=.049
        u=x+r*sin(a)
        v=z+r*cos(a)
        skin(g,[(y-.041,x,z,.013,.013),(y-.005,u,v,.043,.035),(y+.033,u,v,.018,.023)],
             outer if i%2 else inner,True,k=7)
    skin(g,[(y+.012,x,z,.034,.034),(y+.043,x,z,.023,.023),(y+.052,x,z,.001,.001)],
         GOLD,True,k=8)


def sprig(g,ax,ay,az,bx,by,bz,pale=False):
    line(g,(ax,ay,az),(bx,by,bz),.009,JADE)
    for j in (-1,1):
        u=.68+.11*j
        x,y,z=ax+(bx-ax)*u,ay+(by-ay)*u,az+(bz-az)*u
        skin(g,[(y,x,z,.002,.002),(y+.029,x+j*.051,z+.019,.048,.035),
                (y+.072,x+j*.097,z+.038,.002,.002)],(37,85,56) if j==1 else JADE,True,k=6)
    bloom(g,bx,by,bz,pale)


def bowl():
    g=Mesh()
    skin(g,[(0.,0,0,.11,.11),(.018,0,0,.121,.121),(.096,0,0,.184,.184),
            (.172,0,0,.18,.18),(.21,0,0,.173,.173),(.242,0,0,.126,.126)],(41,70,89),True,k=24)
    line(g,(0,.218,0),(0,.236,0),.153,IVORY)
    line(g,(0,.237,0),(0,.258,0),.135,(42,105,108))
    for a,b,c,f in [(-.119,.51,.012,True),(.047,.585,.038,False),(.13,.413,-.053,True),(-.051,.388,-.124,False)]:
        sprig(g,0.,.213,0.,a,b,c,f)
    return g


def flowers():
    g=Mesh()
    sprig(g,0.,-.18,0.,.03,.185,.041)
    return g


if __name__=="__main__":
    from foe_fidgets import motion_bytes
    from hoshi_roofs import write
    from motfile import load
    root=PROJECT/"resource/native_environment"
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    write(root/"estate_note.mot",motion_bytes(parts,poses(parts,True,True)))
    for name,g in (("left",board(-1)),("right",board(1)),("seat",board(-1,True)),
                   ("warning",scroll()),("bowl",bowl()),("flowers",flowers())):
        save(root,"estate_"+name,g)
