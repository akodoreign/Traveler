"""Offering basin, hanging shrine bell and fitted road prayers."""
from pathlib import Path
from math import cos, pi, sin
import sys
import numpy as np

from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import orb
from drop_soup_motion import matrix, quaternion, smooth
from human_fit import motion, frame, mesh, person, skin
from kitsuki_hands import X, Y, Z
from lion_wood import lathe
from river_charge_assets import art

GOLD = (232, 181, 81)
LIP = (192, 125, 51)
COPPER = (121, 75, 42)
GREEN = (61, 94, 80)
DARK = (53, 36, 29)
TIE = (173, 44, 25)
LINEN = (251, 220, 144)


def bell():
    g = Mesh()
    # Pivot buried in the soffit. Cast boss, flared lip and concave interior.
    lathe(g, [(0.,-.12),(.035,-.12),(.035,-.032),(.056,-.031),
              (.056,.013),(0.,.013)], [DARK, COPPER, GOLD, LIP, GREEN])
    lathe(g, [(.178,-.372),(.211,-.372),(.214,-.353),(.193,-.337),
              (.177,-.309),(.156,-.17),(.131,-.112),(.061,-.082),
              (.044,-.055),(0.,-.055)],
          [COPPER, GOLD, LIP, GREEN, COPPER, LIP, GOLD, GREEN, LIP], 40)
    lathe(g, [(0.,-.096),(.102,-.147),(.166,-.331),(.178,-.372)],
          [DARK, (78,56,36), LIP], 40)
    for r,y in ((.173,-.284),(.162,-.192),(.15,-.147)):
        lathe(g, [(r-.008,y-.008),(r+.006,y-.007),(r+.006,y+.007),
                  (r-.008,y+.008)], [LIP, GOLD, LIP], 40)
    for i in range(16):
        a = i*pi/8
        orb(g, .166*cos(a), -.24, .166*sin(a), .014, .023, .014, GOLD,
            sides=8, rings=5)
    return g


def cord():
    g = Mesh()
    # Clapper and braid swing about the same girder as the bronze.
    lathe(g, [(0.,-.427),(.018,-.427),(.015,-.09),(0.,-.09)], [DARK,LIP,DARK])
    orb(g,0.,-.369,0.,.052,.064,.052,COPPER)
    for j, color in enumerate((LINEN, TIE, LINEN)):
        def twist(i):
            a = i*pi/7 + j*2*pi/3
            return (.012*cos(a), -.416-i*.011, .012*sin(a))
        for i in range(57):
            g.tube("ink",twist(i),twist(i+1),.0135,7,col=color)
    lathe(g, [(0.,-1.253),(.057,-1.253),(.029,-1.08),(.031,-1.04),
              (.046,-1.024),(.033,-.991),(0.,-.986)],
          [COPPER,TIE,GOLD,LIP,TIE,GOLD])
    for i in range(12):
        a=i*pi/6
        g.tube("ink",(.025*cos(a),-1.08,.025*sin(a)),
               (.055*cos(a),-1.254,.055*sin(a)),.004,6,col=LINEN)
    return g


def offering():
    g = Mesh()
    wood = (139, 76, 41)
    red = (122, 34, 24)
    for sign in (-1,1):
        x = sign*.356
        g.box("ink",x-.046,x+.046,0.,.231,-.159,.159,col=wood,faces="nsewtb")
    g.box("ink",-.541,.541,.206,.247,-.204,.204,col=red,faces="nsewtb")
    g.box("ink",-.532,.532,.216,.221,-.205,.205,col=GOLD,faces="nsewtb")
    # Salt and a shallow dish near either edge of the lacquer.
    for x in (-.379,.379):
        lathe(g, [(0.,.247),(.046,.247),(.075,.275),(.083,.284),
                  (.076,.287),(.057,.278),(0.,.271)], [DARK,LIP,LINEN,GOLD,LINEN,LINEN],24,x)
        lathe(g, [(.051,.273),(.014,.338),(0.,.343)],
              [(233,230,222),(255,249,237)],10,x)
    lathe(g, [(0.,.247),(.12,.247),(.136,.262),(.132,.277),
              (.178,.307),(.202,.381),(.202,.391),(.188,.391),(.176,.357)],
          [COPPER,GOLD,GREEN,COPPER,GREEN,LIP,GOLD,COPPER],48)
    lathe(g, [(.184,.376),(.179,.376),(.17,.376),(.128,.376),
              (.085,.376),(.032,.376),(0.,.376)],
          [(171,229,211),(248,251,215),(77,168,165),(49,138,151),
           (39,119,140),(37,114,135)],48)
    for j in (-1,1):
        for i in range(9):
            a = i*.146+.23+j*pi*.5
            r = .136 if j>0 else .158
            g.tube("ink",(r*cos(a),.3766,r*sin(a)),
                   (r*cos(a+.147),.3766,r*sin(a+.147)),.0016,5,col=(163,228,209))
    return g


def cloud():
    g = Mesh()
    # The soft outline spreads over the blue surface and draws back in.
    for i in range(72):
        def rim(j,r):
            a = j*pi/36
            r *= 1.+.047*sin(5*a)+.026*sin(7*a)
            return (r*cos(a),0.,r*sin(a))
        outer=.165
        for a,b,c in ((outer,.145,(155,177,142)),(.145,.102,(212,202,163)),
                      (.102,.057,(228,218,178)),(.057,.008,(245,236,193))):
            g.quad("ink",[rim(i,a),rim(i,b),rim(i+1,b),rim(i+1,a)],col=c)
    lathe(g,[(.01,.0003),(0.,.0003)],[(245,236,193)])
    return g


def poses(role):
    # Retain the camp kneel's two feet and shin solve. Re-seat the worn boots
    # at each sample, then settle into a bow or turn to listen to the kami.
    src = "native_environment/sorrow_camp"
    parts = motion(src)
    body = mesh(person(role,runtime=True)[1]["path"])[0]
    weights = body.weights()
    support = np.where(body.points[:,1] < 16.)[0]
    points, weights = body.points[support], weights[support]
    for f in range(126):
        j = 111 + min(100, f)
        world = frame(src,j)
        shoes = skin(points, weights, body.bones, world)
        lift = -shoes[:,1].min()
        settle = smooth(f,72.,109.)
        listen = smooth(f,81.,111.)-smooth(f,111.,126.)*.67
        row = []
        for b in parts:
            k = dict(b["keys"][j])
            if b["parent"] < 0:
                k["p"] = np.asarray(k["p"])+(0.,lift,0.)
            if b["name"]=="head":
                rot = world["head"][:3,:3]
                if role=="trav_haruki":
                    rot = rot @ matrix(Z,.093*settle) @ matrix(X,.162*listen) @ matrix(Y,-.21*listen)
                else:
                    rot = rot @ matrix(Z,-.202*settle)
                k["q"] = quaternion(rot @ np.linalg.inv(world["neck"][:3,:3]))
            row.append(k)
        yield row


def build(dst):
    dst.mkdir(parents=True,exist_ok=True)
    for name, factory in (("bell",bell),("cord",cord),("salt",offering),("cloud",cloud)):
        art(dst,"pilgrim_"+name,factory())
    tracks = motion("native_environment/sorrow_camp")
    frames = (row for key in ("trav_shizue","trav_haruki") for row in poses(key))
    (dst/"pilgrim_rest.mot").write_bytes(bank(tracks,frames))


if __name__=="__main__":
    build(Path(sys.argv[1]))
