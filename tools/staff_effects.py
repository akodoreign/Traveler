"""Hand and impact cels for Kiku and the seven hired staff fighters.

Bake with python -X utf8 -E tools/staff_effects.py. An optional list of
names selects individual strips. The gesture follows the existing hand
and its smaller echo on the target. Only hit_normal starts a full swing.
"""
from math import cos, pi, sin, tau
import sys

from PIL import ImageChops

from caller_effects import DEST, GOLD, JADE, SILK
from ink_effects import Brush, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import pressure, star
from mask_effects import gilt, leaf, thread
from pressure_effects import debris, ripple
from recovery_effects import bead, open_center, trail
from wild_effects import facet, point

SCARLET = 0x56102C, 0xDA2D23, 0xFFCB63
OAK = 0x391B39, 0xAC5524, 0xFFDB82
PINE = 0x0B253A, 0x078067, 0xB8F679
RICE = 0x632431, 0xE59225, 0xFFF2AC
AMETHYST = 0x2C0E44, 0x6D38BA, 0xFABAE8
MIDNIGHT = 0x100F26, 0x312749, 0xA88AB7
INDIGO = 0x132947, 0x315BAD, 0xC3F4FF
SKY = 0x0E2E4B, 0x1794D2, 0xE8FFFA
RUSSET = 0x66122A, 0xC44D20, 0xFFBA59


def baton(b, p, length, r, c, a, grip=GOLD, bow=0):
    """The flat lacquered end, ferrule and two turns of cord stay blunt."""
    end = length * .5
    def pos(x, y):
        return p(x, y + bow*(1-(x/end)**2))
    axis = [end*(1-2*i/24) for i in range(25)]
    top = [pos(x, -r) for x in axis]
    foot = [pos(x, r) for x in axis[::-1]]
    b.paint(top + foot, c[0], a)
    b.paint([pos(x, -r*.76) for x in axis] + [pos(x, r*.44) for x in axis[::-1]], c[1], a)
    b.stroke([pos(x, -r*.42) for x in axis], r*.49, c[2], a, .18)
    for i, ink in enumerate([grip, c, grip]):
        x = -end + (i*.74+.48)*r
        facet(b, [pos(x-.4*r,-1.04*r), pos(x+.27*r,-1.04*r),
                  pos(x+.45*r,1.04*r), pos(x-.28*r,1.04*r)], ink, a)


def petal(b, x, y, turn, w, c, a):
    """Fluted chrysanthemum petals with a turned gold rim."""
    p = point(x, y, turn)
    outline = [p(u*w, v*w) for u, v in [
        (-.55,0), (-.09,-.19), (.27,-.28), (.49,-.23), (.42,-.12),
        (.55,-.015), (.38,.105), (.08,.16), (-.15,.14)]]
    facet(b, outline, c, a)
    b.stroke(quad(p(-.48*w,0),p(.1*w,.06*w),p(.43*w,-w*.15)), .079*w, c[2], a)


def blossom(b, t, a, reach, count):
    # A few outer petals open late and carry into the fall.
    for i in range(count):
        f = t - .03*(i%3)
        v = ease(f/.54)
        q = -1.24 + tau*i/count - .78*v
        r = 30+(reach+7*cos(5.8*i))*ease(f/.58)
        x,y = polar(r, q)
        c = SCARLET if i%2 else GOLD
        span = (33+20*sin(pi*v)+5*v)*a
        if span > 2:
            petal(b, x, y+35*f*f-18*f, q+1.12-.97*v+.43*sin(8*f+i), span, c, a)


def kiku(b, t):
    # A weighty, descending blow. The hooked rising backswing is much thinner.
    a = pressure(t,-.12,.085,.49,.89)
    v = ease(t/.36)
    trail(b, quad((80,-66),(65,69),(-87,32)), t, 34, SCARLET, a, .28)
    p = point(43-61*v,-22+24*v,-1.2+.86*v)
    baton(b, p, 149, 12, OAK, pressure(t,-.03,.11,.26,.56), SCARLET)
    blossom(b, t, a, 48, 11)
    trail(b, quad((92,-43),(-4,86),(-85,17)), t-.095, 13, GOLD, a, .43)
    debris(b,t,GOLD,"flake",10,-pi/2,5.8,19)


