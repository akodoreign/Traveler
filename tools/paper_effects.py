"""Hand-painted cues for the fallback boards. No external illustration or font input.

    python -X utf8 -E tools/paper_effects.py
"""
from math import cos, pi, sin
from random import Random

from PIL import Image

from ink_effects import Brush, INK, PAPER, arc, mix, polar, quad
from mask_effects import DEST, GOLD, MINT, TAU, gilt, star, thread

SIZE = 224
RUST = (0x531F2B, 0xC73824, 0xFF8962)
BLUE = (0x0E2B4F, 0x175AA4, 0x89E6ED)
JADE = (0x0E3F45, 0x159A82, 0xCDF9C1)
BAMBOO = (0x503024, 0xBA722E, 0xFFE4A4)
BONE = (0x543732, 0xE6C088, 0xFFEFBB)
BLACK = (0x0F1425, 0x252A3E, 0x5C697C)


def disc(b, x, y, w, h, color, angle=0, a=1):
    b.paint(arc(x, y, w, h, 0, TAU, angle), color, a)


def stroke(b, p, q, width, color, taper=.04):
    b.stroke([p, mix(p,q,.5), q], width, color, taper=taper)


def ground(b):
    """A dry, irregular reserve of paper around the object."""
    rng = Random(479)
    for rad, color in ((108,0xA46930), (105,0xF7D387), (101,0xB97E43), (99,0xEAC18C), (91,0xF4D69A), (80,0xFFE6B6)):
        b.paint([polar(rad+rng.uniform(-2,2),i*TAU/116) for i in range(116)], color)
    for i in range(780):
        x,y = polar(rng.uniform(2,97), rng.uniform(0,TAU))
        disc(b,x,y,rng.uniform(.6,2.7),rng.uniform(.2,.87),rng.choice([0xEED098,0xD3B07B,0xFFF2C8]))
    for k in range(8):
        thread(b,arc(0,0,104,104,.46+k*pi/4,.33+(k+1)*pi/4),2.3,GOLD)
        x,y = polar(104,.39+k*pi/4)
        gilt(b,x,y,.39+k*pi/4,11,BONE)


def umbrella(b):
    # A red washi canopy held on the diagonal. The drops fall independently of the ribs.
    disc(b,1,78,40,6,0xCC9B69)
    for width,color in ((9,INK),(5,BAMBOO[1]),(2,GOLD[2])):
        stroke(b,(-30,69),(12,-65),width,color)
    disc(b,-30,68,7,14,BAMBOO[0],.30)
    top = (13,-65)
    rim = arc(0,-15,88,21,pi,0,.29,17)
    b.paint([top,*rim],RUST[0])
    for i,(p,q) in enumerate(zip(rim,rim[1:])):
        b.paint([top,p,q],RUST[1] if i%2 else 0xA32826)
        for v,width,col in ((.51,7,RUST[0]),(.62,4,BONE[2]),(.87,4,RUST[0]),(.91,2,GOLD[2])):
            stroke(b,mix(top,p,v),mix(top,q,v),width,col)
        stroke(b,top,p,1.7,INK)
        disc(b,*p,2,2,BAMBOO[2])
    disc(b,*top,6,4,INK,.29)
    for i,(x,y) in enumerate([(-72,14),(-53,33),(33,23),(56,54),(76,14),(-50,-68),(66,-44),(4,42)]):
        b.paint([(x,y-10),(x-5,y+2),(x,y+8),(x+4,y+2)],BLUE[0])
        disc(b,x-1,y+2,3,4,BLUE[2])


def hoof(b):
    # Red clay in a hoofprint with a V-shaped frog and a broken heel.
    rng = Random(779)
    for j in range(49):
        x,y = polar(rng.uniform(54,89),rng.uniform(0,TAU))
        disc(b,x,y,rng.uniform(2,7),rng.uniform(1,4),rng.choice(RUST[:2]),j)
    b.paint(arc(0,0,69,77,0,TAU,.31),0xA14029)
    for width,color in ((33,INK),(26,0x783221),(19,0xD75A28),(5,0xF59349)):
        b.stroke(arc(0,-3,52,60,2.22,7.25,.31),width,color,taper=.15)
    for i in range(9):
        x,y=arc(0,-3,53,61,2.61,6.92,.31,n=9)[i]
        disc(b,x,y,3,4,INK)
    b.paint([(-19,75),(-41,12),(-12,44),(7,-20),(12,53),(34,32),(12,74)],0xF1B378)
    for x,y in [(-10,16),(-23,-9),(16,-31)]:
        disc(b,x,y,8,5,RUST[0],-.41)


