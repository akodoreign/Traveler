"""The eleven island finds in the field and the same objects in the giver's hands."""
from math import cos, sin, pi
from pathlib import Path
import sys
import numpy as np

from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import orb, reach
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from human_fit import motion, frame, table
from kitsuki_hands import X, Y, Z, FINGERS, orientation
from port_cargo_assets import box
from river_charge_assets import art

OCHRE=(173,111,46)
GILT=(226,171,64)
SUN=(255,221,122)
STRAW=(206,160,89)
PAPER=(239,221,181)
INK=(48,34,36)
BARK=(94,51,34)
CORD=(189,48,30)
BRICK=(142,37,20)
BLUE=(30,72,103)
FOAM=(159,212,211)
TEAL=(52,130,121)
RICE=(255,247,219)
SILVER=(173,201,213)


def line(g,a,b,r,c,n=8):
    g.tube("ink",a,b,r,n,col=c)


def rod(g,a,b,y,z,r,c,n=16):
    line(g,(a,y,z),(b,y,z),r,c,n)


def stroke(g,points,r,c):
    for a,b in zip(points,points[1:]):
        line(g,a,b,r,c)


def loop(g,x,y,z,w,h,r,c):
    stroke(g,[(x+w*cos(i*pi/10.),y+h*sin(i*pi/10.),z) for i in range(21)],r,c)


def net(g):
    # The floats and weighted edge are tied around the folded mesh.
    for j in range(3):
        x=.084-.004*j
        for i in range(9):
            z=(i-4)*.012
            rod(g,-x,x,.009+.008*j,z,.0059,TEAL if (i+j)%2 else BLUE,7)
    for i in range(11):
        x=-.076+i*.0152
        for s in (-1,1):
            stroke(g,[(x+.012*s*(2*(j%2)-1),.030+.001*(j%2),-.046+j*.023)
                      for j in range(5)],.00195,FOAM)
    for s in (-1,1):
        box(g,.052*s,0.,0.,.009,.035,.111,OCHRE)
        box(g,.052*s,.003,0.,.004,.032,.112,SUN)
        rod(g,-.095,.095,.011,.053*s,.0037,STRAW)
        for i in range(6):
            c=(CORD if i%2 else PAPER) if s<0 else (70,80,81)
            orb(g,i*.033-.0825,.011,.052*s,.0106,.011,.0106,c,sides=10,rings=6)


def cedar(g):
    for j in range(3):
        for i in range(5):
            x=.094+.002*((j*5+i)%5)
            y=.0171+.0093*j
            z=(i-2)*.009
            rod(g,-x,x,y,z,.0048,(96+13*i,54+13*j,26),9)
            rod(g,x-.022,x+.001,y,z,.0049,BRICK,9)
    rod(g,-.038,.041,.027,0.,.0266,TEAL)
    for s in (-1,1):
        rod(g,.037*s-.004,.037*s+.004,.027,0.,.027,GILT)
        rod(g,.049*s-.006,.049*s+.006,.027,0.,.027,CORD)
    box(g,0.,.052,0.,.052,.002,.02,PAPER)
    for j in range(4):
        box(g,-.016+.011*j,.0539,0.,.004,.0012,.009+.002*(j%2),INK)


def chart(g):
    box(g,0.,0.,0.,.21,.005,.143,(182,145,92))
    box(g,0.,.004,0.,.206,.003,.141,PAPER)
    for i in (-1,0,1):
        box(g,0.,.007,.044*i,.194,.0005,.0018,(192,156,104))
    for j in range(3):
        orb(g,.062+j*.01,.007,.024-j*.009,.022,.0013,.018,(174,134,81))
    for s in (-1,1):
        x=-.079 if s<0 else .048
        for j in range(3):
            c=(125,156,128) if s<0 else TEAL
            orb(g,x+.014*j,.008,.025*s+.013*j,.019,.0015,.014,c)
    stroke(g,[(-.072,.010,.008),(-.056,.010,.034),(-.022,.010,.038),
              (.016,.010,-.003),(.047,.010,-.019)],.0018,BLUE)
    for i in range(4):
        a=i*pi*.5
        line(g,(.019,.0098,-.039),(.019+.019*cos(a),.0098,-.039+.019*sin(a)),.002,BRICK)
    line(g,(.019,.009,-.039),(.019,.012,-.039),.0056,CORD)
    for z in (-.065,.065):
        rod(g,-.105,.105,.008,z,.008,STRAW)


