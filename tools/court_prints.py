"""Original colour woodblock designs for the Winter Court hangings.

Run this authoring tool separately. The room builder uses the checked-in prints.
Coordinates are in a 960 by 600 design space. Each ink path is a tapered
brushstroke. Noise, deckle and colours are deterministic.
"""
from math import cos, sin, pi
from pathlib import Path
import random
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]/"_tools/rpgcobo-tool/project/resource/native_environment/tex"
DARK="#1a2732"
BLACK="#22212a"
WHITE="#fff4d4"
GOLD="#dda351"
VERMILION="#b7372d"
S=3


def colour(c):
    return np.array([int(c[i:i+2],16) for i in (1,3,5)])


def blend(a,b,t):
    return "#%02x%02x%02x"%tuple((colour(a)*(1-t)+colour(b)*t).astype(int))


class Print:
    def __init__(self,top,base,seed):
        self.r=random.Random(seed)
        self.seed=seed
        self.page=Image.new("RGB",(960*S,600*S))
        self.d=ImageDraw.Draw(self.page)
        for y in range(600*S):
            self.d.line([(0,y),(960*S,y)],fill=blend(top,base,min(1.,y/(S*460))))

    def shape(self,col,*xy):
        self.d.polygon([(int(x*S),int(y*S)) for x,y in zip(xy[::2],xy[1::2])],fill=col)

    def oval(self,col,x,y,rx,ry=None):
        if ry is None: ry=rx
        self.d.ellipse(((x-rx)*S,(y-ry)*S,(x+rx)*S,(y+ry)*S),fill=col)

    def stroke(self,col,w,*xy):
        # Smooth the knots twice, then taper both ends with dry brush edges.
        p=np.array(xy,dtype=float).reshape(-1,2)
        for _ in range(2):
            a,b=p[:-1],p[1:]
            p=np.vstack((p[0],np.stack((.75*a+.25*b,.25*a+.75*b),axis=1).reshape(-1,2),p[-1]))
        d=np.gradient(p,axis=0)
        k=np.linspace(0,pi,len(p))
        n=d[:,::-1]*[1.,-1.]/np.maximum(.01,np.linalg.norm(d,axis=1)[:,None])
        v=np.array([self.r.uniform(.87,1.11) for _ in k])
        off=n*(w*(.08+.46*np.sin(k)**.57)*v)[:,None]
        self.shape(col,*np.vstack((p+off,(p-off)[::-1])).flatten())

    def branch(self,col,w,*xy):
        self.d.line([(int(x*S),int(y*S))for x,y in zip(xy[::2],xy[1::2])],fill=col,width=int(w*S),joint="curve")

    def hills(self,y,h,col,snow):
        r=self.r
        peaks=[(-10,y)]
        x=-30
        while x<1020:
            x+=r.uniform(44,149)
            peaks.append((x,y-r.uniform(0,h)))
        edge=[]
        for (x1,y1),(x2,y2) in zip(peaks,peaks[1:]):
            for j in range(13):
                edge.extend((x1+(x2-x1)*j/13,y1+(y2-y1)*j/13+r.uniform(-2.9,2.9)))
        self.shape(col,*edge,980,620,-20,620)
        for x,v in peaks:
            if v>y-.5*h: continue
            self.stroke(snow,h*.22,x-61,v+21,x,v,x+57,v+29)
            for i in range(8):
                u=r.uniform(-35,35)
                self.stroke(snow,r.uniform(1,6),x+u,v+abs(u)*.25,x+u-15,v+24,x+u-38,v+45+r.uniform(-12,12))

    def pine(self,x,y,h,ink,light):
        r=self.r
        self.stroke(ink,h*.068,x,y+6,x-3,y-.6*h,x+2,y-h)
        for j in range(14):
            a=j/14.
            v=y-h*(.17+.81*a)
            l=(1.-a)*h*r.uniform(.17,.27)+3
            for s in (1,-1):
                self.stroke(ink,h*.062,x-4,v+1,x+s*.68*l,v+6,x+s*l,v)
                for i in range(9):
                    xx=x+s*l*r.random()
                    self.stroke(ink,r.uniform(.024,.062)*h,xx,v+h*.04,xx+s*.045*h,v-.03*h,xx+s*.069*h,v-.08*h)
                if j%3==1: self.stroke(light,h*.037,x,v-2,x+s*l*.65,v-h*.025,x+s*l,v-.05*h)

    def snow(self,num):
        for i in range(num): self.oval(WHITE,self.r.randrange(960),self.r.randrange(600),self.r.uniform(.4,3.))

    def seal(self,x,y):
        self.shape(VERMILION,x,y,x+32,y+1,x+31,y+43,x,y+42)
        self.d.rectangle((S*(x+3),S*(y+3),S*(x+28),S*(y+39)),None,WHITE,width=2*S)
        self.branch(WHITE,2,x+9,y+32,x+9,y+11,x+23,y+11,x+23,y+32,x+16,y+32,x+16,y+8)
        self.branch(WHITE,2,x+7,y+19,x+26,y+19)

    def finish(self,key):
        a=np.asarray(self.page.resize((960,600),Image.Resampling.LANCZOS),dtype=float)
        rng=np.random.default_rng(self.seed)
        grain=rng.normal(0,4,(600,960,1))+rng.normal(0,1.3,(1,960,1))
        y,x=np.mgrid[0:600,0:960]
        ox=np.minimum(x,959-x)
        oy=np.minimum(y,599-y)
        age=np.clip(np.minimum(ox,oy)/12.,0.,1.)
        a=(a+grain)*(.84+.16*age[:,:,None])
        Image.fromarray(np.clip(a,0,255).astype(np.uint8)).save(ROOT/("court_"+key+".png"))


