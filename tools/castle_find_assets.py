"""Thirty-two castle parcels for the same cloth at either end of each errand."""
from math import pi,cos,sin
from pathlib import Path
import sys

from island_find_assets import (Mesh,art,box,disc,orb,line,ring,stroke,rod,loop,wheel,
    GILT,OCHRE,STRAW,PAPER,RICE,SILVER,BLUE,BRICK,BARK,CLAY,MOSS,CORD,ROSE,INK,SUN,TEAL)

# Crab, Crane, Lion, Phoenix, Scorpion, Dragon, Unicorn, monks.
DYES=((32,65,104),(82,169,201),(216,150,32),(203,74,29),
      (145,23,36),(51,125,78),(115,68,145),(172,99,38))
THREAD=(SILVER,RICE,BRICK,SUN,(39,25,37),GILT,(222,184,244),PAPER)
SHRINE=(TEAL,RICE,OCHRE,BRICK,ROSE,(65,107,42),(116,83,138),CLAY)


def device(g,i,x,y,z,r,c):
    # Different crests on each case, incense label and tied folder.
    def blade(*path):
        stroke(g,[(x+a*r,y,z+b*r) for a,b in path],.091*r,c)
    if i==0:
        blade((-.83,-.6),(-.36,.41),(.36,.41),(.83,-.6))
        blade((-.55,-.8),(-.25,.05),(.25,.05),(.55,-.8))
    elif i==1:
        blade((-.92,-.41),(0.,.51),(.46,-.21),(.31,-.58),(.66,-.67))
        blade((-.92,-.41),(-.23,.03),(.91,-.31),(.19,.41))
    elif i==2:
        for d in (-.7,0.,.7):blade((d-.18,.57),(d+.18,-.57))
        blade((-.87,-.04),(.9,-.04))
    elif i==3:
        blade((-.84,-.75),(-.4,.47),(0.,.83),(.4,.47),(.84,-.75),(.0,.09),(-.84,-.75))
        blade((0.,-.83),(0.,.77))
    elif i==4:
        blade((.68,-.4),(.17,-.78),(-.7,-.21),(-.55,.33),(.3,.72),(.71,.38),
              (.45,-.1),(-.05,-.04),(.1,.2))
    elif i==5:
        blade((-.9,.49),(-.32,-.68),(.32,.49))
        blade((-.1,.43),(.43,-.38),(.9,.49))
    elif i==6:
        blade((-.67,-.55),(-.64,.21),(0.,.73),(.61,.19),(.63,-.55))
        for a in (-.62,.62):blade((a-.19,-.57),(a+.19,-.57))
    else:
        ring(g,y,.65*r,.11*r,c,x,z)
        disc(g,y,.2*r,.08*r,c,x,z)


def lacquer(g,i):
    dye,trim=DYES[i],THREAD[i]
    # Lid beside the open case. Lacquered outside, fitted brocade within.
    for s in (-1,1):
        x=.056*s
        box(g,x,0.,0.,.106,.012,.112,dye)
        box(g,x,.011,0.,.105,.003,.111,GILT)
        box(g,x,.014,0.,.102,.004,.109,INK)
    for s in (-1,1):
        box(g,.056+.048*s,.018,0.,.009,.031,.108,dye)
        box(g,.056,.018,.05*s,.09,.031,.009,dye)
        box(g,.056+.048*s,.049,0.,.009,.002,.108,GILT)
        box(g,.056,.049,.05*s,.09,.002,.009,GILT)
    disc(g,.018,.041,.003,dye,-.056)
    ring(g,.022,.036,.002,GILT,-.056)
    device(g,i,-.056,.023,0.,.033,trim)
    box(g,.056,.018,0.,.086,.015,.091,trim)
    # Carved stone stamp, its loop seen above the rim.
    box(g,.046,.033,0.,.059,.015,.066,TEAL)
    box(g,.042,.048,0.,.047,.006,.053,GILT)
    loop(g,.023,.067,0.,.016,.015,.004,GILT)
    box(g,.034,.052,0.,.031,.008,.025,OCHRE)
    line(g,(.034,.056,0.),(.023,.069,0.),.006,OCHRE)
    for j in range(3):
        box(g,.058,.054,.011*(j-1),.008,.002,.002,INK)