def seal(g):
    box(g,0.,0.,0.,.102,.009,.096,TEAL)
    box(g,0.,.009,0.,.079,.068,.075,BRICK)
    for y in (.011,.064):
        box(g,0.,y,0.,.081,.006,.077,GILT)
    box(g,0.,.024,-.038,.042,.032,.002,INK)
    for i in (-1,0,1):
        box(g,.01*i,.031,-.039,.0035,.019,.002,GILT)
    # Seated gilt guardian lion.
    orb(g,-.008,.089,.006,.027,.019,.021,GILT)
    orb(g,.013,.106,-.006,.021,.023,.021,OCHRE)
    for s in (-1,1):
        orb(g,.012+.015*s,.122,-.005,.008,.008,.007,SUN)
        orb(g,.013+.009*s,.11,-.025,.003,.003,.002,INK)
        orb(g,.013+.011*s,.082,-.018,.009,.006,.011,SUN)
    orb(g,.014,.102,-.023,.012,.009,.01,SUN)
    orb(g,.014,.105,-.032,.004,.003,.003,INK)


def bell(g):
    radii=[(.004,.045),(.014,.046),(.032,.04),(.048,.034),(.064,.033),
           (.091,.029),(.101,.023),(.108,.013)]
    # A flared, dark bronze mouth, struck brass bands and a top ring.
    for (a,r),(b,s) in zip(radii,radii[1:]):
        for j in range(24):
            u=j*pi/12.;v=(j+1)*pi/12.
            def p(t,h,d):return d*cos(t),h,d*sin(t)
            g.quad("ink",[p(u,a,r),p(u,b,s),p(v,b,s),p(v,a,r)],col=GILT if b<.04 else OCHRE)
    for y,r in ((0.,.045),(.017,.044),(.061,.034),(.089,.031),(.104,.018)):
        line(g,(0.,y,0.),(0.,y+.005,0.),r,SUN,24)
    loop(g,0.,.124,0.,.016,.017,.0046,GILT)
    line(g,(-.012,.11,0.),(.013,.11,0.),.006,CORD)
    for i in range(12):
        a=i*pi/6.
        orb(g,.033*cos(a),.05,.033*sin(a),.0036,.004,.0036,SUN,sides=8,rings=6)


def notes(g):
    for i in range(7):
        box(g,.002*sin(2.*i),.004*i+.002,.001*cos(2.*i),.188,.004,.121,
            SILVER if i%2 else PAPER)
    for j in range(5):
        for i in (-1,1):
            stroke(g,[(i*(.025+.014*k),.0305,-.042+j*.021+.004*sin(2*k+j))
                      for k in range(5)],.0015,BLUE)
    box(g,0.,0.,0.,.027,.034,.127,CORD)
    box(g,0.,.034,0.,.009,.002,.127,GILT)
    for sign in (-1,1):
        loop(g,.011*sign,.041,0.,.014,.006,.0027,CORD)


def tube(g):
    rod(g,-.102,.102,.029,0.,.024,STRAW,22)
    for s in (-1,1):
        x=.106*s
        rod(g,x-.012,x+.012,.029,0.,.029,BRICK,22)
        rod(g,x-.003,x+.003,.029,0.,.0292,GILT,22)
        rod(g,.057*s-.006,.057*s+.006,.029,0.,.025,BLUE,20)
    box(g,0.,.052,0.,.064,.001,.017,PAPER)
    orb(g,.019,.055,0.,.012,.004,.012,CORD)


