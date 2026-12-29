"""Hiruto's rooms and the barricaded upper floor at Shiro Iuchi.

All coordinates in metres. Run python -B tools/field_hiruto.py to rebuild.
"""
from math import sin, cos, pi
from field_furniture import (ENV, Mesh, box, bar, encode, LACQUER, PALE, INDIGO,
                             CHESTNUT, BRASS, BRONZE, RED, BLACK)
from field_surface import fine_furniture
from field_joinery import BOARD
from field_reception import raised_mat, turn, TEAL, CELADON
from field_court import LION, SAFFRON, OAK


def altar():
    """The cold ancestor shrine. No candle flares while the spirits are silent."""
    m=raised_mat(2.5,.5,LION,5)
    for y,h,w,d,c in [(.514,.047,1.226,.407,BLACK),(.56,.038,1.179,.409,LACQUER),
                      (.597,.025,1.193,.397,BRASS),(.616,.039,1.122,.399,BLACK)]:
        box(m,0,y,.019,w,h,d,c)
    for i in range(-2,3):
        x=.192*i
        h=.471-.037*abs(i)
        box(m,x,.645,.1,.139,h,.064,LACQUER)
        box(m,x,.68,.062,.12,h-.049,.016,BRASS)
        box(m,x,.704,.05,.104,h-.092,.011,BLACK)
        for j in range(3):
            box(m,x+.012*(-1)**j,.774+.056*j,.04,.033,.028,.009,BRONZE)
    for side in (-1,1):
        x=side*.926
        turn(m,x,.031,[(.513,.086,BRONZE),(.547,.063,BLACK),(.598,.04,BRONZE),
                       (.789,.026,BRONZE),(.823,.105,BRASS),(.859,.126,LION),
                       (.877,.125,BRASS),(.881,.108,BLACK)],12)
        turn(m,x,.031,[(.883,.051,PALE),(1.053,.05,PALE),(1.059,.025,BRONZE)],10)
        bar(m,(x,1.046,.031),(x,1.088,.033),.008,BLACK,5)
        x=side*.46
        turn(m,x,-.091,[(.651,.043,TEAL),(.731,.083,CELADON),(.743,.082,BRASS),
                         (.749,.071,PALE),(.77,.041,PALE)],12)
    turn(m,0,-.083,[(.649,.071,BRONZE),(.691,.115,LACQUER),(.752,.09,BRONZE),
                     (.779,.104,BRASS),(.786,.081,(131,113,104))])
    for i in (-1,0,1):
        bar(m,(.022*i,.781,-.083),(.042*i,.931-.018*i,-.084),.005,BLACK,4)
    return m


def barricade():
    """Oak planks braced to the dark barricade under Shahai's hands."""
    m=Mesh()
    box(m,0,.009,0,3.011,1.001,.515,BLACK)
    for i in range(12):
        x=(i-5.5)*.25
        box(m,x,.017,0,.245,.992,.536,[(196,152,126),(188,129,98),OAK][i%3],BOARD)
    for side in (-1,1):
        z=side*.284
        for y in (.112,.796):
            box(m,0,y,z,3.054,.112,.055,(172,126,96),BOARD)
        for x in (-1.446,-.487,.487,1.446):
            box(m,x,.002,z,.124,.993,.092,LACQUER)
            for y in (.168,.852):
                box(m,x,y-.062,z,.125,.128,.107,BLACK)
                bar(m,(x,y,z+side*.042),(x,y,z+side*.064),.023,BRONZE,8)
        for i in range(3):
            x=(i-1)*.968
            bar(m,(x-.409,.208,z),(x+.409,.805,z),.055,CHESTNUT,6)
            if i!=1:
                bar(m,(x-.409,.77,z),(x+.409,.214,z),.043,BRONZE,6)
    for j in range(3):
        box(m,0,1.004,(j-1)*.186,3.041,.034,.181,OAK,BOARD)
    for x in (-1.374,-.729,.729,1.374):
        for n in range(3):
            xx=x+(n-1)*.032
            bar(m,(xx,1.043,-.296),(xx,1.043,.296),.016,SAFFRON,7)
            for s in (-1,1):
                bar(m,(xx,.018,s*.291),(xx,1.043,s*.296),.016,SAFFRON,7)
    return m


def guest():
    m=raised_mat(1.5,1.,LION,3)
    box(m,-.072,.517,.05,.825,.032,.435,BLACK)
    box(m,-.072,.548,.05,.79,.019,.417,LACQUER)
    for s in (-1,1):
        x=s*.216-.073
        turn(m,x,.045,[(.564,.057,BRASS),(.581,.049,INDIGO),(.676,.085,PALE),
                       (.688,.084,BRASS),(.689,.073,(127,62,28))],14)
    bar(m,(.465,.584,-.19),(.465,.584,.241),.068,PALE,14)
    for z in (-.071,.108):
        bar(m,(.465,.584,z),(.465,.584,z+.025),.071,RED,14)
    return m


def assets():
    yield "field_hiruto_altar", altar()
    yield "field_hiruto_mat", raised_mat(1.5,1.,LION,3)
    yield "field_hiruto_dais", raised_mat(3.,1.,LION,4)
    yield "field_hiruto_tea", guest()
    yield "field_iuchi_barricade", barricade()


def fitted(name, mesh):
    write = encode if name in ('field_iuchi_barricade',) else fine_furniture
    return write(name, mesh)


if __name__ == "__main__":
    for name,mesh in assets():
        for path,b in fitted(name,mesh).items():
            (ENV/path).write_bytes(b)
