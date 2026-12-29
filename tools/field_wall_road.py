"""M177. The Wall seen from the Shadowlands, in native world metres.

The field stops at x69. Keep the full 34 m front closed. All gateways in
this chapter are on the home side of the Wall, in M101. Do not add an
unusable door to this face.
"""
from math import sin, cos, pi
from random import Random
import numpy as np
from field_furniture import Mesh, box, bar, TEXTURE
from field_joinery import BOARD

ROOF = 'hida_tile'
TEXTURE[ROOF] = 'castle_hida_roof.png'
DARK = (36, 34, 38)
IRON = (60, 65, 76)
PLASTER = (218, 195, 158)
PALE = (225, 215, 192)
WOOD = (153, 127, 119)
INDIGO = (31, 52, 82)
BRASS = (178, 128, 68)
STONE = 'kaiu_stone'


def rampart():
    # New flared profile. Large unexposed faces retain tiled stone UVs.
    m = Mesh()
    m.box(STONE, 69.7, 87., -.01, 8.48, .0, 34., s=2., col=(180,175,170), faces='netbs')
    def surf(a, b, c, d, uv, tint):
        m.quad(STONE, [a,b,c,d], uv, col=tint)
    def front(y):
        return 69.024 + .676 * max(0.,(y-2.)/6.48)**.87
    rng = Random(177)
    ys = [-.01,2.,2.7,3.39,4.08,4.75,5.41,6.06,6.72,7.36,7.97,8.48]
    for j,(y0,y1) in enumerate(zip(ys,ys[1:])):
        l, h = front(y0),front(y1)
        uv = [(0.,.0),(.0,.61),(.48,.61),(.48,.0)]
        for z in (0.,34.):
            pts = [(l,y0,z), (h,y1,z), (69.7,y1,z), (69.7,y0,z)]
            if h == 69.7:
                m.tris(STONE,pts,[(0,1,3)]if z==0. else [(0,3,1)],uv,(145,144,140))
            else:
                m.quad(STONE,pts if z==0. else pts[::-1],uv,col=(145,144,140))
        surf((l,y0,34.),(h,y1,34.),(h,y1,0.),(l,y0,0.),
             [(17.,1.),(17.,0.),(0.,0.),(0.,1.)],(122,120,116))
        if not j:continue
        # A 3-D stone facing with chipped arrises. Side bevels are real geometry,
        # not tile decals on a vertical slab. The last row is a projecting coping.
        d = .176 if j==10 else .048 if j<4 else .076
        z = .0
        while z < 33.999:
            length = min(34.-z,rng.uniform(.89,1.73) if (z or j%2) else .55)
            if 34.-z-length < .49:length=34.-z
            tint = rng.uniform(.77,.965)*np.array([243,237,225])
            a,b = z+.025,z+length-.025
            low,high = y0+.021,y1-.023
            lift = rng.uniform(-.021,.02)
            f = [(l-d,low,b), (h-d,high,b+lift), (h-d,high,a+lift), (l-d,low,a)]
            rim = [(l+.01,y0,z+length),(h+.01,y1,z+length),(h+.01,y1,z),(l+.01,y0,z)]
            # Project a continuous metre-space texture across the broken edge.
            uv = [(p[2]*.37+lift,-p[1]*.37)for p in f]
            m.quad(STONE,f,uv,col=tint)
            for k in range(4):
                points=[f[(k+1)%4],f[k],rim[k],rim[(k+1)%4]]
                m.quad(STONE,points,[(0,0),(length*.5,0),(length*.5,.04),(0,.04)],
                       col=tint*(.81,.99,.79,.56)[k])
            z += length
    # Wedge-shaped, stepped buttresses. Their lower courses stay inside the
    # physical wall face, even beside the field path at the foot of the Wall.
    for z in (.61,6.58,13.42,20.58,27.42,33.39):
        for j in range(9):
            y=1.964+j*.715
            x=68.968+j*.028
            half=.549-j*.023
            v0=np.array([[x+.093,z+half],[x,z+half-.093],[x,z-half+.093],
                         [x+.093,z-half],[69.86,z-half],[69.86,z+half]])
            rows=[]
            for dx,r,dy in ((.036,.92,.0),(.0,1.,.053),(.02,1.,.666),(.05,.92,.712)):
                rows.append([(a+dx,y+dy,z+(b-z)*r)for a,b in v0])
            for k in range(3):
                for i in range(5):
                    a,b=rows[k],rows[k+1]
                    m.quad(STONE,[a[i],b[i],b[i+1],a[i+1]],[(0.,0.),(.0,.3),(.54,.30),(.54,.0)],
                           col=(155,149,139)if k==0 else (218,212,197)if k==1 else (231,225,212))
            m.tris(STONE,rows[3],[(0,i+1,i)for i in range(1,5)],
                   [(q[0],q[2])for q in rows[3]],(208,210,208))
    return m