def blue_ink(b):
    # The wet brush crossing two small overlapping sheets of letter paper.
    for x,y in [(-9,4),(-3,-4)]:
        b.paint([(x-56,y-43),(x+41,y-57),(x+57,y+49),(x-42,y+65)],BAMBOO[0])
        b.paint([(x-52,y-40),(x+38,y-53),(x+53,y+45),(x-39,y+61)],0xFFEFCC)
    for i in range(5):
        x=-39+i*14
        for j in range(3+i%3):
            y=-30-i*2+j*14
            b.stroke(quad((x,y),(x+8,y+4),(x-1,y+12)),3.3,BLUE[0])
    b.stroke(arc(2,21,35,22,.4,5.85),14,BLUE[1])
    for w,c in [(14,INK),(9,BAMBOO[1]),(3,GOLD[2])]:
        stroke(b,(60,-70),(8,12),w,c)
    stroke(b,(17,-6),(5,15),15,BLUE[0])
    b.paint([(1,7),(12,13),(2,31),(-21,38),(-6,22)],INK)
    b.paint([(-1,15),(4,21),(-3,33),(-21,39)],BLUE[1])
    for x,y,r in [(-26,45,6),(-36,54,3),(31,36,7),(-43,39,2),(51,26,3)]:
        disc(b,x,y,r,r*.87,BLUE[1])


def frost(b):
    disc(b,0,0,89,89,0xA5BACE)
    for j in range(15):
        x,y=polar(65+(j%4)*5,j*1.85)
        for k in range(3):
            d,v=polar(6+j%3,k*pi/3+j)
            stroke(b,(x-d,y-v),(x+d,y+v),2.6,PAPER)
    for x,y,h in [(-38,43,-.16),(13,17,.35),(-9,-30,-.03),(38,-47,.56)]:
        for off,rx,ry in [(-8,13,16),(13,10,8)]:
            p=x-off*sin(h)
            q=y+off*cos(h)
            disc(b,p,q,rx+3,ry+3,PAPER,h)
            disc(b,p,q,rx,ry,BLUE[0],h)
            for j in (-1,1):
                stroke(b,(p-rx*.7,q+j*3),(p+rx*.7,q+j*3),2,BLUE[1])


def sandals(b):
    disc(b,0,27,85,47,0x9FC0CA)
    for i in (-1,1):
        x,y=34*i,8*i
        for add,col in ((6,INK),(4,BAMBOO[1]),(0,BONE[2])):
            disc(b,x,y,24+add,57+add,col,.13*i)
        for j in range(-5,6):
            w=19-.47*j*j
            stroke(b,(x-w-i*j,y+j*9),(x+w-i*j,y+j*9),3.1,BAMBOO[1])
        for d in (-1,1):
            path=quad((x+i*5,y-25),(x+27*d,y+2),(x+25*d-3*i,y+29))
            for size,c in ((11,INK),(6,RUST[1])):
                b.stroke(path,size,c,taper=.13)
        disc(b,x+i*5,y-23,6,6,INK)
        for u,v,w in [(-5,-44,14),(6,-42,10),(-12,34,10),(3,38,14)]:
            disc(b,x+u,y+v,w,9,0xADD9E5)
            disc(b,x+u,y+v-3,w,8,PAPER)
    for x,y in [(-66,45),(28,72),(-31,69),(71,26),(0,41)]:
        star(b,x,y,14,1,PAPER)


def scales(b):
    # The jade side hangs high.
    for w,c in ((13,INK),(8,BAMBOO[1]),(3,GOLD[2])):
        stroke(b,(0,69),(0,-62),w,c)
        stroke(b,(-70,-56),(70,-22),w,c)
        stroke(b,(-38,68),(38,68),w+3,c)
    disc(b,0,-39,10,10,BAMBOO[0])
    disc(b,0,-39,6,6,GOLD[2])
    for i in (-1,1):
        x,y=56*i,-39+14*i
        for sign in (-1,1):
            stroke(b,(x,y),(x+sign*29,y+64),2.3,BAMBOO[0])
        if i<0:
            b.paint([(x-18,y+54),(x-9,y+40),(x+14,y+39),(x+21,y+57),(x+9,y+65),(x-13,y+65)],JADE[0])
            b.paint([(x-14,y+53),(x-6,y+43),(x+10,y+42),(x+15,y+55),(x+3,y+61)],JADE[1])
            star(b,x+1,y+46,17,1,JADE[2])
        else:
            b.paint([(x-16,y+64),(x-9,y+41),(x+9,y+41),(x+16,y+64)],INK)
            disc(b,x,y+41,8,8,INK)
        b.paint(arc(x,y+63,31,14,0,pi),BAMBOO[0])
        stroke(b,(x-29,y+65),(x+29,y+65),4,GOLD[1])