def incense(g,i):
    # Unfolded label and paper collar, exposed tips of the fragrant sticks.
    wood=SHRINE[i]
    for row in range(3):
        for j in range(7):
            z=(j-3)*.010
            x=.091+.003*((i+2*j+row)%5)
            y=.005+.01*row
            rod(g,-.106,x,y,z,.005,wood,10)
            rod(g,x-.014,x+.001,y,z,.0052,INK if i==1 else CLAY,10)
    box(g,-.015,0.,0.,.126,.034,.078,PAPER)
    for s in (-1,1):
        x=-.015+.047*s
        box(g,x,0.,0.,.009,.038,.082,DYES[i])
        box(g,x,.038,0.,.003,.002,.083,GILT)
    box(g,-.015,.034,0.,.058,.002,.059,DYES[i])
    device(g,i,-.015,.04,0.,.022,THREAD[i])
    if i==3:
        for j,c in enumerate((BLUE,BRICK,MOSS,GILT,INK)):
            disc(g,.034,.004,.003,c,.021,.011*(j-2))


def supplies(g,i):
    if i==0:
        for j in range(3):
            z=.038*(j-1)
            box(g,0.,0.,z,.155,.023,.034,((86,98,111),SILVER,(143,112,81))[j])
            box(g,0.,.023,z,.15,.002,.03,((123,142,153),(201,213,209),STRAW)[j])
        for x in (-.042,.042):box(g,x,0.,0.,.008,.028,.118,BLUE)
    elif i==1:
        for j in range(18):
            rod(g,-.081,.071,.0033,.0065*(j-9),.0033,STRAW,8)
        for j in range(4):
            z=.022*(j-1.5)
            rod(g,-.117,.065,.013,z,.0057,CLAY if j%2 else BARK)
            rod(g,.054,.068,.013,z,.006,GILT)
            orb(g,.085,.013,z,.021,.0065,.0065,INK)
            rod(g,.1,.112,.013,z,.002,INK)
        for x in (-.063,.034):box(g,x,0.,0.,.009,.021,.12,BLUE)
    elif i==2:
        for j,c in enumerate((DYES[i],CORD,STRAW)):
            z=.041*(j-1)
            for h in (.003,.009,.015):
                stroke(g,[(.084*cos(k*pi/24),h,z+.016*sin(k*pi/24)) for k in range(49)],.003,c)
        box(g,0.,0.,0.,.015,.02,.117,BRICK)
        for z in (-.04,0.,.04):disc(g,.02,.004,.002,SUN,0.,z)
    elif i==3:
        for j in range(3):
            x=.058*(j-1)
            box(g,x,0.,0.,.05,.031,.081,BARK)
            box(g,x,.03,0.,.053,.005,.084,(TEAL,BRICK,OCHRE)[j])
            box(g,x,.035,0.,.023,.002,.049,PAPER)
            for z in (-.014,0.,.014):box(g,x,.037,z,.014,.001,.005,INK)
    elif i==4:
        for j,c in enumerate((CORD,INK,BRICK,ROSE)):
            z=.027*(j-1.5)
            for a in (-1,1):
                box(g,0.,0.,z+a*.008,.153,.011,.009,c)
                box(g,a*.071,0.,z,.009,.011,.012,c)
        box(g,-.002,0.,0.,.022,.014,.115,INK)
        device(g,i,0.,.015,0.,.011,GILT)
    elif i==5:
        for j,c in enumerate((MOSS,BARK,GILT)):
            x=.053*(j-1)
            disc(g,0.,.025,.038,c,x)
            for k in range(4):ring(g,.038,.022-k*.004,.0016,STRAW,x)
            disc(g,.038,.005,.002,INK,x)
        box(g,0.,.04,0.,.164,.003,.011,MOSS)
        box(g,0.,.043,0.,.164,.002,.003,PAPER)
    elif i==6:
        for j in range(3):
            z=(j-1)*.043
            box(g,0.,0.,z,.21,.019,.029,BARK)
            box(g,0.,.019,z,.205,.002,.024,CLAY)
            for s in (-1,1):
                box(g,.062,.021,z+.016*s,.034,.005,.004,GILT)
                box(g,.062+.017*s,.021,z,.004,.005,.035,GILT)
            for x in (-.085,-.063,-.041):disc(g,.021,.0026,.001,INK,x,z)
    else:
        for j in range(3):
            z=.04*(j-1)
            rod(g,-.078,.078,.018,z,.018,RICE,20)
            for s in (-1,1):
                x=.078*s
                rod(g,x-.002,x+.002,.018,z,.011,PAPER)
                rod(g,x-.003,x+.003,.018,z,.005,BARK)
        box(g,0.,0.,0.,.026,.039,.12,CLAY)
        device(g,i,0.,.04,0.,.013,PAPER)