def feather(g):
    def pt(t,s,k):
        x=.233*t-.117
        w=.029*sin(pi*t)**.69 if t>0 else 0.
        y=.005+.031*t*t
        z=.008*sin(pi*t)
        return x,y-.004*k*sin(pi*t),z+s*w*k
    for i in range(22):
        a,b=i/22.,(i+1)/22.
        line(g,pt(a,0,0),pt(b,0,0),.0025,STRAW)
        for s in (-1,1):
            c=INK if i>=18 else (PAPER if i%2 else RICE)
            d=min(1.,b+.037)
            p=[pt(a,s,0),pt(b,s,0),pt(d,s,1),pt(min(1.,a+.037),s,1)]
            g.quad("ink",p,col=c)
            g.quad("ink",p[::-1],col=c)
    rod(g,-.119,-.092,.003,0.,.003,STRAW)


def wicks(g):
    box(g,0.,0.,0.,.143,.012,.098,BARK)
    for sign in (-1,1):
        box(g,.068*sign,.01,0.,.007,.04,.098,BRICK)
        box(g,0.,.01,.045*sign,.143,.04,.007,OCHRE)
        box(g,0.,.045,.045*sign,.143,.006,.007,GILT)
    for i in range(5):
        x=-.048+i*.024
        for j in range(5):
            loop(g,x,.034,j*.014-.028,.0095,.02,.0034,RICE if j%2 else PAPER)
        box(g,x,.01,0.,.005,.048,.071,TEAL)


def hook(g):
    # A single turned, barbed hook with a braided eye.
    pts=[(-.028,.004,.019),(.019,.004,.019)]
    pts.extend((.019+.021*cos(t),.004,-.002+.021*sin(t)) for t in np.linspace(1.49,-1.99,19))
    stroke(g,pts,.004,SILVER)
    line(g,pts[-1],(-.005,.004,-.015),.0031,(220,231,239))
    line(g,(-.005,.004,-.015),(.005,.004,-.013),.002,SILVER)
    rod(g,-.029,-.017,.005,.019,.005,CORD)
    stroke(g,[(-.035+.007*cos(t),.004,.019+.006*sin(t)) for t in np.linspace(0.,2*pi,15)],.0029,GILT)


def flute(g):
    rod(g,-.133,.133,.019,0.,.016,STRAW,24)
    for x in (-.111,.018,.11):
        rod(g,x-.007,x+.007,.019,0.,.019,BRICK)
        rod(g,x-.002,x+.002,.019,0.,.019,GILT)
    for i in range(6):
        x=-.082+i*.028
        line(g,(x,.033,0.),(x,.036,0.),.005,INK)
    for sign in (-1,1):
        rod(g,sign*.133-.0008,sign*.133+.0008,.019,0.,.012,INK)


FINDS=(net,cedar,chart,seal,bell,notes,tube,feather,wicks,hook,flute)

# Town articles use the same 298 x 158 mm fold of indigo cloth. Keep their
# bottoms on the cloth and fit even the tall finds beneath the moving chin.
CLAY=(179,91,52)
MOSS=(70,111,57)
ROSE=(194,70,110)
COBALT=(45,85,164)


def disc(g,y,r,h,c,x=0.,z=0.):
    line(g,(x,y,z),(x,y+h,z),r,c,28)


def ring(g,y,r,t,c,x=0.,z=0.):
    stroke(g,[(x+r*cos(a*pi/14),y,z+r*sin(a*pi/14)) for a in range(29)],t,c)


def wheel(g,profile,c,zscale=1.):
    # A turned wooden or ceramic vessel, with a flat foot and a lip.
    for (a,r),(b,s) in zip(profile,profile[1:]):
        for j in range(28):
            u=j*pi/14;v=(j+1)*pi/14
            def p(t,h,d):return d*cos(t),h,zscale*d*sin(t)
            g.quad("ink",[p(u,a,r),p(u,b,s),p(v,b,s),p(v,a,r)],col=c)
    disc(g,0.,profile[0][1]*min(1.,zscale),.003,c)


