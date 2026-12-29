"""Cracked shrine at M407's original 3 m by 1 m raised stone landing.

Keep the terrain support, hidden solid cells, audience triggers and ghost positions.
Run after field_mine_lights.py. Add --apply to install the generated native pair.
"""
import argparse
import json
from math import cos, pi, sin
from random import Random

from field_furniture import ENV, TEXTURE, Mesh, box, bar
from field_hearth import profile
from field_surface import fine_furniture

SHRINE="field_iuchi_cracked_gate"
TEXTURE["granite"]="rs1_detail_rock.png"
GRAY=(156,162,166)
MOSS=(129,150,139)
SLATE=(94,101,113)
DARK=(43,40,47)
BRONZE=(134,91,47)
TARNISH=(109,126,93)
GOLD=(227,176,92)
PURPLE=(76,46,103)
PAPER=(247,218,177)


def face(m,points,col):
    """Rough-hewn granite surface. Keep the grain scale close across bevels."""
    p,q=points[0],points[1]
    r=points[-1]
    span=lambda s: sum((a-b)**2 for a,b in zip(p,s))**.5
    h,w=span(q)*1.31,span(r)*1.31
    m.quad("granite",points,[(0,h),(0,0),(w,0),(w,h)],col)


def slab(m,x,y,z,w,h,d,bevel,col,cut=0.):
    # Horizontal sections run clockwise from the southwest corner in plan.
    def ring(local,inset):
        rx,rz=w*.5-inset,d*.5-inset
        c=bevel*.93
        corner=max(c,cut)
        return [(x+i,y+local,z+j) for i,j in (
            (-rx+c,-rz),(rx-c,-rz),(rx,-rz+c),(rx,rz-c),
            (rx-c,rz),(-rx+corner,rz),(-rx,rz-corner),(-rx,-rz+c))]
    rim=[ring(0,bevel),ring(bevel,0.),ring(h-bevel,0.),ring(h,bevel)]
    for a,b in zip(rim,rim[1:]):
        for i in range(8):
            j=(i+1)%8
            face(m,[a[i],b[i],b[j],a[j]],col)
    for u in (rim[0],rim[-1][::-1]):
        for i in range(1,7):
            m.tris("granite",[u[0],u[i],u[i+1]],[(0,1,2)],
                   [(p[0],p[2]) for p in (u[0],u[i],u[i+1])],col)


def base(m):
    # Thin cladding around solid stone. Keep the existing player step.
    # Front and rear slabs have staggered joints above a bronze footing.
    rand=Random(407)
    # The west buttress curves over the back left of the original
    # ledge. Finish the facing shy of the rock rather than burying it.
    slab(m,0,-.01,0,3.012,1.012,1.012,.003,(56,51,53),.324)
    for side in (-1,1):
        for row in range(4):
            y=.008+row*.239
            cuts=[-1.5 if side<0 else -1.257]+[i*.5-1.5+rand.uniform(-.136,.136) for i in range(1,6)]+[1.5]
            for x0,x1 in zip(cuts,cuts[1:]):
                c=rand.choice([GRAY,MOSS,SLATE,(146,147,140),(133,134,139)])
                slab(m,(x0+x1)/2,y,side*.493,x1-x0-.005,.232,.076,.012,c)
            mid=rand.uniform(-.112,.061)
            for z0,z1 in ((-.47,mid),(mid,.47 if side>0 else .246)):
                slab(m,side*1.49,y,(z0+z1)/2,.082,.232,z1-z0-.006,.013,GRAY)
    slab(m,0,.94,0,3.066,.114,1.06,.023,MOSS,.336)
    slab(m,0,.932,0,3.042,.028,1.039,.004,DARK,.324)
    for s in (-1,1):
        # Worn corner straps with round-headed tacks.
        x=s*1.36
        box(m,x,.073,-.535,.079,.892,.026,BRONZE)
        for y in (.128,.443,.866):
            bar(m,(x,y,-.547),(x,y,-.564),.016,TARNISH)
    slab(m,0,1.052,.018,2.819,.069,.917,.018,SLATE,.206)


def lintel(m):
    # Separate stones broken at a jagged transverse joint. The right half
    # has dropped and its inner end is resting against the cross tie.
    for side in (-1,1):
        levels=[(0.,.165),(.046,.205),(.091,.181),(.195,.186),(.252,.244)]
        split=[-.242,-.306,-.258,-.32,-.269]
        for i in range(9):
            def section(k,t):
                y,d=levels[k]
                x=(split[k]+side*.021)*(1.-t)+side*(1.266+y*.25)*t
                u=2.52+y+.114*(abs(x)/1.33)**3-(.052*(1.-t) if side==1 else 0.)
                return [(x,u,.126-d),(x,u,.126+d)]
            left=i/9
            right=(i+1)/9
            l=[section(k,left)for k in range(5)]
            r=[section(k,right)for k in range(5)]
            face(m,[l[0][0],r[0][0],r[0][1],l[0][1]][::side],DARK)
            face(m,[r[4][0],l[4][0],l[4][1],r[4][1]][::side],MOSS)
            for k,c in enumerate((SLATE,SLATE,GRAY,MOSS)):
                for edge in (0,1):
                    v=[l[k][edge],l[k+1][edge],r[k+1][edge],r[k][edge]]
                    face(m,v[::side if edge==0 else -side],c)
                for wall,s,tint in ((l,-side,SLATE),(r,side,GRAY)):
                    if (wall is l and i==0) or (wall is r and i==8):
                        face(m,[wall[k][0],wall[k+1][0],wall[k+1][1],wall[k][1]][::s],tint)


