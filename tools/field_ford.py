"""M267 refugee shelters and burned bridge. Run python -B tools/field_ford.py.

The road, household plots, original walkable ground, water, checks and ford
use the original grid. The brushwork in the grouped Lion terrain on this
specific map has two isolated material slots, 4 (piers) and 5 (plaster).
"""
from math import sin, cos, pi
from random import Random
from field_furniture import Mesh, box, bar, encode, ENV
from field_joinery import BOARD

CORD = (169,132,80)
BEAM = (93,54,34)
ASH = (48,38,37)
CLOTH = [(233,213,176),(184,159,123),(224,206,171),(199,174,129)]
HEM = [(143,49,33),(61,90,101),(176,94,34),(98,76,63)]


def tint(c, q):
    return tuple(min(255,round(v*q)) for v in c)


def fabric(m, p, c):
    # Both sides visible through an opening and from the reverse camera.
    m.quad('paper', p, col=c)
    m.quad('paper', p[::-1], col=tint(c,.81))


def shelter(index):
    m=Mesh()
    rng=Random(13512+index)
    dye,hem=CLOTH[index],HEM[index]
    # A pegged bamboo ridge. End tenons and rope lashings visible.
    top=1.934+.07*(index%2)
    front=1.147+.118*(index%3)
    for side in (-1,1):
        x=side*1.815
        bar(m,(x,-.055,0),(x,top+.108,0),.056,BEAM,9)
        for sign in (-1,1):
            bar(m,(x,-.047,sign*1.093),(x,front+.029,sign*1.093),.038,BEAM,8)
            bar(m,(x,front,sign*1.093),(x,top-.072,0),.037,(127,81,47),8)
            bar(m,(x,front+.02,sign*1.093),(side*1.98,.074,sign*1.187),.014,CORD,6)
            bar(m,(side*1.98,-.04,sign*1.187),(side*1.95,.16,sign*1.187),.023,BEAM,6)
        for i in range(4):
            y=top-.125+i*.024
            bar(m,(x,y,0),(x,y+.022,0),.069,CORD,9)
    # Allow a full radius plus the sloped canvas and central sag.
    bar(m,(-2.,top-.084,0),(2.,top-.084,0),.061,BEAM,9)
    for sign in (-1,1):
        # Tensioned canvas. The centre sags between poles and a heavier
        # seam crosses every second panel. Hem height varies along the edge.
        def roof(x,t):
            fold=.035*sin(5.15*x+index+t*.34)+.022*cos(10*x-t)
            sag=.113*(1-(x/1.9)**2)*sin(t*pi*.82)
            y=top+.052+(front-top-.038)*t+fold*sin(pi*t)-sag+.027*t*sin(5*x+index)
            return (x,y,t*sign*1.201)
        for j in range(24):
            a=-1.91+j*(3.82/24)
            b=a+3.82/24
            col=tint(dye,rng.uniform(.945,1.01))
            for step in range(6):
                t,u=step/6,(step+1)/6
                corners=[roof(a,t),roof(a,u),roof(b,u),roof(b,t)]
                fabric(m,corners if sign>0 else corners[::-1],col)
                if j%6==0 or j==23:
                    x=b if j==23 else a
                    bar(m,roof(x,t),roof(x,u),.014,tint(hem,1.24),6)
            def curtain(x,t):
                _,y,z=roof(x,1)
                return (x,y-t*(.182+.014*cos(7*x+index)),z+sign*t*.021)
            for t,u,c in ((0.,.58,dye),(.58,.86,hem),(.86,1.,dye)):
                fabric(m,[curtain(a,t),curtain(a,u),curtain(b,u),curtain(b,t)],c)
        # A closed rear wall and gathered front panels. Bedrolls inside
        # sit on reed mats in the shadow beyond the split.
        def wall(x,t):
            z=1.041+.047*sin(18*x+index+t*.7)+.029*cos(8*x+t*.46)
            return (x,t*(front+.009)-.044,sign*z)
        for j in range(32):
            if sign<0 and 12<=j<20:
                continue
            a,b=-1.81+j*3.62/32,-1.81+(j+1)*3.62/32
            for t,u in ((0.,.24),(.24,.51),(.51,.78),(.78,1.)):
                c=tint(dye,.74+.107*sin(3.4*j+2*t+index)+.072*cos(1.1*j+index))
                fabric(m,[wall(a,t),wall(a,u),wall(b,u),wall(b,t)],c)
        # Three-panel end wall, seams running from ridge to ground.
        x=sign*1.793
        for j in range(16):
            def end(q,t):
                z=(q/8-1)*1.098
                _,y,_=roof(x,abs(z)/1.201)
                return (x+sign*.014*sin(4*q),-.04+(y+.04)*t,z)
            fabric(m,[end(j,0.),end(j,1.),end(j+1,1.),end(j+1,0.)],tint(dye,.83+.071*cos(4*j)))
        # Both tied tips turn inward under the front valance.
        rolled=[(sign*.15,front-.114,-1.042)]
        rolled.extend((sign*x,y*front,-1.087) for x,y in ((.41,.78),(.58,.53),(.555,.22),(.43,0.)))
        for j in range(4):
            bar(m,rolled[j],rolled[j+1],.093,tint(dye,1.08),8)
        bar(m,rolled[2],(sign*.564,front*.46,-1.087),.105,hem)
    box(m,0,.004,-.906,1.045,.053,.549,(169,140,91),BOARD)
    box(m,0,.01,-.615,1.357,front+.028,.097,(36,28,26))
    for k in range(2+index%2):
        x=-.214+k*.225
        bar(m,(x,.135,-1.04),(x,.135,-.701),.103,(hem,CORD,dye)[k],10)
        bar(m,(x,.135,-.904),(x,.135,-.849),.11,(78,53,36),10)
    for j in range(3):
        x=1.16 if index%2 else -1.16
        bar(m,(x-.41,.087+j*.147,-1.154),(x+.41,.087+j*.147,-1.154),.074,
            (176,133,79)if j else (112,77,50),9)
        for offset in (-.243,.217):
            bar(m,(x+offset-.03,.087+j*.147,-1.154),(x+offset+.03,.087+j*.147,-1.154),.081,
                (73,48,33),9)
    return m


