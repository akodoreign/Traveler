"""Arrows suspended from the castle-town eaves. Dimensions in metres."""
from math import cos, pi, sin
from pathlib import Path
import sys

from borders.mesh import Mesh
from river_charge_assets import art
from wall_rites_assets import box, rod


BRONZE=(177,116,46)
HONEY=(239,185,100)
RED=(163,39,25)
VERMILION=(225,77,37)
INDIGO=(26,45,70)
IVORY=(248,238,208)


def arrow():
    a=Mesh()
    # The peg enters the beam at y=0. The silk is doubled through the
    # bronze eye and tied beneath the two prongs of the nock.
    rod(a,(0.,.001,0.),(0.,-.024,0.),.009,BRONZE)
    def eye(t):return .015*sin(t),-.038+.015*cos(t),0.
    for j in range(16):
        rod(a,eye(pi*j/8),eye(pi*(j+1)/8),.0037,HONEY,6)
    for s in (-1,1):
        rod(a,(0.,-.048,.004*s),(0.,-.264,.012*s),.0029,RED if s<0 else VERMILION,6)
        rod(a,(.006*s,-.234,0.),(.011*s,-.210,0.),.0055,IVORY,10)
    rod(a,(0.,-.235,0.),(0.,-.248,0.),.0118,IVORY)
    rod(a,(0.,-.242,0.),(0.,-1.032,0.),.0091,(190,136,72))
    for y in (-.251,-.257,-.263,-.269,-.276):
        rod(a,(0.,y,0.),(0.,y-.006,0.),.0137,VERMILION if y>-.26 else RED)
    for y in (-.284,-.461,-.508,-.919,-.961,-.987):
        rod(a,(0.,y,0.),(0.,y-.026,0.),.0105,INDIGO)
        rod(a,(0.,y-.003,0.),(0.,y-.009,0.),.0109,HONEY)
    # Three shaped, separately barred vanes. The outer edge tapers into
    # the shaft at the lower binding. Vary their angle about the shaft.
    for j in range(3):
        t=j*2*pi/3
        def edge(v,u):
            r=.007+u*(.035-.011*v-.023*v**8)
            phi=t-.139*v
            return r*cos(phi),-.299-.169*v-.014*u,r*sin(phi)
        for n in range(16):
            y=n/16
            z=(n+1)/16
            col=INDIGO if n in (2,3,7,10,11) else (190,192,184) if n%3==0 else IVORY
            q=[edge(y,0.),edge(y,1.),edge(z,1.),edge(z,0.)]
            a.quad("ink",q,col=col)
            a.quad("ink",q[::-1],col=col)
    # Two bright cuts in the dark lacquer, and a folded paper prayer
    # hanging by its own knot below the fletching.
    for y in (-.634,-.679):
        rod(a,(0.,y,0.),(0.,y-.03,0.),.0104,INDIGO)
        rod(a,(0.,y-.013,0.),(0.,y-.019,0.),.0107,IVORY)
    rod(a,(0.,-.515,0.),(.052,-.574,0.),.0028,RED)
    box(a,.052,-.698,0.,.058,.128,.003,IVORY)
    box(a,.052,-.590,0.,.059,.007,.004,RED)
    rod(a,(.052,-.574,-.004),(.052,-.574,.004),.004,RED,7)
    # Paired chevrons in the colours of the Crab.
    for s in (-1,1):
        for y in (-.610,-.632,-.654):
            rod(a,(.052,y,-.002),(.052+.015*s,y-.014,-.002),.002,INDIGO,6)
    # Diamond-section steel head with a defined midrib.
    rod(a,(0.,-1.015,0.),(0.,-1.056,0.),.009,INDIGO)
    blade=[(-.032,-1.024,0.),(0.,-1.044,-.009),(.032,-1.024,0.),(0.,-1.044,.009)]
    for i,p in enumerate(blade):
        q=blade[(i+1)%4]
        for w in ((p,q,(0.,-1.139,0.)),(q,p,(0.,-1.018,0.))):
            a.tris("ink",w+w[::-1],[(0,1,2),(3,4,5)],[(0,0),(1,0),(0,1)]*2,
                   (184,201,212) if i%2 else (78,103,129))
    return a


def basin():
    g=Mesh()
    # Salt-glazed blue stoneware, gilt rim and a ring of pale flecks
    # beneath the lip. One world-space water level for both outcomes.
    def pt(j,r,y):
        t=2*pi*j/64
        return r*sin(t),y,r*cos(t)
    profile=[(.072,0.),(.073,.015),(.083,.021),(.112,.047),
             (.132,.069),(.139,.107),(.142,.111),(.142,.117),(.128,.117),(.125,.092)]
    colours=[INDIGO,BRONZE,(36,61,84),(37,77,108),(54,104,129),INDIGO,
             BRONZE,HONEY,(85,138,151)]
    for (r,y),(s,w),c in zip(profile,profile[1:],colours):
        for j in range(64):
            glint=int(6*cos(.3*j)+4*sin(.74*j))
            g.quad("ink",[pt(j,r,y),pt(j+1,r,y),pt(j+1,s,w),pt(j,s,w)],
                   col=tuple(min(255,q+glint) for q in c))
    for j in range(20):
        u=64.*j/20
        for k in (-1.,1.):
            rod(g,pt(u,.138,.093),pt(u+.64*k,.135,.077),.0018,HONEY,6)
    rod(g,(0.,.090,0.),(0.,.097,0.),.126,(92,182,183),64)
    for x,z,w in ((-.069,.059,.044),(-.054,.069,.029),(.06,-.059,.049),(.071,-.069,.025)):
        rod(g,(x-w/2,.09725,z),(x+w/2,.09725,z),.00083,(220,242,222),6)
    return g


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for model in (basin,arrow):
        art(folder,"hachiman_"+model.__name__,model())


if __name__=="__main__":
    build(Path(sys.argv[1]))