def wing(b):
    # Long overlapping flight feathers, each split down its quill.
    for j in range(8):
        shoulder=(-58+j*13,36-(j%4)*3)
        tip=(-72+j*22,-70+j*11)
        upper=quad(shoulder,(tip[0]-19,tip[1]+63),tip)
        lower=quad(tip,(tip[0]+25,tip[1]+53),shoulder)
        b.paint(upper+lower,INK)
        thread(b,upper,7,BONE)
        b.paint(upper[12:]+lower[:17],BONE[2])
        b.stroke(lower,5,RUST[1])
        b.stroke(quad(shoulder,(tip[0]+1,tip[1]+48),tip),3,GOLD[2])
    for j in range(3):
        thread(b,quad((-62-j*5,19+j*6),(-20,66+j*12),(65,16+j*6)),14-j*2,BONE)


def river(b):
    for i in range(6):
        p=quad((-81,-47+i*13),(62,-106+i*17),(9,-27+i*13))
        p+=quad(p[-1],(-26,24+i*12),(87,14+i*10))
        thread(b,p,10+4*(i%2),BLUE if i<4 else JADE)
    for angle,r in [(.6,77),(2.45,61),(-.36,67)]:
        x,y=polar(r,angle)
        for j in range(2):
            thread(b,arc(x,y+4*j,23-j*9,17-j*8,.04,5.97),4,BONE)


def stripe(b):
    for j in range(5):
        t=(-82+j*30,62-j*10)
        end=(t[0]+59,-57-j*3)
        outer=quad(t,(t[0]+3,2),end)
        back=quad(end,(t[0]+14,5),(t[0]+28,41-j*10))
        b.paint(outer+back,GOLD[1])
        thread(b,outer,7,RUST)
        b.stroke(back,4,GOLD[2])
    eye=quad((-31,14),(6,-7),(57,0))+quad((57,0),(12,52),(-31,14))
    b.paint(eye,INK)
    b.stroke(eye,5,BAMBOO[2])
    disc(b,14,12,12,11,JADE[1])
    disc(b,14,12,3,11,INK)
    disc(b,17,8,4,3,PAPER)


def dragon(b):
    path=[polar(88-i*.28,1.7-i*.051) for i in range(178)]
    for w,c in [(35,JADE[0]),(28,JADE[1]),(11,JADE[2])]:
        b.stroke(path,w,c)
    for i in range(22,146,5):
        x,y=path[i]
        h=1.7-i*.051
        b.stroke(arc(x,y,7,12,0,pi,h+1.5),4,JADE[0])
    for x,y,h in [(-23,-44,-1.5),(-46,-39,-2.1)]:
        thread(b,quad((4,-17),(x+9,y),(x,y-8)),8,GOLD)
        gilt(b,x,y,h,33,GOLD)
    b.paint([(-14,-4),(-21,-45),(7,-33),(22,-14),(48,-8),(49,12),(18,20),(7,2)],JADE[0])
    b.paint([(-4,-21),(9,-26),(22,-8),(44,-5),(41,1),(7,-3)],JADE[2])
    disc(b,9,-16,5,4,INK)
    disc(b,11,-16,2,2,GOLD[2])
    for i in (0,1):
        thread(b,quad((33,4+i*7),(72,0+i*25),(42,51+i*10)),4,GOLD)


def phoenix(b):
    for d in (-1,1):
        for i in range(6):
            path=quad((0,29-i*3),(d*(47+i*8),46-i*10),(d*(83-i*11),12-i*19))
            thread(b,path,14-i*.86,RUST if i<3 else GOLD)
        for j in range(3):
            thread(b,quad((0,20),(j*d*22,35),(d*(12+j*6),84-j*7)),9,GOLD if j==1 else RUST)
    thread(b,quad((0,42),(-27,-59),(23,-33)),20,GOLD)
    disc(b,5,-36,9,8,RUST[1])
    disc(b,8,-38,2,2,PAPER)
    gilt(b,1,-54,-2,31,GOLD)