def pyre(index):
    """A surviving strip of deck, charred cross-laps and splintered piles."""
    m=Mesh()
    rng=Random(index*95+139)
    for s in (-1,1):
        x=s*.521
        # Horizontal beams span the full surviving deck footprint.
        box(m,x,.473,0,.246,.312,2.76,(78,56,44),BOARD)
        for j,z in enumerate((-1.20,-.34,.58,1.21)):
            y=.736+rng.uniform(.011,.24)
            bar(m,(x,-.163,z),(x,y,z),.137,(71,46,38),10)
            bar(m,(x,y-.071,z),(x,y+.034,z),.141,ASH,10)
            for v in range(6):
                a=(v+index*.43)*pi/3
                u=x+.113*sin(a)
                w=z+.113*cos(a)
                bar(m,(u,.653,w),(u+.022*sin(a),y+rng.uniform(.048,.167),w+.019*cos(a)),
                    rng.uniform(.018,.034),ASH if v%3 else (120,82,57),6)
            for k in range(3):
                u=.512+k*.028
                bar(m,(x,u,z),(x,u+.024,z),.15,(97,77,56),9)
        bar(m,(x,.454,-.98),(x,.81,.82),.064,ASH,7)
        bar(m,(x,.426,.81),(x,.799,-1.),.061,(89,60,43),7)
    for k in range(12):
        z=(k-5.5)*.244
        wid=1.485 if k not in (1,4,8) else (1.223 if k==1 else 1.37)
        y=.849+rng.uniform(-.019,.015)
        color=(rng.randrange(90,124),rng.randrange(61,89),rng.randrange(44,57))
        box(m,0,y,z,wid,.141,.24,color,BOARD)
        for s in (-1,1):
            x=s*(wid*.5-.035)
            box(m,x,y-.002,z,.068,.149,.24,(46,39,34),BOARD)
            bar(m,(s*.418,y+.14,z),(s*.418,y+.16,z),.024,(48,45,43),7)
        for j in range(2):
            x=rng.uniform(-.59,.59)
            box(m,x,y+.141,z+.065*j,.115,.009,.022,ASH)
    # A burnt rail rests across two sheared posts, leaving the middle clear.
    side=(-1 if index else 1)
    bar(m,(side*.622,1.0,.72),(side*.619,1.55,.72),.071,ASH)
    bar(m,(side*.616,1.45,.74),(side*.581,1.092,-1.397),.059,(71,48,37))
    for j in range(4):
        z=.664+j*.023
        bar(m,(side*.616,1.45,z),(side*.616,1.45,z+.019),.077,(98,66,45),7)
    return m


def furled():
    """Bound tent cloth supporting a returning player until they step down."""
    m=Mesh()
    for i in range(6):
        z=-1.+.40*i
        for j in range(3):
            color=tint(CLOTH[(i+j)%4],.80+j*.08)
            bar(m,(-1.94,.146+j*.313,z),(1.94,.146+j*.313,z),.177,color,10)
            for x in (-1.64,-.54,.54,1.64):
                bar(m,(x-.02,.146+j*.313,z),(x+.02,.146+j*.313,z),.19,BEAM,10)
    for i in range(7):
        x=-1.645+i*.548
        box(m,x,.91,0.,.545,.083,2.4,tint(CLOTH[0],.93+.045*(i%2)),"paper")
    for x in (-1.64,-.54,.54,1.64):
        box(m,x,.99,0.,.034,.013,2.427,BEAM)
    return m


def assets():
    files = {}
    for label,n,make in [('camp',4,shelter),('stump',2,pyre)]:
        for i in range(n):
            files.update(encode('field_ford_%s%d'%(label,i),make(i)))
    files.update(encode("field_ford_furled",furled()))
    return files


if __name__ == '__main__':
    for name,data in assets().items():
        (ENV/name).write_bytes(data)