def wall():
    p=Print("#655061","#fbc775",810)
    p.oval("#dd4a2f",692,155,122)
    for y in [43,53,108,134,184]:
        p.stroke("#e3b47c",9,319,y+4,600,y,787,y-6,1000,y)
    p.hills(197,98,"#796069","#ad7872")
    p.hills(238,89,"#433944","#9e5f49")
    # Keep the battle high above the nest.
    p.shape("#2f3949",0,147,960,276,960,604,0,604)
    for j in range(6):
        y=149+j*37
        p.branch("#131f29",3,0,y,960,y+131)
        for x in range(34*(j%2),960,72):
            v=y+.137*x
            p.branch("#141f2b",2,x,v,x-5,v+36)
            p.stroke("#4a4a55",3,x+2,v+3,x+28,v+6,x+68,v+12)
    for x in range(-8,980,32):
        y=151+.137*x
        p.shape(DARK,x,y-19,x+24,y-16,x+24,y+5,x,y+2)
        p.stroke("#d07743",3,x,y-19,x+11,y-19,x+25,y-15)
    for x in (70,351,810):
        y=151+.137*x
        p.shape(DARK,x-34,y,x-31,y-65,x+32,y-65,x+35,y+7)
        for i in range(3):
            m=y-62-23*i;w=56-9*i
            p.shape(DARK,x-w,m,x-w*.6,m-2,x,m-25,x+w*.7,m-2,x+w,m,x+w,m+7,x-w,m+7)
            p.stroke("#ec9263",2,x-w,m,x,m-24,x+w,m)
            p.branch(DARK,11,x,m,x,m+20)
        for j in range(-2,3): p.branch("#ffb54c",5,x+11*j,y-43,x+11*j,y-30)
    for x in (136,177,240,459,492,539,847,904,934):
        y=143+x*.137
        side=1 if x<500 else -1
        p.oval(BLACK,x,y-38,6)
        p.stroke(BLACK,17,x,y-35,x+2*side,y-12,x,y+7)
        p.branch(BLACK,7,x-8,y+5,x,y-15,x+6,y+5)
        p.branch(BLACK,5,x-8,y-13,x,y-32,x+side*15,y-24)
        p.branch(BLACK,2,x+12*side,y-7,x+29*side,y-90)
        if x%2==0:
            p.shape(VERMILION,x+27*side,y-85,x-8*side,y-94,x-22*side,y-88,x-13*side,y-76,x-23*side,y-64,x+21*side,y-57)
            p.oval(GOLD,x+6*side,y-74,4)
    for x in (391,413,419,426,723,752,773):
        y=139+.137*x
        p.stroke("#cb3325",22,x,y,x+8,y-20,x-12,y-44,x+16,y-90)
        p.stroke("#ffbb43",11,x,y,x+5,y-22,x-3,y-52)
    for i in range(80):
        x=p.r.randrange(960); y=p.r.randrange(143)
        p.stroke("#f9ae51",2,x,y,x+4,y-7)
    p.hills(376,83,"#23313b","#393c47")
    for x in range(-5,950,37):p.pine(x,460,p.r.randint(110,183),"#182633","#364854")
    p.shape("#152334",0,457,960,383,960,600,0,600)
    # A sparrow brings a green caterpillar to three chicks.
    p.stroke("#0c1622",82,-95,616,252,564,498,566,842,496,1060,351)
    p.stroke("#86654e",9,-40,591,250,542,486,534,811,480,1000,360)
    p.stroke("#20202c",34,739,534,890,410,916,247)
    for x,y,sign in [(810,462,-1),(858,409,1),(877,358,-1),(871,304,-1),(144,545,-1)]:
        for j in range(13):
            p.stroke("#3a6859" if j%3 else "#bf974e",7,x,y,x+sign*p.r.uniform(38,112),y-p.r.uniform(8,75))
    p.oval("#090f1b",597,479,159,60)
    for x,y in [(516,445),(595,426),(676,450)]:
        p.oval("#615046",x,y+35,42,43)
        p.oval("#d39851",x,y,31,30)
        p.oval("#fbe6b7",x-11,y+7,22,18)
        p.oval(DARK,x+3,y-8,5)
        p.shape("#f2a53b",x-14,y-4,x-56,y-46,x-41,y+5,x-14,y+9)
        p.shape("#902817",x-15,y+4,x-53,y-35,x-40,y-1)
        p.stroke(WHITE,4,x-55,y-45,x-34,y-27,x-14,y-4)
    p.shape("#694026",434,472,765,469,703,545,549,554,490,540)
    for i in range(146):
        x=p.r.uniform(410,631);y=p.r.uniform(454,503)
        length=p.r.uniform(77,184)
        p.stroke(p.r.choice(("#a5773c","#633830","#d4ac69","#f2ce7c","#422433")),p.r.uniform(2,7),x,y,x+length*.46,y+p.r.uniform(18,70),x+length,y+p.r.uniform(-18,21))
    # tapered tail and feathers
    p.shape("#c9ac6b",315,453,79,387,134,428,278,493)
    p.shape("#46323b",288,454,84,391,151,418,304,480)
    p.oval("#f7d59d",329,422,101,68)
    p.oval("#a4562e",392,371,61,60)
    p.oval("#f8edd2",402,388,50,32)
    p.oval(DARK,420,363,11)
    p.oval("#fffce6",423,358,3)
    p.oval("#39242a",385,388,13)
    p.shape("#2a2030",436,369,493,381,442,386)
    p.stroke("#b7be5f",8,481,378,475,393,484,408,475,415,473,420)
    p.oval("#84402d",302,415,83,42)
    for i in range(7):
        p.stroke("#452b32",11,186+8*i,401+i*4,300,402+i*7,359,399+i*6)
        p.stroke("#efbd71",3,194+8*i,404+i*4,300,405+i*7,351,402+i*6)
    for x in (312,368):
        p.branch("#db8731",5,x,487,x-5,523,x+21,527)
        p.branch(GOLD,2,x,520,x-11,529)
    p.seal(28,215)
    return p