def crest(b):
    for i in range(3):
        h=i*TAU/3+.32
        path=[]
        for j in range(65):
            p=h+j*.047
            r=59*(1-(j/68)**1.33)
            path.append(polar(r,p))
        b.stroke(path,35,RUST[1])
        thread(b,path,12,GOLD)
        disc(b,*polar(56,h+.32),18,18,GOLD[2])
        disc(b,*polar(56,h+.32),9,9,RUST[1])
    thread(b,arc(0,0,82,82,0,TAU),8,GOLD)


def lacquer(b):
    for rad,col in [(114,INK),(111,GOLD[1]),(109,0x5E2530),(105,0x311C2A),(99,BAMBOO[1]),(98,0x202234)]:
        b.paint([(-rad+11,-rad),(rad-11,-rad),(rad,-rad+11),(rad,rad-11),(rad-11,rad),
                 (-rad+11,rad),(-rad,rad-11),(-rad,-rad+11)],col)
    for j in range(9):
        thread(b,arc(0,87,2+7*j,2+7*j,3.28,6.1),2,BLACK)
    for k in range(4):
        for i in range(5):
            angle=k*pi/2+i*.31+.17
            x,y=polar(67,angle)
            gilt(b,x,y,angle,12,BLACK)
    for x in [-102,102]:
        for y in [-102,102]:
            disc(b,x,y,9,9,GOLD[0])
            star(b,x,y,19,1,GOLD[2])


def truth(b):
    thread(b,arc(0,0,76,76,-.39,4.88),15,MINT)
    thread(b,quad((-88,3),(-41,19),(-11,66)),41,MINT)
    thread(b,quad((-23,73),(1,-3),(91,-88)),41,MINT)


def falsehood(b):
    thread(b,arc(0,0,76,76,2.84,7.98),15,RUST)
    thread(b,quad((-67,-88),(-27,-26),(82,67)),37,RUST)
    thread(b,quad((81,-71),(-8,-5),(-76,84)),37,RUST)


def balance(b):
    for j,c in enumerate([BAMBOO,BLUE,RUST,BONE,(0x352652,0x905AEA,0xF0CCFF)]):
        angle=TAU*j/5-pi/2
        x,y=polar(54,angle)
        thread(b,arc(x,y,41,41,angle-1.3,angle+4.94),10,c)
        thread(b,arc(x,y,34,34,angle-1.3,angle+4.94),4,GOLD)
        star(b,*polar(92,angle),14)
    star(b,0,0,27)


def bowl(b,white):
    # Two opposing materials, turned wood and inlaid white shell.
    colors=BONE if white else BLACK
    disc(b,1,51,68,16,INK)
    disc(b,1,42,48,20,BAMBOO[0])
    disc(b,0,41,46,18,BAMBOO[1])
    b.paint(arc(0,-14,87,70,0,pi),BAMBOO[0])
    for i in range(5):
        b.stroke(arc(0,-14,86,49+i,0,pi),3 if i<4 else 6,BAMBOO[1])
    disc(b,0,-14,87,39,BAMBOO[1])
    disc(b,0,-14,83,36,GOLD[2])
    disc(b,0,-14,80,34,INK)
    for j,(x,y) in enumerate([(-39,-31),(7,-39),(41,-29),(-52,-11),(-14,-20),(29,-16),
                              (54,-10),(-31,2),(6,-2),(38,0),(-10,-45),(18,-34)]):
        disc(b,x,y,21,14,INK)
        disc(b,x,y-3,20,13,colors[0])
        disc(b,x,y-5,19,11,colors[1])
        disc(b,x-5,y-7,9,6,colors[2])
        disc(b,x-10,y-8,4,2,PAPER)
    thread(b,arc(0,-14,82,35,.03,3.11),9,GOLD)
    b.stroke(arc(0,-14,80,61,.53,2.61),3,GOLD[2])


CLUES=(umbrella,hoof,blue_ink,frost,sandals,scales)
INKS=(wing,river,stripe,dragon,phoenix,crest)
ACCENTS=(lacquer,truth,falsehood,balance,lambda b:bowl(b,False),lambda b:bowl(b,True))


def atlas():
    sheet=Image.new("RGBA",(6*SIZE,3*SIZE))
    for row,items in enumerate((CLUES,INKS,ACCENTS)):
        for i,paint in enumerate(items):
            b=Brush(SIZE)
            if row==0:
                ground(b)
            paint(b)
            sheet.paste(b.finish(),(i*SIZE,row*SIZE))
    return sheet


if __name__=="__main__":
    path=DEST/"paper_motion.png"
    sheet=atlas()
    sheet.save(path,compress_level=9)
    print(path,sheet.size,path.stat().st_size)
