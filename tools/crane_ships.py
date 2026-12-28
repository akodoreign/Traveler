"""Build the two anchored junks at M220 and White Wing under sail on M490-494.
Run python tools/crane_ships.py OUTPUT_DIR. Copy the output to native_environment.
Ship local X runs stern to stem, Y=0 is the boarding deck. The chart uses +Z forward.
"""
from math import sin, cos, pi
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh, pm, smdl


def junk(merchant=False, sea=False):
    m = Mesh()
    length = 4.5 if merchant else 4.
    ink = (41, 48, 67) if merchant else (29, 63, 105)
    trim = (177, 60, 40) if merchant else (69, 158, 218)
    bronze = (248, 179, 82)
    cream = (255, 248, 222)
    rope = (174, 133, 84)
    tar = (60, 53, 50)
    paint = 'crane_junk_sailcloth'
    timber = 'nwa_wood'
    deck = 'nwa_wet_deck'

    def spar(a, b, r, color, mat=paint, sides=6):
        m.tube(mat, a, b, r, sides, color, caps=False)

    def cord(a, b, sag=.08, r=.013, color=rope):
        count = 6 if sag else 1
        prev = a
        for t in np.linspace(0, 1, count+1)[1:]:
            pt = (1-t)*np.array(a)+t*np.array(b)-(0, 4*sag*t*(1-t), 0)
            spar(prev, pt, r, color, sides=4)
            prev = pt

    def sheet(pts, color):
        m.quad(paint, pts, col=color)
        m.quad(paint, pts[::-1], col=color)

    # A wide transom meets the plank from the west. Flare each strake outwards
    # above the bilge, then roll the bulwark in under the hardwood cap.
    def beam(t):
        return (1.22 if merchant else 1.17)*(1-.29*t**2-.68*max(t, 0)**4)

    def rise(t):
        return .09+.19*max(0, -t)**4+.51*max(0, t)**5

    sections = np.linspace(-1, 1, 29)
    def chine(t, h, w, side):
        return (length*t*(1-.13*max(0,-h)), h+rise(t)*max(0, 1+h), side*beam(t)*w)

    bands = [(-1.42,.48),(-1.1,.79),(-.84,.91),(-.80,.93),(-.64,.96),
             (-.48,.99),(-.32,1.01),(-.28,1.025),(-.105,1.02),(-.07,1.01),
             (0,1),(.045,1.02),(.045,.93),(-.070,.93)]
    colors = [tar,ink,trim,None,None,None,bronze,ink,trim,ink,bronze,bronze,ink]
    for side in (-1,1):
        for j, (a,b) in enumerate(zip(bands,bands[1:])):
            color = colors[j]
            for l,r in zip(sections, sections[1:]):
                pts=[chine(l,*a,side),chine(r,*a,side),chine(r,*b,side),chine(l,*b,side)]
                uvs=[(l*3,0),(r*3,0),(r*3,.37),(l*3,.37)]
                if side<0:
                    pts.reverse()
                    uvs.reverse()
                m.quad(paint if color else 'nwa_hull',pts,uvs,col=color or (255,232,207))
        # Curved rail with spindles, bright brass sockets and silk inserts.
        for i,t in enumerate(sections):
            def rail(t,h):
                return (t*length,rise(t)+h,side*beam(t)*.97)
            if i%2==0:
                spar(rail(t,.025),rail(t,.36),.036,ink)
                spar(rail(t,.31),rail(t,.385),.042,bronze)
            if i:
                prev=sections[i-1]
                spar(rail(prev,.32),rail(t,.32),.038,ink)
                spar(rail(prev,.155),rail(t,.155),.018,bronze)
                if i>=23 or 2<=i<=5:
                    sheet([rail(prev,.05),rail(prev,.29),rail(t,.29),rail(t,.05)],trim)
        # Bow eye, concentric inlaid plates.
        for r,offset,c in [(.145,0,bronze),(.11,.018,cream),(.068,.034,ink)]:
            def eye(d):
                return (.86*length+d*.68,-.016,side*(beam(.86)+d*.74))
            m.tube(paint,eye(offset-.025),eye(offset+.02),r,14,c)

    for l,r in zip(sections, sections[1:]):
        def floor(t,s):
            return (length*t,.006+max(t,0)**5*.45,s*beam(t)*.992)
        m.quad(deck,[floor(l,-1),floor(l,1),floor(r,1),floor(r,-1)],
               [(0,l*3),(1,l*3),(1,r*3),(0,r*3)])
        for side in (-1,1):
            sheet([floor(l,side),floor(r,side),chine(r,.012,.94,side),chine(l,.012,.94,side)],ink)
    for t in (-1,1):
        for a,b in zip(bands,bands[1:]):
            sheet([chine(t,*a,-1),chine(t,*b,-1),chine(t,*b,1),chine(t,*a,1)],ink)
    for y in (-.35,-.09):
        spar(chine(-1,y,1,1),chine(-1,y,1,-1),.036,bronze)
    if sea:
        for y in (.39,.59):
            spar((-length,y,-.82),(-length,y,.82),.033,bronze)
        for z in (-.42,0,.42):
            spar((-length,.23,z),(-length,.62,z),.042,ink)
        spar((-length-.07,-.93,0),(-length-.07,.44,0),.096,tar)
        spar((-length-.07,.44,0),(-length+.79,.56,0),.046,bronze)
    # Raised prow and bronze shoe, plus the two whisker stays.
    spar((length*.87,-.98,0),(length+.22,.91,0),.085,ink)
    spar((length+.184,.71,0),(length+.24,1.,0),.093,bronze)
    for s in (-1,1):
        cord((length+.21,.86,0),(.67*length,.49,s*beam(.67)),.03)
    if not sea:
        # Lashing rings and piles below the old quay, ramp at collision height.
        for s in (-1,1):
            p=(-length-1.0,.17,s*.98)
            m.tube(timber,(p[0],-1.42,p[2]),p,.125,10)
            spar((p[0],.02,p[2]),(p[0],.12,p[2]),.13,rope, sides=10)
            cord(p,(-length+.38,.53,s*.88),.25,.026)
        for i in range(8):
            x=-length-.56+i*.121
            m.box(deck,x,x+.117,.023,.078,-.25,.74,1,faces='nsewtb')
    # Roofed forward house, open shutters, amber paper lamps.
    cx = 1.56
    m.box(timber,cx-.77,cx+.77,.01,.93,-.69,.69)
    for s in (-1,1):
        for j in range(3):
            x=cx-.45+j*.45
            z=.705*s
            m.box(paint,x-.184,x+.184,.34,.79,z-.018,z+.018,1,(255,194,100))
            for dx in (-.19,0,.19):
                spar((x+dx,.31,z*1.03),(x+dx,.85,z*1.03),.019,ink)
        for y in (.275,.62,.83):
            spar((cx-.76,y,.738*s),(cx+.76,y,.738*s),.025,ink)
        for dx in (-.76,.76):
            spar((cx+dx,.02,.695*s),(cx+dx,.99,.695*s),.056,ink)
        for j in range(16):
            x=cx-.99+.132*j
            lift=.12*((x-cx)/.99)**4
            def tile(d):
                return (x,1.265+lift-.32*d+.106*d*d,s*d)
            if j:
                m.quad('nwa_roof',[prev0,prev1,tile(.93),tile(0)][::s])
            spar(tile(0),tile(.93),.028,ink)
            prev0,prev1=tile(0),tile(.93)
        x=cx-.81
        z=.81*s
        spar((x,.49,z),(x,1.07,z),.021,tar)
        for lo,hi,r,c in [(.53,.59,.082,ink),(.59,.835,.103,(255,156,60)),(.835,.88,.082,ink)]:
            m.tube(paint,(x,lo,z),(x,hi,z),r,10,c)
    spar((cx-1,1.32,0),(cx+1,1.32,0),.062,bronze)
    # Spliced casks and crossed lashings on the freight ship.
    for i in range(5 if merchant else 2):
        x=-1.45-(i//2)*.52
        z=.67 if i%2==0 else -.67
        m.tube(timber,(x,.008,z),(x,.58,z),.236,12)
        for y in (.09,.45):
            spar((x,y,z),(x,y+.058,z),.247,ink,sides=12)
    if merchant:
        for z in (-.4,.4):
            m.box(deck,-3.55,-2.84,.01,.71,z-.35,z+.35,1.)
            for s in (-1,1):
                spar((-3.55,.05,z+.36*s),(-2.84,.68,z+.36*s),.03,rope)
                spar((-3.55,.68,z+.36*s),(-2.84,.05,z+.36*s),.03,rope)

    # Fore and main sails are set obliquely. The roach and twist are shared
    # by canvas, piping, battens and the crest on both sides of the cloth.
    def rig(x,top,width,small):
        spar((x,0,0),(x,top,0),.06 if small else .088,tar,timber,10)
        for y in (.2,top-.4,top-.12):
            spar((x,y,0),(x,y+.095,0),.099,bronze,sides=10)
        for s in (-1,1):
            cord((x,top-.38,0),(x-.56,.39,s*.93*beam((x-.56)/length)),.025,.017,tar)
            cord((x,top-.52,0),(x+.54,.39,s*.93*beam((x+.54)/length)),.02,.012)
        for j in range(10):
            def pennant(i,h):
                t=i/10
                return (x-t*(.78 if small else 1.28),top-.08-.21*t-h*(1-.55*t),.113*sin(7*t))
            for a,b,c in [(0,.21,trim),(.21,.255,cream)]:
                sheet([pennant(j,a),pennant(j+1,a),pennant(j+1,b),pennant(j,b)],c)
        count=5 if small else 7
        bottom = (.67 if small else .76) if sea else (top-.87 if small else 1.31)
        height=top-.51-bottom
        def sail(u,v,offset=0):
            # Wind fills the cloth between bamboo battens.
            q=width*((u-.5)*(.91+.17*sin(pi*v)-.23*v*v)-.105*v)
            belly=width*(.14*sin(pi*u)*sin(pi*(v*.7+.16))+.017*abs(sin(count*pi*v)))
            ang=.73 if sea else .245
            return np.array([x+q*cos(ang)-(belly+offset)*sin(ang),
                             bottom+height*v+width*(.09*(.5-u)*(.4+v)-.04*sin(pi*u)),
                             q*sin(ang)+(belly+offset)*cos(ang)+.085])
        for j in range(count*2):
            for i in range(12):
                a,b=i/12,(i+1)/12
                l,h=j/(count*2),(j+1)/(count*2)
                sheet([sail(a,l),sail(b,l),sail(b,h),sail(a,h)],
                      trim if i in (0,11) else (cream if j%2 else (240,225,191)))
        for j in range(count+1):
            for i in range(6):
                spar(sail(i/6,j/count),sail((i+1)/6,j/count),.026 if j in (0,count) else .014,ink)
        for u in (0,1):
            cord(sail(u,1),(x,top-.27,0),.026,.011,tar)
        if small:
            return
        # A white crane in flight above two crests of water, or a gold trade diamond.
        # Project the medallion into the same faceted sail lattice as the fabric.
        for side in (-1,1):
            def mark(a,b,d):
                u=.5+a*.244
                v=.52+b*.244*width/height
                i,j=int(u*12),int(v*2*count)
                f,g=u*12-i,v*2*count-j
                def pt(l,h):
                    return sail((i+l)/12,(j+h)/(2*count),side*d)
                return pt(0,0)*(1-max(f,g))+pt(1,1)*min(f,g)+pt(1,0)*max(f-g,0)+pt(0,1)*max(g-f,0)
            def triangle(a,b,c,color,d,steps):
                if steps:
                    ab,bc,ca=[(p+q)/2 for p,q in [(a,b),(b,c),(c,a)]]
                    for pts in ((a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca)):
                        triangle(*pts,color,d,steps-1)
                else:
                    m.tris(paint,[mark(*p,d) for p in (a,b,c)],[(0,1,2) if side>0 else (2,1,0)],[(0,0)]*3,color)
            for j in range(24):
                a,b=[np.array((cos(i*pi/12),sin(i*pi/12))) for i in (j,j+1)]
                triangle(np.zeros(2),a,b,ink,.029,2)
            if merchant:
                strokes=[[(0,.8),(-.78,0),(0,-.8)],[(0,.8),(0,-.8),(.78,0)]]
            else:
                strokes=[[(-.84,.53),(.23,-.15),(-.31,-.08)],[(-.28,.75),(.27,-.11),(-.13,.07)],
                         [(-.61,-.24),(.44,.03),(.16,-.28)],[(.15,-.27),(.46,.41),(.48,.08)],
                         [(.46,.41),(.78,.21),(.39,.25)],[(-.6,-.49),(.58,-.46),(-.13,-.61)]]
            for pts in strokes:
                a,b,c=np.asarray(pts)
                if np.linalg.det([b-a,c-a])<0:
                    b,c=c,b
                triangle(a,b,c,bronze if merchant else cream,.057,2)
    rig(-.52,4.95 if sea else 4.03,3.53 if sea else 3.07,False)
    rig(2.76,3.24 if sea else 2.84,1.8,True)
    cord((-.52,4.51 if sea else 3.64,0),(2.76,2.95 if sea else 2.55,0),.11)
    if sea:
        # Set the chart waterline at the dark lower wale. Keep the same actor
        # origin, so all landfalls and encounters retain their trigger radius.
        for p,n,*_ in m.parts.values():
            for pts,normals in zip(p,n):
                pts[:]=pts[:,[2,1,0]]*[-.59,.6,.59]+[0,.53,0]
                normals[:]=normals[:,[2,1,0]]*[-1,1,1]
    return m


def wake():
    """Short broken bow waves in the chart's water plane, separate from hull roll."""
    m=Mesh()
    rng=np.random.default_rng(220)
    for side in (-1,1):
        for i in range(75):
            t=(i+rng.random())/75
            outer=i%3==0
            if not outer and .35<t<.72 and i%2:
                continue
            width=(.037 if outer else .087)*rng.uniform(.45,1.3)*(1-.3*t)
            radius=rng.uniform(.02,.095) if outer else rng.uniform(.045,.14)
            offset=rng.uniform(.13,.28) if outer else rng.uniform(-.055,.02)
            def pt(u,w):
                d=5.72*t+u
                x=.11+.63*(1-np.exp(-1.34*d))+.135*max(0,d-2.4)+offset
                return (side*(x+w),.007*i%0.015,2.18-d)
            pts=[pt(-radius,0),pt(0,-width),pt(radius,0),pt(.02,width*.58)]
            m.quad('crane_junk_sailcloth',pts[::-side],col=(157,224,229) if outer else (222,253,255))
    return m


def build():
    files={}
    for name,merchant,sea in [('crane_white_wing',False,False),('yasuki_freighter',True,False),
                              ('crane_white_wing_sea',False,True),('crane_bow_wave',False,False)]:
        m=wake() if name=='crane_bow_wave' else junk(merchant,sea)
        mats=list(m.parts)
        raw,lo,hi=smdl(m,mats)
        files[name+'.mdl']=raw
        files[name+'.pm']=pm(name,lo,hi,[(k,.78,k+'.png') for k in mats]).encode()
        print(name,m.count(),'triangles',len(raw),'bytes')
    return files


if __name__=='__main__':
    dest=Path(sys.argv[1])
    dest.mkdir(parents=True,exist_ok=True)
    for name,raw in build().items():
        file=dest/name
        if file.exists() and file.stat().st_nlink>1:
            raise RuntimeError('Use a fresh output folder for shared assets')
        file.write_bytes(raw)