def plum():
    p=Print("#669187","#fff6e5",210)
    p.oval("#dd6253",705,184,134)
    p.hills(366,163,"#90afaa",WHITE)
    p.hills(427,95,"#537e74",WHITE)
    p.shape("#fff6e7",0,341,501,461,975,364,970,609,0,620)
    # One broken spray with both open flowers and tight buds.
    p.stroke("#462b32",83,-120,494,122,364,203,224,470,236,682,91)
    p.stroke("#903f34",14,-128,470,90,363,208,197,427,254,681,90)
    p.stroke(WHITE,28,-90,455,120,318,165,210,294,211,405,218,548,174)
    p.stroke("#372937",28,95,391,263,283,402,369,531,298,721,268)
    p.stroke("#412637",29,129,353,150,153,47,78,256,-46)
    for x,y,a,b in [(613,147,785,58),(610,155,637,23),(425,216,504,45),(312,234,398,176),(139,131,329,19),(338,341,385,413),(511,318,582,228),(543,298,727,273),(128,128,7,71),(145,194,272,162)]:
        p.stroke("#2d2531",8,x,y,a-39,b+13,a,b)
        for k in (.38,.72,1.):
            X=x+(a-x)*k+p.r.uniform(-17,17);Y=y+(b-y)*k+p.r.uniform(-8,16)
            if k==.72: p.oval("#8f2643",X,Y,10);continue
            size=p.r.uniform(12,23)
            for j in range(5):
                u=j*2*pi/5
                p.oval(p.r.choice(("#ac1635","#d32d48","#cf3341")),X+size*.83*cos(u),Y+size*.83*sin(u),size*.76)
            for j in range(8):
                u=j*2*pi/8
                p.stroke("#e39960",2,X,Y,X+size*.67*cos(u),Y+size*.67*sin(u))
                p.oval("#ffda87",X+size*.67*cos(u),Y+size*.67*sin(u),2.3)
    for x,y,r in [(919,383,185),(740,421,95),(880,424,94),(297,483,187),(35,540,280)]:
        p.stroke("#aac6be",19,x-r,y+36,x,y-29,x+r,y+24)
    # Hare tracks stop under the low branch.
    for i in range(6):
        x=853-80*i;y=616-31*i
        for a,b in [(0,0),(22,8),(16,-16),(32,-7)]:
            p.oval("#759996",x+a,y+b,8 if b>=0 else 5,4)
    p.oval("#f2b3ab",466,466,10,6)
    p.oval("#f04855",438,433,9,6)
    p.snow(195);p.seal(884,47)
    return p