def oak(b, t):
    # Two different planes of a low, returning knee sweep.
    a = pressure(t, -.08,.12,.37,.82)
    f = ease(t/.35)
    p = point(27-56*f,28+13*sin(t*5.6),.31-.49*f)
    baton(b, p, 151, 9, OAK, a, PINE, -6)
    trail(b, arc(2,27,98,32, .16, 4.35, -.13), t, 25, PINE, a, .35)
    trail(b, arc(-6,26,88,17, 3.11, .26, .05), t-.11, 11, GOLD, 1, .35)
    for i in range(6):
        u = t-.039*(i%3)
        k = pressure(u,.04,.27,.42,.83)
        q = 2.33+i*.64+.81*u
        x = (33+52*ease(u/.63))*cos(q)
        y = 26-(64-i*7)*sin(u*pi)+31*sin(q)+39*u*u
        leaf(b,x,y,q-2.7*u,34*k+3, PINE if i%2 else RICE,k)


def grain(b, p, factor, a):
    thread(b,quad(p(-28,0),p(6,8),p(42,0)),10*factor,INDIGO,a)
    for i in range(5):
        s = -1 if i%2 else 1
        x = -19+13*i
        path = [p(x-6, 3),p(x-1, 16*s),p(x+18, 24*s),p(x+12, 7*s)]
        facet(b,path,RICE,a)


def porter(b, t):
    # Bow the carrying pole against the shins and let it spring straight.
    a = pressure(t,-.06,.11,.31,.72)
    f = ease(t/.48)
    p = point(7-18*f,43,-.21+.26*f)
    bow = 19*sin(11*t)*a
    baton(b, p, 168, 12, OAK, a, INDIGO, bow)
    for j in (-1,1):
        x,y = p(j*55,0)
        thread(b,quad((x-4,y-12),(x+11,y+18),(x+15*j,y+19)),14,INDIGO,a)
        grain(b,point(x-5*j, y-81*f, -.83*j-2.2*t), 1, a)
    trail(b,quad((96,21),(-26,76),(-95,14)),t-.045,19,INDIGO,1,.42)
    for i in range(15):
        u = t-.012*(i%4)
        v = pressure(u,.06,.21,.57,.91)
        x = (1 if i%2 else -1)*(13+70*ease(u/.87))*(.56+.49*cos(3.53*i))
        y = 38-(54+42*cos(4.7*i))*sin(pi*u)+7*u*u
        gilt(b,x,y,2.7*u+i,15*v,RICE,v,.54)


def rosary(b, x, y, q, w, c, a, start, count):
    line = arc(x, y, w, w*.7, start, start+2.52, q)
    thread(b,line,6,GOLD,a)
    for i in range(count):
        xx,yy = line[round((len(line)-1)*i/(count-1))]
        bead(b,xx,yy,8 if i else 11, c if i%3 else GOLD,a)


def temple(b, t):
    # Counter-rotating prayer beads follow a spinning temple staff.
    v = ease(t/.58)
    a = pressure(t,-.04,.16,.48,.89)
    angle = 1.1-4.2*v
    baton(b, point(0,0,angle), 166,10,AMETHYST,a,GOLD)
    for j in (0,1):
        q = angle+j*pi
        rosary(b,0,0,q,48+40*v,AMETHYST,a,q*.36,8)
        trail(b,arc(0,0,81,67,-.83,2.14,q), t-.03*j, 16, GOLD if j else AMETHYST, a, .32)
    for i in range(5):
        x,y = polar(39+53*ease(t/.83), i*1.26-1.96*t)
        star(b,x,y,10*a,SILK[2],a,angle)


