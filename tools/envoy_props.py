"""A sealed guest wing and the small exhibits for Kitsuki Gendo's investigation."""
from math import cos, sin, pi
from pathlib import Path
import json
import sys
import uuid

from borders.mesh import Mesh
from court_frames import PROJECT, save, GOLD, BRONZE, RED, DARK, CHESTNUT, CREAM
from stacks_props import INDIGO, IVORY, INK, JADE, BLACK, WALNUT, line, box
from hoshi_roofs import write

TAN = (206, 145, 86)
PINE = (33, 86, 73)
VERMILION = (181, 25, 9)


def wall(g, x, end, z):
    g.box("silk", x, end, 1., 4.42, z, z+.18, col=(241, 225, 181))
    for j in range(17):
        t=x+(end-x)*j/16
        box(g,t-.016,t+.016,1.,4.42,z-.038,z,WALNUT)
    for y in (1.,1.54,2.,2.47,2.94,3.41,3.88,4.32):
        box(g,x,end,y,y+.045,z-.078,z-.04,CHESTNUT)
    for xx in (x,end):
        box(g,xx-.088,xx+.088,1.,4.55,z-.166,z+.17,DARK)
        box(g,xx-.092,xx+.092,4.22,4.33,z-.18,z+.17,GOLD)
    box(g,x-.14,end+.14,4.37,4.53,z-.18,z+.18,DARK)