def records(g,i):
    # Staggered sheets of paper, a mon seal and double-tied cotton cords.
    for j in range(7):
        box(g,.002*sin(j),.003*j,.002*cos(j),.197,.003,.12,PAPER if j%2 else RICE)
    box(g,0.,.021,0.,.2,.004,.124,DYES[i])
    box(g,-.025,.025,0.,.13,.002,.104,RICE)
    for j in range(4):
        x=-.034+.017*j
        for k in range(5):
            if (k+2*j+i)%5:
                box(g,x,.027,.017*(k-2),.006,.001,.008 if k%2 else .01,INK)
    for s in (-1,1):
        x=.064*s
        box(g,x,0.,0.,.006,.03,.127,THREAD[i])
        for z in (-.017,.017):
            ring(g,.032,.014,.002,THREAD[i],x,z)
        disc(g,.031,.008,.004,GILT,x)
    device(g,i,-.047,.029,-.021,.011,BRICK)


def base(g,crate):
    if crate:
        # Signed shipping crate with a shallow tray between the battens.
        box(g,0.,-.035,0.,.651,.384,.53,BARK)
        for i in range(5):
            for s in (-1,1):
                box(g,(i-2)*.127,.001,s*.269,.122,.346,.01,STRAW)
                box(g,s*.328,.001,(i-2)*.104,.01,.346,.098,STRAW)
                box(g,(i-2)*.127,.35,0.,.122,.028,.55,STRAW)
        for s in (-1,1):
            for z in (-.223,.223):
                box(g,s*.334,0.,z,.024,.381,.04,BARK)
            box(g,0.,.039,s*.277,.68,.033,.011,BARK)
            box(g,0.,.31,s*.277,.68,.033,.011,BARK)
            box(g,s*.178,.379,0.,.038,.013,.554,BARK)
            for m in (-1,1):
                line(g,(.06*m,.112,s*.276),(-.06*m,.235,s*.276),.009,BRICK)
            box(g,s*.338,.118,0.,.006,.126,.115,PAPER)
            for j in range(3):
                box(g,s*.342,.14+j*.031,0.,.003,.012,.074-.013*j,INK)
        box(g,0.,.347,0.,.646,.004,.538,INK)
    else:
        # Dark stone step beneath the existing shrine offering.
        for h,y,r,c in ((.138,-.035,.735,(85,91,93)),(.013,.103,.704,INK),
                        (.119,.116,.661,(107,109,105)),(.019,.235,.684,(113,120,124)),
                        (.114,.254,.717,(152,152,143)),(.012,.368,.689,(174,173,158))):
            box(g,0.,y,0.,r,h,.573,c)
    # Same slotted ledge as the island stand. Its two hand recesses are
    # outside the tall parcel footprint on either side of the wooden tongue.
    box(g,0.,.378,-.24,.312,.072,.102,BARK)
    box(g,0.,.450,-.24,.32,.012,.106,GILT)
    box(g,0.,.295,-.368,.128,.148,.178,BARK)
    box(g,0.,.443,-.374,.136,.019,.175,GILT)


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for i in range(8):
        for j,fn in enumerate((lacquer,incense,supplies,records)):
            g=Mesh()
            fn(g,i)
            art(folder,"castle_i"+str(505+i*4+j),g)
    for name in ("supply","step"):
        g=Mesh()
        base(g,name=="supply")
        art(folder,"castle_"+name,g)


if __name__=="__main__":
    build(Path(sys.argv[1]))