def salt(g):
    wheel(g,[(0.,.042),(.013,.047),(.052,.048)],OCHRE)
    for y in (.007,.045):ring(g,y,.047,.0025,SUN)
    disc(g,.049,.047,.003,GILT)
    disc(g,.052,.042,.002,INK)
    # Central pinch of salt and the square double-riveted grip.
    orb(g,0.,.054,0.,.031,.009,.035,RICE)
    box(g,.084,.027,0.,.081,.008,.022,OCHRE)
    for x in (.059,.108):disc(g,.035,.003,.002,SUN,x)
    line(g,(-.061,.026,0.),(-.045,.026,0.),.004,GILT)


def lantern(g):
    wheel(g,[(0.,.022),(.011,.033),(.03,.043),(.074,.043),(.092,.033),(.10,.021)],COBALT)
    for j in range(9):
        ring(g,.017+.009*j,.044 if 1<j<7 else .038 if j in (0,8) else .042,.0015,BLUE)
    for y in (0.,.095):disc(g,y,.027,.007,INK)
    disc(g,.102,.016,.001,GILT)
    # Moon mon in unpainted paper.
    for s in (-1,1):orb(g,0.,.053,.044*s,.013,.013,.001,RICE)
    stroke(g,[(-.021,.10,0.),(-.021,.121,0.),(0.,.133,0.),(.021,.121,0.),(.021,.10,0.)],.002,BARK)


def sickle(g):
    rod(g,-.129,.06,.011,-.049,.011,BARK)
    for j in range(6):rod(g,-.12+.012*j,-.114+.012*j,.011,-.049,.0115,STRAW)
    rod(g,.038,.078,.0125,-.049,.012,INK)
    rod(g,.047,.052,.0125,-.049,.0125,GILT)
    # Sharpened crescent curving back over the handle.
    def edge(t,s,y):
        a=t*2.57
        return (.019+(.051+s*.015*(1-t))*cos(a),y,-.042+(.094+s*.012*(1-t))*sin(a))
    for j in range(24):
        for s,t,c in ((-1,-.6,RICE),(-.6,1,SILVER)):
            g.quad("ink",[edge(j/24,s,.016),edge((j+1)/24,s,.016),
                          edge((j+1)/24,t,.016),edge(j/24,t,.016)],col=c)
    disc(g,.021,.005,.002,GILT,.059,-.049)


def packet(g,y=.015):
    box(g,0.,0.,0.,.199,y,.107,PAPER)
    box(g,0.,y,0.,.197,.002,.101,RICE)


def dispatch(g):
    packet(g)
    for s in (-1,1):
        line(g,(.097*s,.018,.049),(0.,.018,-.012),.0018,STRAW)
    box(g,0.,.017,0.,.011,.003,.108,CORD)
    disc(g,.019,.018,.006,BRICK)
    disc(g,.025,.015,.001,CORD)
    stroke(g,[(-.009,.026,.005),(.009,.026,.005),(.012,.026,-.002),(-.012,.026,-.002)],.0016,SUN)
    line(g,(0.,.026,.006),(0.,.026,-.012),.0015,SUN)


def pattern(g):
    # An asymmetric paper sail template, pattern line and tailor's snips.
    box(g,0.,0.,0.,.22,.005,.125,STRAW)
    g.quad("ink",[(-.102,.006,-.054),(-.102,.006,.054),(.103,.006,.04),(.035,.006,-.05)],col=RICE)
    stroke(g,[(-.09+.18*t,.008,.046-.084*t*(2.-t)) for t in np.linspace(0.,1.,18)],.0018,BLUE)
    for k in range(7):
        x=-.088+k*.025
        line(g,(x,.008,.044),(x+.009,.008,.043),.001,BRICK)
    rod(g,-.112,.112,.008,-.062,.008,PAPER)