def hall():
    g=Mesh()
    g.box("board",2.,20.,.86,1.,3.42,14.5,s=4)
    for u in (2.,19.79):
        g.box("silk",u,u+.21,1.,4.44,3.42,14.5,col=CREAM)
        for j in range(5):
            z=3.5+2.65*j
            box(g,u-.053,u+.26,1.,4.51,z,z+.15,WALNUT)
        box(g,u-.07,u+.27,4.44,4.55,3.4,14.7,DARK)
    for x in (2.3,11.):
        wall(g,x,x+8.7,14.18)
        for i in range(4):
            for j in (0,1):
                t=x+.12+2.1*i
                z=9.14+2.33*j
                g.box("mat",t,t+2.094,1.,1.018,z,z+2.315,s=3)
                box(g,t,t+.062,1.019,1.026,z,z+2.3,PINE)
        xx=x+4.4
        # Bales of rolled bedding, the only belongings the Council left.
        for j in range(3):
            z=13.+.482*(j%2)
            y=1.28+.397*(j//2)
            if j==2: z=13.24
            g.tube("silk",(xx-1.12,y,z),(xx+1.12,y,z),.23,22,col=(CREAM,PINE,INDIGO)[j])
            for dx in (-1.126,1.126):
                for i,c in enumerate((IVORY,TAN,CREAM,TAN,IVORY)):
                    w=dx*(1.+.006*i)
                    g.tube("ink",(xx+w,y,z),(xx+w+.004,y,z),.21-.041*i,16,col=c)
            for dx in (-.68,.62):
                g.tube("ink",(xx+dx,y,z),(xx+dx+.067,y,z),.238,24,col=CHESTNUT)
        # Gold crescent over cold mountain peaks.
        box(g,xx-.78,xx+.78,2.09,4.19,13.98,14.005,PINE)
        for y in (2.09,4.19):line(g,(xx-.92,y,13.969),(xx+.92,y,13.969),.047,GOLD)
        g.tube("ink",(xx+.23,3.62,13.948),(xx+.23,3.62,13.969),.266,24,col=GOLD)
        g.tube("ink",(xx+.125,3.7,13.93),(xx+.125,3.7,13.945),.245,24,col=PINE)
        for j in range(3):
            def ridge(i):
                return (xx-.74+.12*i,2.34+.115*j+.54*abs(sin(.43*i+j*.22)),13.947)
            for i in range(12):line(g,ridge(i),ridge(i+1),.019,IVORY)
    g.box("silk",10.8,11.2,1.,3.32,9.04,14.19,col=CREAM)
    box(g,10.77,11.23,3.31,3.41,9.04,14.3,WALNUT)
    for z in (9.16,11.48,13.96):
        box(g,10.737,11.259,1.,3.42,z,z+.103,WALNUT)
    for a,b in [(2.,4.45),(17.55,20.)]:
        wall(g,a,b,8.7)
    for a,b in [(2.,9.5),(12.5,20.)]:
        box(g,a,b,1.,1.43,3.46,3.77,CHESTNUT)
        box(g,a,b,1.43,1.5,3.41,3.82,DARK)
    for x in (9.5,12.5):
        box(g,x-.09,x+.09,1.,1.65,3.43,3.8,DARK)
        box(g,x-.1,x+.1,1.55,1.61,3.414,3.813,BRONZE)
    return g


def seal(g,x,y,z):
    box(g,x-.115,x+.115,y-.41,y+.41,z,z+.018,IVORY)
    for j in (-1,1):
        box(g,x-.087,x+.087,y+.291*j,y+.291*j+.017,z-.012,z,VERMILION)
    for i in range(4):
        a=y-.203+.115*i
        for s in (-1,1):line(g,(x,a+.044,z-.024),(x+.055*s,a,z-.024),.012,RED)
        line(g,(x,a+.059,z-.025),(x,a-.03,z-.025),.009,RED)
    box(g,x+.033,x+.083,y-.365,y-.319,z-.014,z,RED)


def doors():
    g=Mesh()
    for x in (-1.23,1.23):
        for i in range(10):
            u=x-1.23+.246*i
            g.box("board",u,u+.243,0.,2.72,-.16,.14,s=1.5,col=(191,144,111))
        for y in (.04,.28,2.31,2.58):
            box(g,x-1.23,x+1.23,y,y+.099,-.23,-.161,WALNUT)
        for u in (x-1.14,x+1.14):
            box(g,u-.052,u+.052,.04,2.65,-.25,-.172,DARK)
            for y in (.1,.337,2.37,2.64):
                g.tube("ink",(u,y,-.282),(u,y,-.239),.031,10,col=BRONZE)
        seal(g,x+.34,1.845,-.254)
        # A tapering brush dragged across each closed door, with flecks below.
        sign=1 if x<0 else -1
        def pigment(points,c):
            for pts in (points,points[::-1]):
                g.quad("ink",pts,col=c)
        def arc(t,side):
            h=1.62-.88*t-.29*sin(t*1.72*pi)+sign*.038*sin(t*11.)
            w=.009+.061*sin(pi*t)**.55
            return (x-.9+1.79*t,h+side*w,-.173)
        for k in range(31):
            a,b=k/31,(k+1)/31
            pigment([arc(a,-1),arc(b,-1),arc(b,1),arc(a,1)],VERMILION)
        pigment([(x-.44,.706,-.179),(x+.43,1.47,-.179),(x+.46,1.38,-.179),
                 (x-.49,.597,-.179)],VERMILION)
        for dx in (-.084,.096,.172):
            mid=x+dx
            base=arc((dx+.9)/1.79,-.2)[1]
            pigment([(mid-.016,base,-.181),(mid+.02,base,-.181),
                     (mid+.011,base-.217+dx*.49,-.181),(mid-.006,base-.201+dx*.49,-.181)],VERMILION)
        g.tube("ink",(x-.81,1.18,-.232),(x-.81,1.18,-.21),.074,14,col=GOLD)
    box(g,-2.54,2.54,2.68,2.84,-.28,.2,DARK)
    box(g,-2.53,2.53,2.76,2.79,-.31,-.279,GOLD)
    return g


def gate(locked):
    g=Mesh()
    if locked:
        for j in range(2):
            g.box("wood",-1.+j,.004+j,.035,2.55,-.09,.062,s=2)
        box(g,-1.08,1.08,.91,1.07,-.22,-.096,CHESTNUT)
        seal(g,0.,1.16,-.25)
        for x in (-.97,.97):
            box(g,x-.095,x+.095,.824,1.18,-.232,-.19,BRONZE)
        return g
    box(g,-1.07,1.07,.02,2.53,.07,.12,(44,27,28))
    for u in (-1.19,1.19):
        box(g,u-.18,u+.18,.0,2.87,-.165,.16,DARK)
        for y in (.11,2.48):box(g,u-.19,u+.19,y,y+.114,-.17,.164,BRONZE)
    box(g,-1.44,1.44,2.5,2.83,-.21,.137,PINE)
    box(g,-1.49,1.49,2.83,2.94,-.235,.147,WALNUT)
    for dx in (-.75,0.,.75):
        g.tube("ink",(dx,2.677,-.241),(dx,2.677,-.205),.096,18,col=GOLD)
    for j in range(4):
        box(g,-.997,.997,.026+.13*j,.074+.13*j,.026*j-.047,.15,BRONZE)
    return g


def lamp():
    g=Mesh()
    for y,c,r,d in ((0.,DARK,.128,.058),(.035,GOLD,.117,.038),(.073,(255,214,122),.111,.257),
                    (.329,GOLD,.118,.025),(.352,DARK,.131,.043)):
        g.tube("ink",(0.,y,0.),(0.,y+d,0.),r,16,col=c)
    for i in range(6):
        x,z=.111*cos(i*pi/3),.111*sin(i*pi/3)
        line(g,(x,.052,z),(x,.367,z),.009,DARK)
    for x in (-.088,.088):line(g,(x,.375,0.),(x,.527,-.092),.011,WALNUT)
    line(g,(-.088,.527,-.092),(.088,.527,-.092),.017,BRONZE)
    return g


def track(side):
    g=Mesh()
    # A footprint pointing north with heel, arch, ball and individual toes.
    for x,z,r in ((0.,-.103,.049),(-.015,-.045,.037),(-.004,.005,.057),(.008,.032,.058)):
        g.tube("ink",(x*side,.002,z),(x*side,.006,z),r,14,col=(100,53,37))
    for i in range(5):
        x=.066-i*.032
        z=.109-.0027*(i-1)**2
        g.tube("ink",(x*side,.001,z),(x*side,.006,z),.022-i*.002,11,col=(87,44,34))
    return g


def glass():
    g=Mesh()
    # A thin fractured sliver, a faceted edge and a shorter chip knocked off it.
    for x,z,s,tilt in ((.016,.017,.105,-.46),(-.061,.011,.074,-.64),(.08,-.031,.051,.47)):
        def at(a,b,c):
            return (x+s*(a+tilt*b),s*b,z+s*c)
        ring=[at(-.39,.02,-.16),at(-.25,.57,-.12),at(.09,1.53,-.06),
              at(.24,1.39,.04),at(.44,.33,.06),at(.29,.05,-.16)]
        center=at(.04,.46,-.31)
        back=at(.03,.53,.28)
        def tri(a,b,c,hue):
            for v in ((a,b,c),(c,b,a)):
                g.tris("ink",v,[(0,1,2)],[(0,0),(0,1),(1,0)],col=hue)
        for i,a in enumerate(ring):
            b=ring[(i+1)%len(ring)]
            tri(a,b,center,[(8,9,18),(12,15,28),(59,91,123),(6,8,21),(25,34,53),(3,4,11)][i])
            tri(a,b,back,(8,10,18))
        line(g,ring[2],ring[3],.0025,(162,227,255))
        line(g,ring[3],center,.0019,(84,124,175))
    return g


def art():
    root=PROJECT/"resource/native_environment"
    pieces={"hall":hall(),"doors":doors(),"gate":gate(False),"bar":gate(True),
            "lamp":lamp(),"left":track(-1),"right":track(1),"glass":glass()}
    water=Mesh()
    for i,r in enumerate((.012,.018,.019,.014,.01,.006)):
        water.tube("ink",(0.,i*.009,0.),(0.,(i+1)*.009,0.),r,12,col=(136,202,230))
    pieces["drop"]=water
    for name,m in pieces.items():save(root,"envoy_"+name,m)
    objects=[["hoshi_andon",x,1.,z,.88,0.] for x,z in
             ((3.,4.26),(19.,4.26),(8.27,13.42),(13.73,13.42),(4.27,8.11),(17.73,8.11))]
    row=dict(terrain="envoy_hall",hideStockScenery=True,placements=objects)
    write(root/"rows/M628.json",(json.dumps(row,indent=2)+"\n").encode())


def floor():
    import playbot
    name="tmp/envoy_"+uuid.uuid4().hex+".bw"
    steps=["wait 1600","evalf "+str(Path(__file__).resolve().with_name("envoy_floor.sk")),"wait 640"]
    _,late=playbot._launch("envoy_floor","M296",12,15,steps,vars_="G673",lead="P104",lv="41",
                           quiet=True,hidden=True,extra=["envoyfloor "+name],secs=65)
    f=Path(playbot.TOOL)/name
    if late or not f.exists():raise RuntimeError("Check envoy_floor")
    write(PROJECT/"data/mapdata/M628.bw",f.read_bytes())
    f.unlink()



if __name__=="__main__":
    art()
    if "--floor" in sys.argv:floor()