def tiled_eaves(m, x, y, z, width, length, rise):
    # A swept hip roof. Triangular end slopes meet pitched sides at four ridges.
    hw, hl = width/2, length/2
    crest = max(.21,hl-hw*.87)
    for side in (-1,1):
        def node(t,u):
            lift = .137*abs(t)**5*(1.-u)
            return (x+side*hw*(1.-u), y+rise*(u*.62+.38*u*u)+lift, z+t*(hl+(crest-hl)*u))
        for j in range(4):
            for k in range(10):
                t=.2*k-1.
                u=j*.25
                q=[node(t,u),node(t+.2,u),node(t+.2,u+.25),node(t,u+.25)]
                uv=[((a[2]-z)*.55,abs(a[0]-x)*.59)for a in q]
                if side==1:q,uv=q[::-1],uv[::-1]
                m.quad(ROOF,q,uv,col=(218,225,239))
        for t in (-1,1):
            for i in range(4):
                bar(m,node(t,i*.25),node(t,(i+1)*.25),.073,IRON,7)
        for n in range(10):
            bar(m,node(-1.+n*.2,.0),node(-.8+n*.2,.0),.076,DARK,6)
    for side in (-1,1):
        def edge(t,u):
            return (x+hw*t*(1.-u), y+rise*(u*.62+.38*u*u)+.137*abs(t)**5*(1.-u), z+side*(hl+(crest-hl)*u))
        for i in range(10):
            t=-1.+.2*i
            bar(m,edge(t,.0),edge(t+.2,.0),.076,DARK,6)
            for j in range(4):
                u=j*.25
                q=[edge(t,u),edge(t+.2,u),edge(t+.2,u+.25),edge(t,u+.25)]
                uv=[((a[0]-x)*.59,abs(a[2]-z)*.55)for a in q]
                if side==-1:q,uv=q[::-1],uv[::-1]
                tri=[(0,1,2)] if side==1 else [(1,2,3)]
                if j==3:
                    idx=tri[0]
                    m.tris(ROOF,[q[a]for a in idx],[(0,1,2)],[uv[a]for a in idx],(218,225,239))
                else:
                    m.quad(ROOF,q,uv,col=(218,225,239))
    box(m,x,y-.08,z,width-.19,.074,length-.19,DARK)
    bar(m,(x,y+rise,z-crest-.17),(x,y+rise,z+crest+.17),.127,IRON)
    for s in (-1,1):
        a=(x,y+rise,z+s*crest)
        b=(x,y+rise+.27,z+s*(crest+.22))
        bar(m,a,b,.081,BRASS)
        bar(m,b,(x,y+rise+.41,z+s*(crest+.20)),.052,BRASS)