def muster(g):
    for j in range(3):
        rod(g,-.111,.111,.016,.034*(j-1),.016,PAPER)
        for x in (-.092,.092):rod(g,x-.004,x+.004,.016,.034*(j-1),.0165,OCHRE)
    box(g,0.,.03,0.,.109,.004,.084,STRAW)
    for x in (-.062,.062):
        box(g,x,0.,0.,.011,.037,.106,BRICK)
        box(g,x,.037,0.,.004,.002,.107,GILT)
    for j in range(5):
        box(g,.036-j*.018,.034,-.004,.006,.001,.047-.008*(j%3),INK)


def pilgrim(g):
    wheel(g,[(0.,.046),(.019,.039),(.065,.032),(.077,.027),(.083,.012)],(94,125,101))
    disc(g,0.,.047,.006,(96,78,37))
    for y,r in ((.008,.044),(.059,.033),(.075,.028)):
        ring(g,y,r,.0021,GILT)
    for j in range(8):
        t=j*pi/4
        orb(g,.035*cos(t),.039,.035*sin(t),.004,.004,.004,GILT)
    loop(g,0.,.096,0.,.013,.013,.003,OCHRE)
    stroke(g,[(-.034,.104,0.),(0.,.111,0.),(.031,.093,.003),(.035,.083,.003)],.003,CORD)


def book(g,cover,binding):
    box(g,0.,0.,0.,.177,.005,.12,cover)
    for i in range(4):
        box(g,0.,.005+.004*i,0.,.172,.004,.115,PAPER if i%2 else RICE)
    box(g,0.,.021,0.,.177,.004,.12,cover)
    for i in range(5):
        box(g,-.081,0.,.021*(i-2),.018,.026,.003,binding)
    box(g,-.073,.025,0.,.002,.002,.085,binding)


def treaty(g):
    book(g,(98,67,121),SUN)
    box(g,.007,.025,0.,.125,.002,.086,PAPER)
    for j in range(7):
        box(g,-.045+.017*j,.027,-.015,.003,.001,.032+.006*(j%3),INK)
    for x in (-.024,.031):
        disc(g,.027,.012,.003,CORD,x,.024)
        ring(g,.030,.008,.001,SUN,x,.024)


def tapers(g):
    for j in range(5):
        z=(j-2)*.019
        rod(g,-.093,.089,.0095,z,.0095,RICE)
        rod(g,.089,.099,.0095,z,.0013,BARK,7)
    for s in (-1,1):
        box(g,.055*s,0.,0.,.009,.021,.098,CORD)
        box(g,.055*s,.021,0.,.003,.001,.098,GILT)


def ledger(g):
    book(g,BLUE,SILVER)
    box(g,.004,.025,0.,.141,.002,.102,RICE)
    for i in range(6):box(g,-.056+.023*i,.027,0.,.001,.001,.089,TEAL)
    for i in range(4):box(g,.002,.027,-.04+.027*i,.116,.001,.001,TEAL)
    for j in range(5):
        for i in range(3):
            box(g,-.044+.023*j,.028,-.025+i*.026,.007,.001,.007+((i+j)%3)*.004,INK)


def foxglove(g):
    packet(g,.028)
    for x in (-.08,.08):box(g,x,.030,0.,.018,.003,.107,STRAW)
    stroke(g,[(-.079,.033,.024),(.014,.033,0.),(.071,.033,-.031)],.0024,MOSS)
    for i in range(7):
        x=-.033+i*.014
        z=-x*.42+(-.011 if i%2 else .011)
        orb(g,x,.038,z,.009,.008,.012,ROSE if i%3 else (139,60,113))
        disc(g,.046,.003,.001,PAPER,x,z)


def festival(g):
    # Shallow oval, brow, plain eye openings, raised nose and cord ties.
    orb(g,0.,.021,0.,.062,.021,.071,RICE)
    for s in (-1,1):
        x=.023*s
        orb(g,x,.038,-.018,.013,.003,.006,INK)
        stroke(g,[(x-.014,.038,-.026),(x,.040,-.03),(x+.014,.038,-.026)],.002,PAPER)
        stroke(g,[(.056*s,.02,0.),(.077*s,.002,0.),(.113*s,.002,-.026),(.126*s,.003,-.012)],.0025,CORD)
    orb(g,0.,.042,.004,.008,.011,.016,PAPER)
    orb(g,0.,.037,.032,.014,.002,.002,BARK)


