"""Draw the Winter Court and the four acts of The Empress of Nothing.

The actor remains visible through the center of each drawing. The smaller
rings sit around the button glyph. No chart or audio input is needed.
"""
from math import cos, pi, sin
from random import Random

from PIL import Image

from ink_effects import Brush, PAPER, arc, clamp, ease, polar, quad
from mask_effects import DEST, GOLD, MINT, TAU, gilt, leaf, star, thread

W, N = 150, 10
HEIGHTS = (120, 120, 120, 126, 98, 146, 148, 134, 108, 86, 138, 104, 118, 130, 122, 126, 86)
PETAL = (0x92224E, 0xF16891, 0xFFE1D6)
SCARLET = (0x831832, 0xE23A27, 0xFFB452)
PEARL = (0x785281, 0xEAC6F6, 0xFFFAFB)
JADE = (0x004154, 0x1BA986, 0xBAFFE9)
GLASS = (0x243F8D, 0x6ABFEA, 0xE5F9FF)
NIGHT = (0x222152, 0x655FD8, 0xB6D6FF)


def blossom(b, x, y, r, tilt, alpha):
    for j in range(5):
        a = j*TAU/5 + tilt
        u,v = polar(.7*r,a)
        b.shard(x+u,y+v,a,1.12*r,.84*r,PETAL[0],alpha*.82)
        b.shard(x+u,y+v,a,r,.67*r,PETAL[1],alpha,PETAL[2])
    star(b,x,y,r*.92,alpha)


def petal(b,t):
    """Eight turns for the original particle clocks."""
    angle = t*TAU
    w = 68*(.24+.76*abs(cos(angle)))
    silhouette = [(0,95),(-.55,63),(-.93,8),(-1,-40),(-.66,-84),(-.31,-92),
                  (.07,-58),(.44,-91),(.78,-86),(1,-54),(.93,-8),(.65,44)]
    def pt(x,y):
        return x*w*cos(angle)-y*sin(angle), x*w*sin(angle)+y*cos(angle)
    p=[pt(x,y) for x,y in silhouette]
    b.paint(p,PETAL[0],.92)
    b.paint([pt(.90*x,.94*y) for x,y in silhouette],PETAL[1])
    b.paint([pt(.88*x,.90*y) for x,y in silhouette[5:]]+[pt(0,80),pt(-.30,10)],PETAL[2])
    b.stroke(quad(pt(.08,74),pt(-.40,14),pt(.02,-46)),7,PAPER,.93)
    b.stroke(p[:6],6,PAPER,.87)


def chime(b,t,q,a):
    for i in range(4):
        angle = i*pi/2+.10+.38*q
        r = 83+15*q
        thread(b,arc(0,0,r,r,angle,angle+1.17-.53*q),12-6*t,GOLD,a)
        for j in range(2):
            p=angle+.47*j
            gilt(b,*polar(98+6*t,p),p,25*(1-.88*t),GOLD,a,.53)


def good(b,t,q,a):
    for i in range(2):
        angle = i*pi+.28*q-.94
        thread(b,arc(0,0,89+11*q,89+11*q,angle,angle+1.67-.42*q),12-5*t,MINT,a)
        star(b,*polar(101,angle),19*(1-.91*t),a,MINT[2])


def miss(b,t,q,a):
    for i in range(8):
        theta = i*pi/4+.5+.18*q
        r = 89+12*q
        path = [polar(r,theta),polar(r-11,theta+.23),polar(r+6,theta+.18),polar(r+4,theta+.49)]
        thread(b,path,11-7*t,SCARLET,a)


def sleeve(b,t,q,a):
    """A trailing red band with a split lining and windblown petals."""
    for j,c in enumerate((PETAL,GOLD,SCARLET)):
        path=quad((20,0),(49+j*21,74-j*15),(87+j*9,-52-j*12))
        line=path[int(34*t*t):int(8+32*ease(.15+t*1.86))]
        thread(b,line,10-2*j,c,a)
        b.stroke([(x+4,y+6) for x,y in line],2,PAPER,a*.88)
    for j in range(8):
        p=-.94+.23*j
        x,y=polar(29+(48+6*(j%4))*q,p)
        if j%3==0:
            blossom(b,x,y,10-.5*j,j+q*1.5,a)
        else:
            gilt(b,x,y,p,24*(1-.72*t),PEARL if j%2 else GOLD,a)


