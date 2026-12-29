"""A wayside statue of the Fortunes, inset in the Tortoise Cove cave wall."""
from math import sin, cos, pi
from field_furniture import Mesh, ENV, box, bar, encode, BRASS, BRONZE, RED, BLACK, PALE

SLATE=(94,113,119)
MOSS=(122,153,119)
STONE=(206,213,196)
GOLD=(201,147,67)
DARK=(54,72,77)


def relief(m, profiles, color, x=0., z=0., n=12):
    # The first and last courses are closed by the plinth, bib or halo.
    for (y0,a,b),(y1,c,d) in zip(profiles,profiles[1:]):
        def pt(i,y,rx,rz):
            t=2*pi*i/n
            return x+rx*cos(t),y,z+rz*sin(t)
        for i in range(n):
            m.quad("ink",[pt(i,y0,a,b),pt(i,y1,c,d),pt(i+1,y1,c,d),pt(i+1,y0,a,b)],col=color)


def stone_shrine():
    m=Mesh()
    # The front of the stone lip follows the sloping cave wall. All the
    # visible elements stay beyond the player's last unobstructed tile.
    for h,w,t,d,front,col in (
        (-.034,1.28,.206,.84,-.225,SLATE),(.163,1.10,.217,.74,-.178,STONE),
        (.368,1.06,.087,.70,-.161,DARK),(.446,1.19,.111,.76,-.202,MOSS),
        (.545,1.10,.048,.73,-.195,SLATE),(.59,.91,.83,.39,.233,DARK)):
        box(m,0,h,front+d/2,w,t,d,col,"stone")
    for s in (-1,1):
        for y,w,h,c in ((.574,.198,.103,SLATE),(.665,.135,.621,STONE),
                        (1.274,.207,.086,MOSS),(1.344,.234,.057,SLATE)):
            box(m,s*.439,y,.147,w,h,.373,c,"stone")
    # Small robed figure against the cut stone. Lacquered bib and gilded nimbus.
    for z,r,c in ((.194,.288,GOLD),(.178,.26,DARK),(.157,.231,BRONZE),(.13,.213,SLATE)):
        bar(m,(0,1.04,z),(0,1.04,z+.071),r,c,22)
    relief(m,[(.584,.287,.116),(.677,.287,.115),(.785,.209,.104),
              (.92,.194,.105),(1.,.093,.073)],STONE,z=.067)
    relief(m,[(.824,.189,.118),(.925,.208,.126),(.98,.151,.119)],RED,z=.052)
    relief(m,[(.927,.112,.093),(.985,.148,.113),(1.115,.148,.115),
              (1.174,.111,.093),(1.21,.051,.041)],STONE,z=.057)
    bar(m,(0,1.195,.058),(0,1.226,.058),.067,SLATE,10)
    for s in (-1,1):
        bar(m,(s*.036,1.064,-.062),(s*.09,1.071,-.042),.014,DARK)
        bar(m,(s*.19,.86,.011),(s*.042,.826,-.061),.049,STONE)
    bar(m,(0,.88,-.082),(0,.88,-.111),.034,GOLD)
    # Onigiri on a small cedar offering tray.
    box(m,-.162,.591,-.095,.229,.034,.172,BRONZE)
    relief(m,[(.622,.097,.07),(.651,.095,.066),(.757,.032,.028)],(250,243,219),-.162,-.095,10)
    bar(m,(-.162,.743,-.095),(-.162,.765,-.095),.034,PALE)
    box(m,-.162,.626,-.156,.088,.073,.038,BLACK)
    for x in (.162,.265):
        bar(m,(x,.593,-.106),(x,.649,-.106),.044,GOLD,10)
        bar(m,(x,.647,-.106),(x,.772,-.106),.027,PALE)
    # Flared stone cap, stepped eaves and a brass ridge finial.
    box(m,0,1.385,.173,1.27,.078,.652,DARK,"stone")
    for s in (-1,1):
        def point(t,y,z):
            return (s*(.64-.566*t),1.481+.29*t**1.46+y,z)
        for i in range(6):
            a,b=i/6,(i+1)/6
            p=[point(a,0,-.16),point(a,0,.57),point(b,0,.57),point(b,0,-.16)]
            front=[point(a,-.05,-.16),point(a,0,-.16),point(b,0,-.16),point(b,-.05,-.16)]
            m.quad("stone",p[::-s],col=MOSS)
            m.quad("ink",front[::-s],col=SLATE)
            panel=[(front[0][0],1.41,-.14),(front[0][0],front[0][1]+.02,-.14),
                   (front[3][0],front[3][1]+.02,-.14),(front[3][0],1.41,-.14)]
            m.quad("stone",panel[::-s],col=STONE)
            bar(m,point(a,-.01,-.166),point(b,-.01,-.166),.027,DARK)
            bar(m,point(a,-.06,-.17),point(b,-.06,-.17),.015,BRASS)
            bar(m,point(a,0,-.147),point(a,0,.51),.031,SLATE)
        bar(m,(s*.487,1.447,-.109),(s*.487,1.293,-.109),.021,BRONZE)
        bar(m,(s*.487,1.362,-.109),(s*.487,1.283,-.109),.048,GOLD)
        bar(m,(s*.487,1.289,-.109),(s*.487,1.26,-.109),.057,BRASS)
    box(m,0,1.444,.135,.161,.321,.586,SLATE,"stone")
    bar(m,(0,1.765,-.176),(0,1.765,.49),.079,DARK,10)
    bar(m,(0,1.765,-.209),(0,1.765,-.166),.055,GOLD,10)
    for i in range(14):
        x=-.478+.956*i/14
        def rope(t):
            return (t,1.303+.323*t*t,-.127)
        bar(m,rope(x),rope(x+.956/14),.023,BRONZE if i%2 else BRASS)
    for x in (-.332,-.198,.198,.332):
        y=1.31+.323*x*x
        for i in range(3):
            u=x+(.027 if i%2 else 0)
            box(m,u,y-(i+1)*.046,-.132,.054,.048,.017,PALE)
    return m


def assets():
    return encode("field_inset_fortunes",stone_shrine())


if __name__=="__main__":
    for key,b in assets().items():
        (ENV/key).write_bytes(b)
