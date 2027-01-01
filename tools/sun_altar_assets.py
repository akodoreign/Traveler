"""The mirror, its glint and the separate, still-sealed offering box at M223."""
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh
from river_charge_assets import art

GOLD = (233, 170, 67)
SUN = (255, 238, 164)
RED = (168, 38, 21)
BRONZE = (137, 74, 24)
BLACK = (43, 25, 29)
WOOD = (105, 43, 26)
PAPER = (246, 219, 168)
WHITE = (255, 255, 241)
NAMES = ("sun_altar", "sun_glint", "sun_ward_box")


def bar(g, x, y, z, w, h, d, col):
    g.box("ink", x-w/2, x+w/2, y, y+h, z-d/2, z+d/2, col=col, faces="nsewtb")


def disc(g, y, z, r, depth, c):
    g.tube("ink", (0, y, z+depth), (0, y, z), r, 72, col=c)


def altar():
    g = Mesh()
    for s in (-1, 1):
        for z in (-.14, .14):
            x = .466*s
            bar(g,x,0,z,.105,.61,.096,RED)
            for y in (.012, .046, .452):
                bar(g,x,y,z,.109,.021,.10,GOLD if y else BLACK)
        bar(g,s*.468,.013,0,.15,.047,.415,BLACK)
        bar(g,s*.468,.45,0,.14,.07,.383,WOOD)
    for y, width, h, d, col in ((.133, .943, .055, .07, RED), (.465, 1., .071, .299, WOOD),
                                 (.53, 1.103, .04, .37, BLACK), (.565, 1.194, .079, .454, RED),
                                 (.577, 1.195, .013, .458, GOLD), (.637, 1.218, .022, .46, BLACK)):
        bar(g,0,y,0,width,h,d,col)
    # Red lacquer mirror stand on a rolled foot. Face looking out over the approach.
    for y,w,h,d,col in ((.659,.558,.04,.252,BRONZE), (.691,.534,.023,.242,GOLD),
                         (.713,.464,.032,.216,RED), (.739,.398,.026,.18,BLACK)):
        bar(g,0,y,0,w,h,d,col)
    for s in (-1,1):
        bar(g,.163*s,.754,.067,.045,.429,.05,RED)
        bar(g,.157*s,.752,-.017,.049,.109,.103,BRONZE)
        bar(g,.157*s,.842,-.017,.05,.011,.107,SUN)
    center = 1.047
    for z,r,depth,col in ((-.022,.292,.05,BRONZE),(-.027,.282,.006,GOLD),(-.029,.277,.005,BLACK),
                           (-.032,.255,.006,GOLD),(-.034,.249,.005,SUN)):
        disc(g,center,z,r,depth,col)
    for n in range(48):
        a = n*pi/24
        x,y = .266*cos(a), center+.266*sin(a)
        g.tube("ink",(x,y,-.028),(x,y,-.035),.006 if n%4 else .009,8,col=GOLD if n%4 else SUN)
    # Convex bronze face with a continuous band of reflected sky and warm tiled eaves.
    u,rho = np.meshgrid(np.linspace(0.,2*pi,97),np.linspace(0.,.245,49))
    x,y = rho*np.cos(u),rho*np.sin(u)
    z = -.045+.009*(rho/.245)**2
    v = y-.263*x+.012*np.cos(22*x)
    colors = np.array([[147,80,31],[207,117,46],[252,173,68],[255,200,104],
                       [255,233,154],[255,250,208],[245,204,104],[204,123,57]])
    shades = np.array([np.interp(v,[-.28,-.21,-.14,-.04,.002,.083,.177,.265],c) for c in colors.T])
    pts = np.stack([x,center+y,z],axis=-1).reshape(-1,3)
    indices = np.arange(x.size).reshape(x.shape)[:-1,:-1].ravel()
    n = x.shape[1]
    faces = np.stack([indices,indices+1,indices+n,indices+1,indices+n+1,indices+n],axis=-1).reshape(-1,3)
    g.tris("ink", pts, faces, np.zeros((len(pts),2)), col=shades.reshape(3,-1).T)
    return g


def glint():
    g = Mesh()
    for i in range(8):
        a = pi*i/4+.163
        radius = .182 if i%2 else .414
        r = np.array([cos(a),sin(a),0.])
        s = np.array([-sin(a),cos(a),0.])
        g.quad("ink",[-r*.007, .036*r+.026*s, radius*r, .036*r-.026*s],col=WHITE if i%2==0 else SUN)
    disc(g,0,-.004,.046,.006,WHITE)
    return g


def box():
    g = Mesh()
    # Corner straps, slot and a continuous paper ward folded over the front of the lid.
    bar(g,0,.0,0,.52,.105,.381,BLACK)
    bar(g,0,.069,0,.572,.04,.425,BRONZE)
    bar(g,0,.099,0,.55,.343,.414,WOOD)
    for x in (-.235,.235):
        bar(g,x,.081,0,.041,.404,.432,BLACK)
        for y in (.142,.315,.456):
            g.tube("ink",(x,y,-.22),(x,y,-.214),.011,10,col=GOLD)
    for y in (.188,.262,.338):
        bar(g,0,y,0,.544,.008,.415,BLACK)
    bar(g,0,.366,0,.613,.077,.467,RED)
    bar(g,0,.374,0,.615,.012,.471,GOLD)
    bar(g,0,.443,0,.619,.036,.469,BLACK)
    bar(g,0,.479,0,.57,.025,.423,RED)
    for i in range(9):
        bar(g,(i-4)*.057,.503,0,.033,.017,.362,WOOD)
    bar(g,0,.519,0,.131,.005,.482,PAPER)
    bar(g,0,.171,-.239,.131,.352,.005,PAPER)
    for x in (-.055,.055):
        bar(g,x,.185,-.242,.0038,.338,.002,RED)
        bar(g,x,.524,0,.0038,.002,.482,RED)
    # Wax seal crosses the joint, with a golden sunburst matching the mirror.
    for z,r,depth,col in ((-.25,.071,.008,RED),(-.252,.06,.004,GOLD),(-.254,.057,.004,RED),(-.256,.029,.004,SUN)):
        disc(g,.366,z,r,depth,col)
    for i in range(12):
        a=i*pi/6
        g.tube("ink",(.034*cos(a), .366+.034*sin(a),-.256),
               (.051*cos(a), .366+.051*sin(a),-.256),.0035,6,col=GOLD)
    for y in (.212,.236,.26):
        bar(g,0,y,-.243,.027 if y==.236 else .063,.004,.003,RED)
    return g


def build(out):
    out.mkdir(parents=True,exist_ok=True)
    for name,mesh in zip(NAMES,(altar(),glint(),box()),strict=True):
        art(out,name,mesh,fire=name=="sun_glint")


if __name__=="__main__":
    build(Path(sys.argv[1]))