def jade(m,x,y,z,w,h,angle):
    # Facets from irregular stone rings with a vein of pale jade in the middle.
    def stone(t,s,shift,turn):
        return [(x+w*(s*cos(2*pi*i/7+turn)+shift),y+h*t,
                 z-w*.74*s*sin(2*pi*i/7+turn)) for i in range(7)]
    rows=[stone(0,.76,0,angle),stone(.38,1.,0,angle),
          stone(.47,1.01,.018,angle+.03),stone(.84,.76,.062,angle-.19),
          stone(1.,.37,.18,angle+.032)]
    for j,(p,q) in enumerate(zip(rows,rows[1:])):
        for i in range(7):
            k=(i+1)%7
            tint=((33,93,73),(127,188,137),(36,140,102),(78,173,117))[j]
            m.quad("ink",[p[i],p[k],q[k],q[i]],col=tint)
    for i in range(1,6):
        m.tris("ink",[rows[-1][k] for k in (0,i,i+1)],[(0,1,2)],[(0,0)]*3,(154,204,170))


def line(m):
    # Double brass-and-straw rope, anchored through both posts.
    def p(t,angle):
        x=-.87+1.74*t
        return x,2.08+.27*x*x+.018*cos(27*pi*t+angle),-.081+.019*sin(27*pi*t+angle)
    for k in range(96):
        for angle,c in [(0,GOLD),(pi,BRONZE)]:
            bar(m,p(k/96,angle),p((k+1)/96,angle),.018,c,5)
    for j in range(6):
        x=-.665+.266*j
        y=2.08+.27*x*x
        for u in range(4 if j not in (1,4) else 2):
            dx=.034*(u%2)
            box(m,x+dx,y-.052*(u+1),-.111,.081,.055,.012,PAPER)


def shrine():
    m=Mesh()
    base(m)
    for side in (-1,1):
        x=side*.864
        slab(m,x,1.117,.126,.467,.108,.502,.029,GRAY)
        profile(m,"ink",x,.126,[(1.219,0,0,.183,.183,SLATE),
            (1.296,0,0,.146,.146,GRAY),(2.432,-side*.044,0,.119,.119,MOSS),
            (2.593,-side*.044,0,.136,.136,SLATE)],16)
        for y,r,h,c in ((1.23,.176,.069,BRONZE),(1.304,.157,.019,GOLD),
                        (2.238,.158,.095,PURPLE),(2.334,.149,.023,BRONZE),
                        (2.47,.187,.073,SLATE)):
            xx=x-side*.04*(y-1.23)/1.3
            bar(m,(xx,y,.126),(xx,y+h,.126),r,c,15)
        bar(m,(side*.842,2.27,.076),(side*.842,2.27,-.119),.056,BRONZE,10)
        bar(m,(side*.842,2.27,-.116),(side*.842,2.27,-.137),.028,GOLD,9)
    box(m,0,2.34,.126,2.255,.092,.151,BRONZE)
    box(m,0,2.427,.126,1.738,.081,.141,DARK)
    lintel(m)
    line(m)
    box(m,0,2.262,.017,.271,.267,.089,BRONZE)
    box(m,0,2.276,-.031,.244,.229,.025,PURPLE)
    for j in range(6):
        t=2*pi*j/6.
        bar(m,(.052*cos(t),2.391+.052*sin(t),-.049),
            (.052*cos(t),2.391+.052*sin(t),-.061),.027,GOLD,7)
    # Three irregular offerings rest in a lacquer tray before the split gate.
    slab(m,0,1.116,-.116,1.251,.104,.475,.023,MOSS)
    for side in (-1,1):
        box(m,side*.368,1.22,-.167,.132,.061,.302,DARK)
    box(m,0,1.28,-.167,1.142,.047,.364,(129,52,21))
    box(m,0,1.326,-.167,1.161,.017,.382,BRONZE)
    for x,w,h in ((-.348,.171,.236),(.016,.123,.138),(.336,.131,.179)):
        jade(m,x,1.343,-.167,w,h,x*.96)
    return m


def files(raw):
    db=json.loads(raw)
    room=db["M407"]
    if room["terrain"]!="m407_rs1_ground":
        raise ValueError("Check the mine shrine landing in M407")
    old=["scorp2_v_iuchi_deep_stone_shrine_story_palette",27.75,2.527,15.75,1.03,.02]
    new=[SHRINE,28.,1.5,16.,1.,0.]
    poses=room["placements"]
    if poses.count(old)==1:
        poses[poses.index(old)]=new
    if [p for p in poses if p[0]in (SHRINE,old[0])]!=[new]:
        raise ValueError("Check the original cracked shrine")
    return {"index.json":json.dumps(db,ensure_ascii=False,indent=2).encode(),
            **fine_furniture(SHRINE,shrine())}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply",action="store_true")
    args=parser.parse_args()
    for name,data in files((ENV/"index.json").read_bytes()).items():
        dst=ENV/name
        if dst.exists() and dst.read_bytes()==data:
            continue
        if not args.apply:
            raise SystemExit("Rebuild "+name)
        temp=dst.with_suffix(".shrine.tmp")
        with temp.open("xb") as output:
            output.write(data)
        temp.replace(dst)
