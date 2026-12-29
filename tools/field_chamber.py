"""Native furnishings for the Crane chambers, in metres.

Run after tools/dress_rooms.py. The shoji opening on M218 belongs to the
back wall. This assembly supplies its sill, sliding leaves and garden.
"""
from math import cos, pi, sin
from field_furniture import (Mesh, ENV, encode, box, bar, BRONZE, BRASS,
                             CHESTNUT, LACQUER, PALE, INDIGO, BLACK)
from field_surface import fine_furniture
from field_joinery import BOARD
from field_reception import raised_mat, turn, CELADON, TEAL

CRANE = (74, 132, 178)
IVORY = (248, 235, 196)
CLOUD = (183, 207, 218)
WOOD = (221, 189, 152)


def writing_mat():
    m = raised_mat(1.5, 1., CRANE, 3)
    for y,w,d,h,c in [(.514,.733,.549,.037,INDIGO),(.55,.71,.532,.014,BRASS),
                      (.562,.708,.525,.056,CRANE),(.617,.647,.473,.016,CLOUD)]:
        box(m, -.21,y,.118,w,h,d,c)
    for i in range(4):
        # Separate the four 110 mm rolls even at the raised silk ties.
        x = .252+.124*i
        bar(m,(x,.571,-.194),(x,.571,.172),.055,IVORY,12)
        bar(m,(x,.571,-.209),(x,.571,.187),.018,BRONZE,8)
        for z in (-.118,.091):
            bar(m,(x,.571,z),(x,.571,z+.019),.058,LACQUER,12)
    for j in range(3):
        k = j*pi*2/3
        bar(m,(-.21,.636,.118),(-.21+.089*cos(k),.636,.118+.089*sin(k)),.013,BRASS)
    return m


def tea_mat():
    m = raised_mat(1.5, 1., CRANE, 3)
    box(m,-.05,.516,.03,1.018,.0175,.508,BLACK)
    box(m,-.05,.531,.03,1.005,.013,.484,LACQUER)
    for x in (-.397,.291):
        turn(m,x,.02,[(.545,.044,TEAL),(.637,.061,PALE),(.645,.063,TEAL),
                       (.646,.055,(149,94,41))],16)
    turn(m,-.071,.024,[(.545,.087,INDIGO),(.576,.124,CRANE),(.666,.144,CLOUD),
                        (.737,.11,CRANE),(.744,.083,BRASS),(.763,.058,CRANE),
                        (.794,.022,INDIGO)],18)
    bar(m,(.026,.65,.023),(.132,.724,.023),.029,CELADON,10)
    bar(m,(.13,.72,.023),(.157,.752,.023),.023,TEAL,10)
    for j in range(12):
        def arc(i):
            a=i*pi/12
            return -.071,.685+.213*sin(a),.024+.136*cos(a)
        bar(m,arc(j),arc(j+1),.012,BRONZE)
    return m


def screen(trim=CRANE, frame=INDIGO):
    """A small silk screen on a square foot over each 0.5 m blocker."""
    m=Mesh()
    for y,h,s,c in [(0.,.058,.586,BLACK),(.056,.037,.557,BRASS),(.09,.082,.536,frame),
                    (.169,1.317,.513,PALE),(1.482,.049,.542,frame),
                    (1.53,.038,.558,BRONZE),(1.566,.05,.595,BLACK)]:
        box(m,0,y,0,s,h,s,c)
    # Each moulding wraps both faces.
    for y in (.195,.266,1.315,1.393):
        box(m,0,y,0,.527,.031,.526,trim)
    for sign in (-1,1):
        for a in (-1,1):
            box(m,sign*.243,.141,a*.243,.052,1.369,.052,frame)
        for j in range(3):
            x=sign*.254
            box(m,x,.283,.126*(j-1),.018,1.062,.023,frame)
        # Raised reed decoration and flying cranes on the silk.
        z=.264*sign
        for i in range(3):
            x = -.147+.052*i
            top = .658+.147*i
            bar(m,(x,.284,z),(x+.056,top,z),.009,TEAL,5)
            for j in range(3):
                u=(j+1)*.244
                h=.284+u*(top-.284)
                xx=x+.056*u
                bar(m,(xx,h,z),(xx+(-1)**j*.069,h+.051,z),.011,TEAL,5)
        for x,h in [(.061,.935),(-.075,1.123),(.132,1.189)]:
            for d in (-1,1):
                bar(m,(x,h,z),(x+d*.049,h+.041,z),.007,frame,5)
                bar(m,(x+d*.049,h+.041,z),(x+d*.076,h+.036,z),.005,frame,5)
    return m


def window():
    # Origin at the original shoji plane. The top runs level at y=.72,
    # with no decorations in the bird's landing area on the right.
    m=Mesh()
    box(m,0,.499,-.047,3.23,.167,.181,INDIGO)
    box(m,0,.624,-.08,3.48,.051,.415,BLACK)
    box(m,0,.667,.053,3.552,.053,.804,WOOD,BOARD)
    box(m,0,.65,-.343,3.544,.036,.017,BRONZE)
    box(m,0,1.935,.056,3.483,.114,.732,INDIGO)
    box(m,0,2.041,-.157,3.654,.04,.213,BRASS)
    for side in (-1,1):
        box(m,side*1.433,.679,.148,.16,1.301,.64,INDIGO)
        box(m,side*1.428,.728,-.181,.046,1.203,.025,BRASS)
        x=side*1.848
        box(m,x,.726,-.162,.717,1.195,.044,WOOD,BOARD)
        box(m,x,.765,-.192,.646,1.109,.033,CLOUD,'paper')
        for j in range(4):
            box(m,x+.192*(j-1.5),.753,-.215,.024,1.137,.027,CRANE)
        for j in range(6):
            box(m,x,.811+.20*j,-.221,.662,.018,.022,INDIGO)
        box(m,side*1.523,1.181,-.219,.028,.211,.041,BRONZE)
        bar(m,(side*1.284,.516,-.073),(side*1.284,.663,-.287),.035,BRONZE,7)
    # A flowering plum beyond the window, rooted on the garden floor.
    twig=[(1.92,-1.,1.176),(1.736,.93,1.166),(1.624,1.466,1.056),
          (.834,1.839,.991),(.068,1.927,.913),(-.624,1.816,.891),(-1.03,1.534,.847)]
    for i in range(len(twig)-1):
        bar(m,twig[i],twig[i+1],[.127,.093,.061,.042,.025,.011][i],LACQUER,8)
    for j,(x,y,z) in enumerate(twig[3:]):
        end=(x-.253,y-.269+.111*(j%2),z-.123)
        bar(m,(x,y,z),end,.013,CHESTNUT,6)
        for u in (.56,.82,1.):
            cx,cy,cz=[v+(w-v)*u for v,w in zip((x,y,z),end)]
            for i in range(5):
                a=2*pi*i/5+j
                bar(m,(cx,cy,cz),(cx+.057*cos(a),cy+.047*sin(a),cz-.013),
                    .019,[(233,134,142),(248,196,201),(203,97,105)][j%3],5)
            bar(m,(cx,cy,cz),(cx,cy,cz-.031),.013,BRASS)
    return m


def assets():
    yield "field_crane_scrolls", writing_mat()
    yield "field_crane_tea", tea_mat()
    yield "field_crane_screen", screen()
    yield "field_miyako_window", window()


def fitted(name, mesh):
    write = encode if name in ('field_miyako_window',) else fine_furniture
    return write(name, mesh)


if __name__ == "__main__":
    for name, mesh in assets():
        for path, data in fitted(name,mesh).items():
            (ENV/path).write_bytes(data)
