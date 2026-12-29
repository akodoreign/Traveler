"""Build fitted native furnishings for the remaining raised collision blocks.

Run python -B tools/field_reception.py. All dimensions are metres. Keep
trigger heights and the half-metre support surfaces under the floor finish.
"""
from math import cos, sin, pi

from field_furniture import (ENV, Mesh, encode, bar, box, BLACK, LACQUER,
                             BRONZE, BRASS, CHESTNUT, INDIGO, PALE)
from field_joinery import BOARD
from field_surface import fine_furniture
from field_tableware import turn, CELADON, TEAL, OAK

CLANS = {'scorpion': (133, 23, 32), 'unicorn': (83, 37, 111), 'dragon': (33, 93, 47)}


def platform(m, w, d, color, sections, side=True):
    """Timber skirt, inset panels and edge binding around an existing plinth."""
    box(m, 0, .001, 0, w+.022, .493, d+.022, (116, 68, 36), BOARD)
    for y, dw, h, tint in [(.013, .061, .061, BLACK), (.074, .04, .018, BRONZE),
                           (.416, .045, .044, BLACK), (.459, .064, .031, color),
                           (.489, .052, .017, BRASS)]:
        box(m, 0, y, 0, w+dw, h, d+dw, tint)
    for s in (-1,1):
        z = s*(d*.5+.018)
        for i in range(sections):
            span = w/sections
            x = -w/2 + (i+.5)*span
            box(m, x, .132, z, span-.114, .247, .026, BLACK)
            box(m, x, .15, z+.009*s, span-.154, .205, .022, color)
            box(m, x, .173, z+.013*s, span-.207, .16, .019, CHESTNUT, BOARD)
            bar(m, (x,.246,z+.015*s), (x,.246,z+.044*s), .042, BRASS, 8)
        for t in (-1,1):
            x = t*(w/2-.033)
            box(m,x,.015,z,.065,.446,.05,BLACK)
            for y in (.133,.365):
                bar(m,(x,y,z+.023*s),(x,y,z+.03*s),.012,BRASS,6)
        if side:
            box(m, s*(w/2+.012), .139, 0, .028, .23, d-.13, color)
            box(m, s*(w/2+.023), .161, 0, .019, .185, d-.19, CHESTNUT)


def raised_mat(w, d, color, n):
    m = Mesh()
    platform(m,w,d,color,n)
    for i in range(n):
        x = -w/2 + (i+.5)*w/n
        tint = (226-7*(i%2), 199-6*(i%2), 127)
        box(m,x,.503,0,w/n-.031,.009,d-.049,tint,'paper')
        for s in (-1,1):
            box(m,x+s*(w/(2*n)-.012),.505,0,.025,.01,d,color)
        for j in range(int(12*d)):
            box(m,x,.511,(j+.5)/12-d/2,w/n-.052,.002,.006,(192,169,116))
    for s in (-1,1):
        box(m,0,.508,s*(d/2-.018),w,.006,.038,color)
    return m


def rice(m,x,z,tint):
    turn(m,x,z,[(.559,.048,BLACK),(.575,.067,BRONZE),(.602,.09,tint),
                (.644,.109,tint),(.649,.108,BRASS),(.652,.099,PALE),
                (.672,.069,PALE),(.677,.035,PALE)],14)
    bar(m,(x,.673,z),(x,.696,z),.021,LACQUER,8)