def lotus(b,t,q,a):
    r = 39+60*q
    for j in range(8):
        p=j*TAU/8+.45*q
        outer=polar(r+9,p)
        inside=polar(r*.45,p)
        for side in (-1,1):
            line=quad(inside,polar(.86*r,p+side*.48),outer)
            thread(b,line,7-3*t,PETAL if j%2 else GOLD,a)
        star(b,*outer,13*(1-t),a)
        thread(b,arc(0,0,r,r,p+.12,p+.55),4,PEARL,a)


def lift(b,t,q,a):
    """Both sleeves rise with a crown of bells."""
    for d in (-1,1):
        for j,c in enumerate((SCARLET,GOLD,PEARL)):
            path=quad((d*24,36),(d*(91+11*j),-2),(d*(49+14*j),-55-j*22))
            thread(b,path[int(35*t*t):int(8+31*ease(.2+t*1.7))],9-2*j,c,a)
            x,y=path[int(7+31*q)]
            star(b,x,y,17-6*t,a,c[2])
        for j in range(7):
            x,y = d*(36+(9*j+6)*q), 11-j*5-70*q
            gilt(b,x,y,pi/2+j*.08,16-j%2*5,GOLD,a,.50)


def garden(b,t,q,a):
    """Branches of blossom open on the tenth step."""
    rng=Random(296)
    for d in (-1,1):
        for j in range(3):
            path=quad((d*9,54+j*6),(d*(88+j*10),42),(d*(100-16*j),-22-j*35))
            head=int(9+31*ease(t*2.1+.09))
            thread(b,path[int(26*t*t):head],6-j,(GOLD,SCARLET,PETAL)[j],a)
            for i in range(4):
                k=10+i*8+j
                if k>head:
                    continue
                x,y=path[k]
                r=6+8*ease((head-k)*.22)
                blossom(b,x,y-26*t*t,r,i+1.8*t,a)
    for j in range(18):
        x,y=polar(rng.uniform(57,105),rng.uniform(0,TAU))
        gilt(b,x*(.7+.30*q),y*(.40+.60*q),j+t,9,GOLD,a)


def wake(b,t,q,a):
    """Twinned threads of gold leaf lift from the last bow."""
    for i in range(5):
        path=quad((0,53),(83+i*4,44),(82-i*10,-64-i*9))
        rng=Random(i)
        for j in range(6):
            k = int(38*clamp(t*1.42-j*.11))
            x,y=path[k]
            x+=rng.uniform(-8,10)
            y+=rng.uniform(-8,10)
            if j==0:
                star(b,x,y,20,a)
            elif j%2:
                leaf(b,x,y,i+j+t*3.3,19-i,GOLD,a)
            else:
                blossom(b,x,y,8,i-t*1.9,a)


def turn(b,t,q,a):
    """Two bands of lacquer sweep in opposite halves of the circle."""
    for i in range(5):
        r=44+13*i+11*q
        start=pi*(i%2)+2.77*q+.12*i
        path=arc(0,0,r,r,start,start+2.40-1.5*t,tilt=-.21)
        thread(b,path,10-1.18*i,SCARLET if i%2 else GOLD,a)
        for j in range(3):
            gilt(b,*path[50-4*j],start+.33*i,14-2*j,GOLD,a)


def stamp(b,t,q,a):
    """A wave crosses the boards beneath the guard."""
    for i in range(3):
        r=47+52*q-i*9
        for side in (0,pi):
            path=arc(0,0,r,r,side+.28*q,side+2.82-.41*q)
            thread(b,path,11-3*i,(GLASS,NIGHT,GOLD)[i],a)
    for j in range(12):
        theta=j*TAU/12+.21
        gilt(b,*polar(40+62*q,theta),theta,31*(1-.78*t),GLASS,a,.37)


def mie(b,t,q,a):
    """Peaked scarlet creases around an open face and chest."""
    for d in (-1,1):
        for j,c in enumerate((SCARLET,GOLD,SCARLET,SCARLET)):
            x0 = 21+30*q
            height=25+j*21
            points=[(d*x0,36),(d*(61+37*q),18-j*16),(d*(52+20*q),11-j*9),
                    (d*(46+50*q-j*8),-height*(.46+.54*q))]
            thread(b,points,11-1.65*j,c,a)
        for k in range(6):
            x=45+31*q+6*(k%3)
            y=-36+18*k
            gilt(b,d*x,y,pi/2+d*.24,25-3*k,GOLD,a)