def gallery(m,x,z,width,length,roof=True):
    """Plastered lookout with set-back vertical arrow slits and timber ties."""
    y=8.464
    h=2.17 if roof else .99
    box(m,x,y,z,width,h,length,PLASTER,'paper')
    for a in (0., h-.21):
        box(m,x,y+a,z,width+.17,.188,length+.18,WOOD,BOARD)
        box(m,x,y+a+.01,z,width+.21,.047,length+.213,DARK)
    for side in (-1,1):
        a=x+side*(width*.5+.02)
        for t in (-1,0,1):
            box(m,a,y,z+t*length*.49,.13,h,.156,WOOD,BOARD)
            box(m,a,y+.18,z+t*length*.49,.155,.133,.175,IRON)
        if roof:
            for f in (-.36,-.144,.144,.36):
                b=z+length*f
                box(m,a,y+.62,b,.094,.97,.319,DARK)
                box(m,a,y+.551,b,.23,.07,.432,IRON)
                for s in (-1,1):box(m,a+.063*side,y+.62,b+.065*s,.061,.97,.039,WOOD,BOARD)
    for d in (-1,1):
        box(m,x,y+.66,z+d*(length*.5+.026),width*.37,.752,.076,DARK)
        for i in range(-2,3):
            box(m,x+i*.219,y+.664,z+d*(length*.5+.068),.075,.75,.053,WOOD,BOARD)
    if roof:tiled_eaves(m,x,y+h,z,width+1.29,length+1.18,width*.323)


def banner(m,z):
    # Indigo standards with a brick-red shell and worn silver pincers.
    x=69.087
    bar(m,(x,8.26,z-.963),(x,8.26,z+.963),.061,BRASS,7)
    for s in (-1,1):
        bar(m,(x,8.26,z+s*.79),(69.71,8.26,z+s*.79),.049,DARK,7)
    box(m,x,5.11,z,.049,3.161,1.57,INDIGO)
    for s in (-1,1):
        box(m,x-.026,5.19,z+s*.661,.027,3.047,.032,BRASS)
    for y in (5.25,5.43,7.88,8.138):
        box(m,x-.026,y,z,.03,.048,1.331,BRASS)
    y=6.755
    m.tube('ink',(x-.023,y,z),(x-.08,y,z),.298,k=10,col=(156,51,37),squash=.81)
    for s in (-1,1):
        for n in range(3):
            a=y+.078-n*.116
            bar(m,(x-.076,a,z+s*.194),(x-.077,a-.11,z+s*.462),.039,(172,178,186),5)
        p=[(.206,.119),(.423,.253),(.462,.394),(.291,.369)]
        for (a,b),(c,d)in zip(p,p[1:]):
            bar(m,(x-.077,y+b,z+s*a),(x-.077,y+d,z+s*c),.063,PALE,7)


def fortress():
    m,trim=rampart(),Mesh()
    # The stone wall terminates at the original top walk. New structures on
    # the parapet have their own culling bounds and leave this walk legible.
    for z in (.61,6.58,13.42,20.58,27.42,33.39):
        box(trim,69.574,8.309,z,1.061,.208,.93,IRON)
        for y in (5.381,7.546):
            x=68.962+.028*(4 if y<6. else 7)
            box(trim,x,y,z,.061,.151,.734,IRON)
            for dz in (-.232,.232):
                bar(trim,(x-.024,y+.076,z+dz),(x-.062,y+.076,z+dz),.044,BRASS,6)
    for z in (10.,24.):
        gallery(trim,71.412,z,3.178,5.38)
        banner(trim,z)
    for z in (3.8,17.,30.2):
        length=7.28 if z==17. else 6.42
        box(trim,70.166,8.415,z,.997,.547,length,IRON)
        for i in range(-3,4):
            a=z+i*(length-.711)/6.
            box(trim,70.142,8.726,a,1.062,.59,.677,(171,166,152),'stone')
            box(trim,70.142,9.308,a,1.153,.111,.73,IRON)
            box(trim,69.596,8.954,a,.067,.251,.091,DARK)
    # Timber walk and a light inner parapet. The rear sheds break up a broad
    # 18 m roof platform when the camera looks down from over the field.
    for i in range(54):
        box(trim,74.856,8.461,.325+.629*i,3.063,.065,.613,(171,142,108),BOARD)
    for x in (73.37,76.34):
        for i in range(18):box(trim,x,8.46,.5+1.931*i,.104,.659,.104,DARK)
        box(trim,x,9.024,17.,.104,.084,33.48,WOOD,BOARD)
    for z in (5.15,16.93,28.77):
        gallery(trim,82.38,z,4.171,7.9)
    return m,trim
