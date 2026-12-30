"""Two small paintings on silk, a pivot mount and the leaf of the existing book."""
from math import sin,cos,pi
from random import Random

from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import precise

K=(28,26,35)
KO=(43,45,51)
R=(145,40,37)
O=(205,88,42)
T=(38,73,81)
M=(53,117,105)
V=(118,144,102)
Y=(251,206,106)
W=(255,239,189)
J=(156,85,41)
A=(231,172,97)
D=(88,48,37)
P=(250,213,155)
C=(114,146,149)
G=(100,79,50)
VIOLET=(98,74,87)

class Print:
    def __init__(self,w=.302,h=.355):
        self.w=w
        self.h=h
        self.g=Mesh()
    def at(self,u,v,k):
        return (self.w*(u*.01-.5),self.h*(v*.01-.5),-.0068-.0005*k)
    def poly(self,c,k,*xy):
        p=[self.at(x,y,k) for x,y in xy]
        if sum(x*b-a*y for (x,y),(a,b)in zip(xy,xy[1:]+xy[:1]))>0:p.reverse()
        self.g.tris('ink',p,[(0,i,i+1) for i in range(1,len(p)-1)],[(0,0)]*len(p),c)
    def spot(self,c,k,x,y,a,b=None,n=20):
        self.poly(c,k,*[(x+a*cos(i*2*pi/n),y+(b or a)*sin(i*2*pi/n)) for i in range(n)])
    def stroke(self,c,k,x,y,a,b,l=.37):
        self.poly(c,k,(x-l,y),(x,y+l),(a,b+l*.15),(a+l,b),(a,b-l*.15),(x,y-l))
    def mount(self):
        x,y=self.w*.5,self.h*.5
        g=self.g
        g.box("ink",-x,x,-y,y,-.006,.006,col=(222,189,124),faces="nsewtb")
        for s in (-1,1):
            for r,z,c in ((.008,.015,D),(.016,.014,Y),(.019,.018,(81,47,45)),(.021,.012,D)):
                g.box('ink',s*(x+r)-.004,s*(x+r)+.004,-y-r,y+r,-z,z,col=c,faces='nsewtb')
                g.box('ink',-x-r,x+r,s*(y+r)-.004,s*(y+r)+.004,-z+.001,z-.001,col=c,faces='nsewtb')
            g.box('ink',-x,x,y*s*.716-.008,y*s*.716+.008,.006,.011,col=(175,113,76),faces='nsewtb')
        return g

def saviour():
    f=Print()
    p,o=f.poly,f.spot
    p((139,72,56),0,(0,0),(0,100),(100,100),(100,0))
    p(A,1,(0,47),(0,81),(100,94),(100,51))
    p(Y,2,(0,76),(0,77),(94,85))
    for a,c in enumerate((Y,O,Y,O,Y)):o(c,a+3,50,63,34-a*1.48,29-a*1.28,48)
    for s in (-1,1):
        x=50+s*36
        p((115,56,60),6,(x-10,22),(x-6,64),(x+6,64),(x+10,22))
        p(R,7,(x-6,47),(x-6,68),(x+6,68),(x+6,47))
        p(T,8,(x-12,31),(x-5,41),(x+6,41),(x+13,31))
        for i in range(3):
            w=13-i*1.7
            y=47+i*10
            p(K,9,(x-w,y),(x-4,y+5),(x,y+9),(x+4,y+5),(x+w,y))
            p(T,10,(x-w,y),(x,y+6),(x+w,y))
            p(Y,11,(x-w,y),(x,y+1.2),(x+w,y))
            for j in (-1,0,1):
                v=x+2.59*j
                p(A,10,(v-.65,y-2),(v+.55,y-2),(v+.55,y-5),(v-.65,y-5))
        f.stroke(K,11,x,71,x,84,.84)
        o(Y,12,x,79,1.42,1.1)
        for j in range(4):
            v=3+5*j
            f.stroke(W,12,x-9,24+j*2,x+8,25+j*2,.68)
            f.stroke(Y,11,x-s*2,90+j*1.9,x+s*7,90+j*2,.43)
    p(K,11,(8,0),(19,27),(49,43),(81,27),(92,0))
    p(M,12,(12,0),(21,25),(46,38),(80,25),(88,0))
    p(T,13,(33,0),(37,30),(52,38),(74,23),(76,0))
    p(W,14,(22,27),(39,35),(61,35),(75,27),(47,3))
    p(K,15,(26,30),(33,34),(60,13),(55,8))
    p(Y,16,(69,34),(77,30),(46,2),(37,3))
    p(T,17,(71,34),(74,32),(43,3),(40,4))
    for x in (26,75):
        o(Y,18,x,17,4.,3.4);o(K,19,x,17,2.9,2.53);o(Y,20,x,17,1.54,1.42)
    o(K,12,51,56,21,22);o(K,13,49,78,6.8,8)
    o(J,17,50,51.7,17.3,16.2)
    p(P,18,(34,61),(45,68),(65,63),(66,48),(55,35),(47,34),(36,43))
    p(K,19,(31,55),(32,68),(45,76),(64,72),(69,57),(56,65),(42,62))
    p(KO,19,(43,36),(47,41),(53,41),(56,36),(50,29))
    for x in (41,59):
        o(K,20,x,52,8.8,7.7)
        o(Y,21,x,52,7.9,6.9)
        o((203,224,211),22,x,52,6.8,5.8)
        o(T,23,x,52,1.9,2.7)
        f.stroke((254,251,222),24,x-5,51,x+1,56,.93)
        f.stroke(K,22,x-6,59,x+4,61,1.)
    f.stroke(K,23,49,52,51,52,.78)
    f.stroke(D,22,46,43,54,44,.75)
    return f.mount()