def persimmons(g):
    # The small basket is laid broadside, fruit nested below the rim.
    box(g,0.,0.,0.,.168,.032,.100,OCHRE)
    for j in range(4):
        box(g,0.,.003+.008*j,0.,.171,.004,.103,STRAW)
    for s in (-1,1):
        for j in range(9):
            box(g,-.08+.02*j,.001,.052*s,.005,.032,.003,BARK)
    for x in (-.052,0.,.052):
        for z in (-.023,.023):
            orb(g,x,.037,z,.022,.017,.022,(221,79 if x==0 else 107,24))
            for a in range(4):
                orb(g,x+.004*cos(a*pi/2),.054,z+.004*sin(a*pi/2),.004,.002,.004,MOSS)


def clapper(g):
    rod(g,-.12,.118,.022,0.,.015,BARK)
    rod(g,-.115,.004,.022,0.,.022,(167,87,39),24)
    for x in (-.103,-.016,.099):
        for i in range(4):
            a=x+.003*i
            rod(g,a,a+.0026,.022,0.,.018 if x>0 else .022,STRAW if i%2 else GILT)
    stroke(g,[(.117,.022,0.),(.131,.018,.008),(.136,.008,.022),
              (.108,.004,.035),(.112,.024,.004)],.003,BRICK)


def rosewater(g):
    wheel(g,[(0.,.024),(.025,.04),(.061,.036),(.079,.016),(.103,.014)],(107,167,160))
    disc(g,.098,.017,.007,GILT)
    disc(g,.105,.012,.016,BARK)
    orb(g,0.,.123,0.,.017,.011,.017,ROSE)
    for s in (-1,1):
        for j in range(5):
            a=.4*pi*j
            orb(g,.011*cos(a),.039+.011*sin(a),s*.037,.008,.008,.003,ROSE)
        orb(g,0.,.039,s*.037,.007,.007,.004,SUN)


def mountain(g):
    book(g,(66,95,65),PAPER)
    for j in range(3):
        x=-.022+.037*j
        stroke(g,[(x-.026,.026,.019),(x,.026,-.032+.012*(j%2)),
                  (x+.033,.026,.019)],.0027,RICE)
    rod(g,-.062,.082,.030,.043,.005,OCHRE)
    rod(g,.069,.097,.030,.043,.003,INK)


def bridle(g):
    for strand,c in enumerate((BRICK,GILT,BARK)):
        points=[]
        for j in range(121):
            t=2*pi*j/120
            d=.0034*cos(12*t+2*pi*strand/3)
            h=.007+.0034*sin(12*t+2*pi*strand/3)
            points.append(((.090+d)*cos(t),h,(.051+d)*sin(t)))
        stroke(g,points,.0032,c)
    for s in (-1,1):
        ring(g,.014,.021,.0037,GILT,.081*s)
        box(g,.068*s,.009,0.,.039,.011,.014,BRICK)
        disc(g,.020,.003,.002,SUN,.074*s)
    rod(g,-.102,.102,.004,.001,.004,SILVER)


def pigment(g):
    wheel(g,[(0.,.034),(.018,.045),(.063,.044),(.078,.035)],COBALT)
    ring(g,.079,.035,.004,SILVER)
    disc(g,.075,.034,.004,(19,38,121))
    for j in range(3):ring(g,.022+j*.009,.045,.0016,FOAM)
    for s in (-1,1):
        orb(g,0.,.063,.044*s,.01,.012,.002,BLUE)


def gauze(g):
    rod(g,-.061,.061,.0285,0.,.0285,RICE,24)
    for x in (-.059,.059):
        rod(g,x-.003,x+.003,.029,0.,.022,PAPER,24)
        rod(g,x-.004,x+.004,.029,0.,.012,STRAW,24)
        rod(g,x-.005,x+.005,.029,0.,.007,INK,24)
    rod(g,-.019,.019,.0289,0.,.0289,TEAL,24)
    box(g,0.,.054,0.,.038,.004,.015,TEAL)