def water(p,y):
    for i in range(435):
        v=p.r.randint(y,600);x=p.r.randrange(960)
        p.stroke(p.r.choice(("#32678a","#355777","#95b4bd")),p.r.uniform(.65,3.2),x,v,x+p.r.uniform(9,132),v+p.r.uniform(-3,3))


def ferry():
    p=Print("#151c42","#6299b5",332)
    p.oval("#fff8c8",242,151,81)
    p.oval("#2f4869",274,125,77)
    for i in range(86):
        p.oval(WHITE,p.r.randint(0,960),p.r.randint(0,152),p.r.uniform(.2,1.91))
    p.hills(301,164,"#2d4d73","#80a1b6")
    p.hills(338,88,"#183659","#496b88")
    for x in range(591,980,25):p.pine(x,355,p.r.randint(93,161),"#0d213a","#2b475a")
    p.shape("#14375c",0,353,960,353,960,600,0,600)
    water(p,359)
    # Lit lantern in the prow, dark lantern on the shore.
    p.stroke("#071c34",81,-20,445,114,513,440,504,621,438)
    p.shape("#101828",86,478,114,376,334,367,465,467)
    for i in range(12):
        p.stroke("#c39161",3,132+i*18,392,158+i*20,421,170+i*22,453)
    p.stroke("#040c20",18,67,398,118,362,336,350,474,419)
    p.stroke("#cf974d",7,-33,427,159,485,405,468,621,423)
    p.branch("#081320",8,498,458,489,291,548,296)
    p.stroke("#f2ae55",2,493,433,485,291)
    p.oval("#ff9d3e",537,344,25,39)
    p.oval("#ffcf60",537,344,19,34)
    p.oval("#fffac7",537,344,11,34)
    p.branch(BLACK,20,520,306,553,306)
    p.branch(BLACK,16,520,382,554,382)
    for y in range(481,599,4):
        x=p.r.randint(523,559)
        p.stroke(p.r.choice((GOLD,"#ffe8ae","#a6592c")),4,x-p.r.randrange(6,66),y,x+p.r.randint(2,32),y-1)
    p.shape("#0e2031",635,360,961,310,960,377,724,373)
    p.branch("#071322",18,711,363,713,214,802,211)
    p.oval("#132334",783,258,22,34)
    p.branch(BLACK,14,761,224,804,223)
    p.branch(BLACK,11,770,294,800,294)
    p.stroke(GOLD,5,478,439,626,459,671,423,716,326)
    p.seal(881,64)
    return p