def gate(b, t):
    # The sentry brings the bar down. Two wing-like streaks split a shadow.
    v = ease(t/.34)
    a = pressure(t,-.05,.12,.42,.82)
    angle = -.8+.88*v
    baton(b, point(0,-34+54*v,angle), 160,11,SCARLET,a,MIDNIGHT,4)
    for j in (-1,1):
        x = (28+35*ease(t/.63))*j
        path = quad((x,59), (x-20*j,-27), (x+16*j,-72))
        trail(b,path,t-.048,29,MIDNIGHT,.94,.37)
        trail(b,quad((x-12*j,63), (x-32*j,-24), (x,-69)),t,10,SCARLET,1,.37)
        p = point(x,-44+34*v,-.42*j-.49*j*v)
        for i in range(3):
            trail(b,quad(p(0,12*i),p(j*21,-1+9*i), p((35-7*i)*j, -32+16*i)),
                  t-.04*i,15-i,SCARLET if i!=1 else GOLD,.94,.39)
    debris(b,t,MIDNIGHT,"wood",10,-pi/2,5.75,27)


def novice(b, t):
    # A blue practice wrap slips over the end on an exaggerated upswing.
    v = ease(t/.32)
    a = pressure(t,-.05,.12,.28,.64)
    p = point(16-21*v, 34-53*v, -.58+1.23*v)
    baton(b,p,161,10,RICE,a,SKY)
    trail(b,arc(4,-9,81,71,.63,4.62,-.62),t,24,SKY,a,.32)
    for j in (-1,1):
        q = j*(1.05+1.08*v)
        x,y = polar(34+28*ease(t/.72),q)
        line = []
        for i in range(33):
            z = i/32
            line.append((x-j*28*sin(z*4.6+7*t)+16*t, y-38+65*z))
        trail(b,line,t-.05,17,INDIGO if j==-1 else SKY,1,.42)
    debris(b,t,OAK,"wood",8,-1.57,2.79,23)


def straw(b, x, y, q, w, a):
    p = point(x,y,q)
    # Individual bristles separate only at the business end.
    for i in range(-4,5):
        k = (44-abs(i)*1.06+2*sin(i*1.6))*w
        path = quad(p(2.2*i*w,-21*w),p(i*6*w,14*w),p(i*8*w,k))
        thread(b,path,13*w, RUSSET if i%2 else RICE,a)
    facet(b,[p(u*w,v*w) for u,v in [(-13,-28),(12,-28),(17,-11),(-15,-11)]],RUSSET,a)
    b.stroke(quad(p(-16*w,-14*w),p(0,-9*w),p(16*w,-13*w)),6*w,PAPER,a)


def broom(b, t):
    # A hard wrist flick across the ground. Dry leaves lift behind the head.
    v = ease(t/.49)
    a = pressure(t,-.025,.11,.43,.77)
    x,y = 59-120*v, 13+21*sin(pi*v)
    p = point(x,y,-.42+.84*v)
    baton(b,point(*p(0,-54),1.15+.84*v),87,10,RUSSET,a,GOLD)
    straw(b,x,y,-.42+.84*v,.89,a)
    for i in range(3):
        path = quad((91-6*i,9+15*i),(16,65+7*i),(-93,35+7*i))
        trail(b,path,t-.04*i,14-2*i,RICE if i==1 else OAK,.85,.47)
    for i in range(7):
        u = t-.027*(i%4)
        kick = ease(u/.7)
        x = 38-13*i-(49+21*cos(3*i))*kick
        y = 37-(44+56*abs(sin(2*i)))*sin(3.8*u)+18*u*u
        opacity = pressure(u,.07,.24,.47,.82)
        leaf(b,x,y,2*i+6*u,33*opacity,(RUSSET,PINE,RICE)[i%3],opacity)


def wake(b, t):
    # A sharp upward blow, then three beats of a bell above the shoulders.
    v = ease(t/.28)
    a = pressure(t,-.06,.09,.24,.66)
    baton(b,point(41-66*v,30-52*v,-1.36-.98*v),149,10,JADE,a,GOLD)
    trail(b,quad((68,62),(-56,41),(-48,-89)),t,23,JADE,a,.28)
    for j in range(3):
        u = t-.09*j
        r = 27+62*ease(u/.52)
        o = pressure(u,-.02,.17,.29,.68)
        for side in (0,1):
            start = side*pi-1.05+.27*cos(5*u+j)
            thread(b,arc(0,-16*u,r,r*.77,start,start+1.98,.11),
                   16-j*2, (INDIGO,GOLD,JADE)[j],o)
    for i in range(7):
        q = -2.98+.46*i
        x, y = polar(36+53*ease(t/.66),q)
        u = pressure(t-.03*(i%3),.07,.23,.44,.79)
        gilt(b,x,y,q,(31+8*(i%2))*u,GOLD,u)


