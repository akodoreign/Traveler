"""Lady Sanae's folding screen, writing tray and stored futon in M217.

Build with python -B tools/field_sanae.py. The cabinet fits the old
1.0 by 1.5 metre bedding solid and never obstructs the open aisle.
"""
from math import copysign, cos, sin, pi
from field_furniture import (ENV, Mesh, box, bar, BLACK, BRASS, PALE, BRONZE,
                             INDIGO, LACQUER)
from field_joinery import BOARD
from field_tableware import writer
from field_surface import fine_furniture

BLUE = (83, 150, 193)
CLOUD = (213, 227, 214)
TIDE = (50, 97, 126)
LINEN = (252, 229, 180)
WOOD = (123, 68, 38)


def folded(m,y,w,d,shade):
    # Rolled binding where the quilt folds back under itself.
    points,faces,colors=[],[],[]
    n=32
    for j,(height,bloat,tint) in enumerate(((0.,.94,TIDE),(.018,.995,shade),
            (.046,1.,shade),(.067,.984,shade),(.078,.935,shade))):
        for i in range(n):
            t=2*pi*i/n
            def turn(q):
                return copysign(abs(q)**.44,q)
            points.append((bloat*w*turn(cos(t)),y+height,.341+bloat*d*turn(sin(t))))
            colors.append(tint)
            if j:
                a=(j-1)*n+i
                b=(j-1)*n+(i+1)%n
                faces.extend(((a,a+n,b),(b,a+n,b+n)))
    for i in range(1,n-1):
        faces.extend(((0,i,i+1),(4*n,4*n+i+1,4*n+i)))
    m.tris('ink',points,faces,[(.5,.5)]*len(points),colors)


def leaf(side):
    m=Mesh()
    box(m,0,.058,0,.372,.639,.024,LINEN,'washi')
    for x in (-.185,.185):
        box(m,x,0,0,.028,.725,.043,INDIGO)
        for y in (.04,.63):
            box(m,x,y,0,.033,.055,.051,BRONZE)
    for y in (.049,.102,.69):
        box(m,0,y,0,.396,.028,.048,TIDE)
    for sign in (-1,1):
        z=sign*.014
        # One continuous marsh scene across the hinged leaves.
        if side<0:
            for j in range(5):
                start=(-.144+j*.059,.123,z)
                end=(-.124+.061*j,.244+.128*sin(j*1.24+.37)**2,z)
                bar(m,start,end,.006,TIDE,6)
                bar(m,(end[0]-.042,end[1]-.033,z),end,.006,TIDE,6)
                bar(m,end,(end[0]+.012,end[1]+.052,z),.009,BRONZE,6)
            flock=((-0.072,.502),(.054,.557))
        else:
            bar(m,(.014,.514,sign*.013),(.014,.514,sign*.019),.095,(215,99,39),28)
            for j in range(4):
                h=.203+j*.041
                bar(m,(-.143,h,z),(.153-j*.037,h,z),.005,TIDE,6)
            flock=((-0.069,.408),)
        for x,y in flock:
            for step in (-1,1):
                bar(m,(x,y,sign*.022),(x+step*.042,y+.037,sign*.022),.007,INDIGO,6)
                bar(m,(x+step*.042,y+.037,sign*.022),(x+step*.076,y+.032,sign*.022),.005,INDIGO,6)
    return m


def bureau():
    m=Mesh()
    box(m,0,.006,0,1.014,.489,1.519,(185,148,121),BOARD)
    for y,h,w,d,shade in ((.009,.069,1.04,1.541,BLACK),(.067,.018,1.045,1.544,BRONZE),
                           (.437,.051,1.052,1.551,INDIGO),(.488,.017,1.048,1.547,BRASS),
                           (.499,.044,1.056,1.558,WOOD),(.541,.018,1.025,1.531,LACQUER)):
        box(m,0,y,0,w,h,d,shade)
    for sign in (-1,1):
        for x in (-.24,.24):
            box(m,x,.119,.764*sign,.435,.284,.033,INDIGO)
            box(m,x,.145,.781*sign,.398,.228,.022,TIDE)
            bar(m,(x,.266,.79*sign),(x,.266,.809*sign),.042,BRASS,10)
        for z in (-.362,.362):
            box(m,.509*sign,.142,z,.031,.241,.643,TIDE)
            box(m,.523*sign,.166,z,.016,.196,.592,INDIGO)
    # Keep the book by its Check. The partition sits on the same cabinet.
    m.add(writer(),at=(.023,.559,-.453))
    for sign in (-1,1):
        m.add(leaf(sign),at=(sign*.204,.559,-.102),yaw=sign*.254)
    for y in (.58,1.196):
        bar(m,(0,y,-.052),(0,y+.061,-.052),.018,BRONZE)
    for i,tint in enumerate((BLUE,PALE,BLUE)):
        folded(m,.559+.077*i,.453-.008*i,.306-.006*i,tint)
    for s in (-1,1):
        x=.26*s
        box(m,x,.787,.343,.044,.009,.527,PALE)
        box(m,x,.793,.343,.014,.012,.526,BRASS)
    for z in (.184,.513):
        bar(m,(-.348,.796,z),(.348,.796,z),.006,CLOUD,6)
    bar(m,(-.327,.887,.431),(.327,.887,.431),.094,CLOUD,16)
    for s in (-1,1):
        bar(m,(s*.257,.887,.431),(s*.285,.887,.431),.098,TIDE,16)
        bar(m,(s*.322,.887,.431),(s*.337,.887,.431),.077,PALE,16)
    return m


def files():
    return fine_furniture('field_sanae_bureau',bureau())


if __name__=='__main__':
    for name,data in files().items():
        (ENV/name).write_bytes(data)