def flake(p,x,y,size):
    for i in range(6):
        u=i*pi/3+.09
        def v(x0,y0):
            return x+size*(x0*cos(u)-y0*sin(u)),y+size*(x0*sin(u)+y0*cos(u))
        p.branch("#fbfffa",6,*v(0,0),*v(1.,0))
        for j in (.45,.68):
            p.branch("#fffef5",5,*v(j+.21,-.21),*v(j,0),*v(j+.21,.21))
        p.oval(WHITE,*v(1.,0),5.)


def blade():
    p=Print("#183448","#728b9e",623)
    p.hills(471,118,"#425265","#d1dddf")
    p.hills(538,67,"#27394d","#acbbc6")
    p.snow(462)
    p.shape(DARK,-40,474,453,330,949,146,889,245,414,429,-40,575)
    p.shape("#8aabbe",-35,479,453,334,939,151,846,238,458,389,-12,538)
    p.stroke("#e5f5ef",21,-76,508,480,350,934,154)
    p.stroke("#cee7e4",10,-51,542,530,370,884,233)
    p.stroke("#ffffff",7,-58,471,457,327,963,138)
    flake(p,438,226,107)
    p.seal(866,457)
    return p


def lion():
    p=Print("#ad5836","#f6d68c",843)
    p.oval("#ffddb0",612,184,141)
    p.hills(424,238,"#b75935","#e4a252")
    for x in range(0,1000,21):
        a=p.r.uniform(-35,49);y=p.r.uniform(307,518)
        p.stroke("#68373a",5,x,606,x+a,y)
        p.stroke(GOLD,16,x+a,y,x+a*2,y-70)
    p.oval("#562428",492,477,362,71)
    p.oval("#70332c",558,351,294,165)
    p.oval("#cf7740",553,348,273,155)
    p.stroke("#934123",36,713,449,787,355,719,272,587,242,462,302)
    p.stroke("#663829",33,612,327,686,327,711,401,631,493)
    for j in range(64):
        a=j*.098;s=p.r.uniform(.95,1.24)
        p.stroke(p.r.choice(("#68212a","#813628","#923425")),58,314,353,323+127*cos(a),351+104*sin(a),325+s*184*cos(a+.23),345+s*150*sin(a+.23))
    for x in (236,417):
        p.oval("#ab5839",x,277,36)
        p.oval("#643233",x,277,23)
    p.oval("#e7a555",332,349,109,92)
    for x in [284,367]:
        p.stroke(DARK,8,x-24,348,x,363,x+28,344)
        p.oval("#ffdc96",x+(19 if x==284 else -19),407,41,31)
    p.shape("#3d2631",299,385,353,385,326,405)
    p.oval("#f7bc74",415,472,137,43)
    p.oval("#cf7740",521,485,99,36)
    for x in (303,332,363,443,463,484):p.stroke("#653135",3,x,502,x-7,484,x,468)
    p.stroke("#ad4d22",30,829,362,856,492,699,529,540,492)
    p.stroke("#4b2530",44,576,497,532,470,467,457)
    p.seal(78,52)
    return p


def garden():
    p=Print("#78a6b3",WHITE,498)
    p.hills(303,147,"#85a399",WHITE)
    p.hills(367,89,"#39625f","#f9f5df")
    p.shape("#30717c",0,364,960,364,960,600,0,600)
    water(p,371)
    p.oval("#efeee0",868,417,225,51)
    p.oval("#efeee0",136,437,145,49)
    for n in range(3):
        y=354-n*84;w=166-n*18
        p.shape("#bc5438",810-w*.53,y+49,810-w*.53,y,810+w*.53,y,810+w*.53,y+49)
        p.stroke(WHITE,44,810-w,y+7,810,y-52,810+w,y+7)
        p.stroke("#203747",33,810-w,y+20,810,y-32,810+w,y+20)
        for j in range(-2,3):p.branch(DARK,11,810+j*28,y+15,810+j*28,y+49)
    for x in (148,601,660,942):p.pine(x,416,p.r.uniform(251,416),DARK,WHITE)
    p.stroke("#141f28",46,205,466,407,328,632,441)
    p.stroke(VERMILION,35,205,458,407,324,632,437)
    p.stroke("#91372e",14,201,400,402,268,639,384)
    for x in range(240,631,39):
        y=333+.0022*(x-410)**2
        p.branch(VERMILION,9,x,y-23,x,y+52)
    p.snow(294);p.seal(46,47)
    return p