def supper():
    m = Mesh()
    platform(m,2.,1.,INDIGO,3)
    box(m,0,.503,0,2.061,.022,1.05,LACQUER)
    box(m,0,.523,0,2.019,.01,1.01,CHESTNUT,BOARD)
    for s in (-1,1):
        x=.544*s
        box(m,x,.532,0,.628,.019,.53,BLACK)
        box(m,x,.549,0,.6,.011,.5,LACQUER)
        rice(m,x-.127,.05,BLACK)
        turn(m,x+.104,.057,[(.558,.064,TEAL),(.584,.093,CELADON),
                              (.598,.094,PALE),(.599,.083,(143,83,34))],14)
        for i in (-1,1):
            bar(m,(x-.164,.583,-.14+.012*i),(x+.171,.583,-.14+.008*i),.006,OAK,6)
        box(m,x+.118,.56,-.14,.03,.021,.07,CELADON)
        turn(m,x,-.348,[(.533,.044,TEAL),(.625,.056,PALE),(.632,.05,TEAL),
                        (.621,.045,(160,104,36))],12)
    turn(m,0,0,[(.533,.091,TEAL),(.56,.122,CELADON),(.65,.153,CELADON),
                (.725,.12,TEAL),(.732,.089,BRASS),(.764,.065,CELADON),(.793,.022,BLACK)],18)
    bar(m,(.116,.641,0),(.191,.724,0),.031,CELADON,9)
    bar(m,(.181,.718,0),(.234,.743,0),.022,TEAL,9)
    for i in range(14):
        def handle(j):
            a=j*pi/14
            return 0,.674+.256*sin(a),.149*cos(a)
        bar(m,handle(i),handle(i+1),.016,OAK if i%2 else CHESTNUT)
    return m

def ward():
    """Quilted mat and indigo tie over the ward's 1.5 m sleeping surface."""
    m=Mesh()
    for y,h,w,d,c in [(.004,.074,1.012,1.522,BLACK),(.077,.227,1.017,1.519,CHESTNUT),
                     (.30,.056,1.037,1.555,INDIGO),(.351,.138,1.042,1.56,PALE),
                     (.482,.026,1.015,1.527,(250,240,200))]:
        box(m,0,y,0,w,h,d,c,BOARD if c==CHESTNUT else 'ink')
    for s in (-1,1):
        box(m,s*.47,.505,0,.027,.01,1.519,INDIGO)
        box(m,0,.402,s*.781,1.047,.028,.012,INDIGO)
        for j in range(6):
            box(m,s*.522,.388,(j-2.5)*.244,.012,.053,.035,INDIGO)
    box(m,0,.506,-.509,.967,.011,.416,(149,81,46))
    for z in (-.639,-.341):
        box(m,0,.515,z,.967,.004,.022,BRASS)
    for i in range(11):
        x=.088*(i-5)
        bar(m,(x-.021,.519,-.482),(x+.021,.519,-.525),.004,PALE,4)
    bar(m,(-.31,.538,.61),(.31,.538,.61),.083,PALE,12)
    for s in (-1,1):
        bar(m,(s*.23,.538,.61),(s*.26,.538,.61),.084,TEAL,12)
    return m


def stair():
    m=Mesh()
    for j in range(3):
        y,z=.5*j,j
        box(m,0,y+.021,z-.51,4.,.418,.032,CHESTNUT,BOARD)
        box(m,0,y+.073,z-.535,4.,.301,.027,INDIGO)
        for i in range(8):
            x=(i-3.5)*.5
            box(m,x,y+.102,z-.547,.45,.239,.025,BLACK)
            box(m,x,y+.12,z-.56,.394,.2,.016,LACQUER)
            bar(m,(x,y+.218,z-.562),(x,y+.218,z-.58),.025,BRASS)
        box(m,0,y+.437,z-.522,4.028,.026,.077,BRASS)
        box(m,0,y+.46,z-.521,4.049,.052,.075,BLACK)
        box(m,0,y+.499,z,4.015,.016,.997,(244,216,178),BOARD)
        for s in (-1,1):
            box(m,s*1.992,y+.015,z,.052,.448,1.,INDIGO)
            box(m,s*1.962,y+.51,z,.046,.01,.996,BRASS)
    return m


def assets():
    yield 'field_crane_supper', supper()
    yield 'field_ward_cot', ward()
    yield 'field_song_stair', stair()
    yield 'field_storm_dais', raised_mat(4.,1.,CLANS['unicorn'],4)
    for name,c in CLANS.items():
        yield 'field_'+name+'_dais', raised_mat(10.,2.,c,10)
        yield 'field_'+name+'_mat', raised_mat(1.5,1.,c,1)


def fitted(name, mesh):
    # The small cups, weave and trim need sub-centimetre positions.
    write = encode if name == 'field_song_stair' else fine_furniture
    return write(name,mesh)


if __name__=='__main__':
    for name,mesh in assets():
        for path,b in fitted(name,mesh).items():
            (ENV/path).write_bytes(b)
