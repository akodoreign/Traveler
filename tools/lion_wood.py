"""A nine-line board with inlaid stars, agate stones and lids for the prisoners."""
from math import sin,cos,pi
from random import Random

from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import precise

PITCH=.036
HEIGHT=.294
INK=(45,30,25)
BOX=(142,71,37)
FOOT=(94,50,28)
GOLD=(233,163,72)
SHELL=(250,243,214)
SLATE=(29,33,48)

def lathe(g,profile,shade,n=24,x=0.,z=0.):
    # Wind a closed section around Y. Each ring has a separate bevel tint.
    def ring(r,h):
        return [(x+r*cos(pi*2*i/n),h,z+r*sin(pi*2*i/n))for i in range(n)]
    for j,((r0,h0),(r1,h1))in enumerate(zip(profile,profile[1:])):
        base=ring(r0,h0)
        top=ring(r1,h1)
        for i in range(n):
            k=(i+1)%n
            col=shade[j%len(shade)]
            if not r0 or not r1:
                p=(base[i],top[i],top[k])if r1 else(base[i],top[i],base[k])
                g.tris('ink',p,[(0,1,2)],[(0.,0.),(0.,1.),(1.,0.)],col)
            else:g.quad('ink',[base[i],top[i],top[k],base[k]],col=col)

def board():
    g=Mesh()
    for sx in (-1.,1.):
        for sz in (-1.,1.):
            lathe(g,[(0.,0.),(.022,0.),(.024,.009),(.021,.019),(.018,.069),(.027,.083),(.027,.112),(0.,.112)],
                [FOOT,BOX,GOLD,BOX,FOOT,BOX,FOOT],8,.144*sx,.144*sz)
    g.box('ink',-.181,.181,.104,.285,-.181,.181,col=(179,100,49),faces='nsewtb')
    g.box('ink',-.182,.182,.243,.251,-.182,.182,col=(146,77,42),faces='nsewtb')
    g.box('ink',-.18,.18,.285,.294,-.18,.18,col=(242,183,98),faces='nsewtb')
    rng=Random(117)
    for j in range(34):
        x=(j-16.5)*.0102
        pts=[(x+.0017*sin((n+j)*.51),.29424,-.179+n*.04475)for n in range(9)]
        for a,b in zip(pts,pts[1:]):
            k=rng.uniform(.00038,.0016)
            g.quad('ink',[a,b,(b[0]+k,b[1],b[2]),(a[0]+k,a[1],a[2])],col=(224,153+rng.randint(0,24),83))
    for q in range(-4,5):
        c=q*PITCH
        half=.00087 if abs(q)<4 else .00127
        g.box('ink',c-half,c+half,.294,.29485,-.145,.145,col=INK,faces='t')
        g.box('ink',-.145,.145,.294,.295,c-half,c+half,col=INK,faces='t')
    for a,b in [(0,0),(2,2),(-2,2),(2,-2),(-2,-2)]:
        lathe(g,[(.0039,.29536),(0.,.29536)],[INK],12,a*PITCH,b*PITCH)
    return g

def stone(color):
    g=Mesh()
    tones=[tuple(min(255,int(c*h+k))for c in color)for h,k in ((.74,0),(.82,0),(.88,0),(.97,0),(1.,3),(1.03,7))]
    lathe(g,[(0.,-.0063),(.005,-.0063),(.012,-.0042),(.0158,-.0014),(.0158,.0014),(.0111,.0045),(0.,.0064)],tones,20)
    return g

def lid():
    g=Mesh()
    lathe(g,[(0.,-.264),(.059,-.264),(.064,-.254),(.055,-.237),(.051,-.081),(.059,-.068),(.061,-.026),(.056,-.007),(0.,.003)],
        [FOOT,FOOT,GOLD,BOX,FOOT,GOLD,BOX,FOOT])
    lathe(g,[(0.,0.),(.047,0.),(.061,.014),(.067,.028),(.067,.033),(.064,.036),(.061,.036),(.057,.029),(.050,.012),(0.,.012)],
          [FOOT,BOX,FOOT,BOX,GOLD,FOOT,BOX,FOOT,BOX])
    return g

PIECES={'board':board,'black':lambda:stone(SLATE),'white':lambda:stone(SHELL),'lid':lid}
def build(root):
    for k,make in PIECES.items():save(root,'lion_go_'+k,precise(make()))
if __name__=='__main__':build(PROJECT/'resource/native_environment')