def stones():
    p=Print("#342536","#7b3b34",562)
    p.oval("#cf9555",693,243,193)
    def xy(a,b):return (200+36*a-20*b,70+4*a+29*b)
    p.shape("#e2ad59",*xy(-.5,-.5),*xy(21,-.5),*xy(21,21),*xy(-.5,21))
    for k in range(22):
        p.branch("#4a2b24",1.6,*xy(k,0),*xy(k,21))
        p.branch("#4a2b24",1.6,*xy(0,k),*xy(21,k))
    for i,j in ((5,8),(5,9),(5,10),(7,8),(8,11),(11,9),(12,10),(11,8),
                (4,9),(4,8),(6,10),(5,7),(9,10),(14,10),(9,9),(13,9),(7,11),(8,8),(13,5)):
        x,y=xy(i,j)
        black=(i,j) in ((5,8),(5,9),(5,10),(9,10),(9,9),(11,8),(12,10),(11,9),(7,8))
        p.oval("#895322",x+5,y+7,18,14)
        p.oval("#16121a" if black else "#97826e",x,y,18,15)
        p.oval("#1a2635" if black else "#f4efdc",x,y-3,17,14)
        p.oval("#586069" if black else "#fffdf1",x-6,y-8,6,3)
    p.seal(27,29)
    return p


def duty():
    p=Print("#a93228","#e78844",239)
    p.oval("#f6c577",327,201,163)
    p.hills(339,166,"#7d3133","#bb5850")
    p.hills(463,200,"#522d38","#a44a39")
    for x in range(0,985,63):p.pine(x,600,p.r.uniform(148,303),DARK,"#432331")
    for x in (530,679):
        p.branch(DARK,54,x,90,x,620)
    p.stroke(DARK,55,383,54,612,121,824,54)
    p.branch(DARK,21,429,182,769,182)
    p.branch(DARK,21,608,99,608,182)
    p.shape("#15212d",0,570,536,429,992,455,960,600,0,600)
    p.oval(BLACK,386,304,23)
    p.stroke(BLACK,71,346,528,391,334,414,406,409,517)
    p.shape("#882a2b",321,311,408,278,438,307)
    p.branch(DARK,8,440,212,440,495)
    p.shape(DARK,433,215,441,159,449,213)
    p.seal(61,65)
    return p


def honor():
    p=Print("#283b44","#d2b971",782)
    p.oval("#faf3d6",648,226,172)
    p.hills(410,111,"#1b3740","#496b6f")
    p.shape("#183545",0,415,960,415,960,600,0,600)
    water(p,420)
    for x in [306,335]:
        p.branch("#381b25",8,x,342,x-6,489)
        p.branch("#581b27",5,x-6,489,x+38,495)
    p.oval(WHITE,339,333,136,53)
    p.stroke(DARK,54,157,341,230,347,353,302)
    p.stroke(WHITE,35,429,332,503,235,455,169,506,116)
    p.oval(BLACK,519,115,41,23)
    p.oval(VERMILION,517,97,29,9)
    p.oval(WHITE,532,114,6)
    p.shape("#5c361d",553,110,670,119,553,124)
    for i in range(13):
        p.stroke("#abcec0",5,246,334+i,341+5*i,306+i)
    p.seal(848,448)
    return p


PRINTS = (wall,plum,ferry,blade,lion,garden,stones,duty,honor)

if __name__=="__main__":
    for scene in PRINTS:
        scene().finish(scene.__name__)
