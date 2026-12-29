"""The five limbs of the jade floor seal and the Archive Court's paper bindings."""
from math import cos, sin, tau

from borders.mesh import Mesh
from court_frames import PROJECT, save, GOLD, BRONZE, RED
from torii_props import box,line
from petition_props import INK, IVORY

JADE=(36,137,119)
LIGHT=(133,233,191)
DEEP=(15,71,74)


def point(r,a,y):
    return (r*cos(a),y,r*sin(a))


def wedge():
    # Matching jagged edges on each side, turned through 72 degrees.
    g=Mesh()
    delta=tau/5
    edge=[(.023,0.),(.196,.131),(.291,-.107),(.43,-.005),
          (.568,-.092),(.67,.043),(.793,-.082),(.858,0.)]
    a=0.
    for i,((r,u),(s,v)) in enumerate(zip(edge,edge[1:])):
        c=JADE if i<5 else LIGHT if i==5 else DEEP
        for k in range(12):
            t=a+k*delta/12
            lo,hi=t,t+delta/12
            g.quad("ink",[point(r,lo+u,.049),point(r,hi+u,.049),
                         point(s,hi+v,.049),point(s,lo+v,.049)],col=c)
        for t in (a,a+delta):
            quad=[point(r,t+u,.001),point(s,t+v,.001),point(s,t+v,.049),point(r,t+u,.049)]
            g.quad("ink",quad if t else list(reversed(quad)),col=DEEP)
    for i in range(12):
        a,b=i*delta/12,(i+1)*delta/12
        g.quad("ink",[point(.858,a,.001),point(.858,a,.049),point(.858,b,.049),point(.858,b,.001)],col=BRONZE)
        for r,w in [(.687,.014),(.794,.01)]:
            line(g,point(r,a,.057),point(r,b,.057),w,GOLD)
    # Cloud scroll curling around a gold stud at the heart of each panel.
    for i in range(26):
        def curl(t):
            r=.207-.159*t
            a=delta*.5+tau*1.38*t
            return (.414*cos(delta*.5)+r*cos(a),.058,.414*sin(delta*.5)+r*sin(a))
        line(g,curl(i/26),curl((i+1)/26),.012,LIGHT)
    line(g,point(.414,delta*.5,.05),point(.414,delta*.5,.074),.035,GOLD)
    return g


def rim():
    g=Mesh()
    g.tube("ink",(0,-.025,0),(0,.001,0),1.04,64,col=INK)
    for i in range(60):
        a,b=i*tau/60,(i+1)*tau/60
        for r,w,c in ((.911,.029,BRONZE),(.995,.018,GOLD)):
            line(g,point(r,a,.017),point(r,b,.017),w,c)
        if i%3==0:
            line(g,point(.951,a,.01),point(.951,a,.05),.024,IVORY)
    return g


def cord():
    g=Mesh()
    for i in range(36):
        def tie(k):
            x=k/30-.6
            return (x,.14*x*x+.005*sin(k*2),.007*cos(k*2))
        line(g,tie(i),tie(i+1),.029+(i%2)*.004,GOLD if i%2 else (163,94,46))
    for x in [-.48,-.26,.0,.26,.48]:
        y=.14*x*x
        for z in [-.013,.013]:
            line(g,(x,y,z),(x+.053,y-.123,z),.016,IVORY)
            line(g,(x+.053,y-.123,z),(x-.027,y-.119,z),.016,IVORY)
            line(g,(x-.027,y-.119,z),(x+.046,y-.235,z),.016,IVORY)
    box(g,-.072,.072,-.122,.12,-.04,-.032,RED)
    for a in [-.036,0.,.036]:
        line(g,(a,-.061,-.047),(a,.061,-.047),.006,IVORY)
    return g


if __name__=="__main__":
    for k,g in [("wedge",wedge()),("rim",rim()),("knot",cord())]:
        save(PROJECT/"resource/native_environment","kuzushi_"+k,g)
