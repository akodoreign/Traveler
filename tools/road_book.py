"""The weathered sewn leaves of the retired magistrate's riding book."""
from borders.mesh import Mesh
from payroll_props import box, plane, precise
from fallen_maps_props import line
from court_frames import save


def notebook():
    g=Mesh()
    edge=(84,53,30)
    paper=(241,212,164)
    ink=(56,46,37)
    red=(150,39,22)
    for d in (-1,1):
        for u in range(4):
            box(g,.0,-.018+u*.005,d*.090,.220+(.011 if u==0 else 0),.005,.184,
                edge if u==0 else (192+u*12,166+u*9,128+u*12))
        plane(g,[(-.106,0,0),(.106,0,0),(.106,.027,.181*d),(-.106,.027,.181*d)],paper)
        def p(x,z):return (x,.003+.149*z,d*z)
        for n in range(5):
            z=.032+n*.028
            for j in range(6 if d<0 else 4+(n+1)%3):
                x=.081-j*.025
                line(g,p(x,z),p(x-.006,z+.013),.0023,ink)
                if (j+n)%3:
                    line(g,p(x-.01,z+.003),p(x-.013,z+.012),.002,ink)
                if (j+n)%2:
                    line(g,p(x-.007,z+.011),p(x-.012,z),.002,ink)
        for z in [.018,.167]:
            line(g,p(-.092,z),p(.094,z),.0017,red)
        line(g,(-.112,-.019,.185*d),(.098,-.019,.185*d),.0045,edge)
    for n in range(4):
        x=-.092+.058*n
        line(g,(x,.005,-.012),(x,.005,.012),.003,edge)
    for j in range(3):
        box(g,.106,.004+j*.003,.076+.026*j,.038+.007*j,.005,.014,
            [(188,124,46),(127,65,32),red][j])
    # One worn corner folded over.
    plane(g,[(.055,.03,.18),(.105,.023,.13),(.055,.036,.13)],(184,146,104))
    return g


def inner_screen():
    """An opaque silk lining and the occupant's outline under the rolled blind."""
    from math import pi,cos,sin
    g=Mesh()
    paper=(201,185,152)
    shadow=(91,91,92)
    dim=(119,116,111)
    # The ends and lower apron have to be opaque through the outside slats.
    box(g,0.,1.317,0.,.706,1.118,1.221,paper)
    for d in (-1.,1.):
        def layer(n,points,col):
            plane(g,[(d*(.354+n*.0017),y,z) for z,y in points],col)

        def shade(level,z,y,w,h,col):
            layer(level,[(z+w*cos(i*pi/16),y+h*sin(i*pi/16))for i in range(32)],col)

        layer(1,[(-.61,.759),(.61,.759),(.61,.855),(-.61,.855)],(127,126,120))
        for i in range(12):
            z=-.585+.10*i
            layer(1,[(z,.86),(z+.023,.86),(z+.023,1.843),(z,1.843)],(194,178,145))
        # The seated lady faces the front pole. Her hairpin and folded
        # sleeve project a softer shadow than the pine frame around them.
        shade(2,-.046,.932,.345,.156,dim)
        layer(3,[(-.265,.93),(-.15,1.32),(.006,1.367),(.219,1.071),(.223,.929)],dim)
        shade(4,-.084,1.295,.105,.068,dim)
        layer(4,[(-.108,1.30),(-.097,1.44),(-.022,1.44),(-.011,1.30)],shadow)
        shade(5,-.053,1.465,.108,.14,shadow)
        layer(6,[(.026,1.417),(.042,1.506),(.076,1.455),(.050,1.446),(.047,1.411)],shadow)
        shade(7,-.102,1.530,.136,.088,shadow)
        shade(8,-.205,1.548,.064,.060,shadow)
        shade(8,-.118,1.621,.075,.037,shadow)
        layer(9,[(-.281,1.634),(-.068,1.547),(-.061,1.555),(-.278,1.648)],shadow)
        shade(10,-.286,1.643,.014,.015,dim)
        layer(7,[(-.115,1.32),(-.186,1.189),(.004,1.014),(.239,1.118),(.202,1.201),(.034,1.172)],shadow)
        layer(8,[(.182,1.184),(.249,1.357),(.264,1.352),(.209,1.177)],shadow)
        layer(10,[(-.025,1.024),(.164,.954),(.228,1.131),(.162,1.154)],dim)
    return g


def build(root):
    save(root,"pass_lining",precise(inner_screen()))
    save(root,"pass_notebook",precise(notebook()))