def sea():
    f=Print(.51,.238)
    p,o=f.poly,f.spot
    p(P,0,(0,0),(0,100),(100,100),(100,0))
    p((144,179,164),1,(0,100),(0,80),(100,71),(100,100))
    o(W,2,61,66,8.,17.4,36)
    p((151,148,136),3,(15,38),(50,56),(59,45),(78,49),(92,26))
    p(C,4,(0,0),(0,42),(100,42),(100,0))
    p(T,5,(0,0),(0,18),(100,27),(100,0))
    rng=Random(1122)
    for j in range(68):
        x,y=rng.uniform(38,71),rng.uniform(1,41)
        f.stroke(W if abs(x-60)<4.6 else (164,183,156),6,x-3,y,x+rng.uniform(.7,3),y+.8,.43)
    for i,c in enumerate(((126,121,123),(84,84,90),(67,68,75),KO)):
        n=i*4.4
        p(c,7+i,(55+n,100),(87+n*.8,100),(79+n,65),(72+n,76))
        p(c,7+i,(73+n,83),(100,100),(100,0),(70+n,0),(76+n,34),(79+n,53))
        f.stroke((161,148,123),12,78+n,62,76+n,18,1.)
    p(V,8,(0,76),(39,34),(54,10),(49,0),(0,0))
    p(T,9,(0,0),(0,43),(34,23),(51,0))
    for x,y in ((37,25),(26,12),(9,0)):
        p(D,10,(x-4,y),(x-2,y+30),(x+2,y+43),(x+1,y))
        for a,b in ((-4,9),(10,5),(1,26),(-8,14),(3,11)):
            o(G,11,max(x+a,7),y+38+b,7,12,9)
            o(M,12,max(x+a+1,6),min(90,y+41+b),6,10,10)
        for _ in range(24):
            u,v=x+rng.uniform(-7,9),y+rng.uniform(41,64)
            o(O if _%3 else Y,13,u,v,1.,2.,8)
    for x in range(38,56,2):
        o(V,14,x,rng.uniform(12,25),.46,1.15,7)
    g=f.mount()
    # Lined silk backing and two cleats fastened between the western timbers.
    # The room's automatic near-wall cutaway can see through bare plaster.
    def panel(x,y,w,h,z,end,c):
        g.box("ink",x-w,x+w,y-h,y+h,z,end,col=c,faces="nsewtb")
    panel(0,0,.430,.290,.01795,.038,(91,61,43))
    panel(0,0,.405,.258,.0165,.018,(103,91,69))
    panel(0,0,.358,.211,.016,.0166,(214,178,109))
    panel(0,0,.354,.207,.0155,.0161,(148,113,74))
    panel(0,0,.343,.196,.015,.0156,(207,177,114))
    panel(0,0,.341,.194,.0146,.0151,(183,151,95))
    for s in (-1,1):
        panel(0,s*.112,.30,.022,.037,.078,(82,55,41))
        panel(0,s*.085,.215,.007,.0105,.0148,(139,77,46))
        panel(s*.414,0,.015,.29,.011,.01799,(91,48,32))
        panel(0,s*.272,.399,.014,.011,.01799,(91,48,32))
        for j in range(15):
            y=(j-7)*.024
            for dx in (-1,1):
                panel(s*.312+dx*.007,y,.004,.003,.01420,.0148,(190,158,100))
                panel(s*.312,y+dx*.006,.0035,.003,.01425,.01485,(194,162,101))
    return g

def hinge():
    g=Mesh()
    for s in (-1,1):
        g.tube('ink',(0.,.184*s,0.),(0.,.251*s,0.),.009,12,col=A)
        g.box('ink',-.018,.018,.243*s-.013,.243*s+.013,-.018,.287,col=(163,126,95),faces='nsewtb')
    return g

def leaf():
    g=Mesh()
    g.box('ink',.001,.178,-.0009,.0009,-.127,.127,col=(255,239,197),faces='nsewtb')
    for z in (-.124,.124):
        g.box('ink',.004,.174,-.0011,.0011,z-.001,z+.001,col=(204,159,89),faces='nsewtb')
    return g

def fire():
    f=Print(.065,.097)
    for i,c in enumerate((R,O,Y,W)):
        f.poly(c,i+1,(12+i*8,0),(20+i*9,42-i*8),(33+i*9,70-i*13),(61,100-i*19),(59,53-i*8),(93-i*10,68-i*15),(87-i*9,30-i*6),(86-i*9,0))
    return f.g

ART={'saviour':saviour,'orchard':sea,'flame':fire,'page':leaf,'hinge':hinge}

def build(root):
    for k,fn in ART.items():
        save(root,'kitsuki_'+k,precise(fn()))
if __name__=='__main__':build(PROJECT/'resource/native_environment')