def lye(g):
    wheel(g,[(0.,.029),(.023,.042),(.066,.043),(.077,.03)],CLAY)
    ring(g,.071,.038,.002,INK)
    disc(g,.077,.041,.012,BARK)
    disc(g,.089,.038,.003,STRAW)
    disc(g,.092,.012,.011,BARK)
    for j in range(4):ring(g,.031+j*.005,.043,.0018,PAPER)


def winter(g):
    # A tied hessian rice bag, laid flat.
    orb(g,-.014,.028,0.,.084,.028,.059,(185,145,91))
    for j in range(9):
        z=.005*(j-4)
        line(g,(.053,.028,z),(.092,.018,z*.48),.005,STRAW)
        line(g,(.092,.018,z*.48),(.122,.014,z*1.25),.005,STRAW)
    rod(g,.079,.096,.018,0.,.014,BARK)
    for s in (-1,1):
        box(g,.038*s-.014,.046,0.,.009,.007,.055,GILT)


def cedarbox(g):
    box(g,0.,0.,0.,.165,.042,.097,(145,80,35))
    box(g,0.,.042,0.,.173,.011,.105,STRAW)
    box(g,0.,.053,0.,.11,.001,.009,INK)
    for x in (-.071,.071):
        box(g,x,0.,0.,.006,.055,.106,BRICK)
        for z in (-.04,.04):disc(g,.055,.003,.001,GILT,x,z)


def lunch(g):
    wheel(g,[(0.,.039),(.01,.052),(.036,.069),(.046,.071)],(72,101,143))
    disc(g,.046,.071,.009,BLUE)
    for k in range(4):
        a=k*pi/2
        line(g,(.041*cos(a),.051,.041*sin(a)),(.011*cos(a),.077,.011*sin(a)),.008,TEAL)
    for s in (-1,1):
        orb(g,.021*s,.082,0.,.017,.012,.009,FOAM)
    orb(g,0.,.079,0.,.013,.014,.014,TEAL)


TOWN=(salt,lantern,sickle,dispatch,pattern,muster,pilgrim,treaty,tapers,ledger,foxglove,
      festival,persimmons,clapper,rosewater,mountain,bridle,pigment,gauze,lye,winter,cedarbox,lunch)


