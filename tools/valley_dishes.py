"""Narrow banquet table, plum bowls with broth, leaf-wrapped rice."""
from math import pi,cos,sin
from random import Random
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import precise
from lion_wood import lathe

DARK=(51,25,38)
RED=(124,43,37)
BRASS=(222,156,61)
GREEN=(47,84,39)
LIGHT=(185,113,62)
RIM=(217,146,49)

def table():
    g=Mesh()
    # The front edge is clear from the low seat on one side to the other.
    for z in (-.158,.158):
        g.box('ink',-.038,.038,0.,.342,z-.019,z+.019,col=DARK,faces='nsewtb')
        g.box('ink',-.065,.065,0.,.022,z-.048,z+.048,col=RED,faces='nsewtb')
        for y in (.035,.261):g.box('ink',-.039,.039,y,y+.005,z-.020,z+.020,col=BRASS,faces='nsewtb')
    for a,b,c in ((.324,.34,DARK),(.340,.344,BRASS),(.344,.350,RED)):
        g.box('ink',-.113,.113,a,b,-.369,.369,col=c,faces='nsewtb')
    for x in (-.105,.105):
        g.box('ink',x-.002,x+.002,.35,.3506,-.355,.355,col=BRASS,faces='t')
    for z in (-.355,.355):
        g.box('ink',-.107,.107,.35,.3506,z-.002,z+.002,col=BRASS,faces='t')
    # A central lacquer dish of pickles, still untouched.
    lathe(g,[(0,.35),(.049,.35),(.089,.368),(.089,.373),(.081,.373),(.059,.361),(0,.361)],
          [DARK,RED,DARK,BRASS,DARK,DARK],24,0.,.220)
    for i in range(5):
        a=2*pi*i/5
        lathe(g,[(0,.361),(.014,.361),(.019,.369),(.017,.379),(0,.382)],
              [GREEN,GREEN,(115,149,43),(171,190,49)],9,.035*cos(a),.22+.035*sin(a))
    return g

def broth():
    g=Mesh()
    lathe(g,[(0.,0.),(.038,0.),(.038,.011),(.053,.022),(.071,.049),(.073,.068),(.073,.072),(.067,.072),
             (.065,.046),(.064,.044),(0.,.044)],
          [DARK,DARK,RED,RED,DARK,RIM,BRASS,RED,(155,62,34),(215,149,76)],28)
    for x,z in [(-.027,-.027),(.014,.012),(.019,-.022),(-.019,.031)]:
        lathe(g,[(0.,.043),(.009,.043),(.009,.047),(0.,.047)],
              [GREEN,(110,140,59),(162,172,71)],9,x,z)
    return g

def sweet():
    g=Mesh()
    rice=(251,240,212)
    lathe(g,[(0.,-.019),(.035,-.019),(.043,-.016),(.045,-.011),(.045,.003),(.042,.012),(.032,.017),(0.,.019)],
          [GREEN,GREEN,(68,124,52),(96,146,61),(228,214,175),rice,rice],24)
    rng=Random(71)
    for i in range(37):
        a=i*2.4;r=.03*(i/37.)**.5
        lathe(g,[(0.,.016),(.0038,.017),(.003,.02),(0.,.0218)],
              [rice,rice,(rng.randint(240,255),rng.randint(222,236),194)],6,r*cos(a),r*sin(a))
    return g

ART={'board':table,'soup':broth,'leaf':sweet}
def build(root):
    for n,fn in ART.items():save(root,'valley_welcome_'+n,precise(fn()))
if __name__=='__main__':build(PROJECT/'resource/native_environment')
