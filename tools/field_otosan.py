"""Furnish the Isle of Silk, the ridge dojo and the historical capital.

Build from scratch with python -B tools/field_otosan.py. Distances in metres.
"""
from math import cos, sin, pi
from field_furniture import (ENV, Mesh, bar, box, BLACK, LACQUER,
                             BRONZE, BRASS, CHESTNUT, INDIGO, PALE, RED)
from field_joinery import BOARD
from field_surface import fine_furniture
from field_reception import raised_mat, turn, TEAL
from field_inns import DYES


def reed_screen(seated):
    """Ink, gold leaf and birds in flight. The right leaf overhangs a dais in M342."""
    m=Mesh()
    frame=LACQUER if seated else INDIGO
    cut=.5 if seated else 0.
    for y,h,c in [(.0,.066,BLACK),(.065,.033,BRASS),(.097,.325,frame),
                  (.417,.049,BLACK),(.464,.05,BRONZE)]:
        box(m,-cut/2,y,0,2.022-cut,h,.524,c)
    box(m,0,.513,0,2.02,.996,.527,(231,198,129) if seated else PALE,'paper')
    for y,h,w,d,c in [(.511,.046,2.037,.551,BLACK),(.556,.023,2.038,.561,BRASS),
                      (1.438,.026,2.042,.555,BRASS),(1.463,.061,2.081,.584,frame),
                      (1.523,.032,2.105,.61,BLACK)]:
        box(m,0,y,0,w,h,d,c)
    for sign in (-1,1):
        for i in range(4-int(2*cut)):
            x=-.75+.5*i
            box(m,x,.137,sign*.265,.405,.242,.023,BLACK)
            box(m,x,.157,sign*.279,.355,.199,.018,(153,103,72),BOARD)
            bar(m,(x,.262,sign*.287),(x,.262,sign*.302),.038,BRASS,8)
        for i in range(5):
            box(m,.5*i-1,.565,sign*.266,.031,.881,.026,frame)
        def stroke(x,y,u,v,w,color):
            bar(m,(x,y,sign*.276),(u,v,sign*.276),w,color,6)
        bar(m,(.277,1.226,sign*.262),(.277,1.226,sign*.272),.145,BRONZE if seated else RED,24)
        for i in range(4):
            base=-.91+.164*i
            h=(1.364,1.195,1.003,.813)[i]
            lean=.146-.054*i
            stroke(base,.578,base+lean,h,.014,TEAL)
            for j in range(3):
                t=.34+.278*j
                xx=base+lean*t
                yy=.578+t*(h-.578)
                spin=(-1)**(j+i)
                stroke(xx,yy,xx+.115*spin,yy+.063,.017,TEAL)
                stroke(xx+.115*spin,yy+.063,xx+.154*spin,yy+.055,.008,TEAL)
        for x,y,r in [(-.207,1.212,.087),(.076,1.017,.131),(.603,.926,.108),(.787,1.103,.088)]:
            for s in (-1,1):
                stroke(x,y,x+s*r,y+.061,.012,BLACK)
                stroke(x+s*r,y+.061,x+s*r*1.49,y+.05,.008,BLACK)
            stroke(x,y,x+.041,y-.02,.011,BLACK)
        for i in range(4):
            stroke(.062+i*.085,.64+.044*i,.96-i*.057,.64+.044*i,.007,BRONZE)
    return m


def dojo():
    """Notched practice post, planted in the far end of the right platform."""
    m=raised_mat(1.5,1.,DYES['dragon'],3)
    x=.55
    turn(m,x,.01,[(.513,.19,BLACK),(.544,.184,BRONZE),(.576,.169,BLACK),
                  (.675,.123,CHESTNUT),(.721,.085,BRONZE),(1.778,.079,CHESTNUT),
                  (1.814,.068,BRASS)],12)
    for n in range(20):
        y=.926+.03*n
        bar(m,(x,y,.01),(x,y+.029,.01),.108-.002*(n%2),
            (207,165,105) if n%5 else LACQUER,12)
    for s in (-1,1):
        for i in range(4):
            y=1.064+i*.087+.044*s
            bar(m,(x+s*.01,y,-.096),(x+s*.075,y+.037*s,-.074),.009,BLACK,5)
    return m


def council():
    """Small campaign table and folded map above the plinth, beside Check #8."""
    m=raised_mat(6.,1.,LACQUER,6)
    x=2.653
    for s in (-1,1):
        box(m,x,.506,s*.241,.513,.162,.067,BLACK)
        box(m,x,.56,s*.241,.521,.022,.072,BRASS)
    box(m,x,.661,0,.644,.056,.721,LACQUER)
    box(m,x,.716,0,.61,.013,.698,BRASS)
    box(m,x,.728,0,.574,.008,.657,PALE)
    for s in (-1,1):
        bar(m,(x-.29,.755,s*.311),(x+.29,.755,s*.311),.024,PALE,8)
    for i in range(5):
        a=x-.223+i*.071
        z=-.214+i*.082
        bar(m,(a,.739,z),(a+.072,.739,z+.082),.008,TEAL,5)
        turn(m,a+(-1)**i*.081,z,[(.735,.036,BLACK),(.771,.032,INDIGO if i<2 else RED),
                                  (.798,.017,BRASS)],8)
    return m


def assets():
    yield 'field_silk_dais', raised_mat(5.,1.,TEAL,5)
    yield 'field_rakusho', raised_mat(1.5,1.,TEAL,3)
    yield 'field_ridge_mat', raised_mat(1.5,1.,DYES['dragon'],3)
    yield 'field_ridge_post', dojo()
    yield 'field_tomeko_screen', reed_screen(False)
    yield 'field_council', council()
    yield 'field_kusada_screen', reed_screen(True)
    yield 'field_kusada_dais', raised_mat(4.,1.,LACQUER,4)


if __name__=='__main__':
    for name,mesh in assets():
        for path,b in fine_furniture(name,mesh).items():
            (ENV/path).write_bytes(b)