def towns(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for i,fn in enumerate(TOWN):
        g=Mesh()
        fn(g)
        art(folder,"island_i"+str(537+i),g)



def items(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for i,fn in enumerate(FINDS):
        g=Mesh()
        fn(g)
        art(folder,"island_i"+str(560+i),g)


def stand(bamboo):
    # Reproduce the offering plinth only where one already stands.
    # Elsewhere a low fishing creel takes its place on this stretch of shore.
    g=Mesh()
    if bamboo:
        box(g,0.,-.043,0.,.638,.364,.514,OCHRE)
        for i in range(14):
            y=.011+i*.023
            c=STRAW if i%2 else (189,131,64)
            box(g,0.,y,0.,.65,.017,.523,c)
        for sign in (-1,1):
            for i in range(-4,5):
                box(g,i*.072,0.,sign*.262,.017,.327,.009,BARK if i%3==0 else STRAW)
            for i in range(-3,4):
                box(g,sign*.325,0.,i*.074,.01,.327,.018,BARK if i%3==0 else STRAW)
        box(g,0.,.323,0.,.727,.018,.644,BARK)
        box(g,0.,.341,.026,.724,.027,.632,STRAW)
        box(g,0.,.368,.026,.717,.012,.637,OCHRE)
        for sign in (-1,1):
            box(g,sign*.23,.376,.026,.045,.005,.638,BLUE)
            box(g,sign*.23,.319,-.294,.045,.062,.006,BLUE)
    else:
        box(g,0.,-.044,0.,.68,.344,.52,BRICK)
        box(g,0.,.3,.028,.92,.06,.66,CORD)
        box(g,0.,.36,.012,.8,.02,.59,PAPER)
        box(g,0.,.318,0.,.924,.005,.724,GILT)
    # A fitted wooden tray, wide behind the parcel. The two side notches
    # let the fingers slide under the linen without going through wood.
    box(g,0.,.38,-.255,.306,.066,.092,BARK)
    box(g,0.,.446,-.255,.316,.016,.094,OCHRE)
    box(g,0.,.321,-.373,.128,.122,.157,BARK)
    box(g,0.,.443,-.374,.136,.019,.175,OCHRE)
    box(g,0.,.449,-.462,.136,.006,.003,GILT)
    for sign in (-1,1):
        box(g,sign*.139,.392,-.302,.016,.042,.003,GILT)
    return g


TRAVELERS=("natsuko","rensei","gendo","shizue","haruki","mitsue","tamotsu","sayo")
WIDTH=(1.075,1.045,1.025,1.045,1.,1.045,1.14,1.)
SCALE=np.array([table("native_chara/roster.json")["trav_"+n]["proportions"] for n in TRAVELERS])*.01125
COUNT=188
PALM=(.04525,.0415,.0426,.0384,.0405,.0396,.0443,.0388)


def parcel(f):
    u=smooth(f,116,155)
    return np.array([.456-.113*u,.472+.118*u,0.])


def pose(parts,named,i,f):
    # Use the already fitted kneel, including the two long coat variants.
    start=0 if i==1 else 252 if i==6 else 126
    n=start+min(105,f)
    width=WIDTH[i]
    scale=SCALE[i]*[width,1.,width]
    drop=-.0015 if i==0 else 0.
    lean=smooth(f,38,94)-1.12*smooth(f,115,158)
    move=smooth(f,54,105)
    close=smooth(f,94,115)
    # Tamotsu's wider riding coat needs an extra handbreadth at the knee.
    t=parcel(f)+[.116 if i==6 else 0.,0.,0.]
    world={};goals={};row=[]
    for b in parts:
        k=dict(b["keys"][n]);name=b["name"]
        p=world.get(b["parent"],np.eye(4))
        if name in ("spine","head"):
            pitch=-.25*lean if name=="spine" else -.103-.124*smooth(f,121,175)
            tilt=matrix(Z,pitch)
            k["q"]=quaternion((local_matrix(k)@p)[:3,:3]@tilt@p[:3,:3].T)
        if name.startswith("upper"):
            s=1 if name.endswith("F") else -1
            shoulder=(local_matrix(k)@p)[3,:3]
            wrist=shoulder*scale+[.09,-.235,.08*s]
            center=t+[-.084,-drop-PALM[i]-(1.-close)*.024,s*.102]
            goal=((1.-move)*wrist+move*center+[0.,0.,s*.073*sin(move*pi)])/scale
            reach(b,named,shoulder,goal,goals,np.array([-.48,-.64,.39*s]))
        if name in goals:k["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            s=1 if (name[-1] if name.startswith("hand") else name[-2])=="F" else -1
            mat=orientation([1.,.111-.765*(1.-move),0.],[0.,-s,.58*(1.-move)])
            if name.startswith(FINGERS):
                curl=.047 if name.startswith("thumb") else .095
                mat=matrix(X,s*curl*int(name[-1]))@mat
            k["q"]=quaternion(b["bind"][:3,:3]@mat@p[:3,:3].T)
        world[b["id"]]=local_matrix(k)@p
        row.append(k)
    return row,{b["name"]:world[b["id"]] for b in parts}


def build(folder):
    towns(folder)
    items(folder)
    for tag,bamboo in (("creel",True),("stand",False)):
        art(folder,"island_"+tag,stand(bamboo))
    parts=motion("native_environment/suitengu_kneel")
    named={b["name"]:b for b in parts}
    frames=(pose(parts,named,i,f)[0] for i in range(8) for f in range(COUNT))
    (folder/"island_lift.mot").write_bytes(bank(parts,frames))


if __name__=="__main__":
    (towns if "--towns" in sys.argv[2:] else build)(Path(sys.argv[1]))