def gesture(b, key, t):
    # The native wind-up takes the first 70–82% of each strip. The smaller
    # target echo plays it through, fading before the full strike arrives.
    a = pressure(t,-.05,.19,.57,.86)
    v = ease(t/.68)
    if key == "kiku":
        blossom(b,t,a,42,7)
        thread(b,arc(0,0,76,62,0,3.2,2*v),15,SCARLET,a)
    elif key == "oak":
        thread(b,arc(0,0,83,48,.12,4.93,-.22-.36*v),24,PINE,a)
        for i in (-1,1):
            leaf(b,51*i,23*i-64*v*i,-.7*v,65,PINE if i>0 else RICE,a)
    elif key == "porter":
        p = point(0,0,-.5+v)
        baton(b, p,142,15,OAK,a,INDIGO, -16*sin(pi*v))
        for j in (-1,1):
            grain(b,point(*p(j*39,31*j),-.72+j*v),1.45,a)
    elif key == "temple":
        for i in (0,1):
            rosary(b,0,0,3*v,73,AMETHYST,a,i*pi,6)
    elif key == "gate":
        for j in (-1,1):
            q = .68*j*(1-v)
            p = point(j*(20+23*v),0,q)
            baton(b,p,128,15,SCARLET,a,MIDNIGHT)
            thread(b,quad(p(56,-12),p(-27,-37),p(-51,-63)),19,MIDNIGHT,a)
    elif key == "novice":
        p = point(0,0,1.33-1.9*v)
        baton(b, p,149,15,RICE,a,INDIGO)
        thread(b,quad(p(-51,-12),p(-73,85),p(52,49)),24,SKY,a)
    elif key == "broom":
        q = -.53+1.13*v
        p = point(0,-7,q)
        baton(b,point(*p(0,-34),q+pi/2),92,12,RUSSET,a)
        straw(b,*p(0,20),q,1.49,a)
    elif key == "wake":
        ripple(b,t,JADE,24-43*v,.12,86,28,.71)
        for i in (-1,1):
            gilt(b,45*i,-42+17*i*v,.71*i,51,GOLD,a,.38)


# Contact duration in milliseconds and world width. Sweeps sit lower in
# their cels to reach the knees without moving the actor or target.
CONTACTS = {
    "kiku": (kiku, 447, 3.27),
    "oak": (oak, 401, 3.19),
    "porter": (porter, 425, 3.13),
    "temple": (temple, 443, 3.07),
    "gate": (gate, 406, 3.25),
    "novice": (novice, 384, 2.92),
    "broom": (broom, 446, 3.28),
    "wake": (wake, 426, 3.07),
}


def paint(key, t, size):
    b = Brush(size)
    if key.endswith("_hand"):
        gesture(b,key[:-5],t)
    elif t < .95:
        CONTACTS[key][0](b,t)
    # Preserve legibility of the face during the hand echo and of the
    # entire figure while the largest strokes are crossing the target.
    mask = open_center(b.sheet.width).point(lambda x: max(0, x-(255-x)*.23))
    b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"),mask))
    return b.finish()


def specs():
    for name, (_, ms, width) in CONTACTS.items():
        yield name, ms, width, 15, 128, False
        yield name+"_hand", 763, 1.41, 12, 80, True


if __name__ == "__main__":
    only = set(sys.argv[1:])
    if only - {name for name, *_ in specs()}:
        raise SystemExit("Unknown effect name")
    for key, ms, width, n, size, hand in specs():
        if not only or key in only:
            flipbook(DEST, key, paint, ms, width, n, size, billboard=hand, generator="staff_effects")
