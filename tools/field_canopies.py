"""Tensioned shelters on the Dragon, siege and caravan roads.

Run python -B tools/field_canopies.py --apply on the current field index.
Keep all approaches open. The carved hems and bamboo are at the edges
of each awning. Lower rises on the beige caravan shelters leave a clear
view of the cliff, while the command posts use broader cloth panels.
"""
import argparse
import json
from math import cos, pi, sin

from field_furniture import ENV, Mesh, bar, box, BRONZE, BRASS, PALE, BLACK
from field_surface import fine_furniture

FIR="field_dragon_wing"
GOLD="field_dragon_command"
WISTERIA="field_siege_crest"
FLAX="field_caravan_canvas"
OLD={
    "scorp2_v_iuchi_dragon_shelter_story_palette":FIR,
    "scorp2_v_iuchi_dragon_command_story_palette":GOLD,
    "scorp2_v_iuchi_siege_pavilion_story_palette":WISTERIA,
    "scorp2_v_iuchi_caravan_lean_to":FLAX,
}
# Half width and depth, eave, crown, cloth, edging, stitching.
SPECS={
    FIR:(1.441,1.108,2.25,2.813,(35,104,72),(22,56,54),(247,189,78)),
    GOLD:(2.781,1.525,2.522,3.274,(33,90,60),(20,54,42),(251,198,75)),
    WISTERIA:(1.651,1.201,2.31,2.980,(99,60,136),(55,33,91),(239,198,150)),
    FLAX:(1.143,.798,2.28,2.662,(198,145,89),(128,56,34),(255,218,137)),
}
# Clear the great maple on the east end and keep four separate feet on
# grade in front of the rocks. Earlier tiny awnings cut into the luggage.
CARAVAN={
    (19.25,12.75):(19.25,12.75), (23.75,13.25):(23.13,12.38),
    (33.25,13.25):(33.25,12.45), (43.75,12.75):(44.2,12.6),
    (55.75,13.75):(55.70,12.31), (63.25,12.75):(64.9,12.35),
}
BAMBOO=(129,80,42)
TIMBER=(84,45,27)
CORD=(194,145,82)


def dye(rgb, k):
    return tuple(min(255,round(v*k)) for v in rgb)


def stitch(m,points,c):
    m.quad("paper",points,col=c)
    m.quad("paper",points[::-1],col=dye(c,.716))


def crest(m,at,n,w,d,trim,gold):
    # Lay the embroidery over the actual cloth, interpolating in each
    # triangle so neither the corner folds nor the main sag can cover it.
    radius=d*.219
    def site(x,y):
        u=n*(.5+x*radius/(2*w))
        v=7*(.426-y*.219)
        i,j=int(u),int(v)
        a,b=u-i,v-j
        c0,c1=at(i,j/7),at(i+1,(j+1)/7)
        c=at(i+1,j/7) if a>b else at(i,(j+1)/7)
        x0,y0,z0=[(1-max(a,b))*p+abs(a-b)*q+min(a,b)*r for p,q,r in zip(c0,c,c1)]
        return x0,y0+.007,z0-.003
    def line(points,thick,color=gold):
        samples=[]
        for p,q in zip(points,points[1:]):
            k=max(1,int(9*max(abs(q[0]-p[0]),abs(q[1]-p[1]))))
            for j in range(k):
                samples.append(site(*[(a*(k-j)+b*j)/k for a,b in zip(p,q)]))
        samples.append(site(*points[-1]))
        for p,q in zip(samples,samples[1:]):
            bar(m,p,q,thick*radius,color,5)
    line([(cos(i*pi/18),sin(i*pi/18)) for i in range(37)],.058,trim)
    line([(.88*cos(i*pi/18),.88*sin(i*pi/18)) for i in range(37)],.031)
    if trim[2]>trim[1]:
        # Curved horse head with the mane streaming back.
        line([(-.47,-.52),(-.44,.04),(-.2,.37),(.04,.42),(.03,.64),
              (.45,.16),(.59,-.19),(.38,-.28),(.06,-.12),(.12,-.57)],.06)
        line([(-.63,-.11),(-.42,.35),(-.16,.54)],.036)
    else:
        # The paired whirl of the Dragon war camp.
        for side in (-1,1):
            line([(x*side,y*side) for x,y in [(-.56,-.34),(-.26,-.07),
              (.22,.16),(.347,.44),(.147,.61),(-.24,.53),(-.45,.29)]],.065)
            line([(-.35*side,-.53*side),(-.54*side,-.36*side),(-.59*side,-.13*side)],.046)


