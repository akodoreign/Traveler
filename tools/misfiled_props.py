"""Three annual files and a removable lining beside the public archive shelves."""
from math import pi, sin, cos
from random import Random
from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import line
from payroll_props import box, precise
from archive_props import WAX, DARK, PAPER, INK, GOLD, ROLLED, BROWN, INDIGO, RED


def stamp(g,x,y,z,r):
    for j in range(14):
        a,b=j*pi/7.,(j+1)*pi/7.
        line(g,(x,y+r*cos(a),z+r*sin(a)),(x,y+r*cos(b),z+r*sin(b)),.0034,WAX)
    box(g,x,y,z,.003,.019,.019,WAX)


def label(g,x,y,z,odd=False):
    # The common stem, a three-year gap, a red seal and its three points.
    box(g,x,y,z,.006,.157,.281,ROLLED)
    x+=.004
    def brush(a,b,c,d):
        line(g,(x,y+a,z+b),(x,y+c,z+d),.0038,INK)
    for side in (-1,1):
        box(g,x,y+.066*side,z,.001,.002,.271,BROWN)
    # 年. One horizontal tally or the enclosed four to the left.
    brush(.043,.066,.017,.049)
    brush(.030,.057,.032,.115)
    brush(.009,.064,.010,.108)
    brush(.008,.065,-.017,.065)
    brush(-.017,.048,-.015,.122)
    brush(.031,.089,-.047,.087)
    if odd:
        brush(0.,.018,0.,-.045)
    else:
        brush(.032,.015,-.031,.014)
        brush(.032,-.042,-.031,-.042)
        brush(.032,.015,.032,-.042)
        brush(-.031,.015,-.031,-.042)
        brush(.031,-.004,-.012,.006)
        brush(.031,-.024,-.006,-.032)
    stamp(g,x+.002,y+.012,z-.092,.022)
    if odd:
        for j in (-1,0,1):
            box(g,x+.002,y-.029,z-.092+j*.018,.004,.008,.008,RED)


def file_box(g,x,z,odd=False):
    base=(116,50,28) if odd else (39,57,84)
    box(g,x,0,z,.398,.186,.498,base)
    for s in (-1,1):
        box(g,x,s*.089,z,.405,.016,.51,DARK)
        box(g,x,s*.079,z,.406,.005,.51,GOLD)
        box(g,x+.201,0,z+s*.212,.011,.158,.023,BROWN)
    label(g,x+.203,0,z,odd)
    box(g,x,.095,z,.351,.01,.465,(73,39,28))


def case():
    g=Mesh()
    for z in (-.54,.54):file_box(g,0,z)
    for y in (-.111,.155):box(g,-.012,y,0,.461,.031,1.72,BROWN)
    for z in (-.826,-.27,.27,.826):box(g,-.02,.011,z,.41,.274,.023,DARK)
    for z in (-.77,.77):box(g,-.05,-.426,z,.177,.614,.082,DARK)
    for z in (-.19,.19):box(g,.04,-.129,z,.307,.023,.032,DARK)
    box(g,-.127,-.431,0,.026,.13,1.5,BROWN)
    return g


def tray():
    g=Mesh()
    file_box(g,0,0,True)
    for z in (-.19,.19):box(g,-.109,-.107,z,.575,.018,.024,GOLD)
    return g


def felt():
    g=Mesh()
    box(g,0,0,0,.367,.013,.467,(43,73,68))
    for j in (-1,1):
        box(g,0,.006,j*.218,.367,.002,.008,GOLD)
    box(g,.181,.003,0,.031,.008,.082,GOLD)
    return g


def page():
    g=Mesh()
    box(g,0,0,0,.205,.006,.294,(241,208,138))
    rng=Random(91)
    for j in range(6):
        for k in range(rng.randrange(3,8)):
            x=.063-k*.021
            z=.109-j*.037
            line(g,(x,.004,z),(x-.009,.004,z+.016),.0024,INK)
            line(g,(x-.006,.004,z),(x-.006,.004,z+.012),.002,INK)
    box(g,-.068,.005,-.111,.034,.004,.028,RED)
    return g


def build(root):
    for name,make in (("rack",case),("box",tray),("ink",felt),("sheet",page)):
        save(root,"year_"+name,precise(make()))


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")