"""Dawn on rice paper and the southern wastes. The paper screen only exists during the account."""
from math import sin,cos,pi
from random import Random
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import box,plane,precise
from fallen_maps_props import line

def horizon(south=False):
    g=Mesh()
    rng=Random(1885+int(south))
    pale,deep=((169,167,141),(46,39,63)) if south else ((255,225,175),(111,129,166))
    for i in range(48):
        f=min(1.,max(0.,(i-12)/36))
        col=tuple(round(a+(b-a)*f) for a,b in zip(pale,deep))
        y=-.6+.098*i
        plane(g,[(-5,y,0),(5,y,0),(5,y+.099,0),(-5,y+.099,0)],col)
    if not south:
        g.tube('ink',(-.99,1.389,-.014),(-.99,1.389,-.005),.353,56,(230,113,76))
        for i in range(3):
            box(g,-.85+.19*i,1.24+.106*i,-.021,1.8-.3*i,.026,.003,(255,221,174))
    for j,col in enumerate([(119,105,100),(84,83,86),(59,64,62)] if south else
                           [(171,154,157),(133,137,149),(95,101,126)]):
        z=-.031-.011*j
        prev=None
        for i in range(121):
            x=-5.+i/12
            w=.832-.211*j+.21*sin(3*x+j)+.113*cos(8*x-.95*j)
            top=(x,w+rng.uniform(-.03,.295 if south else .079),z)
            if prev is not None:
                plane(g,[(prev[0],-.61,z),(x,-.61,z),top,prev],col)
            prev=top
    if south:
        # Bare snags silhouetted against the ridge.
        for i in range(22):
            x=rng.uniform(-4.,4.)
            if abs(x)<1.43:continue
            height=rng.uniform(.75,1.93)
            drift=rng.uniform(-.32,.32)
            for j in range(6):
                a=(x+j*drift/6.,j*height/6.,-.081)
                b=(x+(j+1)*drift/6.,(j+1)*height/6.,-.081)
                line(g,a,b,.006+.004*(6-j),(49,52,53))
                if j>=2:
                    line(g,a,(a[0]+(-1)**j*.19,a[1]+.183,a[2]),.007,(49,52,53))
    else:
        for x in (-1.65,1.65):
            box(g,x,1.,-.073,.071,2.2,.061,(72,48,51))
            for y in (.27,1.81):
                box(g,x,y,-.077,.08,.036,.072,(186,147,88))
        box(g,0,1.964,-.078,3.76,.096,.065,(101,51,54))
    return g


def tatami():
    g=Mesh()
    box(g,0,-.022,0,1.4,.043,.93,(206,194,159))
    for i in range(67):
        box(g,-.66+.02*i,0.,0,.002,.001,.907,(165,155,130))
    for i in (-1,1):
        box(g,i*.675,0,0,.05,.002,.93,(42,69,88))
        box(g,i*.675,.001,0,.009,.001,.93,(165,164,132))
    return g


def dispatch():
    g=Mesh()
    box(g,0,0,0,.187,.004,.288,(232,216,170))
    for j in range(8):
        for i in range(14-2*(j%2)):
            box(g,.071-.02*j,.0026,.113-i*.014,.003+.001*(i%3),.001,.008,(55,49,52))
    box(g,-.059,.0026,-.094,.023,.001,.023,(174,52,40))
    return g


ART={'dawn':horizon,'waste':lambda:horizon(True),'mat':tatami,'signed':dispatch}


def files():
    return ['salt_'+tag+ext for tag in ART for ext in ('.mdl','.pm')]


def build(root):
    for tag,make in ART.items():save(root,'salt_'+tag,precise(make()))


if __name__=='__main__':build(PROJECT/'resource/native_environment')