def canvas(m,w,d,edge,peak,color,trim,binding):
    bays=5 if w>2 else 3
    panels=bays*10
    # Small leather saddles tie the straight ridge seam onto its round pole.
    for i in range(bays+1):
        x=(2*i/bays-1)*(w-.08)
        bar(m,(x,peak-.087,0.),(x,peak-.005,0.),.013,trim,8)
    for side in (-1,1):
        def at(j,t):
            u=j/panels
            wave=.024*sin(5*pi*u)+.011*sin(13*pi*u+.42*t)
            crease=.031*cos(2*pi*u*bays*2-.42*t)
            sag=sin(pi*t)*(.084*sin(pi*u)+wave+crease)
            return ((2*u-1)*w,peak+(edge-peak)*t-sag+t*wave,side*d*t)
        if side<0 and d>1.:
            crest(m,at,panels,w,d,trim,binding)
        def bottom(j,offset):
            x,y,z=at(j,1.)
            drape=.168-.043*cos(2*pi*j/10)
            return x,y-offset*drape,z+side*.014*offset
        for j in range(panels):
            panelshade=dye(color,1.-.044*((j//5)%2)-.032*cos(j*pi*.4))
            for k in range(7):
                a,b=k/7,(k+1)/7
                paint=trim if k==6 else panelshade
                corners=[at(j,a),at(j,b),at(j+1,b),at(j+1,a)]
                stitch(m,corners[::side],paint)
                if j%10==0:
                    bar(m,at(j,a),at(j,b),.013,binding,5)
                if j==panels-1:
                    bar(m,at(j+1,a),at(j+1,b),.013,binding,5)
            for u,v,c in ((0.,.217,binding),(.217,.79,trim),(.79,1.,binding)):
                stitch(m,[bottom(j,u),bottom(j,v),bottom(j+1,v),bottom(j+1,u)][::side],c)
            if j%5==0:
                for i in range(2,4):
                    a,b=bottom(j+i,.52),bottom(j+i+1,.52)
                    for frac in (.07,.38,.69):
                        x=a[0]+frac*(b[0]-a[0])
                        y=a[1]+frac*(b[1]-a[1])
                        z=a[2]+side*.006
                        bar(m,(x,y,z),(x+.022,y+.014,z),.0045,binding,5)
        # Hems are tied to their rails beside each seam.
        for j in range(0,panels+1,10):
            x,y,z=bottom(j,.46)
            pin=max(-w+.073,min(w-.073,x))
            bar(m,(x,y,z),(pin,edge-.138,side*(d-.13)),.009,CORD,6)
        # A raised rolled seam stitched along the junction with the dark band.
        for j in range(panels):
            bar(m,at(j,6/7),at(j+1,6/7),.011,binding,6)


def knots(m,x,z,y):
    for i in range(4):
        h=y+.024*i
        bar(m,(x,h,z),(x,h+.023,z),.067,CORD,9)
    for i in (-1,1):
        bar(m,(x,y+.026,z),(x+.032*i,y-.096,z-.014),.011,CORD,5)


def frame(m,w,d,eave,ridge,trim):
    # Keep the full round section of the ridge pole under the concave roof.
    bar(m,(-w-.052,ridge-.132,0),(w+.052,ridge-.132,0),.078,TIMBER,12)
    span=w-.148
    post=d-.13
    for s in (-1,1):
        x=s*span
        bar(m,(s*w,ridge-.132,0),(s*(w+.079),ridge-.132,0),.087,BRONZE,12)
        bar(m,(s*(w+.079),ridge-.132,0),(s*(w+.088),ridge-.132,0),.064,BRASS,12)
        bar(m,(x,eave-.168,-post),(x,eave-.168,post),.052,TIMBER,9)
        bar(m,(x,eave-.19,0),(x,ridge-.131,0),.051,TIMBER,8)
        knots(m,x,0,ridge-.322)
        for j in (-1,1):
            z=j*post
            box(m,x,-.047,z,.174,.139,.177,(104,94,88),"stone")
            bar(m,(x,.08,z),(x,eave-.102,z),.055,BAMBOO,9)
            for y in (.091,.221,eave-.349):
                bar(m,(x,y,z),(x,y+.035,z),.061,TIMBER,9)
            bar(m,(x,eave-.092,z),(x,ridge-.144,0),.041,TIMBER,8)
            # Braces stay on the two narrow end faces above head height.
            bar(m,(x,eave-.277,z),(x,eave-.168,z*.56),.036,BAMBOO,7)
            knots(m,x,z,eave-.226)
        # Laced end panel and lozenge sewn over the brace.
        base=eave+.041
        high=ridge-.053
        for side in (-1,1):
            points=[(s*(span+.066),base,0.),
                    (s*(span+.066),base,.658*d*side),
                    (s*(span+.066),base+.085,.484*d*side),
                    (s*(span+.066),high,0.)]
            stitch(m,points[::-s*side],trim)
        h=.26*(high-base)
        y=base+.166
        zn=.112*d
        c=s*(span+.073)
        pts=[(c,y-h,0.),(c,y,zn),(c,y+h,0.),(c,y,-zn)]
        stitch(m,pts[::-s],BRASS)
        a=s*(span+.078)
        bar(m,(c,y,0.),(a,y,0.),.030,trim,9)
    for j in (-1,1):
        z=j*post
        bar(m,(-span-.089,eave-.131,z),(span+.089,eave-.131,z),.046,TIMBER,9)
        # Attach each far side of the ridge to the eave, all under the fabric.
        for s in (-1,1):
            bar(m,(s*span,eave-.138,z),(s*(span-.24),eave-.138,z),.048,BAMBOO,8)


def make(name):
    m=Mesh()
    w,d,eave,ridge,color,trim,binding=SPECS[name]
    frame(m,w,d,eave,ridge,trim)
    canvas(m,w,d,eave,ridge,color,trim,binding)
    return m


def files(raw):
    db=json.loads(raw)
    out={k:v for name in SPECS for k,v in fine_furniture(name,make(name)).items()}
    for mid,count in (("M404",9),("M408",7),("M413",6)):
        rows=db[mid]["placements"]
        for i,row in enumerate(rows):
            name,x,y,z,s,h=row[:6]
            if name in OLD:
                if OLD[name]==FLAX:
                    x,z=CARAVAN[(x,z)]
                    s=1.
                rows[i]=[OLD[name],x,2.,z,s,h]
        if sum(r[0] in SPECS for r in rows)!=count:
            raise ValueError(f"Unexpected shelter layout on {mid}")
    out["index.json"]=json.dumps(db,ensure_ascii=False,indent=2).encode()
    return out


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
        temp=dst.with_suffix(".canopy.tmp")
        with temp.open("xb") as output:
            output.write(data)
        temp.replace(dst)
