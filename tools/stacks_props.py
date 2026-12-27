"""Isawa's painted archive bays, two unrolled scrolls, record book and votive tablets."""
from math import sin, cos, pi
from random import Random
from borders.mesh import Mesh
from court_frames import PROJECT, save, GOLD, BRONZE, RED
from torii_props import box, line
from petition_props import INK, IVORY

WALNUT=(82,39,28)
BLACK=(41,25,28)
CEDAR=(146,77,49)
INDIGO=(32,86,122)
JADE=(15,112,116)


def bay(seed):
    r=Random(seed+82)
    m=Mesh()
    box(m,-.958,.958,.056,2.12,.204,.235,BLACK)
    for h in (.02,.39,.82,1.24,1.64,2.057):
        box(m,-.959,.959,h,h+.048,-.233,.23,WALNUT)
        box(m,-.96,.96,h+.014,h+.034,-.238,-.232,CEDAR)
    for x in (-.95,0.,.95):
        box(m,x-.04,x+.04,0.,2.138,-.246,.234,WALNUT)
        for y in (.04,.4,2.04):box(m,x-.046,x+.046,y,y+.063,-.25,-.236,BRONZE)
    box(m,-1.,1.,2.116,2.168,-.26,.25,CEDAR)
    for x in (-.475,.475):
        box(m,x-.403,x+.403,.092,.36,-.226,-.16,CEDAR)
        box(m,x-.183,x+.183,.156,.282,-.236,-.225,WALNUT)
        line(m,(x-.062,.197,-.264),(x+.062,.197,-.264),.014,GOLD)
        for h in (.438,.868,1.288,1.688):
            if seed==2 and x>0 and h==.868: continue
            if r.random()<.5:
                for k in range(4):
                    for i in range(3 if k%2 else 4):
                        u=x+(i-1.5)*.184
                        v=h+.043+k*.083
                        line(m,(u-.068,v,-.162),(u+.068,v,-.162),.023,BRONZE)
                        tint=r.choice((IVORY,INDIGO,IVORY,JADE))
                        line(m,(u,v,-.21),(u,v,.175),.042,tint)
                        if i%2:line(m,(u,v,-.224),(u,v,-.21),.02,BRONZE)
            else:
                for side in [-1,1]:
                    for i in range(r.randint(3,5)):
                        u=x+.204*side+r.uniform(-.023,.023)
                        v=h+.066*i
                        box(m,u-.166,u+.166,v,v+.062,-.194,.17,r.choice((JADE,RED,INDIGO,WALNUT,BLACK)))
                        box(m,u-.14,u+.14,v+.013,v+.052,-.196,-.193,IVORY)
                        for j in (-.095,.095):
                            box(m,u+j-.008,u+j+.008,v,v+.062,-.202,-.196,BRONZE)
    return m


def reading(c,sign):
    m=Mesh()
    box(m,-.223,.223,-.006,.003,-.15,.15,IVORY)
    for x in [-.224,.224]:
        line(m,(x,0,-.179),(x,0,.179),.012,GOLD)
        line(m,(x,0,-.154),(x,0,.154),.022,c)
    for z in (-.134,.134):box(m,-.201,.201,.004,.007,z-.004,z+.004,BRONZE)
    for i in range(5):
        x=-.185+.039*i
        for k in range(8-(i%3)):
            z=.11-k*.027
            box(m,x,x+.012+((i+k)%3)*.004,.005,.008,z-.014,z,INK)
    for i in range(28):
        a,b=2*pi*i/28,2*pi*(i+1)/28
        def mark(t):
            if sign==1:return (.095+.063*sin(2*t),.01,.064*cos(t))
            if sign==2:return (.098+.069*cos(2*t),.01,.086*(t/pi-1))
            return (.098+.056*sin(t),.01,.057*cos(t))
        line(m,mark(a),mark(b),.005,c)
    box(m,.155,.182,.006,.01,-.109,-.082,RED)
    return m


def folio():
    m=Mesh()
    box(m,0,.194,-.036,.006,-.145,.145,INDIGO)
    box(m,.003,.19,-.027,-.001,-.141,.141,IVORY)
    box(m,.006,.188,.006,.009,-.14,.14,IVORY)
    for i in range(6):
        for j in range(4+(i%3)):
            u=.021+i*.027
            z=.119-.038*j
            box(m,u,u+.016,.009,.011,z-.023,z,INK)
    for z in (-.118,-.071,.071,.118):
        line(m,(0.,-.04,z),(.031,-.04,z),.004,GOLD)
    return m


def stand():
    m=Mesh()
    box(m,-.446,.446,.515,.581,-.23,.23,WALNUT)
    box(m,-.45,.45,.537,.552,-.234,.234,GOLD)
    for x in (-.328,.328):
        box(m,x-.045,x+.045,0.,.518,-.164,.164,BLACK)
        box(m,x-.076,x+.076,.012,.086,-.195,.195,CEDAR)
    return m


def memorial():
    m=stand()
    for i,tint in enumerate([IVORY,RED,INDIGO,JADE,BLACK]):
        x=(i-2)*.158
        box(m,x-.058,x+.058,.58,.96,-.046,.048,WALNUT)
        box(m,x-.052,x+.052,.611,.941,-.054,-.044,BRONZE)
        box(m,x-.043,x+.043,.627,.92,-.059,-.055,BLACK)
        box(m,x-.034,x+.034,.854,.902,-.067,-.06,tint)
        for j in range(4):
            y=.803-.047*j
            box(m,x-.024,x+.014*(1+j%2),y,y+.022,-.066,-.06,GOLD)
    return m


if __name__=="__main__":
    assets={"folio":folio(),"stand":stand(),"names":memorial(),
            "souls":reading(INDIGO,1),"snake":reading(RED,2),"letter":reading(INK,0)}
    for i in range(5):assets["bay"+str(i)]=bay(i)
    for name,mesh in assets.items():save(PROJECT/"resource/native_environment","stacks_"+name,mesh)
