"""The meeting point on the causeway, the torn corner and the silk bundle."""
from math import pi, sin, cos
from random import Random

from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import line, disk
from garden_tea_props import body, INDIGO, GLAZE
from payroll_props import box, plane, precise

OAK=(129, 74, 29)
SALT=(203, 147, 85)
SILK=(244, 237, 217)
SHADE=(188, 191, 210)
WICK=(132, 32, 18)
PAPER=(247, 194, 112)
RIVER=(47, 102, 147)


def stakes():
    g=Mesh()
    for x,z,h in ((-.26,.08,.79),(.11,-.02,1.24)):
        line(g,(x,-.22,z),(x,h,z),.064,OAK)
        disk(g,x,h+.002,z,.058,.058,SALT)
        for i in range(4):
            a=h-.075-i*.078
            line(g,(x,a,z),(x,a+.039,z),.066,WICK if i%2==0 else SILK)
        for i in range(5):
            a=.228+i*.028
            line(g,(x,a,z),(x,a+.025,z),.076,SALT)
    for a in (.26,.34):
        line(g,(-.266,a,.083),(.11,.6-a,-.018),.019,INDIGO)
    for i in range(3):
        line(g,(.11,.875+i*.021,-.02),(.11,.895+i*.021,-.02),.077,INDIGO)
    for side in (1,-1):
        begin=(.11,.88,-.02)
        for i in range(1,8):
            end=(.11+side*i*.032,.845-i*.051,-.025+.062*cos(i*.81+side))
            line(g,begin,end,.024,SILK)
            begin=end
    return g


def scrap():
    g=Mesh()
    box(g,0,.002,0,.203,.012,.298,PAPER)
    # A folded corner with a tidal inlet and a row of soundings.
    for layer in range(3):
        box(g,.002-layer*.002,.008+layer*.001,.001*layer,.196,.003,.288,(255,209,143))
    for i in range(18):
        def pt(j):
            z=(j-9)*.014
            return (.025+.029*cos(j*.64)+.015*sin(j*.91),.014,z)
        a,b=pt(i),pt(i+1)
        plane(g,[a,b,(.091,.014,b[2]),(.091,.014,a[2])],RIVER)
        line(g,a,b,.0015,INDIGO)
        if not i%3:disk(g,a[0]-.016,.015,a[2],.004,.004,WICK)
    for i in range(4):
        for t in range(3):
            x=-.076+i*.007
            line(g,(x,.012,.028+t*.016),(x+.001,.012,.039+t*.016),.0018,INDIGO)
    line(g,(-.066,.011,-.091),(-.047,.011,-.073),.003,WICK)
    line(g,(-.066,.011,-.073),(-.047,.011,-.091),.003,WICK)
    return g


def bundle():
    g=Mesh()
    # Keep an opening at the lip. The vessel is porcelain and the outer
    # wrapping gathers into two silk loops above its foot.
    body(g,0,-.012,0,[(0,.037,None),(.014,.044,INDIGO),(.028,.052,SILK),
         (.100,.069,SILK),(.111,.071,GLAZE),(.121,.072,SILK),(.125,.074,INDIGO)])
    disk(g,0,.115,0,.068,.068,SILK)
    disk(g,0,.117,0,.055,.055,(169,191,208))
    for i in range(20):
        def edge(j):
            f=j*pi/10
            return (.094*cos(f),.034+.013*sin(f*5.),.094*sin(f))
        def high(j):
            f=j*pi/10
            return (.075*cos(f),.081+.019*cos(f*2.),.075*sin(f))
        c=SHADE if i%4==0 else SILK
        plane(g,[(0,-.015,0),edge(i),edge(i+1)],c)
        plane(g,[edge(i),edge(i+1),high(i+1),high(i)],c)
    for side in (-1,1):
        for z in (-1,1):
            loop=[(.054*side,.048,.071*z),(.104*side,.069,.095*z),
                  (.130*side,.055,.097*z),(.090*side,.036,.085*z),(.055*side,.048,.071*z)]
            for p,q in zip(loop,loop[1:]):line(g,p,q,.010,SILK)
    return g


def wash():
    # A patch of broken surf in front of the two pairs of sandals. The front
    # follows the angle of the lip on the low-water map and the trailing
    # edge falls through the existing water surface.
    g=Mesh()
    rand=Random(212)
    def point(i,d):
        x=(i-40)*.080
        crest=max(0.,(d-.49)/.51)
        return (x,-.0019*x*x-.56*crest*crest+.008*sin(4*x-d*6),
                -.177*x+.065*sin(4.5*x)+.022*cos(13*x)-2.60*d)
    for i in range(80):
        for col,a,b in (((146,214,221),0,.026),((56,166,185),.026,.13),
                        ((43,151,176),.13,.28),((31,142,171),.28,.47),
                        ((32,129,163),.47,.63),((36,120,149),.63,.78),
                        ((43,108,138),.78,.92),((46,97,125),.92,1.)):
            plane(g,[point(i,a),point(i,b),point(i+1,b),point(i+1,a)],col)
        for j in range(rand.randint(1,3)):
            x,y,z=point(i,rand.choice((.0,.016,.039,.070,.135)))
            disk(g,x,y+.008,z,.042+rand.random()*.073,.011+rand.random()*.024,(229,244,234),.22)
    return g


def build(root):
    from hoshi_roofs import write
    from tidal_props import passing
    write(root/'intertidal_gift.mot',passing(True))
    for key,fn in (("stakes",stakes),("scrap",scrap),("bundle",bundle),("wash",wash)):
        save(root,"intertidal_"+key,precise(fn()))


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
