"""Room-specific bedding, tea seats and merchandise in metres.

The old floor blocks remain as collision only. Width 2 represents paired
bedding on a continuous base, where there is no aisle between the two.
Run python -B tools/field_inns.py to generate the native models.
"""
from math import copysign, cos, sin, pi
from field_furniture import (Mesh, ENV, box, bar, encode, BRASS, BRONZE, BLACK,
                             PALE, INDIGO, LACQUER, RED)
from field_joinery import BOARD
from field_court import OAK
from field_reception import raised_mat, turn, TEAL, CELADON
from field_hearth import profile

PLUM = (92, 47, 93)
CLOUD = (202, 217, 211)
GOLD = (224, 168, 90)
DYES = dict(crab=INDIGO, crane=(86, 147, 189), ronin=(127, 72, 49),
            lion=(171, 102, 26), dragon=(41, 107, 62), scorpion=(123, 22, 34),
            phoenix=(199, 75, 30), mantis=TEAL, unicorn=PLUM)


def quilt(m,x,tone):
    """A rounded rectangle, rolled over at the foot of the bed."""
    points,tri,colors=[],[],[]
    def rounded(a):
        return copysign(abs(a)**.31, a)
    for j,(y,w,d,c) in enumerate([(.502,.408,.489,BLACK),(.536,.439,.515,tone),
                                  (.562,.414,.488,tone),(.577,.397,.472,tone)]):
        for i in range(24):
            a=i*pi/12
            points.append((x+w*rounded(cos(a)), y, -.216+d*rounded(sin(a))))
            colors.append(c)
            if j:
                u=(j-1)*24+i
                v=(j-1)*24+(i+1)%24
                tri.extend([(u,u+24,v),(v,u+24,v+24)])
    for i in range(1,23):
        tri.extend([(0,i,i+1),(72,73+i,72+i)])
    m.tris('ink',points,tri,[(.5,.5)]*len(points),colors)
    for z in (.14,.179):
        box(m,x,.576,z,.753,.008,.014,GOLD)
    bar(m,(x-.379,.592,.201),(x+.379,.592,.201),.025,PALE,10)


def embroidery(m,x):
    """Lay thread on the 1/128 m export grid. Quilt crown rounds to 74/128 m.

    Each band has a raised ridge. The nine silk stitches follow both ridges
    across the intervening cloth, with no sub-grid round strands to collapse.
    """
    pts,faces,tints=[],[],[]

    def braid(rows,tone):
        start=len(pts)
        for row in rows:
            for u,y,z in row:
                pts.append((x+u/128.,y/128.,z/128.))
                tints.append(tone)
        for i in range(len(rows)-1):
            for k in range(2):
                a=start+3*i+k
                faces.extend(((a,a+1,a+3),(a+3,a+1,a+4)))
        end=len(pts)-3
        faces.extend(((start,start+2,start+1),(end,end+1,end+2)))

    for z in (-58,-51,2):
        braid([[(u,74,z-1),(u,75,z),(u,74,z+1)] for u in (-42,42)],GOLD)
    for u in range(-36,37,9):
        # Negative Z direction gives the same outward winding as a horizontal band.
        rows=[]
        for z in (-49,-50,-51,-52,-54,-55,-57,-58,-59,-60):
            y=75 if z in (-51,-58) else 74
            v=u+round((-51-z)*3/7)
            rows.append([(v-1,y,z),(v,y+1,z),(v+1,y,z)])
        braid(rows,PALE)
    m.tris('ink',pts,faces,[(.5,.5)]*len(pts),tints)


def mattress(tint, count=1, goods=False):
    """Lacquer base and multilayer cotton quilts, stopping clear of the counter."""
    m=Mesh()
    for y,h,w,d,c in [(0.,.042,.019,1.516,BLACK),(.042,.211,.017,1.513,OAK),
                      (.251,.031,.025,1.522,LACQUER),(.278,.037,.031,1.522,tint),
                      (.311,.012,.028,1.52,BRASS),(.323,.184,.023,1.521,PALE)]:
        box(m,0,y,0,count+w,h,d,c,BOARD if c==OAK else 'ink')
    for i in range(count):
        x=i-(count-1)*.5
        tone=tint if i==0 else LACQUER
        box(m,x,.086,-.762,.871,.124,.017,LACQUER)
        box(m,x,.105,-.773,.826,.083,.012,tone)
        for u in (-.242,.242):
            bar(m,(x+u,.147,-.777),(x+u,.147,-.801),.029,BRASS,8)
        box(m,x,.389,-.762,.953,.103,.031,tone)
        for s in (-1,1):
            box(m,x+s*.46,.501,0,.041,.012,1.51,tone)
            # Keep piping beside the side band. The old edges overlapped
            # by one cell on the same depth plane after SMDL quantization.
            stripe = .436 if goods else 55/128.
            box(m,x+s*stripe,.503,0,.016,.012,1.517,GOLD)
        if goods:
            # Bolts on the dry goods platforms at the village shop.
            for n in range(4):
                z=-.468+n*.308
                c=(TEAL,RED,BRASS,INDIGO)[n]
                bar(m,(x-.379,.62,z),(x+.379,.62,z),.123,c,14)
                for s in (-1,1):
                    a=x+s*.371
                    bar(m,(a,.62,z),(a+s*.018,.62,z),.102,PALE,12)
                    bar(m,(a,.62,z),(a+s*.026,.62,z),.042,BRONZE,12)
                    a=x+s*.21
                    bar(m,(a,.62,z),(a+s*.025,.62,z),.125,BRASS,14)
            continue
        # Quilt has crowned corners, contrasting cuff, stitch lines and a
        # folded strip turning down over the edge rather than a flat decal.
        quilt(m,x,tone)
        embroidery(m,x)
        for j in range(4):
            a=pi*.5*j
            dx,dz=cos(a),sin(a)
            bar(m,(x+.04*dx,.58,-.194+.04*dz),
                (x+.117*dx,.58,-.194+.117*dz),.019,GOLD,6)
        bar(m,(x,.569,-.194),(x,.586,-.194),.035,BRASS,10)
        for s in (-1,1):
            z=.471
            bar(m,(x,.598,z),(x+s*.302,.598,z),.097,CLOUD,14)
            bar(m,(x+s*.21,.598,z),(x+s*.235,.598,z),.103,tone,14)
            bar(m,(x+s*.298,.598,z),(x+s*.312,.598,z),.083,PALE,14)
    return m


def rest_mat():
    m=raised_mat(1.5,1.,TEAL,3)
    box(m,-.364,.516,.06,.522,.036,.321,BLACK)
    box(m,-.364,.548,.06,.495,.018,.306,LACQUER)
    for x in (-.472,-.25):
        turn(m,x,.061,[(.563,.043,TEAL),(.647,.064,PALE),(.659,.064,CELADON),
                       (.66,.053,(103,63,33))],12)
    profile(m,'ink',.235,-.035,[(.512,0,0,.211,.241,INDIGO),
             (.55,0,0,.234,.257,TEAL),(.587,0,0,.19,.206,TEAL)],20)
    return m


def assets():
    for name,dye in DYES.items():
        yield 'field_futon_'+name, mattress(dye)
    yield 'field_paired_futons', mattress(DYES['phoenix'],2)
    yield 'field_rest_mat', rest_mat()
    yield 'field_cloth_bolts', mattress(TEAL,1,True)


if __name__ == "__main__":
    for label,m in assets():
        for path,b in encode(label,m).items():
            (ENV/path).write_bytes(b)