def draw(b,t,q,a):
    """A clean green cut peels into two strands of silver."""
    for i,c in enumerate((JADE,GLASS,JADE)):
        path=quad((-89,41+i*9),(22+i*9,38+i*6),(108-i*12,-27-i*19))
        line=path[int(35*t):int(11+29*ease(t*2.8+.15))]
        thread(b,line,11-3*i,c,a)
        if line:
            star(b,*line[-1],19-i*4,a,GLASS[2])
    for j in range(9):
        theta=j*.20-.97
        x,y=polar(42+(41+8*(j%4))*q,theta)
        gilt(b,x,y,theta,25*(1-.81*t),GLASS if j%2 else JADE,a)


def court(b,t,q,a):
    """Act one. Gold lacquer and the lobes of the painted pine."""
    for side in (-1,1):
        for j in range(4):
            x = side*(36+q*(18+j*10))
            y = 40 - (24+j*31)*q
            for k in range(3):
                path = arc(x + side*(k-1)*12, y + 4*abs(k-1), 12, 8, -pi, 0)
                thread(b,path,6,GOLD,a)
            thread(b,quad((side*25,54),(x,y+44),(x,y-2)),4.2,SCARLET,a)
            star(b,x,y-11,14-4*t,a)


def mirror(b,t,q,a):
    """Act two. Reflections break into alternating fragments of jade."""
    for i in range(8):
        r=52+42*q
        theta=i*pi/4+.52*q
        path=arc(0,0,r,r,theta,theta+.69-.34*q)
        thread(b,path,10-4*q,JADE if i%2 else GOLD,a)
        thread(b,arc(0,0,.83*r,.83*r,theta+.26,theta+.76),5,MINT,a)
        gilt(b,*polar(57+43*q,theta+.75),theta,23-8*q,JADE,a,.72)
        star(b,*polar(55+38*q,theta+.58),16-7*q,a,MINT[2])


def moon(b,t,q,a):
    """Act three. The two edges of a blade under the crescent moon."""
    for d in (-1,1):
        angle = (pi if d<0 else 0)-.79+.9*q
        radius=49+46*q
        for i,c in enumerate((NIGHT,GLASS,PEARL)):
            line=arc(0,0,radius+i*6,radius+i*6,angle-1.07,angle+1.21-i*.31)
            thread(b,line,12-4*i,c,a)
        for j in range(3):
            p=angle+.84-j*.24
            gilt(b,*polar(44+50*q,p),p+1.25,29-7*j,GLASS,a)
            star(b,*polar(51+41*q,p),16-j*3,a,GLASS[2])


def title(b,t,q,a):
    """Act four. A pleated court fan opens, then separates at the hinges."""
    for d in (-1,1):
        for j in range(7):
            theta= -.36*pi + q*(j-3)*.17+.55
            inner=40+19*t
            r=56+43*q
            def pt(r,v):
                x,y=polar(r,v)
                return d*x, y
            w=.062*q+.024
            left,right=pt(r,theta-w),pt(r,theta+w)
            hinge,crest=pt(inner,theta),pt(r+7,theta)
            c=(SCARLET,GOLD)[j%2]
            b.paint([hinge,left,crest,right],c[0],a)
            b.paint([hinge,crest,right],c[1],a)
            b.stroke([left,crest,right],4.5,c[2],a)
            b.stroke([hinge,pt((r+inner)/2,theta),crest],2,GOLD[2],a)
            if j%2==0:
                star(b,*crest,13,a)


ROWS = (chime,good,miss,sleeve,lotus,lift,garden,wake,turn,stamp,mie,draw,court,mirror,moon,title,petal)


def atlas():
    sheet=Image.new("RGBA",(W*N,sum(HEIGHTS)))
    y=0
    for paint,h in zip(ROWS,HEIGHTS):
        for i in range(8 if paint is petal else N-1):
            b=Brush(W)
            t=i/(N-1)
            if paint is petal:
                petal(b,i/8)
                w=h
            else:
                w=W
                paint(b,t,1-(1-t)**2,1-ease((t-.46)/.54))
            im=b.sheet.resize((w,h),Image.Resampling.LANCZOS)
            sheet.paste(im,(i*w,y))
        y+=h
    return sheet


if __name__=="__main__":
    path=DEST/"stage_motion.png"
    sheet=atlas()
    sheet.save(path,compress_level=9)
    print(path,sheet.size,path.stat().st_size)
